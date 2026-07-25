from __future__ import annotations

import asyncio
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.api import analytics, auth, campaigns, links, redirects, system
from app.config import BASE_DIR, get_settings
from app.database import Base, SessionLocal, engine
from app.realtime import redis_realtime_listener
from app.seed import ensure_seed


logger = logging.getLogger("linkpulse.api")
STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        ensure_seed(db)
        db.execute(text("SELECT 1"))
    stop_event = asyncio.Event()
    listener_task = asyncio.create_task(redis_realtime_listener(stop_event))
    logger.info("%s %s started in %s mode", settings.app_name, settings.app_version, settings.app_env)
    try:
        yield
    finally:
        stop_event.set()
        listener_task.cancel()
        try:
            await listener_task
        except asyncio.CancelledError:
            pass


settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="A production-ready URL shortener with real-time analytics, caching, background processing and a portfolio-grade user experience.",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_id_and_timing(request: Request, call_next):
    import secrets

    request_id = request.headers.get("x-request-id", secrets.token_hex(8))
    started = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Request-Id"] = request_id
    response.headers["X-Response-Time-Ms"] = f"{(time.perf_counter() - started) * 1000:.3f}"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response


@app.exception_handler(HTTPException)
async def http_error(_request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"error": {"code": exc.status_code, "message": exc.detail}})


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error for %s", request.url.path)
    return JSONResponse(status_code=500, content={"error": {"code": 500, "message": "An unexpected error occurred"}})


app.include_router(system.router)
app.include_router(auth.router)
app.include_router(links.router)
app.include_router(campaigns.router)
app.include_router(analytics.router)
app.include_router(redirects.router)

app.mount("/assets", StaticFiles(directory=STATIC_DIR / "assets"), name="assets")


@app.get("/", include_in_schema=False)
def landing() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/app", include_in_schema=False)
def dashboard_app() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/robots.txt", include_in_schema=False)
def robots() -> FileResponse:
    return FileResponse(STATIC_DIR / "robots.txt")
