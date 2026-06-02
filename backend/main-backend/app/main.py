from contextlib import asynccontextmanager
from collections import defaultdict, deque
import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.init_db import create_schema, seed_required_records
from app.db.session import SessionLocal
from app.modules.academics.router import router as academics_router
from app.modules.ai.router import router as ai_router
from app.modules.analytics.router import router as analytics_router
from app.modules.assets.router import router as assets_router
from app.modules.auth.router import router as auth_router
from app.modules.courses.router import router as courses_router
from app.modules.enrollments.router import router as enrollments_router
from app.modules.finance.router import router as finance_router
from app.modules.library.router import router as library_router
from app.modules.nlp.router import router as nlp_router
from app.modules.portal.router import router as portal_router
from app.modules.realtime.router import router as realtime_router
from app.modules.reports.router import router as reports_router
from app.modules.settings.router import router as settings_router
from app.modules.staff.router import router as staff_router
from app.modules.students_compat import router as students_router
from app.modules.transport.router import router as transport_router
from app.modules.users.router import router as users_router
from app.modules.workspace.router import router as workspace_router


configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()
_request_windows: dict[str, deque[float]] = defaultdict(deque)


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("Starting %s", settings.project_name)
    create_schema()
    with SessionLocal() as db:
        seed_required_records(db)
    yield
    logger.info("Stopping %s", settings.project_name)


app = FastAPI(title=settings.project_name, version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logging_and_rate_limit(request: Request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    window = _request_windows[client_ip]
    cutoff = now - settings.rate_limit_window_seconds
    while window and window[0] < cutoff:
        window.popleft()
    if len(window) >= settings.rate_limit_requests:
        logger.warning("Rate limit exceeded ip=%s path=%s", client_ip, request.url.path)
        return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})
    window.append(now)

    started = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    logger.info(
        "request method=%s path=%s status=%s duration_ms=%s",
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
    )
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/health", tags=["system"])
def health() -> dict:
    return {"status": "ok", "service": "backend"}


for router in [
    auth_router,
    academics_router,
    users_router,
    courses_router,
    enrollments_router,
    analytics_router,
    assets_router,
    transport_router,
    finance_router,
    library_router,
    settings_router,
    staff_router,
    portal_router,
    realtime_router,
    reports_router,
    ai_router,
    nlp_router,
    workspace_router,
    students_router,
]:
    app.include_router(router)
