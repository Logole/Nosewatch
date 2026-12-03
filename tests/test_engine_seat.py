from nosewatch.seat import Seat
from nosewatch.storage import Settings

from test_engine import Setup
from test_engine_laptop import Laptop

ME = Seat(0.5, 0.5, 0.2)


def settings_with(seat, **kwargs):
    settings = Settings(**kwargs)
    settings.set_seat(seat)
    return settings


def test_saved_seat_reaches_tracker():
    s = Setup()
    s.tick()
    assert s.tracker.seats[-1] is None
    s.engine.apply_settings(settings_with(ME))
    s.tick()
    assert s.tracker.seats[-1] == ME


def test_capture_scans_whole_image():
    s = Setup()
    s.engine.apply_settings(settings_with(Seat(0.1, 0.1, 0.1)))
    s.engine.begin_capture()
    assert s.tick(20).capturing
    assert s.tracker.scans == 20 and s.tracker.seats == []
    s.engine.end_capture()
    assert s.engine.captured_seat() == ME
    assert not s.tick().capturing


def test_capture_without_face_gives_no_seat():
    s = Setup()
    s.tracker.found = None
    s.tracker.value = None
    s.engine.begin_capture()
    s.tick(20)
    s.engine.end_capture()
    assert s.engine.captured_seat() is None


def test_captures_do_not_mix():
    s = Setup()
    s.engine.begin_capture()
    s.tick(20)
    s.engine.end_capture()
    s.tracker.found = Seat(0.2, 0.2, 0.3)
    s.engine.begin_capture()
    s.tick(6)
    s.engine.end_capture()
    assert s.engine.captured_seat() == Seat(0.2, 0.2, 0.3)


def test_capture_from_rest_reads_at_once():
    s = Laptop()
    s.tick(60)
    reads = s.camera.reads
    s.engine.begin_capture()
    s.tick()
    assert s.camera.reads == reads + 1 and s.tracker.scans == 1
