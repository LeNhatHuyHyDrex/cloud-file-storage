"""Sinh tai nguyen do hoa cho slide: nen bau troi/may va icon (Segoe Fluent Icons)."""
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "slide_assets")
os.makedirs(OUT, exist_ok=True)

W, H = 2667, 1500          # 13.333" x 7.5" @ 200 dpi
ICON_FONT = "C:/Windows/Fonts/SegoeIcons.ttf"


def _gradient(c0, c1, c2=None, angle=0.35):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    t = (x / W) * angle + (y / H) * (1 - angle)
    t = np.clip(t, 0, 1)[..., None]
    a, b = np.array(c0, np.float32), np.array(c1, np.float32)
    if c2 is None:
        img = a + (b - a) * t
    else:
        c = np.array(c2, np.float32)
        img = np.where(t < 0.5, a + (b - a) * (t * 2), b + (c - b) * ((t - 0.5) * 2))
    return Image.fromarray(img.astype(np.uint8), "RGB").convert("RGBA")


def _cloud(draw, cx, cy, s, fill):
    """Dam may tu cac hinh tron + day bo tron."""
    for dx, dy, r in [(-0.9, 0.15, 0.55), (-0.35, -0.25, 0.75), (0.35, -0.1, 0.62), (0.9, 0.2, 0.48)]:
        draw.ellipse([cx + (dx - r) * s, cy + (dy - r) * s, cx + (dx + r) * s, cy + (dy + r) * s], fill=fill)
    draw.rounded_rectangle([cx - 1.4 * s, cy + 0.05 * s, cx + 1.4 * s, cy + 0.68 * s], radius=0.32 * s, fill=fill)


def _cloud_layer(clouds, blur, alpha_fill):
    layer = Image.new("RGBA", (W, H), alpha_fill[:3] + (0,))
    d = ImageDraw.Draw(layer)
    for cx, cy, s in clouds:
        _cloud(d, cx, cy, s, alpha_fill)
    return layer.filter(ImageFilter.GaussianBlur(blur)) if blur else layer


def _tiles(img, x0, y0, cols, rows, size, gap, rnd, base_alpha, color=(255, 255, 255), accent=None, fade="left"):
    """Luoi o vuong bo goc: goi nho o luu tru object va luoi o trong logo VKU."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for r in range(rows):
        for c in range(cols):
            if rnd.random() < 0.28:
                continue
            k = c / max(cols - 1, 1) if fade == "left" else 1 - c / max(cols - 1, 1)
            a = int(base_alpha * (0.25 + 0.75 * k) * (0.6 + 0.4 * rnd.random()))
            col = color
            if accent and rnd.random() < 0.07:
                col, a = accent, int(a * 2.2)
            x, y = x0 + c * (size + gap), y0 + r * (size + gap)
            d.rounded_rectangle([x, y, x + size, y + size], radius=size * 0.18, fill=col + (min(a, 255),))
    img.alpha_composite(layer)


def bg_title(path):
    img = _gradient((246, 249, 253), (228, 238, 250), (205, 222, 244), angle=0.55)
    rnd = random.Random(7)
    _tiles(img, 1560, 150, 12, 9, 70, 14, rnd, 50, color=(52, 85, 143), accent=(240, 140, 26))
    img.alpha_composite(_cloud_layer([(250, 1460, 170), (950, 1520, 210), (2400, 1470, 230), (1700, 1540, 170)], 14, (255, 255, 255, 235)))
    img.alpha_composite(_cloud_layer([(1350, 190, 70), (2480, 1080, 60)], 5, (255, 255, 255, 200)))
    # Cung cam o chan trang, lay cam hung tu vong cung trong logo VKU
    arc = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(arc)
    d.arc([-700, 1370, W + 700, 2390], 190, 350, fill=(240, 140, 26, 210), width=9)
    d.arc([-700, 1395, W + 700, 2415], 195, 345, fill=(240, 140, 26, 90), width=4)
    img.alpha_composite(arc)
    img.convert("RGB").save(path, quality=92)


def bg_section(path):
    img = _gradient((52, 85, 143), (35, 60, 108), (27, 47, 85), angle=0.6)
    rnd = random.Random(11)
    _tiles(img, 1500, 170, 12, 12, 70, 14, rnd, 30, accent=(240, 140, 26))
    img.alpha_composite(_cloud_layer([(2150, 1250, 380), (1500, 1430, 260), (2550, 900, 160)], 30, (255, 255, 255, 40)))
    img.alpha_composite(_cloud_layer([(2150, 1250, 380)], 0, (255, 255, 255, 18)))
    img.convert("RGB").save(path, quality=92)


def bg_content(path):
    img = _gradient((247, 250, 253), (240, 245, 251), angle=0.25)
    img.alpha_composite(_cloud_layer([(2520, 1480, 210), (2150, 1530, 150)], 4, (226, 235, 247, 255)))
    img.alpha_composite(_cloud_layer([(130, 1520, 120)], 4, (233, 240, 249, 255)))
    img.convert("RGB").save(path, quality=92)


def bg_end(path):
    img = _gradient((240, 246, 253), (221, 233, 248), (196, 216, 242), angle=0.4)
    img.alpha_composite(_cloud_layer([(300, 1450, 220), (1300, 1540, 260), (2350, 1460, 250)], 14, (255, 255, 255, 240)))
    img.alpha_composite(_cloud_layer([(2300, 260, 140), (380, 230, 100), (1900, 140, 60)], 6, (255, 255, 255, 210)))
    img.convert("RGB").save(path, quality=92)


_icon_cache = {}


def icon(code, color=(255, 255, 255), px=256):
    key = (code, color)
    if key in _icon_cache:
        return _icon_cache[key]
    f = ImageFont.truetype(ICON_FONT, int(px * 0.78))
    im = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ch = chr(int(code, 16))
    l, t, r, b = d.textbbox((0, 0), ch, font=f)
    d.text(((px - (r - l)) / 2 - l, (px - (b - t)) / 2 - t), ch, font=f, fill=color + (255,))
    p = os.path.join(OUT, f"ic_{code}_{'%02x%02x%02x' % color}.png")
    im.save(p)
    _icon_cache[key] = p
    return p


def build():
    paths = {}
    for name, fn in [("title", bg_title), ("section", bg_section), ("content", bg_content), ("end", bg_end)]:
        p = os.path.join(OUT, f"bg_{name}.jpg")
        fn(p)
        paths[name] = p
    return paths


if __name__ == "__main__":
    print(build())
