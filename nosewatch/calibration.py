"""Personal threshold from two recordings: mouth closed and mouth loosely open."""

from dataclasses import dataclass
from statistics import median

MIN_SAMPLES = 10
MIN_DIFFERENCE = 0.04


class CalibrationError(ValueError):
    pass


@dataclass(frozen=True)
class Calibration:
    closed_ref: float
    open_ref: float

    @property
    def threshold(self) -> float:
        return (self.closed_ref + self.open_ref) / 2

    @property
    def movement_step(self) -> float:
        return (self.open_ref - self.closed_ref) / 2

    @property
    def wide_limit(self) -> float:
        return self.closed_ref + 2 * (self.open_ref - self.closed_ref)


DEFAULT = Calibration(0.02, 0.20)


def calibrate(closed: list[float], opened: list[float]) -> Calibration:
    if min(len(closed), len(opened)) < MIN_SAMPLES:
        raise CalibrationError(
            "Your face was not visible long enough. Look straight into the camera and try again.")
    result = Calibration(median(closed), median(opened))
    if result.open_ref - result.closed_ref < MIN_DIFFERENCE:
        raise CalibrationError(
            "Closed and open mouth looked almost the same. Open your mouth a bit wider the second time.")
    return result
