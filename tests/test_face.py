import numpy
import pytest

from nosewatch.face import FaceTracker
from nosewatch.seat import Seat

ME = Seat(0.5, 0.5, 0.2)
FRAME = numpy.zeros((480, 640, 3), numpy.uint8)


def face(cx, cy, width=128, gap=10, turned=False):
    """Landmarks in pixels of the image the detection receives."""
    nose = cx - 0.4 * width if turned else cx
    return {234: (cx - width / 2, cy), 454: (cx + width / 2, cy), 1: (nose, cy),
            13: (cx, cy + 20), 14: (cx, cy + 20 + gap), 78: (cx - 25, cy + 25), 308: (cx + 25, cy + 25)}


class Tracker(FaceTracker):
    def __init__(self, *faces):
        self.faces, self.shapes = list(faces), []

    def _detect(self, image_bgr, t_ms):
        self.shapes.append(image_bgr.shape)
        return self.faces

    def _detect_fresh(self, image_bgr):
        return self._detect(image_bgr, 0)


def test_only_the_crop_is_analysed_and_my_face_measured():
    tracker = Tracker(face(160, 160, gap=10))  # centre of the 320 crop = centre of the image
    assert tracker.measure(FRAME, 1, ME) == pytest.approx(0.2)
    assert tracker.shapes == [(320, 320, 3)]


@pytest.mark.parametrize("other", [face(160, 160, width=60), face(300, 160)], ids=["too small", "off centre"])
def test_other_faces_are_not_measured(other):
    assert Tracker(other).measure(FRAME, 1, ME) is None


def test_matching_face_wins_over_other():
    tracker = Tracker(face(60, 60, width=60, gap=40), face(160, 160, gap=5))
    assert tracker.measure(FRAME, 1, ME) == pytest.approx(0.1)


def test_scan_uses_whole_image_and_largest_face():
    tracker = Tracker(face(100, 240, width=64), face(320, 240, gap=10))
    openness, seat = tracker.scan(FRAME, 1)
    assert tracker.shapes == [(480, 640, 3)]
    assert openness == pytest.approx(0.2) and seat == Seat(0.5, 0.5, 0.2)


def test_scan_turned_head_still_gives_seat():
    openness, seat = Tracker(face(320, 240, turned=True)).scan(FRAME, 1)
    assert openness is None and seat is not None


def test_no_face():
    assert Tracker().scan(FRAME, 1) == (None, None)
    assert Tracker().measure(FRAME, 2) is None
