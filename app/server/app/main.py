"""FastAPI application entrypoint."""
from __future__ import annotations

import asyncio
import logging
import sys
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
import socketio
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

# psycopg async is not compatible with ProactorEventLoop on Windows.
if sys.platform == "win32":
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    except Exception:  # pragma: no cover
        pass

from app.api.v1.router import api_router
from app.config import settings
from app.db import close_engine, get_session_factory, init_engine
from app.lib.csrf import enforce_csrf
from app.lib.socketio import sio
from app.lib.tenant_context import resolve_tenant_from_request
from app.routes.root_routes import router as root_router
from app.services.appointment_reminder_service import run_appointment_reminders
from app.services.subscription_service import SubscriptionService

logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
logger = logging.getLogger(__name__)


scheduler: AsyncIOScheduler | None = None


async def run_trial_expiry_check() -> None:
    """Background job: auto-downgrade expired trials to Free plan."""
    factory = get_session_factory() or init_engine()
    if factory is None:
        return
    try:
        async with factory() as session:
            downgraded = await SubscriptionService.process_expired_trials(session)
            downgraded += await SubscriptionService.process_expired_paid_subscriptions(session)
            await session.commit()
            if downgraded:
                logger.info("Subscription expiry job downgraded %d subscription(s)", downgraded)
    except Exception:
        logger.exception("Trial expiry job failed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: initialize and dispose database resources."""
    global scheduler
    init_engine()
    scheduler = AsyncIOScheduler(timezone="UTC")
    scheduler.add_job(
        run_appointment_reminders,
        trigger="interval",
        minutes=15,
        id="appointment_reminders",
        replace_existing=True,
    )
    scheduler.add_job(
        run_trial_expiry_check,
        trigger="cron",
        hour=0,
        minute=5,
        id="trial_expiry_check",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("APScheduler started: appointment reminders every 15 minutes, subscription expiry check daily at 00:05 UTC")
    try:
        yield
    finally:
        if scheduler:
            scheduler.shutdown(wait=False)
            logger.info("APScheduler shutdown")
        await close_engine()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        debug=settings.debug,
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def subdomain_tenant_middleware(request: Request, call_next):
        try:
            factory = get_session_factory() or init_engine() and get_session_factory()
            if factory is not None:
                async with factory() as session:
                    await resolve_tenant_from_request(request, session)
        except Exception as e:
            from fastapi import HTTPException
            from fastapi.responses import JSONResponse
            if isinstance(e, HTTPException):
                return JSONResponse(status_code=e.status_code, content={"detail": e.detail})
        return await call_next(request)

    @app.middleware("http")
    async def csrf_middleware(request: Request, call_next):
        from fastapi import HTTPException
        from fastapi.responses import JSONResponse
        try:
            await enforce_csrf(request)
        except HTTPException as e:
            return JSONResponse(status_code=e.status_code, content={"detail": e.detail})
        return await call_next(request)

    # CORS must be OUTERMOST (added last) so it wraps ALL responses,
    # including early returns from csrf/subdomain middleware.
    origins = settings.cors_origins_list
    allow_credentials = origins != ["*"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_origin_regex=settings.cors_origin_regex,
        allow_credentials=allow_credentials,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    from fastapi.responses import JSONResponse

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        # Return via JSONResponse so the response flows back through the
        # (now-outer) CORS middleware and error responses still carry headers.
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    app.include_router(root_router)
    app.include_router(api_router, prefix=settings.api_prefix)

    return app


fastapi_app = create_app()
app = socketio.ASGIApp(sio, other_asgi_app=fastapi_app)
