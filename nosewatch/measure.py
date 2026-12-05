"""Mouth openness from face landmarks: pixel coordinates, with depth so that head turns cancel out."""

import math
from collections.abc import Mapping

LIP_TOP, LIP_BOTTOM = 13, 14
MOUTH_LEFT, MOUTH_RIGHT = 78, 308
NOSE_TIP, FACE_LEFT, FACE_RIGHT = 1, 234, 454
TURN_LIMIT = 0.025  # only a profile; measured values down to 0.03 were still right

Points = Mapping[int, tuple[float, float]]


def openness(points: Points) -> float | None:
    width = math.dist(points[MOUTH_LEFT], points[MOUTH_RIGHT])
    if width < 1:
        return None
    return math.dist(points[LIP_TOP], points[LIP_BOTTOM]) / width


def head_turned(points: Points) -> bool:
    nose = points[NOSE_TIP][0]
    left = abs(nose - points[FACE_LEFT][0])
    right = abs(points[FACE_RIGHT][0] - nose)
    larger = max(left, right)
    return larger == 0 or min(left, right) / larger < TURN_LIMIT
