"""The face detection must not contain a built-in sender for usage data."""

from pathlib import Path

import mediapipe


def test_mediapipe_has_no_usage_logger():
    libraries = [p for p in Path(mediapipe.__file__).parent.rglob("*") if p.suffix in (".dll", ".pyd")]
    assert libraries
    for library in libraries:
        content = library.read_bytes().lower()
        assert b"clearcut" not in content, library.name
        assert b"play.googleapis.com" not in content, library.name
