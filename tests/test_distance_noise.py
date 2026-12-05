"""Far from the camera the value of an open mouth jitters; that must not count as talking."""

import random

from nosewatch.calibration import Calibration
from nosewatch.engine import INTERVAL_S
from nosewatch.monitor import Config, MouthMonitor, count_swings

# measured on the laptop: about 1.5 times the usual distance, mouth calmly open
FAR_OPEN = [0.2374, 0.2437, 0.2704, 0.2617, 0.2967, 0.2195, 0.2147, 0.2642, 0.2837, 0.2742, 0.2700, 0.2460,
            0.2499, 0.2409, 0.2503, 0.2564, 0.2107, 0.2224, 0.2427, 0.2323, 0.2406, 0.2123, 0.2580, 0.2594,
            0.2539, 0.2376, 0.1347, 0.2458]
MINE = Calibration(0.0207, 0.2273)  # the calibration of that measurement


def config(reference):
    return Config(reference.threshold, reference.movement_step, wide_limit=reference.wide_limit)


def alarms(reference, values):
    monitor = MouthMonitor(config(reference))
    return sum(monitor.update(i * INTERVAL_S, v).new_alarm for i, v in enumerate(values))


def test_measured_open_mouth_at_a_distance_alarms():
    assert alarms(MINE, FAR_OPEN * 2) == 1


def missed(jitter, trials=100):
    count = 0
    for trial in range(trials):
        rng = random.Random(trial)
        count += alarms(MINE, [0.25 + rng.gauss(0, jitter) for _ in range(int(6.5 / INTERVAL_S))]) != 1
    return count


def test_jittering_open_mouth_alarms():
    assert missed(0.029) == 0  # jitter measured at 1.5 times the distance
    assert missed(0.035) <= 2  # even stronger jitter


def test_one_outlier_down_is_not_talking():
    values = [0.25, 0.32, 0.22, 0.30, 0.10, 0.26, 0.24, 0.31, 0.23]
    assert count_swings(values, 0.06, dip_below=0.17) == 2


def test_swing_counts_only_if_the_mouth_nearly_closes():
    assert count_swings([0.3, 0.2, 0.3, 0.2], 0.05) == 3
    assert count_swings([0.3, 0.2, 0.3, 0.2], 0.05, dip_below=0.15) == 0
    assert count_swings([0.3, 0.1, 0.3, 0.1], 0.05, dip_below=0.15) == 3
