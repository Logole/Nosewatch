from types import SimpleNamespace

import numpy
import pytest

from nosewatch.face import MAX_FACES, MODEL_PATH, FaceTracker
from nosewatch.follow import Follower

FRAME = numpy.zeros((480, 640, 3), numpy.uint8)


def face(cx, cy, width=128, gap=10, depth=0, turned=False):
    """Landmarks in pixels of the image the detection receives."""
    nose = cx - 0.49 * width if turned else cx
    return {234: (cx - width / 2, cy, 0), 454: (cx + width / 2, cy, 0), 1: (nose, cy, 0),
            13: (cx, cy + 20, 0), 14: (cx, cy + 20 + gap, depth), 78: (cx - 25, cy + 25, 0),
            308: (cx + 25, cy + 25, 0)}


class Tracker(FaceTracker):
    """One list of faces per detection."""

    def __init__(self, *answers):
        self.answers, self.shapes = list(answers), []
        self._follower = Follower()

    def _detect(self, image_bgr):
        self.shapes.append(image_bgr.shape[:2])
        return self.answers.pop(0)


def test_whole_image_first_and_nearest_face_measured():
    tracker = Tracker([face(100, 240, width=64, gap=40), face(320, 240, gap=10)])
    assert tracker.measure(FRAME, 0.0) == pytest.approx(0.2)
    assert tracker.shapes == [(480, 640)]


def test_then_only_the_crop_around_the_face_is_analysed():
    tracker = Tracker([face(320, 240)], [face(160, 160, gap=5)], [face(160, 160, gap=20)])
    tracker.measure(FRAME, 0.0)
    assert tracker.measure(FRAME, 0.1) == pytest.approx(0.1)
    assert tracker.measure(FRAME, 0.2) == pytest.approx(0.4)  # the crop did not wander: coordinates are mapped back
    assert tracker.shapes[1:] == [(320, 320), (320, 320)]


def test_depth_counts_towards_the_opening():
    assert Tracker([face(320, 240, gap=6, depth=8)]).measure(FRAME, 0.0) == pytest.approx(0.2)


def test_depth_is_taken_from_the_model_in_image_widths():
    landmarks = [SimpleNamespace(x=0.5, y=0.25, z=-0.1)] * 478
    points = FaceTracker._points(SimpleNamespace(face_landmarks=[landmarks]), FRAME)
    assert points[0][13] == pytest.approx((320, 120, -64))


def test_profile_gives_no_value_but_is_still_followed():
    tracker = Tracker([face(320, 240, turned=True)], [face(160, 160)])
    assert tracker.measure(FRAME, 0.0) is None
    assert tracker.measure(FRAME, 0.1) == pytest.approx(0.2)
    assert tracker.shapes[1] == (320, 320)


def test_check_of_whole_image_falls_back_to_the_crop_at_once():
    tracker = Tracker([face(320, 240)], [], [face(160, 160)])
    tracker.measure(FRAME, 0.0)
    assert tracker.measure(FRAME, 5.0) == pytest.approx(0.2)
    assert tracker.shapes == [(480, 640), (480, 640), (320, 320)]


def test_no_face():
    tracker = Tracker([])
    assert tracker.measure(FRAME, 0.0) is None and len(tracker.shapes) == 1


@pytest.mark.skipif(not MODEL_PATH.exists(), reason="model not downloaded")
def test_real_model_runs_on_images_of_changing_size():
    tracker = FaceTracker(MODEL_PATH)
    assert MAX_FACES >= 4
    for t, size in enumerate(((480, 640), (1080, 1920), (480, 640))):
        assert tracker.measure(numpy.zeros((*size, 3), numpy.uint8), float(t)) is None
