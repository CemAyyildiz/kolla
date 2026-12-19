import logging
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import db as database
from . import migrate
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


class RetentionLoop:
    """Deletes expired evidence on a schedule, not only when the service happens to restart."""

    def __init__(self, folder: str, days: int, every_s: float = 3600.0) -> None:
        self._folder, self._days, self._every_s = folder, days, every_s
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="retention", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        while True:
            try:
                removed = purge_old_evidence(self._folder, self._days)
                if removed:
                    log.info("retention: deleted %s expired evidence frame(s)", removed)
            except OSError:
                log.exception("retention run failed")
            if self._stop.wait(self._every_s):
                return


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.validate_for_production()
    migrate.run(database.engine)
    with database.SessionLocal() as session:
        seed(session)
    retention = RetentionLoop(settings.evidence_dir, settings.retention_days)
    retention.start()
    loop = EscalationLoop(database.SessionLocal, settings.escalation_tick_s)
    loop.start()
    try:
        yield
    finally:
        loop.stop()
        retention.stop()


def create_app() -> FastAPI:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    # httpx logs every request URL at INFO; CallMeBot carries the API key and phone in it.
    logging.getLogger("httpx").setLevel(logging.WARNING)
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
