"""Intro 03 widescreen review, 960 x 540 at 30 fps."""
from pathlib import Path
from functools import lru_cache
import os
import subprocess as sp
import argparse

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

import media
from wide_mix import BAND, CREDIT, CURTAIN, SONG, TOTAL, ramp, mix
from curtain_stills import LOOKS, glyphs, project

SIZE = (960, 540)
BLACK = Image.new("RGB", SIZE)
FONTS = Path(os.environ.get("NP4_FONTS", Path(os.getenv("WINDIR", ".")) / "Fonts"))


def wide(path, start, count, trim=None, concert=False):
    # Crop the full-resolution HLG base before tone mapping. Follow the tilt late.
    crop = ""
    if trim:
        y = "1320" if not concert else "530-188*clip((t-4.4)/3.3,0,1)"
        crop = f"crop=1080:608:0:'{y}',"
    vf = "fps=30," + crop + media.conversion(media.probe(path), hlg_npl=trim)
    vf += "scale=960:540:in_color_matrix=bt709:out_range=pc,format=rgb24"
    command = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", str(path),
               "-map", "0:V:0", "-vf", vf, "-frames:v", str(count), "-f", "rawvideo", "-"]
    with sp.Popen(command, stdout=sp.PIPE) as p:
        for _ in range(count):
            buf = p.stdout.read(960*540*3)
            if len(buf) != 960*540*3:
                raise ValueError("Short source")
            yield Image.frombytes("RGB", SIZE, buf)
        if p.wait():
            raise ValueError("Source decode failed")

def credit_card(credit):
    page = Image.new("RGB", (1920, 1080))
    draw = ImageDraw.Draw(page)
    draw.text((960, 501), "Shot on iPhone", font=ImageFont.truetype(str(FONTS/"seguisb.ttf"), 110),
              anchor="mm", fill="white", stroke_width=1)
    draw.text((960, 615), credit, font=ImageFont.truetype(str(FONTS/"segoeui.ttf"), 55),
              anchor="mm", fill=(238, 238, 240))
    return page.resize(SIZE, Image.Resampling.LANCZOS)


def remap(stream, count, keys):
    source, target = zip(*keys)
    a = b = next(stream)
    idx = 0
    for j in range(count):
        pos = np.interp(j, target, source)
        while idx < pos:
            a, b = b, next(stream)
            idx += 1
        yield Image.blend(a, b, float(1 + pos - idx))


def cloth(frame, j):
    # The camera drifts down and right after the impact. Track the fold at the N.
    src = np.interp(j, [0, 132, 244], [0, 132, 201])
    t = 3.2 + src/30
    s = (j - 48)/30
    if j < 116:
        return Image.blend(BLACK, frame, ramp(j, 0, 10))
    k = [7.07, 7.30, 7.55, 7.73, 7.9, 8.12, 8.40, 8.65, 8.86, 9.2, 9.9]
    x = int(np.interp(t, k, [555, 587, 623, 622, 617, 615, 631, 648, 661, 678, 697]))
    y = int(np.interp(t, k, [351, 340, 317, 296, 280, 253, 233, 219, 204, 189, 164]))
    tilt = np.interp(t, k, [-.12, -.10, -.048, 0, .023, .045, .083, .099, .105, .118, .13])
    mask = Image.new("L", SIZE)
    if 7.28 < t and s < 5.56:
        box = (x-152, y-270, x+152, y+270)
        patch = frame.crop(box).resize((608, 1080))
        shadow = project(patch, LOOKS[1], FONTS, anchor=(304,540), tilt=tilt, mask_only=True)
        mask.paste(shadow.resize((304, 540), Image.Resampling.LANCZOS), box[:2])
    # Smooth push into the light. Offset the shadow only during its brief refraction.
    g = ramp(t, 7.08, 7.74)
    zoom = 1 + .41*ramp(j, 116, 179) + .24*ramp(s, 4.7, 5.75)
    w, h = 960/zoom, 540/zoom
    left = min(960-w, (x-480 + (960-w)/2)*ramp(j,116,181))
    top = np.clip(y-h/2, 0, 540-h)
    window = (left, top, left+w, top+h)
    rgb = frame.resize(SIZE, Image.Resampling.BICUBIC, window)
    alpha = mask.resize(SIZE, Image.Resampling.BICUBIC, window)
    luma = ImageOps.grayscale(rgb)
    tint = ImageOps.colorize(luma, (18, 9, 31), (255, 216, 173), mid=(156, 118, 122))
    rgb = Image.blend(rgb, tint, .54*g)
    strength = ramp(t, 7.29, 7.72) * (1-ramp(s, 4.93, 5.28))
    flare = ramp(s, 4.46, 4.97) * (1-ramp(s, 4.97, 5.61))
    if strength > 0:
        def shifted(delta):
            out = Image.new("L", SIZE)
            out.paste(alpha, (delta, 0))
            return out
        hue = Image.merge("RGB", (shifted(round(-11*flare)), alpha, shifted(round(15*flare))))
        dark = Image.blend(rgb, Image.new("RGB", SIZE, (24, 14, 32)), .90*strength)
        a = np.asarray(hue, np.float32)/255
        col = np.asarray(rgb, np.float32)*(1-a) + np.asarray(dark, np.float32)*a
        if flare > 0:
            glow = np.asarray(alpha.filter(ImageFilter.GaussianBlur(16)), np.float32)/255
            col += flare * glow[:,:,None] * np.array([168, 86, 52], np.float32)
        rgb = Image.fromarray(np.minimum(255, col).astype("uint8"))
    if s > 4.98:
        rgb = reveal(rgb, s)
    return rgb


def reveal(rgb, s):
    # Pull the suffix out of the shadow and open the negative space for the song.
    p = ramp(s, 5.35, 6.05)
    bg = Image.blend(rgb, Image.new("RGB", SIZE, (10, 6, 16)), .94*ramp(s, 4.98, 5.62))
    face = FONTS / "BOD_BLAR.TTF"
    suffix = glyphs("NP4", face, 226, 90)
    song = glyphs("SURREAL.", face, 511, 90)
    x = round(367 + 255*p)
    mask = Image.new("L", SIZE)
    mask.paste(suffix.point(lambda v: v*ramp(s, 5.22, 5.46)), (x, 225))
    # Reveal the word from the right edge as the suffix glides across.
    width = round(511*p)
    if width > 0:
        line = song.crop((511-width, 0, 511, 90))
        mask.paste(line.point(lambda v: v*ramp(p, .36, .98)), (x-width-3, 225))
    glow = mask.filter(ImageFilter.GaussianBlur(28))
    bg.paste((116, 62, 47), mask=glow.point(lambda v: v*.36))
    bg.paste((255, 243, 222), mask=mask)
    return Image.blend(bg, BLACK, ramp(s, 6.05, 6.51))


def sequence(face, keys, band, curtain, byline):
    for frame in face:
        out = BLACK.copy()
        out.paste(frame.resize((304, 540), Image.Resampling.LANCZOS), (328, 0))
        yield out
    yield from keys
    for i, im in enumerate(remap(band, 262, [(0,0), (114,138), (182,206), (231,261)])):
        yield Image.blend(im, BLACK, ramp(i, 250, 261))
    page = credit_card(byline)
    for i in range(48):
        yield Image.blend(BLACK, page, ramp(i, 0, 4)*(1-ramp(i, 41, 47)))
    for i, im in enumerate(remap(curtain, 245, [(0,0), (132,132), (201,244)])):
        yield cloth(im, i)
    for _ in range(TOTAL-CURTAIN-245):
        yield BLACK


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("piano", "band", "curtain", "song", "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    mix([args.piano, args.band, args.curtain, args.song], args.out)
    sequence_frames = sequence(
        (Image.fromarray(a) for a in media.video(args.piano, 32/30, 69, hlg_npl=350)),
        wide(args.piano, 101/30, BAND-69, 350),
        wide(args.band, 0, 232, 450, True),
        wide(args.curtain, 3.2, 202),
        os.environ.get("NP4_BYLINE", ""),
    )
    media.encode((np.asarray(f) for f in sequence_frames), args.out/"Review.wav",
                 args.out/"Intro-03-Wide.mp4", size=SIZE)


if __name__ == "__main__":
    main()
