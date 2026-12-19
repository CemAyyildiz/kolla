"""Cheap local gate in front of the vision model.

Motion is always measured. Object detection (YOLO-World) is optional because it needs
the heavy `ultralytics` package; without it every trigger is confirmed by the model alone
and the two-signal rule keeps such a trigger from reaching Critical on one opinion.
"""

import logging
from dataclasses import dataclass, field

import cv2
import numpy as np

log = logging.getLogger(__name__)
THREAT_CLASSES = ["knife", "gun", "pistol", "person lying on the ground"]
CONTEXT_CLASSES = ["scissors", "person"]


@dataclass
class Signals:
    motion: float = 0.0
    objects: list[str] = field(default_factory=list)
    person_boxes: list[tuple[int, int, int, int]] = field(default_factory=list)

    @property
    def threat_objects(self) -> list[str]:
        return [o for o in self.objects if o in THREAT_CLASSES]


class ObjectDetector:
    """Wraps YOLO-World when available; otherwise reports nothing."""

    def __init__(self, enabled: bool) -> None:
        self.model = None
        self.name = "motion"
        if not enabled:
            return
        try:
            from ultralytics import YOLOWorld  # type: ignore[import-not-found]

            self.model = YOLOWorld("yolov8s-world.pt")
            self.model.set_classes(THREAT_CLASSES + CONTEXT_CLASSES)
            self.name = "motion+yolo-world"
        except Exception as exc:  # optional dependency, any failure means "not available"
            log.warning("YOLO-World unavailable, continuing with motion only: %s", exc)

    def detect(self, frame: np.ndarray) -> tuple[list[str], list[tuple[int, int, int, int]]]:
        if self.model is None:
            return [], []
        result = self.model.predict(frame, conf=0.35, verbose=False)[0]
        names, persons = [], []
        for box in result.boxes:
            label = result.names[int(box.cls)]
            if label == "person":
                x1, y1, x2, y2 = (int(v) for v in box.xyxy[0])
                persons.append((x1, y1, x2 - x1, y2 - y1))
            else:
                names.append(label)
        return names, persons


class MotionMeter:
    """Share of pixels that changed since the previous frame of the same camera."""

    def __init__(self) -> None:
        self._previous: np.ndarray | None = None

    def measure(self, frame: np.ndarray) -> float:
        gray = cv2.cvtColor(cv2.resize(frame, (320, 180)), cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (9, 9), 0)
        previous, self._previous = self._previous, gray
        if previous is None:
            return 0.0
        changed = cv2.absdiff(previous, gray) > 25
        return float(np.count_nonzero(changed)) / changed.size
