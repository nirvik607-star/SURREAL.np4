"""Build the private stereo review mix from the five local sources."""
import subprocess as sp
import wave

import numpy as np

SR = 48000
STEP = SR // 30
TOTAL = 782
BAND = 323
CURTAIN = 511


def ramp(t, a, b):
    return .5 - .5 * np.cos(np.pi * np.clip((t - a) / (b - a), 0, 1))


def read(path, start, frames, af="anull"):
    data = sp.check_output([
        "ffmpeg", "-v", "error", "-ss", str(start), "-i", str(path),
        "-map", "0:a:0", "-af", af, "-ac", "2", "-ar", str(SR),
        "-t", str(frames / 30), "-f", "f32le", "-",
    ])
    a = np.frombuffer(data, "<f4").reshape(-1, 2)
    if len(a) < frames * STEP - 48:
        raise ValueError("Short audio range")
    return np.pad(a[:frames * STEP], ((0, max(0, frames * STEP - len(a))), (0, 0)))


def tail(notes):
    # Stretch a decaying piano attack with quiet, progressively detuned reflections.
    t = np.arange(4 * SR) / SR
    result = np.zeros((len(t), 2))
    for channel, sign in enumerate((-1, 1)):
        for j in range(7):
            u = t - j * (.261 + sign * .009)
            phase = u * (1 - .035 * t + sign * .006 * t) + .002 * t * np.sin(7 * t)
            offset = 0 if not j else -.135
            x = np.interp((phase + offset) * SR, np.arange(len(notes)) - 7200,
                          notes[:, channel], left=0, right=0)
            edge = 1 if not j else ramp(u, 0, .04)
            # Progressively narrow the bandwidth of the reflections.
            width = 1 + j * 5
            x = np.convolve(x, np.ones(width) / width, "same")
            result[:, channel] += x * edge * (u >= 0) * .79 ** j
    return result * ((.10 + .23 * ramp(t, .05, 1.1)) *
                     (1 - ramp(t, 2.2, 3.55)))[:, None]


def mix(paths, output):
    hair, piano, band, curtain, song = paths
    result = np.zeros((TOTAL * STEP, 2))

    def add(frame, samples, gain):
        i = frame * STEP
        result[i:i + len(samples)] += samples * np.asarray(gain).reshape(-1, 1)

    def time(frames):
        return np.arange(frames * STEP) / SR

    t = time(112)
    add(0, read(hair, 4.5, 112), .86 * ramp(t, 0, .006) * (1 - ramp(t, 3.68, 112/30)))
    t = time(211)
    keys = read(piano, 32/30, 231)
    add(112, keys[:211 * STEP], .62 * ramp(t, 0, .035) * (1 - ramp(t, 7.02, 211/30)))
    add(BAND, tail(keys[211 * STEP - 7200:]), 1)

    t = time(200)
    dry = read(band, 0, 200)
    presence = read(band, 0, 200, "equalizer=f=4500:width_type=o:w=1.6:g=1.4")
    lift = ramp(t, 3.8, 4.04) - ramp(t, 5.32, 5.54)
    lift += .44 * (ramp(t, 5.63, 5.76) - ramp(t, 5.97, 6.15))
    horn = dry + (presence * 10**(.09) - dry) * lift[:, None]
    add(BAND, horn, (.96 + .91 * ramp(t, .92, 1.6)) * (1 - ramp(t, 6.23, 6.66)))

    t = time(202)
    add(CURTAIN, read(curtain, 3.2, 202), 1.03 * ramp(t, 0, .16) * (1 - ramp(t, 6, 6.65)))
    t = time(TOTAL - CURTAIN)
    level = .105 + .08 * ramp(t, .45, 2.4) + .52 * ramp(t, 4.15, 6.09)
    add(CURTAIN, read(song, 0, TOTAL - CURTAIN), level * ramp(t, .01, .4))
    # Transparent peak protection. Leave the music running across black.
    data = sp.check_output([
        "ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2",
        "-i", "-", "-af", "alimiter=limit=0.89:level=false:latency=true",
        "-f", "s16le", "-",
    ], input=result.astype("<f4").tobytes())
    assert len(data) == TOTAL * STEP * 4
    with wave.open(str(output), "wb") as f:
        f.setparams((2, 2, SR, 0, "NONE", ""))
        f.writeframes(data)
