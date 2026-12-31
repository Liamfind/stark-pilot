#!/usr/bin/env python3
"""Generate the Stark Pilot Arc Reactor logo assets.

Produces:
- skill_pilot/web/static/favicon-stark.svg
- assets/StarkPilot.svg
- assets/StarkPilot.icns (uses macOS iconutil when available)
"""
import math
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def mark_elements():
    """Core Arc Reactor SVG geometry in a 64x64 viewBox."""
    coils = []
    for index in range(10):
        angle = index * 36
        coils.append(
            f'<rect x="29.6" y="10.2" width="4.8" height="7.4" rx="1.2" '
            f'fill="#F0C44D" stroke="#7F1D1D" stroke-width="0.9" '
            f'transform="rotate({angle} 32 32)"/>'
        )
    ticks = []
    for index in range(10):
        angle = index * 36 + 18
        ticks.append(
            f'<rect x="31.1" y="13.0" width="1.8" height="4.8" rx="0.6" '
            f'fill="#38BDF8" transform="rotate({angle} 32 32)"/>'
        )
    return (
        '<circle cx="32" cy="32" r="29" fill="#0B0E14" stroke="#991B1B" stroke-width="4"/>'
        '<circle cx="32" cy="32" r="25.2" fill="none" stroke="#D4A017" stroke-width="1.6"/>'
        '<circle cx="32" cy="32" r="19.5" fill="#0F172A" stroke="#38BDF8" stroke-width="2.2"/>'
        + ''.join(coils)
        + ''.join(ticks)
        + '<circle cx="32" cy="32" r="11.5" fill="#0EA5E9" fill-opacity="0.28" stroke="#00D8FF" stroke-width="2.4"/>'
        '<polygon points="32,23.5 39.4,36.4 24.6,36.4" fill="#E0F7FF" stroke="#00D8FF" stroke-width="1.4" stroke-linejoin="round"/>'
        '<circle cx="32" cy="32.2" r="3.4" fill="#FFFFFF"/>'
    )


def favicon_svg():
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">\n'
        f'  {mark_elements()}\n'
        '</svg>\n'
    )


def app_svg():
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">\n'
        '  <defs>\n'
        '    <linearGradient id="armor" x1="0" y1="0" x2="1" y2="1">\n'
        '      <stop offset="0%" stop-color="#1E2534"/>\n'
        '      <stop offset="55%" stop-color="#111622"/>\n'
        '      <stop offset="100%" stop-color="#090C12"/>\n'
        '    </linearGradient>\n'
        '    <linearGradient id="rim" x1="0" y1="0" x2="1" y2="1">\n'
        '      <stop offset="0%" stop-color="#DC2626"/>\n'
        '      <stop offset="50%" stop-color="#991B1B"/>\n'
        '      <stop offset="100%" stop-color="#D4A017"/>\n'
        '    </linearGradient>\n'
        '    <radialGradient id="glow" cx="50%" cy="50%" r="50%">\n'
        '      <stop offset="0%" stop-color="#E0F7FF" stop-opacity="0.95"/>\n'
        '      <stop offset="35%" stop-color="#00D8FF" stop-opacity="0.45"/>\n'
        '      <stop offset="100%" stop-color="#00D8FF" stop-opacity="0"/>\n'
        '    </radialGradient>\n'
        '  </defs>\n'
        '  <rect x="96" y="96" width="832" height="832" rx="188" fill="url(#armor)" stroke="url(#rim)" stroke-width="28"/>\n'
        '  <circle cx="512" cy="512" r="356" fill="url(#glow)"/>\n'
        f'  <g transform="translate(176 176) scale(10.5)">{mark_elements()}</g>\n'
        '</svg>\n'
    )


def _png(size, pixel):
    raw = b''.join(b'\0' + b''.join(bytes(pixel(x, y)) for x in range(size)) for y in range(size))
    chunk = lambda kind, data: struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    return (
        b'\x89PNG\r\n\x1a\n'
        + chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0))
        + chunk(b'IDAT', zlib.compress(raw, 9))
        + chunk(b'IEND', b'')
    )


def _blend(base, over, alpha):
    a = max(0.0, min(1.0, alpha))
    return tuple(base[i] * (1.0 - a) + over[i] * a for i in range(3))


def _point_in_triangle(px, py, a, b, c):
    def sign(p1, p2, p3):
        return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
    d1, d2, d3 = sign((px, py), a, b), sign((px, py), b, c), sign((px, py), c, a)
    has_neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
    has_pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
    return not (has_neg and has_pos)


def _sample(u, v):
    # Rounded square icon tile: [96, 928] with radius 188 in 1024 space
    dx = max(284.0 - u, u - 740.0, 0.0)
    dy = max(284.0 - v, v - 740.0, 0.0)
    tile_dist = math.hypot(dx, dy)
    if tile_dist > 188.0:
        return None
    # Armor plate background gradient
    t = (u + v) / 2048.0
    col = (30 - 18 * t, 37 - 22 * t, 52 - 30 * t)
    # Outer metallic red-gold border
    if tile_dist > 164.0:
        gold = max(0.0, min(1.0, (u + v - 650.0) / 800.0))
        col = _blend((185, 28, 28), (212, 160, 23), gold * 0.7)
    elif tile_dist > 158.0:
        col = (212, 160, 23)

    cx, cy = u - 512.0, v - 512.0
    r = math.hypot(cx, cy)
    angle = (math.degrees(math.atan2(cy, cx)) + 360.0) % 360.0

    # Ambient cyan reactor glow
    if r < 340.0:
        glow = max(0.0, 1.0 - r / 340.0)
        col = _blend(col, (0, 216, 255), glow * glow * 0.36)

    # Outer crimson housing ring
    if 268.0 <= r <= 316.0:
        col = (153, 27, 27)
    elif 252.0 <= r < 268.0:
        col = (212, 160, 23)
    elif 195.0 <= r < 252.0:
        col = (15, 23, 42)
        # 10 gold armor coils + 10 cyan energy ticks
        slot = angle % 36.0
        if (slot < 7.5 or slot > 28.5) and 204.0 <= r <= 248.0:
            col = (240, 196, 77)
        elif 14.5 <= slot <= 21.5 and 206.0 <= r <= 240.0:
            col = (56, 189, 248)
    elif 178.0 <= r < 195.0:
        col = (56, 189, 248)
    elif 115.0 <= r < 178.0:
        col = _blend((12, 24, 44), (0, 216, 255), 0.38)
    elif 96.0 <= r < 115.0:
        col = (0, 216, 255)
    elif r < 96.0:
        col = _blend((14, 165, 233), (224, 247, 255), 0.55)

    # Central Mark VI triangular arc core
    if _point_in_triangle(cx, cy, (0.0, -88.0), (78.0, 48.0), (-78.0, 48.0)):
        col = (224, 247, 255)
    if r < 34.0:
        col = (255, 255, 255)
    return col


def render_icon(size):
    def pixel(x, y):
        r_sum = g_sum = b_sum = 0.0
        cover = 0
        for j in (0.25, 0.75):
            for i in (0.25, 0.75):
                hit = _sample((x + i) * 1024.0 / size, (y + j) * 1024.0 / size)
                if hit is not None:
                    r_sum += hit[0]
                    g_sum += hit[1]
                    b_sum += hit[2]
                    cover += 1
        if not cover:
            return (0, 0, 0, 0)
        return (
            max(0, min(255, int(r_sum / cover))),
            max(0, min(255, int(g_sum / cover))),
            max(0, min(255, int(b_sum / cover))),
            cover * 255 // 4,
        )
    return _png(size, pixel)


def main():
    (ROOT / 'skill_pilot/web/static/favicon-stark.svg').write_text(favicon_svg(), encoding='utf-8')
    (ROOT / 'assets/StarkPilot.svg').write_text(app_svg(), encoding='utf-8')
    with tempfile.TemporaryDirectory() as folder:
        icons = Path(folder) / 'StarkPilot.iconset'
        icons.mkdir()
        for size in (16, 32, 128, 256, 512):
            for scale, suffix in ((1, ''), (2, '@2x')):
                pixels = size * scale
                (icons / f'icon_{size}x{size}{suffix}.png').write_bytes(render_icon(pixels))
        subprocess.run(['iconutil', '-c', 'icns', str(icons), '-o', str(ROOT / 'assets/StarkPilot.icns')], check=True)


if __name__ == '__main__':
    main()
