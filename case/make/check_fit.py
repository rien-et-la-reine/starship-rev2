# SPDX-License-Identifier: CC-BY-SA-4.0
"""Folds the box, puts the stowed keyboard and its legs in it, and measures the gaps. It fails if any is under its limit.

FreeCAD's Python: check_fit.py. Needs base/out. The walls are tried square, and 1 degree out and in.

The keyboard is covered in points no more than SPACING apart, and each is measured to the metal's own faces. The nearest spot can
fall between the points, and the most that could hide is taken off, so a gap of 1 reads up to 0.01 low and never high. Curves are
made of flat pieces, though, which can be off by 0.01 on the metal and 0.08 on the base's printed parts.

The keyboard's parts are counted first, because one that's missing from its models would always fit.

The cables aren't checked here, and neither is the cord.
"""
import importlib.util
import json
import math
import os
import sys
from typing import NamedTuple

import fold  # has to come before Part, because it finds FreeCAD
import MeshPart
import Part
from FreeCAD import Placement, Rotation, Vector
from scipy.spatial import cKDTree

import flat
import layout
import numpy as np
from sizes import (CORD_HOLE, GROMMET, HOOK_ANGLE, LID_ROOM, PAD, SCREW_HEAD, SCREW_HOLE, SCREW_LENGTH, SHEET, SPACER,
                   TAB_ROOM)

sys.path.append(os.path.join(layout.BASE, "make", "checks"))
from common import sample

ANGLES = (89, 90, 91)
SPACING = 0.25              # between the points on the keyboard
HIDDEN = SPACING / 3 ** 0.5     # the furthest any spot on it can be from a point
REACH = 10.0                # gaps are only measured up to here
THICKEST = 63               # the closed box
SAME_SIZE = 0.1             # how much the keyboard's size may differ from layout.json's

class Row(NamedTuple):
    name: str
    value: float
    limit: float            # None if it can be anything, and it's only shown
    most: bool = False      # the limit is the most it can be, not the least

    @property
    def passes(self):
        """With a limit of 0, anything passes that doesn't touch."""
        if self.limit is None:
            return True
        if self.most:
            return self.value <= self.limit + 1e-6
        return self.value >= self.limit if self.limit else self.value > 1e-3


def triangles(shape):
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.01, AngularDeflection=0.5)
    return np.array([facet.Points for facet in mesh.Facets], float)


def halved(mesh, longest):
    """The same triangles, cut in half until no side is longer than this."""
    while True:
        sides = np.linalg.norm(mesh - np.roll(mesh, -1, 1), axis=2)
        long = sides.max(1) > longest
        if not long.any():
            return mesh
        rows, k = np.arange(long.sum()), sides[long].argmax(1)
        a, b, c = (mesh[long][rows, (k + n) % 3] for n in range(3))
        middle = (a + b) / 2
        mesh = np.concatenate([mesh[~long], np.stack([a, middle, c], 1), np.stack([middle, b, c], 1)])


def to_triangle(points, a, b, c):
    """The distance from each point to one triangle."""
    def to_side(p, q):
        along = q - p
        share = np.clip((points - p) @ along / max(along @ along, 1e-18), 0, 1)
        return np.linalg.norm(points - p - share[:, None] * along, axis=1)

    found = np.minimum(np.minimum(to_side(a, b), to_side(b, c)), to_side(c, a))
    normal = np.cross(b - a, c - a)
    size = np.linalg.norm(normal)
    if size > 1e-9:
        over = np.ones(len(points), bool)
        for p, q in ((a, b), (b, c), (c, a)):
            over &= (points - p) @ np.cross(normal, q - p) >= 0
        found[over] = np.abs((points[over] - a) @ normal) / size
    return found


def middles(mesh):
    """The middle of each triangle, and how far its corners are from it."""
    middle = mesh.mean(1)
    return middle, np.linalg.norm(mesh - middle[:, None], axis=2).max(1)


def gap(mesh, *metal):
    """The smallest distance from some triangles to any of these other sets: 0 if they meet, REACH if it's more than that."""
    if not len(mesh) or not metal or not all(map(len, metal)):
        raise ValueError("there's nothing to measure between")
    best, low, high = REACH, mesh.min(1), mesh.max(1)
    for piece in metal:
        near = ((low < piece.max((0, 1)) + best) & (high > piece.min((0, 1)) - best)).all(1)
        if near.any():
            some = halved(mesh[near], 2)
            piece = piece[((piece.min(1) < some.max((0, 1)) + best) & (piece.max(1) > some.min((0, 1)) - best)).all(1)]
            best = nearest(some, piece, best) if len(piece) else best
    return float(max(best ** 2 - HIDDEN ** 2, 0) ** 0.5) if best < REACH else REACH


def nearest(mesh, metal, best):
    """The smallest distance from points all over some triangles to some others, or best if it isn't under that."""
    # points on the metal show roughly how far everything is, so that only what may be nearest is measured properly
    rough, spare = cKDTree(sample(halved(metal, 2), 4 * SPACING)), 4 * HIDDEN
    middle, radius = middles(mesh)
    away = rough.query(middle, distance_upper_bound=best + spare + radius.max(), workers=-1)[0]
    points = sample(mesh[away - radius - spare < best], SPACING)
    away = rough.query(points, distance_upper_bound=best + spare, workers=-1)[0]
    best = min(best, away.min(initial=best))
    points = points[away ** 2 - spare ** 2 < best ** 2]
    if len(points):
        middle, radius = middles(metal)
        for triangle in metal[cKDTree(points).query(middle)[0] - radius <= best]:
            close = (np.maximum(triangle.min(0) - points, points - triangle.max(0)) < best).all(1)
            if close.any():
                best = min(best, to_triangle(points[close], *triangle).min())
    return best


def shadow_gap(mesh, *metal):
    """The smallest gap seen from straight above, whatever the heights, which is the least there is on the way up or down."""
    return gap(mesh * (1, 1, 0), *(piece * (1, 1, 0) for piece in metal))


class Keyboard:
    """Both stowed halves and their loose legs, where they go in the box."""

    def __init__(self, up=SPACER[1]):
        """up is how high the spacers hold its feet."""
        halves = layout.load(f"{layout.BASE}/out/L", f"{layout.BASE}/out/R")
        self.missing = layout.missing_parts()
        self.places, _ = layout.arrange(halves)
        self.halves, self.legs = [], []
        for half, (side, across, along) in zip(halves, self.places):
            self.halves.append(half.keyboard * (side, 1, 1) + (across, along, up - half.floor))
            self.legs.append(half.leg * (side, 1, 1) + (across, along, PAD))
        self.both = np.concatenate(self.halves)
        with open(os.path.join(layout.HERE, "layout.json")) as file:
            self.saved = json.load(file)

    def size_off(self):
        """How far the keyboard's size is from layout.json's, in the direction where that's most."""
        size = self.both.max((0, 1)) - self.both.min((0, 1))
        return float(np.abs(size - self.saved["keyboard"]).max())

    def feet_off(self):
        """How far the saved feet, and so the spacers, are from where the base's own files put them."""
        # by its path, because case/make has a sizes.py too
        spec = importlib.util.spec_from_file_location("base_sizes", os.path.join(layout.BASE, "make", "sizes.py"))
        sizes = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sizes)
        real = []
        for name, (side, across, along) in zip("LR", self.places):
            with open(f"{layout.BASE}/out/{name}/m/joint.json") as file:
                feet = json.load(file)["outer_feet"] + [sizes.LEG_AT]
            real += [(x * side + across, y + along) for x, y in feet]
        return max(math.dist(a, b) for a, b in zip(real, self.saved["feet"]))


class Box:
    """The folded base and lid, the screws, the cord's grommets and the bent hook."""

    def __init__(self, angle=90.0, upright=None):
        """upright is the box with square walls, if angle is something else."""
        base = flat.base()
        self.pieces = fold.pieces(base, angle)
        self.base = fold.joined(self.pieces)
        self.lid_pieces = fold.pieces(flat.lid(), angle)
        self.lid = fold.joined(self.lid_pieces)
        places, square = fold.moves(base, angle), fold.moves(base)
        self.tips, self.heads, self.pulled = [], [], []
        self.grommets, self.hook = [], fold.hook(base, HOOK_ANGLE, places["long wall +x"])
        for x, y, across in base.holes:
            if across == CORD_HOLE[0]:
                grommet = Part.makeCylinder(GROMMET[0] / 2, SHEET + 2 * GROMMET[1], Vector(x, y, -SHEET - GROMMET[1]))
                grommet.Placement = places["long wall -x"] * grommet.Placement
                self.grommets.append(grommet)
            if across != SCREW_HOLE:
                continue
            # the screws go in square to the long walls, and pull the tabs up to them
            place = places["long wall +x" if x > 0 else "long wall -x"]
            tip = Part.makeCylinder(1.5, SCREW_LENGTH - SHEET, Vector(x, y, 0))
            head = Part.makeCylinder(SCREW_HEAD[0] / 2, SCREW_HEAD[1], Vector(x, y, -SHEET - SCREW_HEAD[1]))
            for shape, kept in ((tip, self.tips), (head, self.heads)):
                shape.Placement = place * shape.Placement
                kept.append(shape)
        for name, tab in (upright or self).pieces.items():
            if name.startswith("tab"):
                wall = f"long wall {name.split()[-1]}"
                across = Placement(Vector(TAB_ROOM if wall.endswith("+x") else -TAB_ROOM, 0, 0), Rotation())
                tab = tab.copy()
                tab.Placement = places[wall] * square[wall].inverse() * across * tab.Placement
                self.pulled.append(tab)

    def metal(self, *kinds):
        """The triangles of each piece of the base whose name starts with any of these."""
        return [triangles(piece) for name, piece in self.pieces.items() if name.startswith(kinds)]


def closed(lid, base):
    """The lid, or a piece of it, turned over and resting on the base."""
    lid = lid.copy()
    lid.Placement = Placement(Vector(0, 0, base.optimalBoundingBox(False).ZMax), Rotation(Vector(0, 1, 0), 180)) * lid.Placement
    return lid


def fits(keyboard, angle, upright=None):
    """The gaps that depend on how far the walls are folded. upright is the box with square walls, if there is one already."""
    upright = upright or Box()
    box = upright if angle == 90 else Box(angle, upright)
    square = angle == 90
    lid = [triangles(closed(piece, box.base)) for piece in box.lid_pieces.values()]
    inside, grommets = [*box.metal("tab"), *map(triangles, box.tips + box.pulled)], list(map(triangles, box.grommets))

    # closing the lid pushes the base's walls upright
    on_top = closed(box.lid, upright.base)
    raised = on_top.translated(Vector(0, 0, 2 * LID_ROOM))      # off the walls it rests on, to measure beside them
    touching = upright.base.common(on_top).Volume > 1e-6
    heads = Part.makeCompound(box.heads + upright.heads)
    cord = Part.makeCompound(box.grommets + upright.grommets), Part.makeCompound([box.hook, upright.hook])
    spare = (on_top.optimalBoundingBox(False).XLength - heads.optimalBoundingBox(False).XLength) / 2

    both, walls = keyboard.both, box.metal("long", "short")
    left, right = keyboard.halves
    lifted_out = [shadow_gap(both, *walls, *inside, *grommets), float(left[..., 1].min() - right[..., 1].max())]
    for leg in keyboard.legs:               # a leg only matters to what's lower than its top
        lifted_out.append(shadow_gap(both[both[..., 2].min(1) < leg[..., 2].max()], leg))
    return [Row("Keycaps to the lid's pad", max(gap(both, *lid) - PAD, 0), 1.5 if square else 1.0),
            Row("Thumb keycaps to the floor's pad", max(gap(both, *box.metal("floor")) - PAD, 0), 1.0),
            Row("Keyboard to walls", gap(both, *walls), 3.0 if square else 2.0),
            Row("Keyboard to tabs and screw tips", gap(both, *inside), 1.0 if square else 0.3),
            Row("Grommets to the keyboard", gap(both, *grommets), 1.0 if square else 0.3),
            Row("Lid to base", 0.0 if touching else upright.base.distToShape(raised)[0], 0.5 if square else 0),
            Row("Each half, lifted straight out", min(lifted_out), 0),
            Row("Grommets to the lid", cord[0].distToShape(on_top)[0], 1.0),
            Row("Bent hook to the lid", cord[1].distToShape(on_top)[0], 1.0),
            Row("Screw heads to lid", heads.distToShape(on_top)[0], 0),
            Row("Screw heads inside the lid's width", spare, 0)]


def fixed(keyboard, upright=None):
    """The checks that don't depend on how far the walls are folded."""
    box = upright or Box()
    on_top = closed(box.lid, box.base)
    whole = Part.makeCompound([box.base, on_top]).optimalBoundingBox(False)
    return [Row("Legs to the keyboard above", gap(keyboard.both, *keyboard.legs), 0.5),
            Row("Closed box's thickness", whole.ZLength, THICKEST, True),
            Row("Bent hook past the lid's side", box.hook.optimalBoundingBox(False).XMax - whole.XMax, None),
            Row("Feet off their spacers", keyboard.feet_off(), 0.2, True),
            Row("Keyboard's size off layout.json's", keyboard.size_off(), SAME_SIZE, True)]


def show(rows):
    """One line of the table, from one row for each angle, or one for all of them."""
    def limit(row):
        if row.limit is None:
            return "any"
        return f"{'at most' if row.most else 'at least'} {row.limit:g}" if row.limit else "no contact"

    limits = list(dict.fromkeys(limit(row) for row in rows))
    values = "".join(f"{row.value:>7.2f}{' ' if row.passes else '!'}" for row in rows)
    # at 89, 90 and 91, the one in the middle has its own limit
    return f"{rows[0].name:<34}{values:<24}  {limits[0] if len(limits) == 1 else f'{limits[1]}, or {limits[0]} if not square'}"


def main() -> int:
    """Prints every gap, and returns 0 if it all fits."""
    keyboard = Keyboard()
    if keyboard.missing:
        print("\n".join([layout.INCOMPLETE + ":", *keyboard.missing]))
        return 1
    upright = Box()
    table = list(zip(*(fits(keyboard, angle, upright) for angle in ANGLES))) + [(row,) for row in fixed(keyboard, upright)]
    print(f"{'Gaps in mm, with walls at':<34}" + "".join(f"{angle:>7} " for angle in ANGLES) + "  limit")
    for rows in table:
        print(show(rows))
    wrong = [rows[0].name for rows in table if not all(row.passes for row in rows)]
    print(f"Doesn't fit: {', '.join(wrong)}" if wrong else "Everything fits")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
