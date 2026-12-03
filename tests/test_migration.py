"""Settings of the former German version are taken over."""

from nosewatch.storage import data_dir


def old_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    old = tmp_path / "Nasenwaechter"
    old.mkdir()
    (old / "settings.json").write_text('{"delay_s": 7}')
    (old / "stats.json").write_text('{"days": {}}')
    (old / "app.log").write_text("old log")
    return old


def test_old_settings_and_stats_are_copied_once(tmp_path, monkeypatch):
    old = old_folder(tmp_path, monkeypatch)
    new = data_dir()
    assert (new / "settings.json").read_text() == '{"delay_s": 7}'
    assert (new / "stats.json").read_text() == '{"days": {}}'
    assert not (new / "app.log").exists() and (old / "settings.json").exists()


def test_existing_new_files_are_never_overwritten(tmp_path, monkeypatch):
    old_folder(tmp_path, monkeypatch)
    new = tmp_path / "Nosewatch"
    new.mkdir()
    (new / "settings.json").write_text('{"delay_s": 9}')
    data_dir()
    assert (new / "settings.json").read_text() == '{"delay_s": 9}'
    assert not (new / "stats.json").exists()


def test_without_old_version_the_folder_starts_empty(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert list(data_dir().iterdir()) == []
