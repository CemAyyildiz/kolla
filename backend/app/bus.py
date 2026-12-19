"""In-process event fan-out to WebSocket clients, safe to call from worker threads."""

import asyncio
import contextlib
import threading
from dataclasses import dataclass, field

PUBLIC_112 = "public-112"


@dataclass(eq=False)
class Subscriber:
    role: str
    loop: asyncio.AbstractEventLoop
    queue: asyncio.Queue = field(default_factory=lambda: asyncio.Queue(maxsize=200))


class EventBus:
    def __init__(self) -> None:
        self._subs: set[Subscriber] = set()
        self._lock = threading.Lock()
        self.history: list[tuple[str, dict, frozenset[str] | None]] = []
        self.keep_history = False

    def subscribe(self, role: str) -> Subscriber:
        sub = Subscriber(role=role, loop=asyncio.get_running_loop())
        with self._lock:
            self._subs.add(sub)
        return sub

    def unsubscribe(self, sub: Subscriber) -> None:
        with self._lock:
            self._subs.discard(sub)

    def publish(self, type_: str, data: dict, roles: set[str] | None = None) -> None:
        """roles=None means every logged-in role; PUBLIC_112 must be named explicitly."""
        audience = None if roles is None else frozenset(str(r) for r in roles)
        if self.keep_history:
            self.history.append((type_, data, audience))
        with self._lock:
            targets = list(self._subs)
        message = {"type": type_, "data": data}
        for sub in targets:
            if audience is None and sub.role == PUBLIC_112:
                continue
            if audience is not None and sub.role not in audience:
                continue
            with contextlib.suppress(RuntimeError):
                sub.loop.call_soon_threadsafe(self._offer, sub, message)

    @staticmethod
    def _offer(sub: Subscriber, message: dict) -> None:
        with contextlib.suppress(asyncio.QueueFull):
            sub.queue.put_nowait(message)


bus = EventBus()
