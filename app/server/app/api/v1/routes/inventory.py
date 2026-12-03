from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.lib.deps import db_session, require_roles
from app.models.inventory import InventoryItem
from app.models.user import User
from app.schemas.inventory import InventoryItemCreate, InventoryItemRead, InventoryItemUpdate

router = APIRouter(prefix="/inventory", tags=["inventory"])


def _read(item: InventoryItem) -> dict:
    payload = InventoryItemRead.model_validate(item).model_dump(mode="json")
    return payload


@router.get("")
async def list_inventory(
    active_only: bool = Query(True),
    current_user: User = Depends(require_roles("owner", "admin", "manager")),
    session: AsyncSession = Depends(db_session),
):
    query = select(InventoryItem).where(InventoryItem.tenant_id == current_user.tenant_id)
    if active_only:
        query = query.where(InventoryItem.is_active.is_(True))
    result = await session.execute(query.order_by(InventoryItem.name.asc()))
    items = result.scalars().all()
    return {"data": [_read(item) for item in items]}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_inventory_item(
    payload: InventoryItemCreate,
    current_user: User = Depends(require_roles("owner", "admin", "manager")),
    session: AsyncSession = Depends(db_session),
):
    values = payload.model_dump()
    values["name"] = payload.name.strip()
    values["sku"] = payload.sku.strip()
    item = InventoryItem(tenant_id=current_user.tenant_id, **values)
    session.add(item)
    try:
        await session.flush()
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="An inventory item with this SKU already exists") from exc
    await session.refresh(item)
    return {"data": _read(item)}


@router.patch("/{item_id}")
async def update_inventory_item(
    item_id: uuid.UUID,
    payload: InventoryItemUpdate,
    current_user: User = Depends(require_roles("owner", "admin", "manager")),
    session: AsyncSession = Depends(db_session),
):
    item = (
        await session.execute(
            select(InventoryItem).where(
                InventoryItem.id == item_id,
                InventoryItem.tenant_id == current_user.tenant_id,
            )
        )
    ).scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    for key, value in payload.model_dump(exclude_unset=True).items():
        if key in {"name", "sku", "unit"} and value is not None:
            value = value.strip()
        setattr(item, key, value)
    try:
        await session.flush()
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="An inventory item with this SKU already exists") from exc
    await session.refresh(item)
    return {"data": _read(item)}


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def archive_inventory_item(
    item_id: uuid.UUID,
    current_user: User = Depends(require_roles("owner", "admin", "manager")),
    session: AsyncSession = Depends(db_session),
):
    item = (
        await session.execute(
            select(InventoryItem).where(
                InventoryItem.id == item_id,
                InventoryItem.tenant_id == current_user.tenant_id,
            )
        )
    ).scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=404, detail="Inventory item not found")
    item.is_active = False
    await session.flush()
