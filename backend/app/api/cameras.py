import base64
import os
import tempfile
import threading
import time

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import runtime
from ..config import get_settings
from ..db import get_db
from ..models import RESPONDERS, Camera, User
from ..security import require_roles
from ..serializers import camera_out
from ..vision.pipeline import BadFrame, decode_jpeg, sample_video

router = APIRouter()
responder = require_roles(*RESPONDERS)


def _read_limited(upload: UploadFile, limit: int) -> bytes:
    data = upload.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"Dosya çok büyük (en fazla {limit // (1024 * 1024)} MB)")
    return data


def _camera(db: Session, camera_id: int) -> Camera:
    camera = db.get(Camera, camera_id)
    if camera is None:
        raise HTTPException(404, "Kamera bulunamadı")
    return camera


@router.get("/cameras")
def list_cameras(db: Session = Depends(get_db), _: User = Depends(responder)) -> list[dict]:
    return [camera_out(c) for c in db.scalars(select(Camera).order_by(Camera.id))]


@router.post("/cameras/{camera_id}/frames")
def ingest_frame(
    camera_id: int,
    frame: UploadFile,
    db: Session = Depends(get_db),
    _: User = Depends(responder),
) -> dict:
    _camera(db, camera_id)
    data = _read_limited(frame, get_settings().max_frame_bytes)
    try:
        image = decode_jpeg(data)
    except BadFrame:
        raise HTTPException(400, "Kare okunamadı; JPEG veya PNG gönderin") from None
    result = runtime.get_pipeline().ingest(camera_id, image, time.monotonic())
    return {
        "blurred_jpeg_b64": base64.b64encode(result.blurred_jpeg).decode(),
        "faces": result.faces,
        "triggered": result.triggered,
        "signals": result.signals,
    }


@router.post("/cameras/{camera_id}/video")
def ingest_video(
    camera_id: int,
    file: UploadFile,
    db: Session = Depends(get_db),
    _: User = Depends(responder),
) -> dict:
    _camera(db, camera_id)
    data = _read_limited(file, get_settings().max_video_bytes)
    if not data:
        raise HTTPException(400, "Boş dosya")
    # OpenCV needs a path; the file is removed as soon as frames are in memory.
    fd, path = tempfile.mkstemp(suffix=".video")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        frames = list(sample_video(path))
    except BadFrame:
        raise HTTPException(400, "Video okunamadı") from None
    finally:
        os.unlink(path)

    def feed() -> None:
        pipeline = runtime.get_pipeline()
        base = time.monotonic()
        for image, offset in frames:
            pipeline.ingest(camera_id, image, base + offset)
        pipeline.flush(camera_id)

    threading.Thread(target=feed, name="video-feed", daemon=True).start()
    return {"frames_queued": len(frames)}
