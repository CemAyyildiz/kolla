"""Per-camera frame buffer, trigger logic and hand-off to the incident agent.

Frames are face-blurred as soon as they arrive and kept only in this in-memory ring buffer.
Raw frames are never stored, never written to disk and never leave the process.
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
# At ~4-5 frames a second the buffer holds about 2.5-3 seconds leading up to the trigger.
# Emit immediately on the trigger frame (no post-trigger wait) so the clip and evidence
# photo capture the event itself rather than what happens after the UI announces a trigger.
BUFFER_FRAMES = 12
POST_TRIGGER_FRAMES = 0
CLIP_FRAMES = 5
# A camera that has just been switched on adjusts exposure and focus; that is not motion.
WARMUP_FRAMES = 6
# A pause longer than this means the stream stopped or restarted; drop stale buffered frames.
STREAM_GAP_S = 5.0
MAX_WIDTH = 960


class BadFrame(ValueError):
    pass


@dataclass
class Clip:
    camera_id: int
    frames: list[bytes]  # blurred JPEGs, oldest first
    signals: list[str]
    detector_objects: list[str]
    evidence_index: int = -1

    @property
    def evidence_frame(self) -> bytes:
        return self.frames[self.evidence_index]


@dataclass
class IngestResult:
    blurred_jpeg: bytes
    faces: int
    triggered: bool
    signals: list[str]


@dataclass
class _BufferedFrame:
    jpeg: bytes
    motion: float
    threat_objects: list[str]


@dataclass
class _CameraState:
    meter: MotionMeter = field(default_factory=MotionMeter)
    frames: deque[_BufferedFrame] = field(default_factory=lambda: deque(maxlen=BUFFER_FRAMES))
    motion: deque[bool] = field(default_factory=lambda: deque(maxlen=3))
    collecting: int = 0
    pending_objects: list[str] = field(default_factory=list)
    last_trigger: float = float("-inf")
    last_at: float | None = None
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


def _burst_start(frames: list[_BufferedFrame], motion_threshold: float) -> int | None:
    """Index where the most recent active burst in the buffer began."""
    active = [bool(f.threat_objects) or f.motion >= motion_threshold for f in frames]
    last_active = next((i for i in range(len(frames) - 1, -1, -1) if active[i]), None)
    if last_active is None:
        return None
    start = last_active
    idle = 0
    for i in range(last_active - 1, -1, -1):
        if active[i]:
            start = i
            idle = 0
        else:
            idle += 1
            if idle >= 2:
                break
    return start


def _select_clip(frames: list[_BufferedFrame], motion_threshold: float) -> tuple[list[bytes], int]:
    """Pick up to CLIP_FRAMES chronologically around the active burst, plus the peak frame."""
    n = len(frames)
    if n <= CLIP_FRAMES:
        picks = list(range(n))
    else:
        burst = _burst_start(frames, motion_threshold)
        start = min(max(burst - 1, 0), n - CLIP_FRAMES) if burst is not None else n - CLIP_FRAMES
        picks = [int(i) for i in np.linspace(start, n - 1, CLIP_FRAMES)]

    peak = max(
        range(picks[0], n),
        key=lambda i: (bool(frames[i].threat_objects), frames[i].motion, i),
    )
    if peak not in picks and len(picks) > 2:
        replace_at = min(range(1, len(picks) - 1), key=lambda k: abs(picks[k] - peak))
        picks[replace_at] = peak
        picks.sort()

    return [frames[i].jpeg for i in picks], picks.index(peak)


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
        clip: Clip | None = None
        with self._lock:
            state = self._states.setdefault(camera_id, _CameraState())
            if state.last_at is not None and timestamp - state.last_at > STREAM_GAP_S:
                state.meter = MotionMeter()
                state.frames.clear()
                state.motion.clear()
                state.collecting = 0
                state.pending_objects = []
            state.last_at = timestamp

            objects, persons = self._detector.detect(frame)
            signals = Signals(state.meter.measure(frame), objects, persons)
            blurred, faces = self._blurrer.blur(frame, persons)
            blurred_jpeg = encode_jpeg(blurred)
            state.frames.append(
                _BufferedFrame(blurred_jpeg, signals.motion, signals.threat_objects)
            )
            state.seen += 1
            state.motion.append(signals.motion >= self.motion_threshold)

            labels = [f"hareket %{signals.motion * 100:.1f}"] + [f"nesne: {o}" for o in objects]
            triggered = False
            if state.collecting:
                state.collecting -= 1
                state.pending_objects += signals.threat_objects
                if state.collecting == 0:
                    clip = self._build_clip(camera_id, state)
            elif timestamp - state.last_trigger >= self.cooldown_s and (
                signals.threat_objects or (state.seen > WARMUP_FRAMES and sum(state.motion) >= 2)
            ):
                triggered = True
                state.last_trigger = timestamp
                state.pending_objects = list(signals.threat_objects)
                if POST_TRIGGER_FRAMES == 0:
                    clip = self._build_clip(camera_id, state)
                else:
                    state.collecting = POST_TRIGGER_FRAMES
        if clip is not None:
            self._dispatch(clip)
        return IngestResult(blurred_jpeg, faces, triggered, labels)

    def _build_clip(self, camera_id: int, state: _CameraState) -> Clip | None:
        frames = list(state.frames)
        if not frames:
            return None
        blurred, evidence_index = _select_clip(frames, self.motion_threshold)
        objects = sorted(set(state.pending_objects))
        state.pending_objects = []
        signals = ["hareket"] + [f"nesne: {o}" for o in objects]
        return Clip(camera_id, blurred, signals, objects, evidence_index=evidence_index)

    def _dispatch(self, clip: Clip) -> None:
        try:
            self._on_clip(clip)
        except Exception:
            log.exception("could not queue clip for camera %s", clip.camera_id)

    def flush(self, camera_id: int) -> None:
        """Emit a pending clip even if the stream ended before enough frames arrived."""
        clip: Clip | None = None
        with self._lock:
            state = self._states.get(camera_id)
            if state and state.collecting:
                state.collecting = 0
                clip = self._build_clip(camera_id, state)
        if clip is not None:
            self._dispatch(clip)


def sample_video(path: str, max_frames: int = 120, fps: float = 4.0):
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
