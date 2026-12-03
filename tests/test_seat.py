import numpy
import pytest

from nosewatch.seat import Seat, crop_box, face_seat, mask, median_seat, pick
from nosewatch.storage import Settings, load_settings, save_settings

ME = Seat(0.5, 0.5, 0.2)


def test_face_seat():
    assert face_seat({234: (256, 240), 454: (384, 240)}, 640, 480) == Seat(0.5, 0.5, 0.2)


def test_crop_is_2_5_face_widths():
    assert crop_box(ME, 640, 480) == (160, 80, 480, 400)


def test_crop_is_clipped_at_edges():
    assert crop_box(Seat(0.0, 1.0, 0.2), 640, 480) == (0, 320, 160, 480)


def test_crop_scales_with_resolution():
    assert crop_box(ME, 1280, 960) == (320, 160, 960, 800)


@pytest.mark.parametrize("face,ok", [(Seat(0.5, 0.5, 0.2), True), (Seat(0.64, 0.5, 0.2), True),
                                     (Seat(0.67, 0.5, 0.2), False), (Seat(0.5, 0.5, 0.13), False),
                                     (Seat(0.5, 0.5, 0.31), False), (Seat(0.5, 0.72, 0.2), False)])
def test_match(face, ok):
    assert (pick([face], ME, 640, 480) == 0) is ok


def test_nearest_match_wins():
    assert pick([Seat(0.6, 0.5, 0.2), Seat(0.51, 0.5, 0.2)], ME, 640, 480) == 1


def test_without_seat_largest_face():
    assert pick([Seat(0.2, 0.5, 0.1), Seat(0.7, 0.5, 0.3)], None, 640, 480) == 1
    assert pick([], None, 640, 480) is None


def test_median_needs_enough_samples():
    assert median_seat([ME] * 4) is None and median_seat([ME] * 5 + [Seat(0.9, 0.9, 0.9)]) == ME


def test_mask_blacks_outside():
    frame = numpy.full((480, 640, 3), 9, numpy.uint8)
    out = mask(frame, ME)
    assert out[0, 0].sum() == 0 and out[240, 320].sum() == 27 and frame[0, 0].sum() == 27


@pytest.mark.parametrize("content", ['{"seat_x": 0.5}', '{"seat_x":0.5,"seat_y":0.5,"seat_w":0}',
                                     '{"seat_x":0.5,"seat_y":0.5,"seat_w":5}',
                                     '{"seat_x":-1,"seat_y":0.5,"seat_w":0.2}'])
def test_nonsense_seat_is_ignored(tmp_path, content):
    p = tmp_path / "s.json"
    p.write_text(content)
    assert load_settings(p).seat is None


def test_seat_roundtrip(tmp_path):
    s = Settings()
    s.set_seat(ME)
    save_settings(tmp_path / "s.json", s)
    assert load_settings(tmp_path / "s.json").seat == ME
