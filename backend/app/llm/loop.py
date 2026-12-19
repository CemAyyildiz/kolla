"""Generic tool-calling loop. Every step is persisted so people can audit the decision."""

import json
import logging
import secrets
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy import update
from sqlalchemy.orm import Session

from .. import clock
from ..bus import bus
from ..models import RESPONDERS, TraceStep
from ..serializers import trace_out
from .client import LLMClient

log = logging.getLogger(__name__)
MAX_TRACE_CHARS = 2000


@dataclass
class Tool:
    name: str
    description: str
    parameters: dict
    handler: Callable[[dict], dict]

    def spec(self) -> dict:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


def params(properties: dict | None = None, required: list[str] | None = None) -> dict:
    return {"type": "object", "properties": properties or {}, "required": required or []}


class Trace:
    def __init__(self, db: Session, agent: str, roles: set | None = None) -> None:
        self.db = db
        self.agent = agent
        self.run_id = secrets.token_hex(8)
        self.incident_id: int | None = None
        self.roles = set(roles or RESPONDERS)
        self._seq = 0

    def record(self, kind: str, name: str = "", content: object = "") -> None:
        text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)
        self._seq += 1
        step = TraceStep(
            run_id=self.run_id,
            agent=self.agent,
            incident_id=self.incident_id,
            seq=self._seq,
            kind=kind,
            name=name,
            content=text[:MAX_TRACE_CHARS],
            at=clock.now(),
        )
        self.db.add(step)
        self.db.commit()
        bus.publish("trace.step", trace_out(step), roles=self.roles)

    def attach(self, incident_id: int) -> None:
        """Link every step of this run, past and future, to an incident."""
        self.incident_id = incident_id
        self.db.execute(
            update(TraceStep).where(TraceStep.run_id == self.run_id).values(incident_id=incident_id)
        )
        self.db.commit()


def run_agent(
    llm: LLMClient,
    *,
    system: str,
    user: str,
    tools: list[Tool],
    trace: Trace,
    done: Callable[[], bool],
    max_steps: int = 8,
) -> bool:
    """Drive the model until `done()` is true. Returns whether it got there."""
    by_name = {tool.name: tool for tool in tools}
    specs = [tool.spec() for tool in tools]
    messages: list[dict] = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    nudged = False
    for _ in range(max_steps):
        reply = llm.chat(messages, specs)
        calls = reply.get("tool_calls") or []
        messages.append(
            {"role": "assistant", "content": reply.get("content") or "", "tool_calls": calls}
            if calls
            else {"role": "assistant", "content": reply.get("content") or ""}
        )
        if not calls:
            if done() or nudged:
                break
            nudged = True
            messages.append(
                {"role": "user", "content": "Finish by calling the required final tool."}
            )
            continue
        for call in calls:
            function = call.get("function") or {}
            name = function.get("name", "")
            result = _invoke(by_name, name, function.get("arguments"), trace)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.get("id", name),
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )
        if done():
            break
    return done()


def _invoke(by_name: dict[str, Tool], name: str, raw_args: object, trace: Trace) -> dict:
    try:
        args = json.loads(raw_args) if isinstance(raw_args, str) and raw_args.strip() else {}
        if not isinstance(args, dict):
            raise ValueError
    except ValueError:
        args = None
    trace.record("tool_call", name, args if args is not None else str(raw_args))
    if name not in by_name:
        result = {"error": f"unknown tool: {name}"}
    elif args is None:
        result = {"error": "arguments were not a JSON object"}
    else:
        try:
            result = by_name[name].handler(args)
        except Exception as exc:  # a failing tool must not kill the run
            log.exception("tool %s failed", name)
            trace.db.rollback()
            result = {"error": f"{type(exc).__name__}: {exc}"}
    trace.record("tool_result", name, result)
    return result
