from datetime import date

import pytest

from nosewatch.stats import Stats


def test_stats_accumulate_persist_and_fill_gaps(tmp_path):
    s = Stats(tmp_path / "t.json")
    d = date(2026, 12, 3)
    s.add(d, 100, 10, 1)
    s.add(d, 100, 30, 1)
    s.save()
    days = Stats(tmp_path / "t.json").last_days(d, 3)
    assert [x.alarms for x in days] == [0, 0, 2]
    assert days[-1].share == pytest.approx(0.2) and days[0].share == 0


@pytest.mark.parametrize("content", ["broken", '{"days": 5}', '{"days": {"2026-12-03": "x"}}'])
def test_broken_stats_start_empty(tmp_path, content):
    p = tmp_path / "t.json"
    p.write_text(content)
    assert Stats(p).last_days(date(2026, 12, 3), 1)[0].alarms == 0
