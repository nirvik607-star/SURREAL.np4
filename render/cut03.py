"""Local 30 fps review. Inputs and byline stay outside version control."""
import argparse
from pathlib import Path
import os
import subprocess as sp
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import media
from curtain_stills import project, LOOKS, glyphs
from mix03 import mix, CURTAIN, BAND, TOTAL, ramp

# Manually key the framing on the face, then the hand, then the first deep crease.
# Source time, portrait crop center in the 1920-wide source.
CAMERA = (
    (3.2, 1115), (3.7, 1020), (4.6, 975), (5.4, 983), (5.95, 1060),
    (6.26, 1050), (6.5, 1010), (6.8, 1002), (7.10, 1084), (7.55, 1220),
    (7.73, 1244), (8.06, 1246), (8.47, 1278), (8.86, 1314), (9.7, 1365),
)
# Source time, projected center in the uncropped shot, change in fabric lean.
TRACK = (
    (7.30, 1174, 680, -.10), (7.55, 1246, 634, -.048),
    (7.73, 1243, 592, 0), (7.90, 1234, 561, .023),
    (8.12, 1230, 505, .045), (8.40, 1262, 465, .083),
    (8.65, 1296, 438, .099), (8.86, 1321, 408, .105),
    (9.20, 1355, 377, .118),
)


def key(t, rows):
    times, *values = zip(*rows)
    return [np.interp(t, times, v) for v in values]


def camera(t):
    return round(np.mean([key(t + j / 30, CAMERA)[0] for j in range(-3, 4)]))


def curtain(path, fonts, credit):
    count = 202
    cmd = [
        "ffmpeg", "-v", "error", "-ss", "3.2", "-i", str(path),
        "-map", "0:V:0", "-vf", "fps=30,scale=in_color_matrix=bt709:out_range=pc,format=rgb24",
        "-frames:v", str(count), "-f", "rawvideo", "-",
    ]
    byline = ImageFont.truetype(str(fonts / "seguisb.ttf"), 22)
    title = glyphs("SURREAL.NP4", fonts / "BOD_BLAR.TTF", 476, 56)
    with sp.Popen(cmd, stdout=sp.PIPE) as proc:
        for j in range(count):
            sec = j / 30
            t = 3.2 + sec
            raw = proc.stdout.read(1920 * 1080 * 3)
            if len(raw) != 1920 * 1080 * 3:
                raise ValueError("Curtain frame missing")
            left = camera(t) - 304
            crop = Image.frombytes("RGB", (1920, 1080), raw).crop((left, 0, left + 608, 1080))
            grade = .22 + .78 * ramp(t, 6.35, 7.67)
            density = ramp(t, 7.28, 7.72) * (1 - ramp(t, 8.59, 8.94))
            if t < 7.28:
                # Give the untouched shadows just a trace of plum.
                shot = crop.convert("RGB", (1.02, 0, 0, 1, 0, 1, 0, 0, 0, 0, 1, 4))
            else:
                x, y, tilt = key(t, TRACK)
                shot = project(crop, LOOKS[1], fonts, anchor=(x-left, y),
                               tilt=tilt, opacity=density)
                shot = Image.blend(crop, shot, grade)
            shot = shot.resize((540, 960), Image.Resampling.LANCZOS)
            if sec > 4.83:
                fade = ramp(sec, 5.36, 6.05)
                shot = Image.blend(shot, Image.new("RGB", shot.size, (10, 7, 14)), .84 * fade)
                ink = Image.new("RGB", shot.size, (255, 249, 236))
                mask = Image.new("L", shot.size)
                width = round(492 - 16 * fade)
                line = title.resize((width, round(56 * width / 476)), Image.Resampling.LANCZOS)
                mask.paste(line.point(lambda p: p * ramp(sec, 5.55, 6.05)),
                           ((540-width)//2, 452))
                ImageDraw.Draw(mask).text((270, 792), credit, anchor="mm", font=byline,
                                          fill=round(244 * ramp(sec, 4.83, 5.16)))
                shot.paste(ink, mask=mask)
            yield np.uint8(np.asarray(shot) * (1 - ramp(sec, 6.05, 6.48)))
        if proc.wait():
            raise ValueError("Curtain decode failed")


def edit(clips, path, fonts, credit):
    hair, piano, trumpet = clips
    yield from hair
    scale = np.array([1.009, 1, .985], np.float32)
    for frame in piano:
        yield np.uint8(np.minimum(255, frame * scale))
    band = iter(trumpet)
    for _ in range(CURTAIN - BAND):
        yield next(band)
    for i, frame in enumerate(curtain(path, fonts, credit)):
        if i < 12:
            a = ramp(i, 0, 11)
            frame = np.uint8(next(band) * (1 - a) + frame * a)
        yield frame
    for _ in range(TOTAL - CURTAIN - 202):
        yield np.zeros((960, 540, 3), np.uint8)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for keyname in ("hair", "piano", "band", "curtain", "song", "output"):
        parser.add_argument(keyname, type=Path)
    args = parser.parse_args()
    credit = os.environ.get("NP4_CREDIT", "Shot on iPhone")
    fonts = Path(os.environ.get("NP4_FONTS", Path(os.environ["WINDIR"]) / "Fonts"))
    paths = [args.hair, args.piano, args.band, args.curtain, args.song]
    clips = [
        media.video(args.hair, 4.5, 112),
        media.video(args.piano, 32/30, 211, hlg_npl=350),
        media.video(args.band, 0, 200, hlg_npl=450),
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as folder:
        wav = Path(folder) / "mix.wav"
        mix(paths, wav)
        media.encode(edit(clips, args.curtain, fonts, credit), wav, args.output)


if __name__ == "__main__":
    main()
