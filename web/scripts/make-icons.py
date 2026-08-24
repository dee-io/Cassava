#!/usr/bin/env python3
"""Render the CassavaGuard app icons.

The installed-app icon has to be a PNG, and a PNG is the one asset that cannot
be written by hand, so it is generated here instead of being committed as an
opaque binary with no source. Run this after changing the mark:

    python3 scripts/make-icons.py

Output: public/icon-192.png, public/icon-512.png, public/icon-180.png.
"""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

PUBLIC = Path(__file__).resolve().parent.parent / "public"

BACKGROUND = (15, 61, 46)      # --cg-primary
LEAF = (168, 214, 176)         # a light green that holds up at 48 px
VEIN = (15, 61, 46)

SUPERSAMPLE = 3


def _srgb(value: float) -> int:
    return max(0, min(255, round(value)))


def _leaf_alpha(x: float, y: float) -> tuple[float, float]:
    """Coverage of the leaf body and of its midrib at a point in [-1, 1]^2.

    The blade is the lens where two circles overlap — the shape you get by
    folding a circle onto itself — rotated so it grows from the lower left.
    """
    angle = math.radians(-45)
    rx = x * math.cos(angle) - y * math.sin(angle)
    ry = x * math.sin(angle) + y * math.cos(angle)

    radius, offset = 1.02, 0.62
    inside_a = math.hypot(rx + offset, ry) <= radius
    inside_b = math.hypot(rx - offset, ry) <= radius
    blade = 1.0 if (inside_a and inside_b) else 0.0

    # Midrib: a thin band along the long axis, stopping short of the tip.
    vein = 1.0 if (blade and abs(ry) < 0.04 and rx < 0.72) else 0.0
    return blade, vein


def render(size: int) -> bytes:
    rows = bytearray()
    step = 2.0 / size
    half = step / (SUPERSAMPLE * 2)

    for py in range(size):
        rows.append(0)  # PNG filter type 0 for this scanline
        for px in range(size):
            r = g = b = 0.0
            for sy in range(SUPERSAMPLE):
                for sx in range(SUPERSAMPLE):
                    x = -1.0 + (px + (sx * 2 + 1) / (SUPERSAMPLE * 2)) * step
                    y = -1.0 + (py + (sy * 2 + 1) / (SUPERSAMPLE * 2)) * step
                    blade, vein = _leaf_alpha(x + half, y + half)
                    if vein:
                        colour = VEIN
                    elif blade:
                        colour = LEAF
                    else:
                        colour = BACKGROUND
                    r += colour[0]
                    g += colour[1]
                    b += colour[2]
            samples = SUPERSAMPLE * SUPERSAMPLE
            rows.extend((_srgb(r / samples), _srgb(g / samples), _srgb(b / samples)))

    def chunk(kind: bytes, payload: bytes) -> bytes:
        return (
            struct.pack(">I", len(payload))
            + kind
            + payload
            + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)
        )

    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)  # 8-bit RGB
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(bytes(rows), 9))
        + chunk(b"IEND", b"")
    )


def main() -> None:
    PUBLIC.mkdir(parents=True, exist_ok=True)
    for size in (192, 512, 180):
        path = PUBLIC / f"icon-{size}.png"
        path.write_bytes(render(size))
        print(f"wrote {path} ({path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
