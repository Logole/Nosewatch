import pytest

from nosewatch.storage import Settings, load_settings, save_settings


def test_settings_roundtrip(tmp_path):
    p = tmp_path / "s.json"
    save_settings(p, Settings(delay_s=7, volume=0.3))
    assert load_settings(p) == Settings(delay_s=7, volume=0.3)


@pytest.mark.parametrize("content", ['{"delay_s": ', '[1,2]', ''])
def test_broken_settings_give_defaults_and_backup(tmp_path, content):
    p = tmp_path / "s.json"
    p.write_text(content)
    assert load_settings(p) == Settings() and (tmp_path / "s.json.bak").exists()


def test_bad_values_are_fixed(tmp_path):
    p = tmp_path / "s.json"
    p.write_text('{"delay_s": 0, "volume": "loud", "x": 1}')
    assert load_settings(p) == Settings(delay_s=2)
