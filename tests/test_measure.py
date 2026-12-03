import pytest

from nosewatch.measure import head_turned, openness


def pts(gap=10, width=50, nose=100):
    return {13: (100, 100), 14: (100, 100 + gap), 78: (75, 105), 308: (75 + width, 105),
            1: (nose, 80), 234: (40, 80), 454: (160, 80)}


def test_openness_ratio():
    assert openness(pts()) == pytest.approx(0.2)


def test_openness_zero_width():
    assert openness(pts(width=0)) is None


def test_frontal_not_turned():
    assert not head_turned(pts())


def test_turned():
    assert head_turned(pts(nose=55)) and head_turned(pts(nose=145))
