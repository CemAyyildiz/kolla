import cv2
import numpy as np

from app import runtime
from app.vision.blur import FaceBlurrer
from app.vision.pipeline import Pipeline, decode_jpeg
from app.vision.prefilter import MotionMeter, ObjectDetector

from .conftest import jpeg


def frame(seed_value):
    return decode_jpeg(jpeg(seed_value))


def scene(step):
    """Grey room with a bright block that moves a little each step."""
    image = np.full((240, 320, 3), 90, np.uint8)
    x = 10 + (step * 37) % 220
    cv2.rectangle(image, (x, 60), (x + 80, 200), (255, 255, 255), -1)
    return image


class FakeDetector(ObjectDetector):
    def __init__(self, objects=()):
        super().__init__(enabled=False)
        self.objects = list(objects)

    def detect(self, image):
        return self.objects, []


def test_motion_is_zero_for_a_still_scene_and_high_for_a_changed_one():
    meter = MotionMeter()
    still = np.full((240, 320, 3), 90, np.uint8)
    moved = still.copy()
    cv2.rectangle(moved, (40, 40), (200, 200), (255, 255, 255), -1)
    assert meter.measure(still) == 0.0
    assert meter.measure(still) == 0.0
    assert meter.measure(moved) > 0.1


def test_person_without_a_detected_face_gets_head_area_blurred():
    image = frame(1)
    blurred, faces = FaceBlurrer().blur(image, person_boxes=[(100, 40, 80, 160)])
    assert faces == 0
    assert not np.array_equal(blurred[40:80, 100:180], image[40:80, 100:180])
    assert np.array_equal(blurred[120:, :], image[120:, :])
    assert np.array_equal(image, frame(1)), "input frame must not be modified"


def test_blur_box_outside_the_frame_is_ignored():
    image = frame(2)
    blurred, _ = FaceBlurrer().blur(image, person_boxes=[(5000, 5000, 50, 50), (-90, -90, 20, 20)])
    assert np.array_equal(blurred, image)


def test_sustained_motion_triggers_one_clip_then_cools_down():
    clips = []
    pipeline = Pipeline(on_clip=clips.append, detector=FakeDetector())
    results = [pipeline.ingest(1, scene(i), float(i)) for i in range(12)]
    assert not any(r.triggered for r in results[:6]), "camera is still warming up"
    assert [r.triggered for r in results].count(True) == 1
    assert len(clips) == 1
    assert 2 <= len(clips[0].frames) <= 5
    assert all(f[:2] == b"\xff\xd8" for f in clips[0].frames)
    assert clips[0].detector_objects == []
    assert not pipeline.ingest(1, scene(13), 13.0).triggered, "still cooling down"
    later = [pipeline.ingest(1, scene(40 + i), 40.0 + i).triggered for i in range(4)]
    assert later.count(True) == 1


def test_still_scene_never_triggers():
    clips = []
    pipeline = Pipeline(on_clip=clips.append, detector=FakeDetector())
    still = np.full((240, 320, 3), 90, np.uint8)
    assert not any(pipeline.ingest(1, still, float(i)).triggered for i in range(10))
    assert clips == []


def test_detected_weapon_triggers_without_motion_and_is_passed_on():
    clips = []
    pipeline = Pipeline(on_clip=clips.append, detector=FakeDetector(["knife"]))
    still = np.full((240, 320, 3), 90, np.uint8)
    assert pipeline.ingest(1, still, 0.0).triggered
    pipeline.ingest(1, still, 1.0)
    pipeline.ingest(1, still, 2.0)
    assert clips[0].detector_objects == ["knife"]


def test_cameras_do_not_share_state():
    clips = []
    pipeline = Pipeline(on_clip=clips.append, detector=FakeDetector())
    for i in range(12):
        pipeline.ingest(1, scene(i), float(i))
        pipeline.ingest(2, np.full((240, 320, 3), 90, np.uint8), float(i))
    assert {c.camera_id for c in clips} == {1}


def test_frame_endpoint_returns_blurred_preview(client, login, camera):
    runtime.reset_pipeline(Pipeline(on_clip=lambda clip: None, detector=FakeDetector()))
    response = client.post(
        f"/api/cameras/{camera('Koridor').id}/frames",
        files={"frame": ("f.jpg", jpeg(3), "image/jpeg")},
        headers=login("guvenlik"),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["triggered"] is False and body["faces"] == 0
    assert body["blurred_jpeg_b64"].startswith("/9j/")


def test_bad_empty_and_oversized_frames_are_rejected(client, login, camera):
    url = f"/api/cameras/{camera('Koridor').id}/frames"
    headers = login("guvenlik")

    def post(data):
        return client.post(
            url,
            files={"frame": ("f.jpg", data, "image/jpeg")},  # noqa: E731
            headers=headers,
        )

    assert post(b"not an image").status_code == 400
    assert post(b"").status_code == 400
    assert post(b"\xff" * (5 * 1024 * 1024 + 1)).status_code == 413
    assert (
        client.post(
            "/api/cameras/9999/frames",
            files={"frame": ("f.jpg", jpeg(), "image/jpeg")},
            headers=headers,
        ).status_code
        == 404
    )


def test_unreadable_video_is_rejected(client, login, camera):
    response = client.post(
        f"/api/cameras/{camera('Koridor').id}/video",
        files={"file": ("v.mp4", b"definitely not a video", "video/mp4")},
        headers=login("mudur"),
    )
    assert response.status_code == 400
