"""Face blurring that runs on our server before any frame leaves it.

Blurring hides faces, not identity: clothing and build stay visible. A missed face is the
main risk, so detection runs at a low confidence threshold and errs towards blurring more.
"""

from pathlib import Path

import cv2
import numpy as np

MODEL = Path(__file__).parent / "models" / "face_detection_yunet_2023mar.onnx"
Box = tuple[int, int, int, int]


class FaceBlurrer:
    def __init__(self, score_threshold: float = 0.5) -> None:
        self._detector = cv2.FaceDetectorYN.create(str(MODEL), "", (320, 320), score_threshold)

    def find_faces(self, frame: np.ndarray) -> list[Box]:
        height, width = frame.shape[:2]
        self._detector.setInputSize((width, height))
        _, faces = self._detector.detect(frame)
        if faces is None:
            return []
        return [(int(f[0]), int(f[1]), int(f[2]), int(f[3])) for f in faces]

    def blur(
        self, frame: np.ndarray, person_boxes: list[Box] | None = None
    ) -> tuple[np.ndarray, int]:
        """Return a blurred copy and the number of faces found.

        A person box with no detected face inside gets its top quarter blurred instead.
        """
        out = frame.copy()
        faces = self.find_faces(frame)
        regions = [_grow(box, 0.25) for box in faces]
        for px, py, pw, ph in person_boxes or []:
            head = (px, py, pw, max(ph // 4, 1))
            if not any(_overlaps(head, face) for face in faces):
                regions.append(head)
        for box in regions:
            _blur_region(out, box)
        return out, len(faces)


def _grow(box: Box, ratio: float) -> Box:
    x, y, w, h = box
    dx, dy = int(w * ratio), int(h * ratio)
    return x - dx, y - dy, w + 2 * dx, h + 2 * dy


def _overlaps(a: Box, b: Box) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def _blur_region(image: np.ndarray, box: Box) -> None:
    height, width = image.shape[:2]
    x, y, w, h = box
    x1, y1, x2, y2 = max(x, 0), max(y, 0), min(x + w, width), min(y + h, height)
    if x2 <= x1 or y2 <= y1:
        return
    patch = image[y1:y2, x1:x2]
    # Pixelate first so the result cannot be sharpened back, then smooth the blocks.
    small = cv2.resize(patch, (6, 6), interpolation=cv2.INTER_AREA)
    coarse = cv2.resize(small, (x2 - x1, y2 - y1), interpolation=cv2.INTER_NEAREST)
    kernel = max(((x2 - x1) // 3) | 1, 3)
    image[y1:y2, x1:x2] = cv2.GaussianBlur(coarse, (kernel, kernel), 0)
