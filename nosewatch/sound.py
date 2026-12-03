"""Create, load and play the alarm sound."""

import array
import io
import logging
import math
import threading
import wave

RATE = 44100
STEP_S = 0.2
STEPS = (880, 1320) * 3
AMPLITUDE = 30000
MAX_FILE_S = 15


def _wav(samples: array.array, channels: int, rate: int) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(samples.tobytes())
    return buffer.getvalue()


def default_tone() -> bytes:
    samples = array.array("h")
    count = int(RATE * STEP_S)
    fade = int(RATE * 0.005)
    for frequency in STEPS:
        for i in range(count):
            envelope = min(1.0, i / fade, (count - i) / fade)
            wave_value = math.sin(2 * math.pi * frequency * i / RATE)
            # slightly overdriven so the tone also stands out against game audio
            wave_value = max(-1.0, min(1.0, 1.8 * wave_value))
            samples.append(int(AMPLITUDE * envelope * wave_value))
    return _wav(samples, 1, RATE)


def _read(source) -> tuple[array.array, int, int]:
    with wave.open(source, "rb") as w:
        if w.getsampwidth() != 2:
            raise ValueError("only 16-bit WAV")
        rate, channels = w.getframerate(), w.getnchannels()
        frames = w.readframes(min(w.getnframes(), rate * MAX_FILE_S))
    if not frames:
        raise ValueError("empty file")
    return array.array("h", frames), channels, rate


def load_alarm(path: str | None, volume: float) -> bytes:
    loaded = None
    if path:
        try:
            loaded = _read(path)
        except Exception:
            logging.warning("Sound file cannot be used, taking the built-in tone", exc_info=True)
    samples, channels, rate = loaded or _read(io.BytesIO(default_tone()))
    volume = max(0.0, min(1.0, volume))
    return _wav(array.array("h", (int(s * volume) for s in samples)), channels, rate)


class Player:
    def __init__(self):
        self._busy = threading.Lock()

    def play(self, data: bytes) -> None:
        if not self._busy.acquire(blocking=False):
            return
        threading.Thread(target=self._play, args=(data,), daemon=True).start()

    def _play(self, data: bytes) -> None:
        try:
            import winsound
            winsound.PlaySound(data, winsound.SND_MEMORY)
        except Exception:
            logging.exception("Sound could not be played")
        finally:
            self._busy.release()
