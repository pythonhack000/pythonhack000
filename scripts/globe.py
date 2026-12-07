"""Render a spinning ASCII Earth, one frame per rotation step, with Dushanbe marked.

A port of the globe on pythonhack000.github.io (globe.js) to Python, so the
profile card can be built offline by a GitHub Action.
"""

from dataclasses import dataclass
from math import asin, atan2, cos, pi, sin, sqrt
from pathlib import Path

from PIL import Image

RAMP = " .,:;-=+*%#@"
HOME_LAT, HOME_LON = 38.56, 68.77
TILT = -0.4                      # radians; negative leans the north pole towards us
SUN = (-0.55, 0.35, 0.76)        # light from the upper left, slightly in front
DEG = pi / 180


@dataclass(frozen=True)
class Frame:
    rows: tuple[str, ...]
    home: tuple[int, int] | None  # (col, row) of Dushanbe, None when it faces away


def load_land(path: Path) -> tuple[list[float], int, int]:
    """Blue Marble map -> 0 (ocean) .. 1 (bright land), normalised like the site does."""
    img = Image.open(path).convert("RGB")
    w, h = img.size
    raw = [max(0.0, 0.65 * r + 0.45 * g - 0.55 * b) / 255 for r, g, b in img.getdata()]
    ordered = sorted(raw)
    lo, hi = ordered[int(len(ordered) * 0.05)], ordered[int(len(ordered) * 0.985)]
    span = max(0.05, hi - lo)
    return [min(1.0, max(0.0, (v - lo) / span)) for v in raw], w, h


def _sample(land: list[float], w: int, h: int, lon: float, lat: float) -> float:
    u = (lon / (2 * pi) + 0.5) % 1
    v = min(0.999, max(0.0, 0.5 - lat / pi))
    fx, fy = u * w - 0.5, v * h - 0.5
    x0, y0 = int(fx // 1), max(0, int(fy // 1))
    tx, ty = fx - x0, fy - y0
    xa, xb, yb = x0 % w, (x0 + 1) % w, min(h - 1, y0 + 1)
    a, b = land[y0 * w + xa], land[y0 * w + xb]
    c, d = land[yb * w + xa], land[yb * w + xb]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty


def _shade(land, w, h, x: float, y: float, rot: float) -> float:
    rr = x * x + y * y
    if rr > 1:
        return -1.0
    z = sqrt(1 - rr)
    ct, st = cos(TILT), sin(TILT)
    light = max(0.0, x * SUN[0] + y * SUN[1] + z * SUN[2])
    ty, tz = y * ct - z * st, y * st + z * ct
    lon = atan2(x, tz) + rot
    lat = asin(max(-1.0, min(1.0, ty)))
    k = min(1.0, max(0.0, (_sample(land, w, h, lon, lat) - 0.22) / 0.4))
    surface = 0.045 + 0.955 * k * k * (3 - 2 * k)  # ocean reads as faint dots, land as solid glyphs
    v = surface * (0.12 + 0.88 * light) * (0.6 + 0.4 * z ** 0.5)
    return min(1.0, v ** 0.62 * 1.15)


def _home_on_disc(rot: float) -> tuple[float, float] | None:
    lat, a = HOME_LAT * DEG, HOME_LON * DEG - rot
    x, ty, tz = cos(lat) * sin(a), sin(lat), cos(lat) * cos(a)
    ct, st = cos(TILT), sin(TILT)
    y, z = ty * ct + tz * st, -ty * st + tz * ct
    return (x, y) if z > 0.15 else None


def render(map_path: Path, frames: int, rows: int, cols: int) -> list[Frame]:
    """`cols` should be about rows * (cell height / cell width) for a round disc."""
    land, w, h = load_land(map_path)
    out = []
    for i in range(frames):
        # the surface moves west to east (left to right), so the longitude
        # facing us falls; frame 0 faces Dushanbe for static and reduced-motion views
        rot = HOME_LON * DEG - 2 * pi * i / frames
        lines = []
        for r in range(rows):
            y = 1 - (r + 0.5) / rows * 2
            line = []
            for c in range(cols):
                x = (c + 0.5) / cols * 2 - 1
                v = _shade(land, w, h, x, y, rot)
                line.append(" " if v < 0 else RAMP[min(len(RAMP) - 1, int(v * len(RAMP)))])
            lines.append("".join(line).rstrip())
        home = _home_on_disc(rot)
        cell = None
        if home:
            cell = (int((home[0] + 1) / 2 * cols), int((1 - home[1]) / 2 * rows))
        out.append(Frame(tuple(lines), cell))
    return out
