"""Intro 03 still study for the original 1920 x 1080 curtain take.

Run with the private source and an output directory. No motion extrapolation.
"""
import argparse
from functools import lru_cache
import os
from pathlib import Path
import subprocess as sp

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Left edge of the proposed portrait crop at source PTS 7.728333.
LEFT, W, H = 940, 608, 1080
LOOKS = (
    ("A", "impact.ttf", "ARIALNB.TTF", 373, 189, 392, 67, 2.5),
    ("B", "BOD_BLAR.TTF", "georgiaz.ttf", 410, 166, 392, 71, 2.1),
    ("C", "ariblk.ttf", "arialbi.ttf", 384, 144, 380, 62, 2.5),
)


def still(source):
    raw = sp.check_output([
        "ffmpeg", "-v", "error", "-ss", "7.70", "-i", str(source),
        "-map", "0:V:0", "-frames:v", "1", "-vf",
        "scale=in_color_matrix=bt709:out_range=pc, format=rgb24",
        "-f", "rawvideo", "-",
    ])
    if len(raw) != 1920 * 1080 * 3:
        raise ValueError("Expected a full 1920 x 1080 curtain frame at 7.70 s")
    return Image.frombytes("RGB", (1920, 1080), raw)


def blur(field, radius):
    im = Image.fromarray(np.clip(field * 255 + .5, 0, 255).astype('uint8'))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(radius)), np.float32) / 255


@lru_cache(maxsize=12)
def glyphs(text, font, w, h):
    face = ImageFont.truetype(str(font), 320)
    x, y, r, b = face.getbbox(text)
    layer = Image.new("L", (r - x + 20, b - y + 20))
    ImageDraw.Draw(layer).text((10 - x, 10 - y), text, fill=255, font=face)
    return layer.crop(layer.getbbox()).resize((w, h), Image.Resampling.LANCZOS)


def project(crop, look, fonts, *, anchor=(303, 592), tilt=0, opacity=1, mask_only=False):
    name, top, bottom, w, h, sw, sh, softness = look
    plate = Image.new('L', (W, H))
    plate.paste(glyphs('NP4', fonts / top, w, h), ((W - w) // 2, (H - h - sh) // 2 - 9))
    plate.paste(glyphs('productions', fonts / bottom, sw, sh), ((W - sw) // 2, (H + h - sh) // 2 + 9))

    rgb = np.asarray(crop, np.float32) / 255
    luma = rgb @ np.array([.2126, .7152, .0722], np.float32)
    # Separate local creases from the broad pool of backlight.
    soft = blur(luma, 6)
    fold = soft - blur(luma, 48)
    slope = np.gradient(soft, axis=1)
    relief = np.clip(fold * 91 + slope * 415, -15, 15)
    y, x = np.indices(luma.shape, dtype=np.float32)
    u, v = x - anchor[0], y - anchor[1]
    # Rectify the lean and narrowing of the hanging fabric in this frame.
    q = (u + (.188 + tilt) * v + relief) / (1 - .00021 * v)
    r = (v - (.141 + tilt) * u + fold * 77 + .26 * relief) / (1 + .00022 * u)
    ix = np.clip(np.rint(q + W / 2).astype(int), 0, W - 1)
    iy = np.clip(np.rint(r + H / 2).astype(int), 0, H - 1)
    mask = np.asarray(plate, np.float32)[iy, ix] / 255
    penumbra = np.clip(.23 - 3.1 * fold - .0009 * u, 0, 1)
    core = blur(mask, softness) * (1 - penumbra) + blur(mask, softness * 2.4) * penumbra
    shadow = core * .89 + blur(mask, 15) * .11
    # The forward ridge scatters more light. Preserve the existing dark shapes.
    veil = np.clip(1 - 1.65 * fold - 8 * np.maximum(slope, 0), .48, 1)
    shadow *= veil * np.clip((soft - .18) * 6, 0, 1)
    if mask_only:
        return Image.fromarray(np.uint8(np.clip(shadow * 255, 0, 255)))
    shade = shadow[:, :, None]
    if name == 'B':
        # Smoky indigo in the darks, peach in the light.
        rgb = rgb * .7 + luma[:, :, None] * .3
        rgb = rgb * [1.10, 1.015, .99] + (1 - luma[:, :, None]) ** 2 * [.024, .003, .093]
        rgb += np.maximum(blur(luma, 60) - .37, 0)[:, :, None] * [.19, .044, .025]
    if name == 'C':
        rgb = rgb * .46 + luma[:, :, None] * .54
        rgb *= [.91, 1.045, 1.085]
        echo = blur(shadow, 8)
        shade = .70 * shade + .30 * np.stack([
            np.roll(echo, 18, axis=1), echo, np.roll(echo, -20, axis=1)
        ], axis=2)
        rgb += np.maximum(blur(luma, 46) - .36, 0)[:, :, None]*[.33, .08, .14]
    floor = np.array([.14, .123, .108]) if name == 'A' else np.array([.135, .108, .143])
    result = rgb - np.maximum(rgb - floor, 0) * shade * (.93 * opacity)
    return Image.fromarray(np.clip(result * 255 + .5, 0, 255).astype('uint8'))


def study(im, out, fonts):
    out.mkdir(exist_ok=True, parents=True)
    crop = im.crop((LEFT, 0, LEFT + W, H))
    for look in LOOKS:
        shot = project(crop, look, fonts)
        shot.resize((594, 1056), Image.Resampling.LANCZOS).save(out / f'{look[0]}.png')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--fonts', type=Path, default=Path(os.getenv('WINDIR', '.')) / 'Fonts')
    args = parser.parse_args()
    study(still(args.source), args.output, args.fonts)
