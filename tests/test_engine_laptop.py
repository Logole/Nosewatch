from datetime import date

from nosewatch.engine import REST_POLL_S, Engine
from nosewatch.monitor import State
from nosewatch.storage import Settings

from test_engine import Setup


class Laptop(Setup):
    def __init__(self, mouth=0.02):
        super().__init__()
        self.tracker.value = mouth
        self.engine = Engine(self.camera, self.tracker, self.player, self.stats, Settings(laptop_mode=True),
                             clock=lambda: self.now, today=lambda: date(2026, 12, 3),
                             load_sound=lambda path, volume: b"tone")

    def seen(self, n):
        result = []
        for _ in range(n):
            result.append(self.tick())
        return result


def test_camera_is_released_during_rest():
    s = Laptop()
    assert s.tick(60).resting and s.camera.released
    reads = s.camera.reads
    s.tick(20)
    assert s.camera.reads == reads


def test_open_mouth_reminds_without_sound():
    s = Laptop(0.2)
    assert s.tick(21).reminder
    assert s.player.played == [] and s.stats.alarms == 1


def test_camera_stays_on_while_mouth_open_and_rests_after_closing():
    s = Laptop(0.2)
    assert not any(status.resting for status in s.seen(100))
    s.tracker.value = 0.02
    status = s.tick(3)
    assert not status.reminder and status.resting


def test_short_blind_keeps_reminder():
    s = Laptop(0.2)
    s.tick(21)
    s.tracker.value = None
    assert all(status.reminder for status in s.seen(4))


def test_rest_shows_yellow_if_nothing_was_seen():
    s = Laptop()
    s.camera.frame = None
    status = s.tick(60)
    assert status.resting and status.state is State.BLIND
    other = Laptop()
    status = other.tick(60)
    assert status.resting and status.state is State.ACTIVE


def test_capture_ends_rest():
    s = Laptop()
    s.tick(60)
    s.engine.begin_capture()
    assert not any(status.resting for status in s.seen(80))
    assert len(s.engine.end_capture()) == 80


def test_watching_keeps_camera_on():
    s = Laptop()
    s.engine.set_watching(True)
    assert not any(status.resting for status in s.seen(100))


def test_pause_and_mode_off_clear_reminder():
    s = Laptop(0.2)
    s.tick(21)
    s.engine.pause(None)
    assert not s.engine.status().reminder
    s.engine.resume()
    assert s.tick(21).reminder
    s.engine.apply_settings(Settings())
    assert not s.engine.status().reminder
    assert not any(status.resting or status.reminder for status in s.seen(100))
    assert s.player.played


def test_standby_during_rest():
    s = Laptop()
    s.tick(60)
    reads = s.camera.reads
    s.tracker.value = 0.2
    s.now += 3600
    status = s.tick()
    assert s.camera.reads == reads + 1
    assert s.player.played == [] and not status.reminder


def test_run_waits_longer_during_rest():
    s = Laptop()
    s.tick(60)

    class Stop:
        waits = []

        def is_set(self):
            return bool(self.waits)

        def wait(self, seconds):
            self.waits.append(seconds)

    stop = Stop()
    s.engine.run(stop)
    assert stop.waits == [REST_POLL_S]


def test_capture_from_rest_reads_at_once():
    s = Laptop()
    s.tick(60)
    reads = s.camera.reads
    s.engine.begin_capture()
    s.tick()
    assert s.camera.reads == reads + 1
