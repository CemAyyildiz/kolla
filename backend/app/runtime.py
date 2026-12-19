"""Process-wide singletons: the LLM client, the frame pipeline and the agent worker pool."""

import logging
from concurrent.futures import ThreadPoolExecutor

from . import db as database
from .agents import incident as incident_agent
from .config import get_settings
from .llm.client import LLMClient
from .vision.pipeline import Clip, Pipeline

log = logging.getLogger(__name__)

llm: LLMClient = LLMClient.from_settings(get_settings())
_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="agent")
_pipeline: Pipeline | None = None


def handle_clip(clip: Clip) -> None:
    with database.SessionLocal() as session:
        incident_agent.run(session, llm, clip)


def submit_clip(clip: Clip) -> None:
    _executor.submit(_guarded, clip)


def _guarded(clip: Clip) -> None:
    try:
        handle_clip(clip)
    except Exception:
        log.exception("agent worker failed")


def get_pipeline() -> Pipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = Pipeline(on_clip=submit_clip)
    return _pipeline


def reset_pipeline(pipeline: Pipeline | None = None) -> None:
    global _pipeline
    _pipeline = pipeline
