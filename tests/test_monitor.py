from nosewatch.monitor import Config, MouthMonitor, State

CFG = Config(threshold=0.1, movement_step=0.1)


def run(m, values, dt=0.25, start=0.0):
    return [m.update(start + i * dt, v) for i, v in enumerate(values)]


def sounds(results):
    return [i for i, r in enumerate(results) if r.play_sound]


def test_alarm_after_5s_and_repeat_every_10s():
    r = run(MouthMonitor(CFG), [0.5] * 61)
    assert sounds(r) == [20, 60]
    assert r[20].new_alarm and r[20].open_delta_s == 5.0
    assert r[21].open_delta_s == 0.25 and not r[21].new_alarm
    assert r[20].state is State.ALARM


def test_single_closed_sample_changes_nothing():
    assert sounds(run(MouthMonitor(CFG), [0.5] * 10 + [0.0] + [0.5] * 10)) == [20]


def test_two_closed_samples_reset_and_end_alarm():
    r = run(MouthMonitor(CFG), [0.5] * 21 + [0.0, 0.0])
    assert r[-1].state is State.ACTIVE and r[-1].open_for_s == 0 and not r[-1].mouth_open


def test_talking_never_alarms():
    # syllables nearly close the mouth (threshold 0.1); a mouth that only jitters while open is not talking
    assert sounds(run(MouthMonitor(CFG), [0.5, 0.12] * 60)) == []


def test_short_open_phase_not_counted_in_stats():
    r = run(MouthMonitor(CFG), [0.5] * 10 + [0.0] * 5)
    assert sum(x.open_delta_s for x in r) == 0
    assert sum(x.monitored_delta_s for x in r) == 3.5


def test_blind_freezes_counter_then_resets_after_3s():
    r = run(MouthMonitor(CFG), [0.5] * 11 + [None] * 4 + [0.5] * 12)
    assert r[11].state is State.BLIND and r[11].monitored_delta_s == 0
    assert sounds(r) == [25]  # index 15 adds nothing (previous sample was blind)
    assert sounds(run(MouthMonitor(CFG), [0.5] * 11 + [None] * 14 + [0.5] * 12)) == []


def test_time_jump_after_standby_resets():
    m = MouthMonitor(CFG)
    run(m, [0.5] * 19)
    r = m.update(3600.0, 0.5)
    assert not r.play_sound and r.monitored_delta_s == 0 and r.open_for_s == 0
