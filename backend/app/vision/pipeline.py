"""Per-camera frame buffer, trigger logic and hand-off to the incident agent.

Raw frames live only in this in-memory ring buffer. They are never written to disk and
never leave the process; everything handed to an agent has already been blurred.
"""

import logging
import threading
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field

import cv2
import numpy as np

from ..config import get_settings
from .blur import FaceBlurrer
from .prefilter import MotionMeter, ObjectDetector, Signals

log = logging.getLogger(__name__)
# At ~4 frames a second the buffer holds about three seconds leading up to the trigger;
# one frame after it is enough, so the clip shows the event and not its aftermath.
BUFFER_FRAMES = 12
POST_TRIGGER_FRAMES = 1
CLIP_FRAMES = 5
# A camera that has just been switched on adjusts exposure and focus; that is not motion.
WARMUP_FRAMES = 6
MAX_WIDTH = 960


class BadFrame(ValueError):
    pass


@dataclass
class Clip:
    camera_id: int
    frames: list[bytes]  # blurred JPEGs, oldest first
    signals: list[str]
    detector_objects: list[str]


@dataclass
class IngestResult:
    blurred_jpeg: bytes
    faces: int
    triggered: bool
    signals: list[str]


@dataclass
class _CameraState:
    meter: MotionMeter = field(default_factory=MotionMeter)
    frames: deque = field(default_factory=lambda: deque(maxlen=BUFFER_FRAMES))
    motion: deque = field(default_factory=lambda: deque(maxlen=3))
    collecting: int = 0
    pending_objects: list[str] = field(default_factory=list)
    last_trigger: float = float("-inf")
    seen: int = 0


def decode_jpeg(data: bytes) -> np.ndarray:
    if not data:
        raise BadFrame("empty frame")
    frame = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
    if frame is None or frame.size == 0:
        raise BadFrame("not a decodable image")
    height, width = frame.shape[:2]
    if width > MAX_WIDTH:
        frame = cv2.resize(frame, (MAX_WIDTH, int(height * MAX_WIDTH / width)))
    return frame


def encode_jpeg(frame: np.ndarray, quality: int = 80) -> bytes:
    ok, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise BadFrame("could not encode frame")
    return buffer.tobytes()


class Pipeline:
    def __init__(self, on_clip: Callable[[Clip], None], detector: ObjectDetector | None = None):
        settings = get_settings()
        self._on_clip = on_clip
        self._detector = detector or ObjectDetector(settings.enable_yolo)
        self._blurrer = FaceBlurrer()
        self._states: dict[int, _CameraState] = {}
        self._lock = threading.Lock()
        self.motion_threshold = settings.motion_threshold
        self.cooldown_s = settings.trigger_cooldown_s

    @property
    def detector_name(self) -> str:
        return self._detector.name

    def ingest(self, camera_id: int, frame: np.ndarray, timestamp: float) -> IngestResult:
        """Process one frame. `timestamp` is seconds on any monotonic scale."""
        with self._lock:
            state = self._states.setdefault(camera_id, _CameraState())
            objects, persons = self._detector.detect(frame)
            signals = Signals(state.meter.measure(frame), objects, persons)
            blurred, faces = self._blurrer.blur(frame, persons)
            state.frames.append(frame)
            state.seen += 1
            state.motion.append(signals.motion >= self.motion_threshold)

            labels = [f"hareket %{signals.motion * 100:.1f}"] + [f"nesne: {o}" for o in objects]
            triggered = False
            if state.collecting:
                state.collecting -= 1
                state.pending_objects += signals.threat_objects
                if state.collecting == 0:
                    self._emit(camera_id, state)
            elif timestamp - state.last_trigger >= self.cooldown_s and (
                signals.threat_objects or (state.seen > WARMUP_FRAMES and sum(state.motion) >= 2)
            ):
                triggered = True
                state.last_trigger = timestamp
                state.collecting = POST_TRIGGER_FRAMES
                state.pending_objects = list(signals.threat_objects)
            return IngestResult(encode_jpeg(blurred), faces, triggered, labels)

    def _emit(self, camera_id: int, state: _CameraState) -> None:
        frames = list(state.frames)
        picks = np.linspace(0, len(frames) - 1, min(CLIP_FRAMES, len(frames))).astype(int)
        blurred = [encode_jpeg(self._blurrer.blur(frames[i])[0]) for i in picks]
        objects = sorted(set(state.pending_objects))
        state.pending_objects = []
        signals = ["hareket"] + [f"nesne: {o}" for o in objects]
        try:
            self._on_clip(Clip(camera_id, blurred, signals, objects))
        except Exception:
            log.exception("could not queue clip for camera %s", camera_id)

    def flush(self, camera_id: int) -> None:
        """Emit a pending clip even if the stream ended before enough frames arrived."""
        with self._lock:
            state = self._states.get(camera_id)
            if state and state.collecting:
                state.collecting = 0
                self._emit(camera_id, state)


def sample_video(path: str, max_frames: int = 60, fps: float = 2.0):
    """Yield (frame, timestamp_seconds) pairs sampled from a video file."""
    capture = cv2.VideoCapture(path)
    try:
        if not capture.isOpened():
            raise BadFrame("not a readable video")
        native = capture.get(cv2.CAP_PROP_FPS) or 25.0
        step = max(int(round(native / fps)), 1)
        index = produced = 0
        while produced < max_frames:
            ok, frame = capture.read()
            if not ok:
                break
            if index % step == 0:
                height, width = frame.shape[:2]
                if width > MAX_WIDTH:
                    frame = cv2.resize(frame, (MAX_WIDTH, int(height * MAX_WIDTH / width)))
                yield frame, index / native
                produced += 1
            index += 1
        if produced == 0:
            raise BadFrame("video has no frames")
    finally:
        capture.release()
