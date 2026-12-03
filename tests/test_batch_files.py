from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_batch_files_use_windows_line_endings():
    # With plain LF line endings cmd.exe swallows characters and the file breaks.
    files = list(ROOT.glob("*.bat"))
    assert files
    for file in files:
        content = file.read_bytes()
        assert content.count(b"\n") == content.count(b"\r\n"), file.name
