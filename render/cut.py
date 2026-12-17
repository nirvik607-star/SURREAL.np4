"""Piano-first review edit. Input times are seconds on each original."""

import json
import subprocess as sp
import sys
from collections import deque
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from media import FPS, SR, encode, report, video
from scipy.io.wavfile import write
from scipy.signal import butter, sosfilt
from title import frame, vignette

STEP = SR // FPS
DISSOLVE = round(0.4 * FPS)
REVEAL = round(2.9 * FPS)
TAIL = 6 * FPS


def read_audio(path, start, samples, target, pad=False):
    raw = sp.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-ss",
            str(start),
            "-i",
            path,
            "-map",
            "0:a:0",
            "-t",
            str(samples / SR),
            "-ar",
            str(SR),
            "-ac",
            "2",
            "-f",
            "f32le",
            "pipe:1",
        ]
    )
    a = np.frombuffer(raw, "<f4").reshape(-1, 2)
    if not len(a) or (not pad and len(a) < samples - SR // 20):
        raise ValueError(f"Check audio range in {path}")
    # Set a rough foreground level from active 50 ms blocks. Do not boost silence.
    block = SR // 20
    rms = np.sqrt(
        np.mean(a[: len(a) // block * block].reshape(-1, block, 2) ** 2, axis=(1, 2))
    )
    gain = min(
        3.0,
        target / max(0.001, np.percentile(rms, 90)),
        0.82 / max(0.001, np.abs(a).max()),
    )
    return np.pad(a[:samples] * gain, ((0, max(0, samples - len(a))), (0, 0))).astype(
        "f"
    )


def ramp(t, start, length):
    u = np.clip((t - start) / length, 0, 1)
    return u * u * (3 - 2 * u)


def mix(c, p, b, fall, song_start):
    P, B, F = [n * STEP for n in (p, b, fall)]
    C = P + B - DISSOLVE * STEP
    end = C + F + TAIL * STEP
    out = np.zeros((end, 2), "f")
    piano = read_audio(c["piano"], c["piano_in"], P, 0.102)
    band = read_audio(c["band"], c["band_in"], B, 0.135)
    curtain = read_audio(c["curtain"], c["curtain_in"], end - C, 0.122, True)
    song = read_audio(c["song"], c["song_in"], end - song_start, 0.146)

    # Trumpet and whisper share a recording. Lift only the marked interval.
    t = np.arange(B)[:, None] / SR
    w0, w1 = [s - c["band_in"] for s in c["whisper"]]
    gate = ramp(t, w0 - 0.06, 0.06) * (1 - ramp(t, w1, 0.10))
    band *= 1 + 0.26 * gate
    band *= ramp(t, 0, 0.005) * (1 - ramp(t, B / SR - 0.36, 0.36))
    out[P : P + B] += band

    # Roll the final piano notes back through a slowing, detuning echo.
    out[:P] = piano
    t = np.arange(min(end - P, round(4.6 * SR))) / SR
    pos = P - 1 - SR * (0.42 * t + 0.095 * np.sin(2.7 * t) + 0.004 * np.sin(23 * t))
    tail = piano[np.clip(pos, 0, P - 1).astype(int)]
    tail = sosfilt(butter(2, 1850, fs=SR, output="sos"), tail, axis=0)
    lag = round(SR * 0.19)
    tail[lag:] += 0.36 * tail[:-lag].copy()
    amp = (
        (1 - 0.85 * ramp(t, 0, 0.034))
        * np.exp(-t * 0.73)
        * (1 - 0.75 * ramp(t, w0 - 0.15, 0.15))
    )
    amp *= 1 - ramp(t, t[-1] - 0.08, 0.08)
    out[P : P + len(t)] += tail * amp[:, None]
    t = np.arange(round(0.052 * SR)) / SR
    blip = (
        0.104
        * np.sin(2 * np.pi * (1180 * t - 8300 * t * t))
        * np.sin(np.pi * t / t[-1]) ** 2
        * np.exp(-t * 23)
    )
    out[P : P + len(t)] += blip[:, None]

    # Bring up curtain room tone across the dissolve. Keep the fall audible.
    t = np.arange(end - C)[:, None] / SR
    out[C:] += curtain * ramp(t, 0, 0.28) * (1 - ramp(t, F / SR + 0.25, 2.65))
    t = np.arange(len(song))[:, None] / SR
    lead = (C + F + REVEAL * STEP - song_start) / SR
    out[song_start:] += (
        song
        * ramp(t, 0, min(0.75, lead))
        * (0.36 + 0.64 * ramp(t, max(0, lead - 1.5), min(1.5, lead)))
    )
    out[-960:] *= np.linspace(1, 0, 960)[:, None]
    out *= min(1, 0.89 / max(0.001, np.abs(out).max()))
    return out


def mild(a, warm):
    # Very small corner falloff and a temperature change on the hard cut.
    tone = [1.018, 1.0, 0.976] if warm else [0.99, 1.0, 1.018]
    return np.clip(
        (a.astype("f") * np.array(tone, "f") - 120) * 1.035
        + 120
        - 12 * vignette[:, :, None] ** 2,
        0,
        255,
    ).astype("uint8")


def pictures(c, p, b, fall):
    for a in video(c["piano"], c["piano_in"], p):
        yield mild(a, True)
    bridge = deque()
    for a in video(c["band"], c["band_in"], b):
        if len(bridge) == DISSOLVE:
            yield bridge.popleft()
        bridge.append(mild(a, False))
    last = None
    for i, a in enumerate(video(c["curtain"], c["curtain_in"], fall)):
        last = a
        curtain = frame((i - fall) / FPS, a)
        if bridge:
            # Bright details carry across the first half of a soft luma dissolve.
            prev = bridge.popleft()
            u = (i + 1) / DISSOLVE
            k = ramp(
                u + 0.38 * u * (1 - u) * (curtain[:, :, 1:2].astype("f") / 128 - 1),
                0,
                1,
            )
            curtain = np.uint8(prev * (1 - k) + curtain * k)
        yield curtain
    # Hold the clean post-fall frame as a texture under the moving projection.
    for i in range(TAIL):
        yield frame(i / FPS, last) if i < 4.62 * FPS else np.zeros_like(last)


def render(c, out):
    for role in ("piano", "band", "curtain"):
        report(c[role])
    p, b, fall = [
        round((c[k] - c[r + "_in"]) * FPS)
        for r, k in (
            ("piano", "piano_out"),
            ("band", "band_out"),
            ("curtain", "post_fall"),
        )
    ]
    if (
        min(p, b, fall) <= DISSOLVE
        or min(c[k + "_in"] for k in ("piano", "band", "curtain", "song")) < 0
    ):
        raise ValueError("Invalid source ranges")
    if not c["band_in"] <= c["whisper"][0] < c["whisper"][1] <= c["band_out"] - 0.36:
        raise ValueError("Keep the whisper before the band fade")
    lead = c["song_reveal"] - c["song_in"]
    if not 0.1 <= lead <= (fall + REVEAL) / FPS:
        raise ValueError("Set song_in so the music begins during the curtain")
    start = (p + b - DISSOLVE + fall + REVEAL) * STEP - round(lead * SR)
    out.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory() as temp:
        wav = Path(temp) / "mix.wav"
        write(wav, SR, mix(c, p, b, fall, start))
        encode(pictures(c, p, b, fall), wav, out)


if __name__ == "__main__":
    render(
        json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig")),
        Path("renders/Intro02-A.mp4"),
    )
