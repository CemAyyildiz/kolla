"""Oversight: response-time enforcement and the accountability report.

Escalation deadlines are enforced by a deterministic timer, not by a model: a safety
deadline must fire even when the LLM provider is down. The agent part reads the same
record and writes the weekly account for the principal.
"""

import logging
import threading

from sqlalchemy.orm import Session

from .. import clock
from ..llm.client import LLMClient, LLMError
from ..llm.loop import Tool, Trace, params, run_agent
from ..models import MANAGEMENT, StoredReport
from ..serializers import incident_out
from ..services import incidents, reports

log = logging.getLogger(__name__)

SYSTEM = """You are the oversight agent of a school safety system in Türkiye. You write the
weekly accountability report for the school principal. Call get_response_stats,
get_open_incidents and get_violations, then call build_report with a short Turkish report:
what happened, how fast staff responded against the deadlines, which steps were missed, and
two concrete improvements. Refer to staff by role, state facts only, and do not speculate."""


class EscalationLoop:
    """Background thread that walks overdue incidents up the chain."""

    def __init__(self, session_factory, interval_s: float) -> None:
        self._session_factory = session_factory
        self._interval = interval_s
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="escalation", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=5)

    def _run(self) -> None:
        while not self._stop.wait(self._interval):
            try:
                with self._session_factory() as db:
                    incidents.escalate_overdue(db)
            except Exception:
                log.exception("escalation tick failed")


def build_report(db: Session, llm: LLMClient) -> StoredReport:
    """Weekly narrative for management. Raises LLMError if the model is unavailable."""
    stored: list[StoredReport] = []

    def get_open_incidents(_: dict) -> dict:
        return {"open": [incident_out(i) for i in reports.open_incidents(db)]}

    def build(args: dict) -> dict:
        body = str(args.get("text", "")).strip()
        if not body:
            return {"error": "text is required"}
        report = StoredReport(kind="management", text=body, generated_at=clock.now())
        db.add(report)
        db.commit()
        stored.append(report)
        return {"saved": True}

    tools = [
        Tool(
            "get_response_stats",
            "Counts and response times for the last 7 days.",
            params(),
            lambda _: reports.weekly(db),
        ),
        Tool(
            "get_open_incidents", "Incidents nobody has closed yet.", params(), get_open_incidents
        ),
        Tool(
            "get_violations",
            "Missed response deadlines in the last 7 days.",
            params(),
            lambda _: {"violations": reports.violations(db)},
        ),
        Tool(
            "build_report",
            "Save the finished weekly report.",
            params({"text": {"type": "string"}}, ["text"]),
            build,
        ),
    ]
    trace = Trace(db, "oversight", roles=set(MANAGEMENT))
    trace.record("start", "haftalık denetim raporu")
    run_agent(
        llm,
        system=SYSTEM,
        user="Write this week's report.",
        tools=tools,
        trace=trace,
        done=lambda: bool(stored),
        max_steps=6,
    )
    if not stored:
        raise LLMError("Agent raporu tamamlamadı")
    return stored[0]
