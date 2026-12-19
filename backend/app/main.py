import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import db as database
from .agents.oversight import EscalationLoop
from .api import auth, cameras, incidents, roles, ws
from .config import get_settings
from .seed import seed

log = logging.getLogger(__name__)


def purge_old_evidence(folder: str, days: int) -> int:
    """Delete evidence frames older than the retention period."""
    cutoff = time.time() - days * 86400
    removed = 0
    for path in Path(folder).glob("*.jpg"):
        if path.stat().st_mtime < cutoff:
            path.unlink(missing_ok=True)
            removed += 1
    return removed


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.validate_for_production()
    database.Base.metadata.create_all(database.engine)
    with database.SessionLocal() as session:
        seed(session)
    purge_old_evidence(settings.evidence_dir, settings.retention_days)
    loop = EscalationLoop(database.SessionLocal, settings.escalation_tick_s)
    loop.start()
    try:
        yield
    finally:
        loop.stop()


def create_app() -> FastAPI:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    app = FastAPI(
        title="Nöbetçi",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )
    origins = [o.strip() for o in get_settings().cors_origins.split(",") if o.strip()]
    if origins:
        app.add_middleware(
            CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"]
        )
    for module in (auth, cameras, incidents, roles, ws):
        app.include_router(module.router, prefix="/api")
    return app


app = create_app()
