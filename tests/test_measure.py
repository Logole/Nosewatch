import math

import pytest

from nosewatch.measure import head_turned, openness


def pts(gap=10, width=50, nose=100):
    return {13: (100, 100, 0), 14: (100, 100 + gap, 0), 78: (75, 105, 0), 308: (75 + width, 105, 0),
            1: (nose, 80, 0), 234: (40, 80, 0), 454: (160, 80, 0)}


def rotated(points, degrees):
    """Head turned around its upright axis."""
    a = math.radians(degrees)
    return {k: (100 + (x - 100) * math.cos(a) + z * math.sin(a), y, -(x - 100) * math.sin(a) + z * math.cos(a))
            for k, (x, y, z) in points.items()}


def test_openness_ratio():
    assert openness(pts()) == pytest.approx(0.2)


def test_openness_does_not_change_when_the_head_turns():
    assert openness(rotated(pts(), 40)) == pytest.approx(0.2)


def test_openness_zero_width():
    assert openness(pts(width=0)) is None


def test_frontal_not_turned():
    assert not head_turned(pts())


def test_clearly_turned_head_is_still_measured():
    # nose 6 px from one edge, 114 px from the other: 0.05, as in the measurement on the laptop
    assert not head_turned(pts(nose=46)) and not head_turned(pts(nose=154))


def test_profile_counts_as_turned_away():
    assert head_turned(pts(nose=41)) and head_turned(pts(nose=159))
