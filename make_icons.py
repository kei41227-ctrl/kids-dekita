#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PWA用アイコンを生成する（ピンク丸角背景＋黄色い星）。文字フォント非依存。"""
import math
from PIL import Image, ImageDraw

OUT = "docs/icons"


def rounded_bg(size, bg=(255, 126, 182, 255), pad_ratio=0.0):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = int(size * pad_ratio)
    r = int(size * 0.22)
    d.rounded_rectangle([pad, pad, size - 1 - pad, size - 1 - pad], radius=r, fill=bg)
    return img, d


def star_points(cx, cy, outer, inner, n=5, rot=-math.pi / 2):
    pts = []
    for i in range(n * 2):
        ang = rot + i * math.pi / n
        rad = outer if i % 2 == 0 else inner
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    return pts


def draw_icon(size, maskable=False):
    # maskable はセーフゾーン確保のため中身を小さめに
    pad_ratio = 0.0
    img, d = rounded_bg(size, pad_ratio=pad_ratio)
    cx = cy = size / 2
    scale = 0.30 if maskable else 0.36
    outer = size * scale
    inner = outer * 0.45
    # 白フチ → 黄色い星
    d.polygon(star_points(cx, cy, outer * 1.08, inner * 1.08), fill=(255, 255, 255, 255))
    d.polygon(star_points(cx, cy, outer, inner), fill=(255, 210, 63, 255))
    # 星の中に小さなニコッと（点目＋口）
    eye_r = size * 0.018
    ey = cy - size * 0.02
    for ex in (cx - size * 0.05, cx + size * 0.05):
        d.ellipse([ex - eye_r, ey - eye_r, ex + eye_r, ey + eye_r], fill=(120, 80, 40, 255))
    d.arc([cx - size * 0.06, cy - size * 0.01, cx + size * 0.06, cy + size * 0.07],
          start=20, end=160, fill=(120, 80, 40, 255), width=max(2, int(size * 0.012)))
    return img


def main():
    draw_icon(192).save(f"{OUT}/icon-192.png")
    draw_icon(512).save(f"{OUT}/icon-512.png")
    draw_icon(512, maskable=True).save(f"{OUT}/icon-512-maskable.png")
    # Apple touch icon は角丸をiOSが付けるので四角ベタ背景で
    apple = Image.new("RGBA", (180, 180), (255, 126, 182, 255))
    ad = ImageDraw.Draw(apple)
    cx = cy = 90
    outer, inner = 180 * 0.36, 180 * 0.36 * 0.45
    ad.polygon(star_points(cx, cy, outer * 1.08, inner * 1.08), fill=(255, 255, 255, 255))
    ad.polygon(star_points(cx, cy, outer, inner), fill=(255, 210, 63, 255))
    apple.convert("RGB").save(f"{OUT}/apple-touch-icon-180.png")
    print("icons written to", OUT)


if __name__ == "__main__":
    main()
