"""Build the private stereo review mix from the four local sources."""
import subprocess as sp
import wave

import numpy as np

SR = 48000
STEP = SR // 30
BAND = 112
CREDIT = BAND + 262
CURTAIN = CREDIT + 48
SONG = CURTAIN + 48
TOTAL = SONG + 268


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



def fx(a, filters):
    data = sp.check_output([
        "ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2",
        "-i", "-", "-af", filters, "-f", "f32le", "-",
    ], input=a.astype("<f4").tobytes())
    return np.frombuffer(data, "<f4").reshape(-1, 2)


def write(path, a):
    with wave.open(str(path), "wb") as f:
        f.setparams((2, 2, SR, 0, "NONE", ""))
        f.writeframes(np.int16(np.clip(a, -1, 1) * 32767).tobytes())


def stretch(x, count):
    y = fx(x, f"atempo={len(x)/(count*STEP)},apad=whole_len={count*STEP}")
    return y[:count*STEP]


def mix(paths, folder):
    piano, band, curtain, song = paths
    result = np.zeros((TOTAL * STEP, 2))

    def stem(name, start, a):
        track = np.zeros_like(result)
        track[start*STEP:start*STEP + len(a)] = a
        write(folder / (name + ".wav"), track)
        result[:] += track

    def time(frames):
        return np.arange(frames * STEP) / SR

    # Keep the performance moving under the horn. Only bend the two side voices.
    keys = read(piano, 32/30, CREDIT + 16)
    t = time(CREDIT + 16)
    u = np.maximum(t - BAND/30, 0)
    dry = .59 - .415*ramp(u, 0, .17) - .084*ramp(u, 3.95, 4.68)
    dry += .059*ramp(u, 6.42, 7.12)
    cloud = np.zeros_like(keys)
    for ch, sign in enumerate((-1, 1)):
        offset = .095 + sign*.037 + u**2*.0038 + sign*u*.004 + .004*np.sin(6*u)
        cloud[:, ch] = np.interp(t-offset, t, keys[:, ch], left=0)
    cloud = fx(cloud, "lowpass=f=1450,aecho=0.8:0.83:178|369:0.33|0.18")[:len(keys)]
    blend = ramp(u, .1, 2.5) * (.128 - .079*ramp(u, 3.9, 4.75))
    keys = keys * dry[:, None] + cloud * blend[:, None]
    stem("Piano", 0, keys * (ramp(t, 0, .01)*(1-ramp(u, 7.45, 9.21)))[:, None])

    raw = read(band, 0, 232)
    horn = np.vstack([stretch(raw[:114*STEP], 138), raw[114*STEP:182*STEP],
                      stretch(raw[182*STEP:], 56)])
    t = time(262)
    focus = fx(horn, "equalizer=f=4700:width_type=o:w=1.5:g=2.4")
    lift = ramp(t, 4.52, 4.79) - ramp(t, 6.22, 6.39)
    lift += .45*(ramp(t, 6.43, 6.57)-ramp(t, 6.80, 6.93))
    horn = horn + (focus*1.26-horn)*lift[:, None]
    gain = (1.08 + 1.17*ramp(t, 1.13, 1.72)) * (1-ramp(t, 8.44, 8.73))
    stem("Concert", BAND, horn * gain[:, None])

    room = read(curtain, 1.6, 250)
    t = time(250)
    stem("Curtain", CREDIT, room*(1.01*ramp(t, 0, .32)*(1-ramp(t, 7.85, 8.32)))[:, None])

    # Reverse the opening guitar into the room, then open the muffled stereo field.
    music = read(song, 0, TOTAL-SONG)
    t = time(TOTAL-SONG)
    mono = np.repeat(music.mean(axis=1, keepdims=True), 2, axis=1)
    dark = fx(mono, "lowpass=f=670:p=2,lowpass=f=1400")
    mid = fx(music, "lowpass=f=2600")
    width = ramp(t, .45, 3.24)[:, None]
    bright = ramp(t, 3.08, 5.97)[:, None]
    wash = fx(music, "highpass=f=470,lowpass=f=3100,aecho=0.7:0.8:188|375|562:0.32|0.26|0.19")
    level = .155 + .075*ramp(t, 1, 2.55) + .39*ramp(t, 3.01, 5.5)
    level -= .08*(ramp(t, 5.55, 5.91)-ramp(t, 5.94, 6.06))
    level += .10*ramp(t, 5.95, 6.06)
    mix = (dark*(1-width) + mid*width)*(1-bright) + music*bright
    mix = mix*level[:, None] + wash[:len(t)]*(.13*(1-bright))
    intro = fx(music[:int(.79*SR)], "aecho=0.8:0.7:190|375|563:0.5|0.38|0.27,lowpass=f=1250")[::-1]
    rise = np.linspace(0, 1, len(intro))
    intro = intro * (.18*rise**1.5*(1-ramp(rise, .94, 1)))[:, None]
    stem("Song", SONG, mix)
    stem("Swell", 0, np.pad(intro, ((SONG*STEP-len(intro), 0), (0, 0))))
    final = fx(result, "alimiter=limit=0.89:level=false:latency=true")
    assert len(final) == TOTAL*STEP
    write(folder / "Review.wav", final)
