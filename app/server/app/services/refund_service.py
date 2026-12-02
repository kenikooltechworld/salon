"""Refund service for managing refund operations."""
from __future__ import annotations

import logging
import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.payment import Payment
from app.models.refund import Refund
from app.services.paystack_service import PaystackService

logger = logging.getLogger(__name__)


class RefundService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.paystack = PaystackService()

    async def create_refund(
        self,
        payment_id: uuid.UUID,
        amount: Decimal,
        reason: str,
    ) -> dict[str, Any]:
        """
        Create a refund for a payment.

        Validates that:
        1. Payment exists and is in success status
        2. Refund amount does not exceed original payment amount
        3. No duplicate refund for same payment (pending/success)

        Args:
            payment_id: Payment ID to refund
            amount: Refund amount
            reason: Reason for refund

        Returns:
            Dictionary with refund details

        Raises:
            ValueError: If validation fails
        """
        payment = await self.session.get(Payment, payment_id)
        if not payment:
            raise ValueError(f"Payment {payment_id} not found")

        if payment.status != "success":
            raise ValueError(f"Payment must be in success status, current status: {payment.status}")

        if amount > payment.amount:
            raise ValueError(
                f"Refund amount {amount} exceeds original payment amount {payment.amount}"
            )

        if amount <= 0:
            raise ValueError("Refund amount must be greater than 0")

        existing_refund = (
            await self.session.execute(
                select(Refund).where(
                    Refund.payment_id == payment_id,
                    Refund.status.in_(["pending", "success"]),
                )
            )
        ).scalar_one_or_none()

        if existing_refund:
            raise ValueError(f"Refund already exists for payment {payment_id}")

        logger.info(f"Processing refund for payment {payment_id}: amount={amount}, reason={reason}")

        gateway = (payment.gateway or "").lower()

        if gateway != "paystack":
            logger.warning(
                "Payment %s uses gateway '%s' (reference=%s); skipping Paystack refund API call. "
                "Marking refund as manual/success.",
                payment_id,
                gateway or "unknown",
                payment.reference,
            )
            refund = Refund(
                tenant_id=payment.tenant_id,
                payment_id=payment_id,
                amount=amount,
                reason=reason,
                status="success",
                paystack_reference=f"manual-refund-{payment.reference}",
                metadata_={
                    "gateway": gateway or "unknown",
                    "manual_refund": True,
                    "note": "Non-Paystack payment; refund recorded manually without gateway API call.",
                },
            )
            self.session.add(refund)
            await self.session.flush()

            logger.info(f"Manual refund {refund.id} recorded with status success")

            return {
                "refund_id": str(refund.id),
                "payment_id": str(payment.id),
                "amount": refund.amount,
                "reason": refund.reason,
                "status": refund.status,
                "reference": refund.paystack_reference,
                "created_at": refund.created_at,
                "updated_at": refund.updated_at,
            }

        try:
            paystack_response = await self.paystack.create_refund(
                transaction=payment.reference,
                amount_kobo=int(amount * 100),
                merchant_note=reason,
            )

            refund = Refund(
                tenant_id=payment.tenant_id,
                payment_id=payment_id,
                amount=amount,
                reason=reason,
                status="pending",
                paystack_reference=paystack_response.get("reference", ""),
                metadata_={"paystack_response": paystack_response},
            )
            self.session.add(refund)
            await self.session.flush()

            logger.info(f"Refund {refund.id} created with status pending")

            return {
                "refund_id": str(refund.id),
                "payment_id": str(payment.id),
                "amount": refund.amount,
                "reason": refund.reason,
                "status": refund.status,
                "reference": refund.paystack_reference,
                "created_at": refund.created_at,
                "updated_at": refund.updated_at,
            }

        except Exception as e:
            logger.error(f"Error processing refund with Paystack: {e}")
            raise ValueError(f"Failed to process refund: {str(e)}") from e

    async def get_refund(self, refund_id: uuid.UUID) -> Refund | None:
        return await self.session.get(Refund, refund_id)

    async def get_refund_by_reference(self, reference: str) -> Refund | None:
        result = await self.session.execute(
            select(Refund).where(Refund.paystack_reference == reference)
        )
        return result.scalar_one_or_none()

    async def update_refund_status(
        self,
        refund_id: uuid.UUID,
        status: str,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if status not in ["pending", "success", "failed"]:
            raise ValueError(f"Invalid status: {status}")

        refund = await self.session.get(Refund, refund_id)
        if not refund:
            raise ValueError(f"Refund {refund_id} not found")

        refund.status = status
        if metadata:
            refund.metadata_.update(metadata)
        await self.session.flush()

        logger.info(f"Refund {refund_id} status updated to {status}")

        return {
            "refund_id": str(refund.id),
            "payment_id": str(refund.payment_id),
            "amount": refund.amount,
            "reason": refund.reason,
            "status": refund.status,
            "reference": refund.paystack_reference,
            "created_at": refund.created_at,
            "updated_at": refund.updated_at,
        }

    async def list_refunds(
        self,
        payment_id: uuid.UUID | None = None,
        status: str | None = None,
        skip: int = 0,
        limit: int = 10,
    ) -> dict[str, Any]:
        from sqlalchemy import func as sqlfunc

        query = select(Refund)
        count_query = select(sqlfunc.count()).select_from(Refund)

        if payment_id:
            query = query.where(Refund.payment_id == payment_id)
            count_query = count_query.where(Refund.payment_id == payment_id)

        if status:
            query = query.where(Refund.status == status)
            count_query = count_query.where(Refund.status == status)

        total = (await self.session.execute(count_query)).scalar_one()
        query = query.order_by(Refund.created_at.desc()).offset(skip).limit(limit)
        refunds = list((await self.session.execute(query)).scalars().all())

        return {
            "total": total,
            "refunds": refunds,
        }