"""Pattern agent: turns repeated low-level sightings at one place and hour into a case file.

Patterns are keyed by location and time slot. No identity is ever stored.
"""

import logging
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import clock
from ..bus import bus
from ..config import get_settings
from ..llm.client import LLMClient, LLMError
from ..llm.loop import Tool, Trace, params, run_agent
from ..models import CaseFile, Location, Observation, PatternThreshold, Role, StoredReport
from ..serializers import case_file_out
from ..services import routing

log = logging.getLogger(__name__)
WINDOW_DAYS = 14
MIN_THRESHOLD, MAX_THRESHOLD = 2, 10
AUDIENCE = {Role.COUNSELOR}

SYSTEM = """You are the pattern agent of a school safety system in Türkiye. You look at repeated
low-severity sightings recorded at one location and hour, and decide whether they look like
possible bullying that the school counselor should review.

Procedure: call get_observations for the cluster you were given. If the sightings repeat on
different days and describe similar behaviour, open a case file with open_case_file (or extend
the existing open one with add_to_case_file). If they look unrelated or harmless, do nothing and
say why. You may call adjust_threshold when a location is clearly noisier or more sensitive.

Never guess who is involved; you only know place and time. Write summary, suggestion and notes
in Turkish. The suggestion must be a preventive, pedagogical step (extra duty teacher at that
hour, a class meeting, a peer-support activity), never a punishment."""

REPORT_SYSTEM = """You are the pattern agent of a school safety system in Türkiye, writing the
counselor's weekly preventive report. Call get_clusters, then call build_counselor_report with
a short Turkish report: where and at which hour tension concentrates, how it changed, and two
or three preventive, pedagogical steps. Do not mention or guess any individual."""


def threshold_for(db: Session, location_id: int, slot: str) -> int:
    row = db.scalar(
        select(PatternThreshold).where(
            PatternThreshold.location_id == location_id, PatternThreshold.time_slot == slot
        )
    )
    return row.threshold if row else get_settings().pattern_threshold


def shift_threshold(db: Session, location_id: int, slot: str, delta: int) -> int:
    row = db.scalar(
        select(PatternThreshold).where(
            PatternThreshold.location_id == location_id, PatternThreshold.time_slot == slot
        )
    )
    if row is None:
        row = PatternThreshold(
            location_id=location_id, time_slot=slot, threshold=get_settings().pattern_threshold
        )
        db.add(row)
    row.threshold = min(max(row.threshold + delta, MIN_THRESHOLD), MAX_THRESHOLD)
    db.commit()
    return row.threshold


def clusters(db: Session) -> list[dict]:
    """Unfiled observations of the last two weeks grouped by place and hour."""
    since = clock.now() - timedelta(days=WINDOW_DAYS)
    rows = db.execute(
        select(Observation.location_id, Observation.time_slot, func.count())
        .where(Observation.case_file_id.is_(None), Observation.at >= since)
        .group_by(Observation.location_id, Observation.time_slot)
    ).all()
    out = []
    for location_id, slot, count in rows:
        location = db.get(Location, location_id)
        out.append(
            {
                "location_id": location_id,
                "location": location.name if location else "?",
                "time_slot": slot,
                "unfiled_observations": count,
                "count": count,
                "threshold": threshold_for(db, location_id, slot),
            }
        )
    return sorted(out, key=lambda c: -c["unfiled_observations"])


def _open_file(db: Session, location_id: int, slot: str) -> CaseFile | None:
    return db.scalar(
        select(CaseFile).where(
            CaseFile.location_id == location_id,
            CaseFile.time_slot == slot,
            CaseFile.status == "open",
        )
    )


def _unfiled(db: Session, location_id: int, slot: str) -> list[Observation]:
    since = clock.now() - timedelta(days=WINDOW_DAYS)
    return list(
        db.scalars(
            select(Observation)
            .where(
                Observation.location_id == location_id,
                Observation.time_slot == slot,
                Observation.case_file_id.is_(None),
                Observation.at >= since,
            )
            .order_by(Observation.at)
        )
    )


def _publish(cf: CaseFile) -> None:
    bus.publish("casefile.updated", case_file_out(cf), roles=AUDIENCE)


def _tools(db: Session, opened: list[int]) -> list[Tool]:
    text, integer = {"type": "string"}, {"type": "integer"}
    cluster = {"location_id": integer, "time_slot": text}

    def get_observations(args: dict) -> dict:
        location_id, slot = int(args["location_id"]), str(args["time_slot"])
        existing = _open_file(db, location_id, slot)
        return {
            "threshold": threshold_for(db, location_id, slot),
            "open_case_file_id": existing.id if existing else None,
            "observations": [
                {
                    "at": clock.to_local(o.at, get_settings().timezone).strftime("%Y-%m-%d %H:%M"),
                    "kind": o.kind,
                    "description": o.description,
                }
                for o in _unfiled(db, location_id, slot)
            ],
        }

    def open_case_file(args: dict) -> dict:
        location_id, slot = int(args["location_id"]), str(args["time_slot"])
        if _open_file(db, location_id, slot):
            return {"error": "an open case file exists; use add_to_case_file"}
        observations = _unfiled(db, location_id, slot)
        if len(observations) < MIN_THRESHOLD:
            return {"error": "not enough observations to open a case file"}
        cf = CaseFile(
            location_id=location_id,
            time_slot=slot,
            summary=str(args.get("summary", "")),
            suggestion=str(args.get("suggestion", "")),
            created_at=clock.now(),
        )
        db.add(cf)
        db.flush()
        for obs in observations:
            obs.case_file_id = cf.id
        db.commit()
        db.refresh(cf)
        opened.append(cf.id)
        _publish(cf)
        return {"case_file_id": cf.id, "observations_attached": len(observations)}

    def add_to_case_file(args: dict) -> dict:
        cf = db.get(CaseFile, int(args["case_file_id"]))
        if cf is None or cf.status != "open":
            return {"error": "no such open case file"}
        observations = _unfiled(db, cf.location_id, cf.time_slot)
        for obs in observations:
            obs.case_file_id = cf.id
        note = str(args.get("note", "")).strip()
        if note:
            cf.summary = f"{cf.summary}\n{note}".strip()
        db.commit()
        db.refresh(cf)
        _publish(cf)
        return {"case_file_id": cf.id, "observations_attached": len(observations)}

    def adjust_threshold(args: dict) -> dict:
        delta = 1 if int(args.get("delta", 0)) > 0 else -1
        value = shift_threshold(db, int(args["location_id"]), str(args["time_slot"]), delta)
        return {"threshold": value}

    return [
        Tool(
            "get_observations",
            "Unfiled low-severity sightings for one location and hour.",
            params(cluster, ["location_id", "time_slot"]),
            get_observations,
        ),
        Tool(
            "open_case_file",
            "Open a possible-bullying case file for the counselor.",
            params({**cluster, "summary": text, "suggestion": text}, [*cluster, "summary"]),
            open_case_file,
        ),
        Tool(
            "add_to_case_file",
            "Attach new sightings and a note to an open case file.",
            params({"case_file_id": integer, "note": text}, ["case_file_id"]),
            add_to_case_file,
        ),
        Tool(
            "adjust_threshold",
            "Raise (+1) or lower (-1) how many sightings open a file at this place and hour.",
            params({**cluster, "delta": integer}, [*cluster, "delta"]),
            adjust_threshold,
        ),
    ]


def review_cluster(db: Session, llm: LLMClient, location_id: int, slot: str) -> list[int]:
    """Let the agent decide on one cluster. Returns ids of case files it opened."""
    opened: list[int] = []
    touched = {"done": False}
    tools = _tools(db, opened)
    for tool in tools[1:]:
        tool.handler = _mark(tool.handler, touched)
    trace = Trace(db, "pattern", roles=AUDIENCE | {Role.VICE_PRINCIPAL, Role.PRINCIPAL})
    location = db.get(Location, location_id)
    trace.record("start", location.name if location else "?", {"time_slot": slot})
    try:
        run_agent(
            llm,
            system=SYSTEM,
            user=f"Cluster to review: location_id={location_id} "
            f"({location.name if location else '?'}), time_slot={slot}.",
            tools=tools,
            trace=trace,
            done=lambda: touched["done"],
            max_steps=5,
        )
    except LLMError as exc:
        trace.record("error", "agent", f"Model yanıt vermedi: {exc}")
    return opened


def _mark(handler, touched: dict):
    def wrapped(args: dict) -> dict:
        result = handler(args)
        if "error" not in result:
            touched["done"] = True
        return result

    return wrapped


def on_observation(db: Session, llm: LLMClient, location_id: int, at: datetime) -> None:
    slot = routing.time_slot(at)
    count = len(_unfiled(db, location_id, slot))
    if _open_file(db, location_id, slot) or count >= threshold_for(db, location_id, slot):
        review_cluster(db, llm, location_id, slot)


def scan(db: Session, llm: LLMClient) -> int:
    opened = 0
    for cluster in clusters(db):
        has_open = _open_file(db, cluster["location_id"], cluster["time_slot"]) is not None
        if has_open or cluster["unfiled_observations"] >= cluster["threshold"]:
            opened += len(review_cluster(db, llm, cluster["location_id"], cluster["time_slot"]))
    return opened


def apply_verdict(db: Session, cf: CaseFile, verdict: str) -> CaseFile:
    """The counselor's decision tunes how sensitive this place and hour is from now on."""
    cf.status = verdict
    cf.decided_at = clock.now()
    db.commit()
    shift_threshold(db, cf.location_id, cf.time_slot, 1 if verdict == "unfounded" else -1)
    db.refresh(cf)
    _publish(cf)
    return cf


def build_report(db: Session, llm: LLMClient) -> StoredReport:
    """Weekly preventive report for the counselor. Raises LLMError if the model is down."""
    stored: list[StoredReport] = []
    since = clock.now() - timedelta(days=7)

    def get_clusters(_: dict) -> dict:
        rows = db.execute(
            select(Observation.location_id, Observation.time_slot, func.count())
            .where(Observation.at >= since)
            .group_by(Observation.location_id, Observation.time_slot)
        ).all()
        files = db.scalars(select(CaseFile).where(CaseFile.created_at >= since)).all()
        return {
            "last_7_days": [
                {"location": db.get(Location, lid).name, "time_slot": slot, "sightings": n}
                for lid, slot, n in rows
            ],
            "case_files": [
                {"location": f.location.name, "time_slot": f.time_slot, "status": f.status}
                for f in files
            ],
        }

    def build_counselor_report(args: dict) -> dict:
        body = str(args.get("text", "")).strip()
        if not body:
            return {"error": "text is required"}
        report = StoredReport(kind="counselor", text=body, generated_at=clock.now())
        db.add(report)
        db.commit()
        stored.append(report)
        return {"saved": True}

    tools = [
        Tool(
            "get_clusters",
            "Sightings by place and hour for the last 7 days.",
            params(),
            get_clusters,
        ),
        Tool(
            "build_counselor_report",
            "Save the finished weekly report.",
            params({"text": {"type": "string"}}, ["text"]),
            build_counselor_report,
        ),
    ]
    trace = Trace(db, "pattern", roles=AUDIENCE)
    trace.record("start", "haftalık rehberlik raporu")
    run_agent(
        llm,
        system=REPORT_SYSTEM,
        user="Write this week's report.",
        tools=tools,
        trace=trace,
        done=lambda: bool(stored),
        max_steps=4,
    )
    if not stored:
        raise LLMError("Agent raporu tamamlamadı")
    return stored[0]
