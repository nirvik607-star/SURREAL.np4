"""Curtain shader. Pass camera pixels or omit them for a timing study."""

import os
from pathlib import Path

import numpy as np
from media import H, W
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter1d

rng = np.random.default_rng(9478)
fonts = Path(os.getenv("NP4_FONTS", "/usr/share/fonts/opentype/urw-base35"))


def typeplate(s, face, size, spacing=0):
    try:
        f = ImageFont.truetype(str(fonts / (face + ".otf")), size)
    except OSError:
        f = ImageFont.truetype("arialbd.ttf" if "Bold" in face else "arial.ttf", size)
    card = Image.new("L", (2000, 400))
    d = ImageDraw.Draw(card)
    x = 4
    for ch in s:
        d.text((x, 12), ch, font=f, fill=255)
        x += f.getlength(ch) + spacing
    return card.crop(card.getbbox())


def fit(card, w, h):
    return card.resize((int(w), int(h)), Image.Resampling.LANCZOS)


logo = typeplate(".NP4", "NimbusSansNarrow-Bold", 220, -5)
title = typeplate("SURREAL", "NimbusSansNarrow-Bold", 220, -5)
credit = typeplate(
    os.getenv("NP4_CREDIT", "Shot on iPhone"), "NimbusSans-Regular", 45, 2
)


def ease(a, b, t):
    u = np.clip((t - a) / (b - a), 0, 1)
    return float(u * u * (3 - 2 * u))


def noise(length, s):
    z = gaussian_filter1d(rng.normal(size=length).astype("f"), s)
    return z / z.std()


Y, X = np.mgrid[0:H, 0:W].astype("f")
x = X / W
y = Y / H
folds = noise(1100, 18) * 0.59 + noise(1100, 6) * 0.13 + noise(1100, 2) * 0.032
vignette = np.sqrt((x - 0.52) ** 2 + 1.65 * (y - 0.45) ** 2)
light = (
    209
    - 129 * vignette**1.58
    + 28 * np.exp(-((x - 0.38) ** 2 / 0.1 + (y - 0.32) ** 2 / 0.19))
)
fabric = rng.normal(0, 3.3, (H, W)).astype("f") + noise(W, 1) * 1.5
ribbon = noise(W, 7)[None, :]
stripe = noise(W, 2)[None, :]


def alpha(im, blur):
    return np.asarray(im.filter(ImageFilter.GaussianBlur(blur)), dtype="f") / 255


def frame(t, source=None):
    bloom = ease(0.1, 0.92, t)
    move = ease(1.38, 2.62, t)
    entry = ease(1.65, 2.9, t)
    flare = ease(3.27, 4.89, t)
    # Settling fabric. Off-axis highlights taper into the edge of the backlight.
    if source is None:
        q = (
            X
            + 140
            + 13 * np.sin(4 * x + 2 * y + 1.7)
            + y * (9 * np.sin(16 * x + 1.3) + 9)
            + np.exp(-t * 1.2) * 24 * np.sin(7 * t + 6 * y + 8 * x)
            + 2 * np.sin(1.72 * t + 4 * y + 10 * x)
        )
        shade = folds[q.astype(int)]
        warp = shade * 4.9 + 2.7 * np.sin(y * 9 + 4 * x + t * 0.5)
        paper = light + shade * (30 - 8 * y) + fabric
        paper += 2.2 * np.sin(X * 2.4 + y * 6) + 1.5 * np.sin(Y * 2.25 + x * 14)
    else:
        paper = source.astype("f") @ np.array([0.2126, 0.7152, 0.0722], "f")
        shade = (
            gaussian_filter1d(paper, 4, axis=1) - gaussian_filter1d(paper, 23, axis=1)
        ) / 38
        warp = np.clip(shade, -2, 2) * 4
        paper = 124 + 119 * np.tanh((paper - 120) / 93) - vignette**2 * 13
        paper += np.maximum(shade, 0) * 6 * ease(-1, 1, t)
    # Extension lands on the right of the wordmark.
    mask = Image.new("L", (W, H))
    width = round(286 - 144 * move)
    height = round(155 - 78 * move)
    cx = round(266 + 142 * move)
    cy = 438
    mask.paste(fit(logo, width, height), (cx - width // 2, cy - height // 2))
    sm = alpha(mask, 1.5 + 14 * (1 - bloom))
    lm = alpha(mask, 10 + 22 * (1 - bloom))
    full = (0.77 * sm + 0.23 * lm) * bloom
    if entry > 0:
        mask = Image.new("L", (W, H))
        mask.paste(fit(title, 276, 77), (57, 400))
        flow = np.clip(
            (entry * 420 - 62 - X * 0.86 - (Y - 442) * 0.46 + ribbon * 8 + stripe * 3)
            / 37,
            0,
            1,
        )
        full += flow * (0.81 * alpha(mask, 1.4) + 0.19 * alpha(mask, 10))
    mask = Image.new("L", (W, H))
    cw = min(430, round(credit.width * 21 / credit.height))
    mask.paste(fit(credit, cw, 21), ((W - cw) // 2, 526))
    full += alpha(mask, 0.48) * ease(2.62, 3.23, t)
    k = 1 - 0.83 * move
    shadow = full
    u = np.clip(X + warp * k, 0, W - 1.01)
    j = u.astype(int)
    v = np.clip((Y + shade * k * 2.1).astype(int), 0, H - 1)
    shadow = shadow[v, j] * (1 - u + j) + shadow[v, j + 1] * (u - j)
    lum = paper * (1 - 0.91 * shadow) + 7 * shadow
    rgb = np.stack([lum * 0.99, lum, lum * 1.012], axis=-1).astype("f")
    if flare:
        # An amber light leak spreads through folds, followed by a violet edge.
        d = (
            np.sqrt(((x - 0.98) * 0.76) ** 2 + ((y - 0.72) * 0.94) ** 2)
            + shade * 0.019
            + np.sin(9 * y + 5 * x) * 0.015
        )
        f = flare * 1.42 - d - 0.08
        for c, shift in enumerate([0.05, 0, -0.04]):
            fire = np.clip((f + shift) * 4.0, 0, 1)
            edge = np.exp(-(((f + shift) / 0.14) ** 2))
            rgb[:, :, c] = (
                rgb[:, :, c] * (1 - fire)
                + fire * [255, 245, 214][c]
                + edge * [55, -52, -100][c]
                + np.exp(-(((f + 0.18) / 0.11) ** 2))
                * [5, -22, 23][c]
                * ease(0, 0.15, flare)
            )
    rgb += rng.normal(0, 2.15, (H, W, 1)).astype("f")
    return np.uint8(np.clip(rgb * (1 - ease(3.85, 4.62, t)), 0, 255))
