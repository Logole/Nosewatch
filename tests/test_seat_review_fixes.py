"""Tests for the findings of the "only my face" review."""

import numpy
import pytest

from nosewatch.face import MODEL_PATH, SCAN_FACES, FaceTracker
from nosewatch.seat import Seat
from nosewatch.storage import Settings

from test_face import FRAME, face


class Tracker(FaceTracker):
    def __init__(self, tracked, all_faces):
        self.tracked, self.all_faces = tracked, all_faces

    def _detect(self, image_bgr, t_ms):
        return self.tracked

    def _detect_fresh(self, image_bgr):
        return self.all_faces


def test_capture_looks_at_all_faces_freshly_not_at_tracked_ones():
    bystanders = [face(100, 240, width=60), face(540, 240, width=70)]
    me = face(320, 240, width=128)
    tracker = Tracker(bystanders, bystanders + [me])
    assert tracker.scan(FRAME, 1)[1] == Seat(0.5, 0.5, 0.2)
    assert SCAN_FACES >= 4


@pytest.mark.skipif(not MODEL_PATH.exists(), reason="model not downloaded")
def test_real_scanner_works_independently_of_video_timestamps():
    tracker = FaceTracker(MODEL_PATH)
    blank = numpy.zeros((480, 640, 3), numpy.uint8)
    assert tracker.measure(blank, 100) is None
    assert tracker.scan(blank, 100) == (None, None)
    assert tracker.measure(blank, 101) is None


def test_seat_at_the_very_edge_still_protects():
    settings = Settings()
    settings.set_seat(Seat(1.02, -0.01, 1.2))
    assert settings.seat == Seat(1.0, 0.0, 1.0)
