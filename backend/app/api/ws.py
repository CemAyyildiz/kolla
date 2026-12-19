import asyncio
import contextlib

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from .. import db as database
from ..bus import PUBLIC_112, bus
from ..security import user_from_token

router = APIRouter()


@router.websocket("/ws")
async def events(websocket: WebSocket, token: str = "") -> None:
    if token == PUBLIC_112:
        role = PUBLIC_112
    else:
        try:
            with database.SessionLocal() as session:
                role = user_from_token(session, token).role
        except ValueError:
            await websocket.close(code=4401)
            return
    await websocket.accept()
    sub = bus.subscribe(role)

    async def pump() -> None:
        while True:
            await websocket.send_json(await sub.queue.get())

    sender = asyncio.create_task(pump())
    try:
        while True:
            await websocket.receive_text()  # clients only listen; this detects disconnects
    except WebSocketDisconnect:
        pass
    finally:
        sender.cancel()
        with contextlib.suppress(asyncio.CancelledError, Exception):
            await sender
        bus.unsubscribe(sub)
