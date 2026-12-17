"""Rehearse 04–05 only. No personal assets or song required."""

from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from media import FPS, SR, encode
from scipy.io.wavfile import write
from title import frame, noise


def sound(t):
    def g(tm, span):
        return np.exp(-(((t - tm) / span) ** 2))

    wind = noise(len(t), 23)
    a = (0.009 + 0.025 * g(0.14, 0.21) + 0.015 * g(3.7, 0.6)) * wind
    a += (
        0.15 * np.sin(2 * np.pi * (49 * t + 3.6 * (1 - np.exp(-t * 22)))) * g(0.1, 0.19)
    )
    a += 0.016 * noise(len(t), 4) * g(2.09, 0.31)
    for i, hz in enumerate([110, 165, 220, 330, 494]):
        a += (
            0.043
            * g(4.7 - i * 0.07, 2.4 - i * 0.22)
            * np.sin(2 * np.pi * (hz * t + 0.08 * np.sin(3 * t + i)))
        )
    return a * np.clip(t * 100, 0, 1) * np.clip((t[-1] - t) * 2, 0, 1)


if __name__ == "__main__":
    out = Path("renders/Intro02-title-test.mp4")
    out.parent.mkdir(exist_ok=True)
    with TemporaryDirectory() as temp:
        wav = Path(temp) / "temp.wav"
        write(wav, SR, sound(np.arange(6 * SR) / SR).astype("f"))
        encode((frame(i / FPS) for i in range(6 * FPS)), wav, out)
