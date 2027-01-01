# SPDX-License-Identifier: CC0-1.0
"""Draws the plinth keycaps: a raised, soft-cornered top on a lower skirt, for Kailh Choc v2.

Needs Python 3 with numpy and scipy. FreeCAD 1.0's own Python has both. On
Windows, from this folder in PowerShell:

    & "C:\\Program Files\\FreeCAD 1.0\\bin\\python.exe" make_plinth.py

Options:
    --cap NAME             make one cap, for example Plinth_1.00u_flat
    --setting NAME=VALUE   change a setting for this run (repeat for more)
    --tests                also make the stem and tilt tests
    --step                 also save STEP models, for the board's 3D view (needs FreeCAD's Python)
    --out FOLDER           where to save (default: this folder)

Each cap is a stack of rings joined into one closed surface. Wider caps are the
1u cap pulled apart in the middle. Heights are in mm above the board with the
key up. The STL files are moved down to sit at zero, the STEP files are not. The
STEP files draw smooth surfaces through the same rings.
"""
import argparse
import math
import os
import re
import sys

import numpy as np
from scipy.spatial import Delaunay

SETTINGS = {
    # Fit
    "stem_diameter": 5.30,      # the ring around the switch's stem is 5.50 inside
    "slot_width": 1.45,         # the switch's cross is 1.30 thick. A loose cap is easier to fix than a tight one
    "slot_length": 4.15,        # and 4.00 long
    "stab_slot_width": 1.35,    # the 2u cap's two outer posts
    # Shape
    "tilt": 13.0,               # tilted 1u cap, degrees
    "thumb_tilt": 5.0,          # tilted thumb caps, degrees
    "plinth_height": 1.62,      # ledge to the edge of the top, before the dish
    "wall_lean": 10.0,          # plinth walls, degrees from upright
    "saddle_sides": 0.50,       # 1u: how far the left and right edges rise
    "saddle_ends": 0.15,        # 1u: how far the front and back edges drop
    "bowl_depth": 0.40,         # thumb: how far every edge rises
    "homing_height": 0.45,      # how far the homing marks stand up
    "thumb_sizes": [1.25, 1.5, 1.75, 2.0],
}

LIMITS = {
    "stem_diameter": (5.0, 5.45),
    "slot_width": (1.0, 1.8),
    "slot_length": (3.8, 4.4),
    "stab_slot_width": (0.8, 1.8),
    "tilt": (0.0, 18.0),
    "thumb_tilt": (0.0, 12.0),
    "plinth_height": (1.1, 4.0),
    "wall_lean": (0.0, 15.0),
    "saddle_sides": (0.0, 1.0),
    "saddle_ends": (0.0, 0.5),
    "bowl_depth": (0.0, 1.0),
    "homing_height": (0.2, 0.8),
}

UNIT = 19.05                    # key spacing
# Heights. The inside follows Kailh's drawing of the switch (CPG135301D03), pressed 3.45 mm.
STEM_BOTTOM, SKIRT_BOTTOM, SLOT_TOP = 4.97, 6.47, 9.07
LEDGE = 9.75
CEILING_BELOW_TOP = 1.65        # roof thickness at the centre of a level cap
CEILING_MAX = 10.17             # taller plinths get a thicker roof instead of a higher ceiling
STAB_OFFSET = 12.0              # centre of the 2u cap to each outer post
STAB_POST_UP, STAB_SKIRT_UP = 0.20, 0.25    # 2u: extra room above the stabilizer
# Half-widths
SKIRT, FOOT, SKIRT_TAPER = 9.15, 7.5, 0.05
# Roundings and lead-ins
LEDGE_EDGE, FOOT_FILLET, TOP_EDGE = 0.55, 0.45, 0.50
STEM_ROOT, STEM_TIP, SLOT_ENTRY = 0.55, 0.10, 0.10
MIN_LIP = 0.15                  # the stem's bottom edge, between those two, at the slot's corners
MIN_ROOF = 1.0
COLOUR = (0.445, 0.455, 0.435)     # only for the STEP files: natural gray MJF nylon. KiCad's 3D view shows it lighter than this
# Homing marks. The star and tilde are the ones in the board's STAR*SHIP~ wordmark, enlarged.
MARKS = ("bar", "star", "tilde")
MARK_Y = -4.2                   # towards you from the centre
MARK_SCALE = 1.55               # wordmark mm to keycap mm
MARK_EDGE = ((0.0, 0.0), (0.06, 0.55), (0.12, 0.85), (0.22, 1.0))   # (mm in from the outline, share of the height)


class CapError(ValueError):
    """A setting is out of range, or a cap came out wrong."""


def _around(points, focus=()):
    """Angles round the cap, closer together at the corners and at `focus` (centre, width, weight)."""
    fine = np.linspace(0, 360, 20001)
    density = np.ones_like(fine)
    for corner in (45, 135, 225, 315):
        density += 3 * np.exp(-(((fine - corner) / 5) ** 2))
    for centre, width, weight in focus:
        away = np.abs((fine - centre + 180) % 360 - 180)
        density += weight * np.exp(-((away / width) ** 4))
    total = np.r_[0, np.cumsum((density[1:] + density[:-1]) / 2)]
    return np.radians(np.interp(np.linspace(0, total[-1], points, endpoint=False), total, fine))


class _Outline:
    """The points that go round every ring of a cap. Wide caps have a straight run in the middle of the front and back."""

    def __init__(self, half, focus):
        angles = _around(240 if focus else 176, focus)
        shift = np.zeros(len(angles))
        self.corners = [0, 44, 88, 132]                 # where the STEP surfaces are split
        if half:                                        # split the ring at the middle and add straight runs
            run = np.linspace(half, -half, 2 * int(12 * half / 4.76) + 2)
            up, down = np.full(len(run), np.pi / 2), np.full(len(run), 1.5 * np.pi)
            angles = np.r_[angles[:44], up, angles[45:132], down, angles[133:]]
            shift = np.r_[np.full(44, half), run, np.full(87, -half), -run, np.full(43, half)]
            self.corners = [0, 44, 43 + len(run), 131 + len(run), 130 + 2 * len(run)]
        self.cos, self.sin = np.cos(angles), np.sin(angles)
        self.cos[np.abs(self.cos) < 1e-12] = 0
        self.sin[np.abs(self.sin) < 1e-12] = 0
        self.move = np.c_[shift, 0 * shift]             # from a 1u cap's outline to this one's

    def __len__(self):
        return len(self.cos)

    def squircle(self, h, power):
        """Between a circle (power 2) and a square. `h` is half its width."""
        cos, sin = self.cos, self.sin
        return np.c_[cos, sin] * ((np.abs(cos / h) ** power + np.abs(sin / h) ** power) ** (-1 / power))[:, None]

    def rounded_square(self, h, r):
        lo, hi = np.zeros(len(self)), np.full(len(self), 2 * h)
        for _ in range(50):
            mid = (lo + hi) / 2
            qx, qy = np.abs(mid * self.cos) - (h - r), np.abs(mid * self.sin) - (h - r)
            d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
            lo, hi = np.where(d < 0, mid, lo), np.where(d < 0, hi, mid)
        return np.c_[lo * self.cos, lo * self.sin]


def _join(a, b):
    """Triangles between two rings with the same number of points."""
    i = np.arange(len(a))
    j = (i + 1) % len(a)
    return [np.stack([a[i], a[j], b[j]], 1), np.stack([a[i], b[j], b[i]], 1)]


def _cross(width, length, grow, z):
    a, b = width / 2 + grow, length / 2 + grow
    p = [(b, -a), (b, a), (a, a), (a, b), (-a, b), (-a, a),
         (-b, a), (-b, -a), (-a, -a), (-a, -b), (a, -b), (a, -a)]
    return np.array([(u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t, z)
                     for u, v in zip(p, p[1:] + p[:1]) for t in (0, 0.5)])


def mark_outline(mark, inset=0.0):
    """The outline of a homing mark, centred on 0, drawn `inset` mm inside its edge."""
    if mark == "bar":
        r, turn = 0.55 - inset, np.linspace(-np.pi / 2, np.pi / 2, 24)
        end = np.c_[2.0 + r * np.cos(turn), r * np.sin(turn)]
        corners = np.r_[end, -end]
    elif mark == "star":                                # six square-ended arms
        w, length = 0.2388 * MARK_SCALE - inset, 1.1239 * MARK_SCALE - inset
        corners = []
        for a in np.radians(np.arange(30, 390, 60)):
            along, across = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
            notch = a + np.pi / 6
            corners += [along * length - across * w, along * length + across * w,
                        2 * w * np.array([np.cos(notch), np.sin(notch)])]
        corners = np.array(corners)
    else:                                               # two half-rings, cut flat at the ends
        r, w = 0.6925 * MARK_SCALE, 0.3065 * MARK_SCALE - inset
        middle = r * np.array([np.cos(np.pi / 6), np.sin(np.pi / 6)])
        cut = lambda radius: math.asin(inset / radius)
        arc = lambda radius, a, b: radius * np.c_[np.cos(np.linspace(a, b, 40)), np.sin(np.linspace(a, b, 40))]
        upper = arc(r + w, np.pi - cut(r + w), np.pi / 6) - middle
        lower = arc(r - w, np.pi / 6, np.pi - cut(r - w)) - middle
        # over the left arch, under the right one, and back: the right half is the left half turned round
        corners = np.r_[upper, -lower, -upper, lower]
    return corners


def _spaced(corners, gap):
    """Points at most `gap` apart along a closed outline, keeping its corners."""
    out = []
    for a, b in zip(corners, np.roll(corners, -1, 0)):
        n = int(np.ceil(np.hypot(*(b - a)) / gap))
        out += [a + (b - a) * i / n for i in range(n)]
    return np.array(out)


def _inside(points, outline):
    x, y = points[:, 0][:, None], points[:, 1][:, None]
    a, b = outline, np.roll(outline, -1, 0)
    crosses = (a[:, 1] > y) != (b[:, 1] > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        at = a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])
    return (crosses & (x < at)).sum(1) % 2 == 1


def _marked_top(rim, top, mark, height):
    """The finger surface inside `rim` with a raised homing mark on it."""
    lines = [_spaced(mark_outline(mark, inset), 0.05) + (0, MARK_Y) for inset, _ in MARK_EDGE]
    plain = np.concatenate([rim[:, :2] * t for t in np.linspace(1, 0, 13)[1:-1]] + [np.zeros((1, 2))])
    apart = np.min(np.hypot(*(plain[:, None] - lines[0][None]).transpose(2, 0, 1)), 1)
    plain = plain[(apart > 0.2) & ~_inside(plain, lines[0])]
    flat = np.concatenate([rim[:, :2], plain] + lines)
    lift = np.r_[np.zeros(len(rim) + len(plain)), np.repeat([h for _, h in MARK_EDGE], [len(l) for l in lines])]
    points = np.c_[flat, top(flat) + height * lift]
    points[:len(rim)] = rim
    tri = Delaunay(flat).simplices
    rim_only = (tri < len(rim)).all(1)                  # slivers outside the rim, where it isn't quite convex
    tri = tri[~rim_only | _inside(flat[tri].mean(1), rim[:, :2])]
    sheet = points[tri]
    down = np.cross(sheet[:, 1] - sheet[:, 0], sheet[:, 2] - sheet[:, 0])[:, 2] < 0
    sheet[down] = sheet[down][:, ::-1]
    return sheet


def _mark_rings(mark, top, height):
    """The homing mark's outlines on the finger surface, from its foot up, and the places where they turn a corner."""
    first = mark_outline(mark)
    keep = np.hypot(*(np.roll(first, -1, 0) - first).T) > 1e-9
    step = np.roll(first[keep], -1, 0) - first[keep]
    size, before = np.hypot(*step.T), np.roll(step, 1, 0)
    turn = np.degrees(np.arccos(np.clip((step * before).sum(1) / size / np.roll(size, 1), -1, 1)))
    ratio = size / np.roll(size, 1)
    sharp = (turn > 20) | (ratio > 3) | (ratio < 1 / 3)
    line = sharp & np.roll(sharp, -1)                   # an edge between two corners, drawn with a few more points
    breaks, count = [], 0
    for corner, straight in zip(sharp, line):
        if corner:
            breaks.append(count)
        count += 4 if straight else 1
    rings = []
    for inset, share in MARK_EDGE:
        p = mark_outline(mark, inset)[keep] + (0, MARK_Y)
        q = np.concatenate([a + (b - a) * np.arange(4)[:, None] / 4 if straight else a[None]
                            for a, b, straight in zip(p, np.roll(p, -1, 0), line)])
        rings.append(np.c_[q, top(q) + height * share])
    return rings, breaks


def _post(x, bottom, slot_width, s, ceiling):
    """One stem with its cross slot. Returns its triangles, its rings from the ceiling down, and the slot's from the mouth up."""
    n, r = 96, s["stem_diameter"] / 2
    turn = np.linspace(0, 2 * np.pi, n, endpoint=False)
    unit = np.c_[np.cos(turn), np.sin(turn)]
    ring = lambda radius: unit * radius + (x, 0)
    level = lambda p, z: np.c_[p, np.broadcast_to(z, n)]
    rings = [level(ring(r + STEM_ROOT), ceiling(ring(r + STEM_ROOT))),
             level(ring(r), ceiling(ring(r)) - STEM_ROOT),
             level(ring(r), bottom + STEM_TIP),
             level(ring(r - STEM_TIP), bottom)]
    faces = [f[:, ::-1] for a, b in zip(rings, rings[1:]) for f in _join(a, b)]

    # the round end of the stem, stitched to the mouth of the slot
    at = np.array([x, 0, 0])
    end = rings[-1] - at
    mouth = _cross(slot_width, s["slot_length"], SLOT_ENTRY, bottom)
    throat = _cross(slot_width, s["slot_length"], 0, bottom + SLOT_ENTRY)
    top = _cross(slot_width, s["slot_length"], 0, SLOT_TOP)
    m = len(mouth)
    angle = lambda p: np.unwrap(np.arctan2(p[:, 1], p[:, 0]))
    ea, ma = angle(end), angle(mouth)
    first = int(np.argmin(np.abs(np.angle(np.exp(1j * (ma - ea[0]))))))
    mouth, throat, top = (np.roll(p, -first, 0) for p in (mouth, throat, top))
    ma = angle(mouth)
    ma -= 2 * np.pi * round((ma[0] - ea[0]) / (2 * np.pi))
    ea, ma = np.r_[ea, ea[0] + 2 * np.pi], np.r_[ma, ma[0] + 2 * np.pi]
    i = j = 0
    inside = []
    while i < n or j < m:
        p, q = end[i % n], mouth[j % m]
        if j >= m or (i < n and ea[i + 1] <= ma[j + 1]):
            i += 1
            inside.append(np.array([[p, q, end[i % n]]]))
        else:
            j += 1
            inside.append(np.array([[p, q, mouth[j % m]]]))
    for a, b in ((mouth, throat), (throat, top)):
        inside += [f[:, ::-1] for f in _join(a, b)]
    centre = np.repeat(np.array([[0, 0, SLOT_TOP]]), m, 0)
    inside.append(np.stack([top, centre, np.roll(top, -1, 0)], 1))
    return faces + [f + at for f in inside], rings, [mouth + at, throat + at, top + at]


def _ceiling_sheet(edge, roots):
    """Triangles across the ceiling inside `edge`, with a hole for each stem. `roots` are the rings where the stems start."""
    points = np.concatenate([edge] + roots)
    owner = np.r_[np.zeros(len(edge), int), np.repeat(np.arange(1, len(roots) + 1), 96)]
    tri = Delaunay(points[:, :2]).simplices
    o = owner[tri]
    sheet = points[tri[~((o[:, 0] > 0) & (o[:, 0] == o[:, 1]) & (o[:, 1] == o[:, 2]))]]
    up = np.cross(sheet[:, 1] - sheet[:, 0], sheet[:, 2] - sheet[:, 0])[:, 2] > 0
    sheet[up] = sheet[up][:, ::-1]
    return sheet


def build_cap(s, units=1.0, thumb=False, tilt=0.0, front_dimples=0, side_dimple=False, back_dots=0, mark=None, solid=False):
    """Returns one cap as an array of triangles, or as a FreeCAD solid, at its height above the board."""
    stabilized = units >= 2.0
    half = (units - 1) * UNIT / 2                       # how far each end moves outwards
    slope, lean = math.tan(math.radians(tilt)), math.tan(math.radians(s["wall_lean"]))

    focus = []
    if front_dimples:
        focus.append((270, 24, 5))
    if side_dimple:
        focus.append((0, 9, 5))
    if back_dots:
        focus.append((90, 26, 2.2))
    outline = _Outline(half, focus)
    cos, sin, move, squircle, rounded_square = outline.cos, outline.sin, outline.move, outline.squircle, outline.rounded_square

    # the finger surface
    foot_z = LEDGE + FOOT_FILLET
    centre_z = LEDGE + s["plinth_height"] + 0.45
    width = FOOT - lean * (centre_z + 0.40 - TOP_EDGE - foot_z)     # half-width of a level top
    reach = width - TOP_EDGE

    def top(p):
        across = np.clip(np.abs(p[:, 0]) - half, 0, None) / reach
        along = p[:, 1] / reach
        if thumb:
            dish = s["bowl_depth"] * (across ** 2 + along ** 2)
        else:
            dish = s["saddle_sides"] * across ** 2 - s["saddle_ends"] * along ** 2
        return centre_z + dish + slope * (p[:, 1] + width)

    rings = []

    def add(p, z):
        rings.append(np.c_[p + move, np.broadcast_to(z, len(p))])

    # outside, from the bottom of the skirt to the middle of the top
    bottom = SKIRT_BOTTOM + (STAB_SKIRT_UP if stabilized else 0)
    widest = SKIRT - SKIRT_TAPER * (bottom - SKIRT_BOTTOM)
    edge_z = LEDGE - 0.12 - LEDGE_EDGE
    edge = SKIRT - SKIRT_TAPER * (edge_z - SKIRT_BOTTOM)
    bands = [0]                                         # rings where one smooth surface ends and the next starts
    add(squircle(widest - 0.25, 9), bottom)
    add(squircle(widest, 9), bottom + 0.25)
    bands.append(len(rings) - 1)
    for z in np.linspace(bottom + 0.25, edge_z, 17 if front_dimples or side_dimple else 2)[1:]:
        t = (z - bottom - 0.25) / (edge_z - bottom - 0.25)
        q = squircle(widest + (edge - widest) * t, 9)
        dimple = lambda u: 0.3 * np.sqrt(np.clip(1 - (np.hypot(u, z - 7.85) / 0.8) ** 2, 0, 1))
        push = np.zeros_like(q)
        for i in range(front_dimples):
            push[:, 1] += np.where(sin < -0.5, dimple(q[:, 0] - (i - (front_dimples - 1) / 2) * 2.5), 0)
        if side_dimple:
            push[:, 0] -= np.where(cos > 0.5, dimple(q[:, 1]), 0)
        add(q + push, z)
    bands.append(len(rings) - 1)
    for a in np.linspace(0, np.pi / 2, 8)[1:]:
        add(squircle(edge - LEDGE_EDGE * (1 - math.cos(a)), 9), edge_z + LEDGE_EDGE * math.sin(a))
    bands.append(len(rings) - 1)
    inner, outer = FOOT + FOOT_FILLET, edge - LEDGE_EDGE
    for t in np.linspace(0, 1, 5)[1:]:
        add(squircle(outer + (inner - outer) * t, 9 - 3.2 * t), LEDGE - 0.12 + 0.12 * t)
    bands.append(len(rings) - 1)
    for a in np.linspace(0, np.pi / 2, 7)[1:]:
        add(squircle(inner - FOOT_FILLET * math.sin(a), 5.8), LEDGE + FOOT_FILLET * (1 - math.cos(a)))
    bands.append(len(rings) - 1)

    foot = squircle(FOOT, 5.8)
    size = np.full(len(outline), width)
    for _ in range(30):                                 # the wall's height and its lean depend on each other
        rim = foot * ((size - TOP_EDGE) / FOOT)[:, None]
        rim_z = top(rim + move)
        size = FOOT - lean * (rim_z - TOP_EDGE - foot_z)
    wall_top = foot * (size / FOOT)[:, None]
    for t in np.linspace(0, 1, 19 if back_dots else 5)[1:]:
        q, z = foot + (wall_top - foot) * t, foot_z + (rim_z - TOP_EDGE - foot_z) * t
        for i in range(back_dots):
            r = np.hypot(q[:, 0] - (i - (back_dots - 1) / 2) * 3.0, z - 12.0)
            q = q + np.c_[0 * r, np.where(sin > 0.5, 0.45 * np.sqrt(np.clip(1 - r ** 2, 0, 1)), 0)]
        add(q, z)
    bands.append(len(rings) - 1)
    for a in np.linspace(0, np.pi / 2, 9)[1:]:
        add(wall_top + (rim - wall_top) * (1 - math.cos(a)), rim_z - TOP_EDGE + TOP_EDGE * math.sin(a))
    bands.append(len(rings) - 1)
    if not mark:
        for t in np.linspace(1, 0, 13)[1:]:
            add(rim * t, top(rim * t + move))
    faces = [f for a, b in zip(rings, rings[1:]) for f in _join(a, b)]
    if mark:
        faces.append(_marked_top(rings[-1], top, mark, s["homing_height"]))

    # inside, from the skirt up over the switch to the edge of the ceiling
    ceiling_z = min(centre_z - CEILING_BELOW_TOP, CEILING_MAX)
    ceiling_half = 5.85 - 0.18 * max(0, ceiling_z - 9.67)
    ceiling = lambda p: ceiling_z + slope * (p[:, 1] + ceiling_half)
    skin = rings
    rings = [skin[0]]
    for q, z in ((rounded_square(8.0, 1.1), bottom), (rounded_square(7.8, 0.9), bottom + 0.2),
                 (rounded_square(7.8, 0.9), 7.70), (rounded_square(6.95, 0.8), 8.25),
                 (rounded_square(6.45, 0.6), 8.95), (squircle(6.1, 2.3), 8.95)):
        add(q, z)
    q = squircle(ceiling_half, 2.6)
    add(q, ceiling(q + move))
    faces += [f for a, b in zip(rings, rings[1:]) for f in _join(b, a)]

    # stems
    posts = [(0.0, STEM_BOTTOM, s["slot_width"])]
    if stabilized:
        posts += [(x, STEM_BOTTOM + STAB_POST_UP, s["stab_slot_width"]) for x in (-STAB_OFFSET, STAB_OFFSET)]
    roots, stems = [], []
    for x, z, slot in posts:
        f, stem, slots = _post(x, z, slot, s, ceiling)
        faces += f
        roots.append(stem[0])
        stems.append((stem, slots))

    faces.append(_ceiling_sheet(rings[-1], roots))

    faces = np.concatenate(faces)
    area = np.linalg.norm(np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0]), axis=1)
    faces = faces[area > 1e-9]

    roof = np.min(top(q + move) - ceiling(q + move))
    if min(roof, CEILING_BELOW_TOP) < MIN_ROOF:
        raise CapError(f"the top is only {roof:.2f} mm thick, it needs {MIN_ROOF} mm")
    check_closed(faces)
    if solid:
        outside = [skin[a:b + 1] for a, b in zip(bands, bands[1:])]
        return _solid(outside, rings, stems, outline.corners, top, half, mark, s["homing_height"])
    return faces


def _solid(outside, inside, stems, corners, top, half, mark, height):
    """The same cap as a FreeCAD solid, with a smooth surface through each band of rings."""
    try:
        import FreeCAD
        import Part
    except ImportError:
        raise CapError("--step needs the Python inside FreeCAD") from None
    from scipy.interpolate import make_interp_spline

    vec = lambda p: FreeCAD.Vector(*map(float, p))
    faces = []

    def surface(grid):
        """The surface through a grid of points, at most cubic each way."""
        poles, setup = np.array(grid), []
        for axis in (0, 1):
            n = poles.shape[axis]
            k = min(3, n - 1)
            fit = make_interp_spline(np.linspace(0, 1, n), np.moveaxis(poles, axis, 0), k)
            poles = np.moveaxis(fit.c, 0, axis)
            knots, counts = np.unique(fit.t, return_counts=True)
            setup.append((k, knots.tolist(), counts.tolist()))
        (ku, u, mu), (kv, v, mv) = setup
        face = Part.BSplineSurface()
        face.buildFromPolesMultsKnots([[vec(p) for p in row] for row in poles], mu, mv, u, v, False, False, ku, kv)
        return face

    def stretches(n, breaks):
        """The points of a ring from each break to the next. Long ones have more than a smooth curve needs."""
        for a, b in zip(breaks, breaks[1:] + [breaks[0] + n]):
            yield np.arange(a, b + 1, 2 if b - a >= 24 and (b - a) % 2 == 0 else 1) % n

    def strip(band, breaks):
        """One face for each stretch between breaks. Straight stretches only need their ends."""
        for pick in stretches(len(band[0]), breaks):
            grid = np.array([ring[pick] for ring in band])
            away = np.linalg.norm(np.cross(grid - grid[:, :1], (grid[:, -1:] - grid[:, :1])), axis=2)
            faces.append(surface(grid if away.max() > 1e-7 else grid[:, [0, -1]]).toShape())

    def edge(ring, breaks):
        """The wire along a ring, matching the edge that strip() gives it."""
        edges = []
        for pick in stretches(len(ring), breaks):
            p = ring[pick]
            if np.linalg.norm(np.cross(p - p[0], p[-1] - p[0]), axis=1).max() < 1e-7:
                edges.append(Part.makeLine(vec(p[0]), vec(p[-1])))
                continue
            fit = make_interp_spline(np.linspace(0, 1, len(p)), p, 3)
            knots, counts = np.unique(fit.t, return_counts=True)
            curve = Part.BSplineCurve()
            curve.buildFromPolesMultsKnots([vec(q) for q in fit.c], counts.tolist(), knots.tolist(), False, 3)
            edges.append(curve.toShape())
        return Part.Wire(edges)

    def trim(face, holes=()):
        if holes:
            face.cutHoles(list(holes))
            face.validate()                             # sorts out which way round the holes go
        faces.append(face)

    def sheet(lift, wires):
        """The finger surface, raised by `lift`, inside the first wire and outside the others."""
        x = np.array([-half - 9, -half, half, half + 9] if half else [-9.0, 9.0])
        y = np.array([-9.0, 9.0])
        # the dish is a parabola each way, so a few quadratic poles draw it exactly
        sites = [np.r_[k[0], (k[1:] + k[:-1]) / 2, k[-1]] for k in (x, y)]
        poles = np.array([[(a, b, top(np.array([[a, b]]))[0] + lift) for b in sites[1]] for a in sites[0]])
        for axis, k in enumerate((x, y)):
            fit = make_interp_spline(sites[axis], np.moveaxis(poles, axis, 0), 2, t=np.r_[k[0], k[0], k, k[-1], k[-1]])
            poles = np.moveaxis(fit.c, 0, axis)
        shape = Part.BSplineSurface()
        shape.buildFromPolesMultsKnots([[vec(p) for p in row] for row in poles], [3] + [1] * (len(x) - 2) + [3], [3, 3],
                                       x.tolist(), y.tolist(), False, False, 2, 2)
        trim(Part.Face(shape, wires[0]), wires[1:])

    for band in outside:
        strip(band, corners)
    rim = edge(outside[-1][-1], corners)
    if mark:
        lines, breaks = _mark_rings(mark, top, height)
        for a, b in zip(lines, lines[1:]):
            strip([a, b], breaks)
        sheet(0, [rim, edge(lines[0], breaks)])
        sheet(height, [edge(lines[-1], breaks)])
    else:
        sheet(0, [rim])

    for a, b in zip(inside, inside[1:]):
        strip([a, b], corners)
    quarters, holes = [0, 24, 48, 72], []
    for stem, (mouth, throat, roof) in stems:
        for a, b in zip(stem, stem[1:]):
            strip([a, b], quarters)
        turn = lambda p: np.cross(p - np.roll(p, 1, 0), np.roll(p, -1, 0) - p)[:, 2]
        breaks = np.flatnonzero(np.abs(turn(mouth)) > 1e-9).tolist()
        for a, b in ((mouth, throat), (throat, roof)):
            strip([a, b], breaks)
        trim(Part.Face(edge(stem[-1], quarters)), [edge(mouth, breaks)])
        trim(Part.Face(edge(roof, breaks)))
        holes.append(edge(stem[0], quarters))
    trim(Part.Face(edge(inside[-1], corners)), holes)

    shell = Part.makeShell(faces)
    shell.sewShape(1e-3)
    if shell.ShapeType != "Shell" or not shell.isClosed():
        raise CapError("the STEP surface isn't closed")
    shell.fix(1e-4, 1e-4, 1e-3)
    body = Part.makeSolid(shell)
    if body.Volume < 0:
        body.reverse()
    if not body.isValid():
        raise CapError("the STEP solid came out broken")
    return body


def check_closed(faces):
    """Every edge must be shared by exactly two triangles that face the same way."""
    points, index = np.unique(faces.reshape(-1, 3).round(5), axis=0, return_inverse=True)
    index = index.reshape(-1, 3)
    index = index[(index[:, 0] != index[:, 1]) & (index[:, 1] != index[:, 2]) & (index[:, 2] != index[:, 0])]
    edges = np.concatenate([index[:, [0, 1]], index[:, [1, 2]], index[:, [2, 0]]])
    key = np.sort(edges[:, 0].astype(np.int64) * len(points) + edges[:, 1])
    back = np.sort(edges[:, 1].astype(np.int64) * len(points) + edges[:, 0])
    if len(np.unique(key)) != len(key) or not np.array_equal(key, back):
        raise CapError("the surface isn't closed, so it can't be printed")


def save_stl(faces, path):
    normal = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-12)[:, None]
    data = np.zeros(len(faces), dtype=[("normal", "<f4", 3), ("points", "<f4", (3, 3)), ("extra", "<u2")])
    data["normal"], data["points"] = normal, faces
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b"CC0-1.0 Starship plinth keycap".ljust(80) + np.uint32(len(faces)).tobytes() + data.tobytes())
    print("saved", path, flush=True)


def save_step(solid, name, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    solid.exportStep(path)
    with open(path, encoding="utf-8") as f:
        text = f.read()
    text = re.sub(r"FILE_DESCRIPTION\(\('[^']*'\)", "FILE_DESCRIPTION(('SPDX-License-Identifier: CC0-1.0. Starship plinth keycap.')", text, count=1)
    text = re.sub(r"'Open CASCADE STEP translator [^']*'", f"'{name}'", text)
    text = re.sub(r"FILE_NAME\('[^']*'", f"FILE_NAME('{name}'", text, count=1)
    body, = re.findall(r"(#\d+) = MANIFOLD_SOLID_BREP", text)
    context, = re.findall(r"ADVANCED_BREP_SHAPE_REPRESENTATION\('',\([^)]*\),\s*(#\d+)\)", text)
    n = max(map(int, re.findall(r"\n#(\d+) = ", text)))
    style = ("COLOUR_RGB('',%.3f,%.3f,%.3f)" % COLOUR, f"FILL_AREA_STYLE_COLOUR('',#{n + 1})", f"FILL_AREA_STYLE('',(#{n + 2}))",
             f"SURFACE_STYLE_FILL_AREA(#{n + 3})", f"SURFACE_SIDE_STYLE('',(#{n + 4}))", f"SURFACE_STYLE_USAGE(.BOTH.,#{n + 5})",
             f"PRESENTATION_STYLE_ASSIGNMENT((#{n + 6}))", f"STYLED_ITEM('color',(#{n + 7}),{body})",
             f"MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',(#{n + 8}),{context})")
    data, end = text.rsplit("ENDSEC;", 1)
    text = data + "".join(f"#{n + i} = {line};\n" for i, line in enumerate(style, 1)) + "ENDSEC;" + end
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("saved", path, flush=True)


def cap_list(s):
    caps = {"Plinth_1.00u_flat": {}, "Plinth_1.00u_tilted": {"tilt": s["tilt"]}}
    for mark in MARKS:
        caps[f"Plinth_Homing_1.00u_{mark}"] = {"mark": mark}
    for units in s["thumb_sizes"]:
        caps[f"Plinth_Thumb_{units:.2f}u_flat"] = {"units": units, "thumb": True}
        caps[f"Plinth_Thumb_{units:.2f}u_tilted"] = {"units": units, "thumb": True, "tilt": s["thumb_tilt"]}
    return caps


def stem_test(s):
    """Six level caps. Front dimples: stem 5.20, 5.30, 5.40. Side dimple: 1.48 slot instead of 1.42."""
    parts = []
    for i, stem in enumerate((5.20, 5.30, 5.40)):
        for j, slot in enumerate((1.42, 1.48)):
            cap = build_cap({**s, "stem_diameter": stem, "slot_width": slot}, front_dimples=i + 1, side_dimple=bool(j))
            parts.append(cap + (10 + 22 * i, 10 + 22 * j, -STEM_BOTTOM))
    return np.concatenate(parts)


def tilt_test(s):
    """Two caps each at 11, 13 and 15 degrees (one, two, three dots) and a level one."""
    half_turn = np.array([-1, -1, 1])
    parts = [build_cap(s) + (76, 32, -STEM_BOTTOM)]
    for i, tilt in enumerate((11, 13, 15)):
        cap = build_cap(s, tilt=tilt, back_dots=i + 1)
        parts += [cap + (10 + 22 * i, 32, -STEM_BOTTOM), cap * half_turn + (10 + 22 * i, 10, -STEM_BOTTOM)]
    return np.concatenate(parts)


def read_settings(changes):
    s = dict(SETTINGS)
    for change in changes:
        name, sep, value = change.partition("=")
        if not sep or name not in s:
            raise CapError(f"unknown setting '{change}'. The settings are: " + ", ".join(s))
        try:
            s[name] = [float(v) for v in value.split(",")] if name == "thumb_sizes" else float(value)
        except ValueError:
            raise CapError(f"{name} needs a number, not '{value}'") from None
    for name, (lo, hi) in LIMITS.items():
        if not lo <= s[name] <= hi:
            raise CapError(f"{name} is {s[name]}, it must be between {lo} and {hi}")
    for name in ("slot_width", "stab_slot_width"):
        corner = math.hypot(s[name] / 2 + SLOT_ENTRY, s["slot_length"] / 2 + SLOT_ENTRY)
        if corner > s["stem_diameter"] / 2 - STEM_TIP - MIN_LIP:
            raise CapError(f"the stem would be too thin at the slot's corners. Make {name} or slot_length smaller, or stem_diameter larger")
    for units in s["thumb_sizes"]:
        if not 1.0 <= units <= 2.0:
            raise CapError(f"thumb size {units} must be between 1 and 2")
    return s


def main(argv):
    here = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(description="Draws the Starship plinth keycaps (CC0).")
    parser.add_argument("--cap", metavar="NAME", help="make one cap")
    parser.add_argument("--setting", metavar="NAME=VALUE", action="append", default=[], help="change a setting")
    parser.add_argument("--tests", action="store_true", help="also make the stem and tilt tests")
    parser.add_argument("--step", action="store_true", help="also save STEP models (needs FreeCAD's Python)")
    parser.add_argument("--out", metavar="FOLDER", default=here, help="where to save (default: this folder)")
    opts = parser.parse_args(argv)
    try:
        s = read_settings(opts.setting)
        caps = cap_list(s)
        if opts.cap:
            if opts.cap not in caps:
                raise CapError(f"no cap called '{opts.cap}'. The caps are: " + ", ".join(caps))
            caps = {opts.cap: caps[opts.cap]}
        # draw everything first, so a bad setting saves nothing
        files = {os.path.join(opts.out, "plinth", name + ".stl"): build_cap(s, **shape) - (0, 0, STEM_BOTTOM)
                 for name, shape in caps.items()}
        if opts.tests:
            files[os.path.join(opts.out, "Stem_fit_test.stl")] = stem_test(s)
            files[os.path.join(opts.out, "Plinth_tilt_test_11_13_15.stl")] = tilt_test(s)
        solids = {name: build_cap(s, solid=True, **shape) for name, shape in caps.items()} if opts.step else {}
        for path, faces in files.items():
            save_stl(faces, path)
        for name, solid in solids.items():
            save_step(solid, name, os.path.join(opts.out, "plinth", name + ".step"))
    except CapError as err:
        print(f"Stopped: {err}", file=sys.stderr)
        return 2
    except OSError as err:
        print(f"File error: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
