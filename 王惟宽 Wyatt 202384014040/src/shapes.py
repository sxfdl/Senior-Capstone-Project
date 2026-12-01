"""Tile geometry shared by both front ends.

Every tile is drawn as a polygon, including the circle (approximated with 24
points). That way pygame and tkinter both draw tiles through a single code
path and the two versions always look the same. The same trick is used for
stars and for the padlock of a locked level.
"""

from __future__ import annotations

import math

# The shape of each tile kind. Tiles carry both a colour and a shape so the
# board stays readable for colour-blind players.
SHAPES = ("circle", "diamond", "square", "triangle", "hexagon", "star")


def tile_polygon(kind: int, cx: float, cy: float, r: float):
    """Return the outline of one tile as a list of ``(x, y)`` points.

    ``(cx, cy)`` is the centre of the tile and ``r`` its radius in pixels.
    """
    shape = SHAPES[kind % len(SHAPES)]

    if shape == "circle":
        return _regular(cx, cy, r, 24)
    if shape == "diamond":
        return _regular(cx, cy, r, 4, phase=0.0)
    if shape == "square":
        return _square(cx, cy, r)
    if shape == "triangle":
        return _regular(cx, cy, r, 3, phase=-math.pi / 2)
    if shape == "hexagon":
        return _regular(cx, cy, r, 6, phase=-math.pi / 2)
    return star_polygon(cx, cy, r)


def star_polygon(cx: float, cy: float, r: float, inner: float = 0.46):
    """A classic five-point star with alternating outer and inner radii."""
    return _star(cx, cy, r, inner=inner)


def arc_ring(cx, cy, r_outer, r_inner, start_deg=180.0, end_deg=360.0, steps=10):
    """A thick half-ring, used for the shackle of a padlock."""
    pts = []
    start = math.radians(start_deg)
    end = math.radians(end_deg)
    for i in range(steps + 1):
        angle = start + (end - start) * i / steps
        pts.append((cx + r_outer * math.cos(angle), cy + r_outer * math.sin(angle)))
    for i in range(steps, -1, -1):
        angle = start + (end - start) * i / steps
        pts.append((cx + r_inner * math.cos(angle), cy + r_inner * math.sin(angle)))
    return pts


def rounded_rect(x, y, w, h, radius, steps=6):
    """Points of a rounded rectangle, with real quarter-circle corners."""
    r = max(0.0, min(radius, min(w, h) / 2))
    if r <= 0:
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]

    corners = (
        (x + w - r, y + r, -90.0, 0.0),      # top right
        (x + w - r, y + h - r, 0.0, 90.0),   # bottom right
        (x + r, y + h - r, 90.0, 180.0),     # bottom left
        (x + r, y + r, 180.0, 270.0),        # top left
    )
    pts = []
    for cx, cy, a0, a1 in corners:
        for i in range(steps + 1):
            angle = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    return pts


def _regular(cx, cy, r, n, phase=-math.pi / 2):
    """``n`` points evenly spaced on a circle of radius ``r``."""
    step = 2 * math.pi / n
    return [
        (cx + r * math.cos(phase + i * step), cy + r * math.sin(phase + i * step))
        for i in range(n)
    ]


def _square(cx, cy, r):
    s = r * 0.84
    return [(cx - s, cy - s), (cx + s, cy - s), (cx + s, cy + s), (cx - s, cy + s)]


def _star(cx, cy, r, points=5, inner=0.46):
    pts = []
    step = math.pi / points
    for i in range(points * 2):
        radius = r if i % 2 == 0 else r * inner
        angle = -math.pi / 2 + i * step
        pts.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    return pts
