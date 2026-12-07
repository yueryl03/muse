import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings, get_settings
from app.db import make_engine, make_session_factory
from app.logging_config import log
from app.routers import assets, campaigns, jobs, metrics, reviews
from app.seed import seed_sample_campaigns, seed_workspace
from app.storage import LocalStorage


@asynccontextmanager
async def lifespan(app: FastAPI):
    factory = app.state.session_factory
    if factory is not None:
        session = factory()
        try:
            seed_workspace(session)
            if app.state.settings.mode == "demo" and app.state.settings.muse_seed_samples:
                seed_sample_campaigns(session)
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    yield


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title="Muse API", version="0.2.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.storage = LocalStorage(Path(settings.storage_dir))
    if settings.database_url:
        engine = make_engine(settings.database_url)
        app.state.engine = engine
        app.state.session_factory = make_session_factory(engine)
    else:
        app.state.engine = None
        app.state.session_factory = None
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def access_log(request: Request, call_next):
        request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
        started = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        log.info(
            "request",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        response.headers["x-request-id"] = request_id
        return response

    app.include_router(campaigns.router)
    app.include_router(jobs.router)
    app.include_router(assets.router)
    app.include_router(reviews.router)
    app.include_router(metrics.router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/v1/mode")
    def mode() -> dict[str, str]:
        live = settings.mode == "live"
        return {
            "mode": "live" if live else "demo",
            "generation": "live" if live else "sample",
        }

    return app


app = create_app()
