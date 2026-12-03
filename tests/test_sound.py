import array
import io
import wave

import pytest

from nosewatch.sound import default_tone, load_alarm


def peak(data):
    with wave.open(io.BytesIO(data)) as w:
        a = array.array("h", w.readframes(w.getnframes()))
    return max(map(abs, a))


def test_volume_scales():
    assert peak(load_alarm(None, 0.5)) == pytest.approx(peak(default_tone()) / 2, abs=2)
    assert peak(load_alarm(None, 0.0)) == 0


def test_missing_or_invalid_file_falls_back(tmp_path):
    bad = tmp_path / "x.wav"
    bad.write_bytes(b"ID3 mp3")
    expected = load_alarm(None, 1.0)
    assert load_alarm(str(bad), 1.0) == expected
    assert load_alarm(str(tmp_path / "missing.wav"), 1.0) == expected
