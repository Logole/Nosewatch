import pytest

from nosewatch.calibration import CalibrationError, calibrate


def test_calibrate_uses_median():
    c = calibrate([0.02] * 15 + [0.9], [0.22] * 16)
    assert c.threshold == pytest.approx(0.12) and c.movement_step == pytest.approx(0.10)


@pytest.mark.parametrize("closed,opened", [([], [0.2] * 20), ([0.02] * 20, [0.2] * 9),
                                           ([0.02] * 20, [0.05] * 20), ([0.2] * 20, [0.02] * 20)])
def test_calibrate_rejects(closed, opened):
    with pytest.raises(CalibrationError):
        calibrate(closed, opened)
