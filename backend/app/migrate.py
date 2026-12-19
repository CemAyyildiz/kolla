"""Schema migrations (Alembic), run at start-up.

A database that was created before migrations existed already has the baseline tables, so it
is stamped at the baseline and only later revisions are applied to it.
"""

import logging
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, inspect

log = logging.getLogger(__name__)
BASELINE = "0001"


def config(engine: Engine) -> Config:
    cfg = Config()
    cfg.set_main_option("script_location", str(Path(__file__).parent / "migrations"))
    cfg.attributes["engine"] = engine
    return cfg


def run(engine: Engine) -> None:
    cfg = config(engine)
    tables = set(inspect(engine).get_table_names())
    if "users" in tables and "alembic_version" not in tables:
        log.info("existing schema without migration history: stamping baseline")
        command.stamp(cfg, BASELINE)
    command.upgrade(cfg, "head")
