# SPDX-License-Identifier: CC-BY-SA-4.0
"""Folds the flat patterns into solids, and saves the base and lid as STEP files.

FreeCAD's Python: fold.py <folder to save in>

These are for checking sizes, not for cutting: each fold is a solid bend, without its slots, and the hook isn't bent. The inside
of the floor is at z = 0, with x and y as in the flat patterns.
"""
import os
import re
import sys

from sizes import BEND_DEDUCTION, HOOK, SHEET

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "base", "make"))
import find_freecad  # noqa: F401, has to come before FreeCAD
from FreeCAD import Placement, Rotation, Vector  # has to come before Part, which crashes without it
import Part
import flat

INSIDE_RADIUS = 0.1
UP = Vector(0, 0, 1)
# how much of the sheet goes into a bend, for each degree
ALLOWANCE = (2 * (INSIDE_RADIUS + SHEET) - BEND_DEDUCTION) / 90


def face(points):
    """An outline as a face, level with the inside of the flat sheet."""
    return Part.Face(Part.makePolygon([Vector(*p, 0) for p in [*points, points[0]]]))


def line(fold):
    """A fold's start and end, and the direction across it, towards the part that moves."""
    start, end = Vector(*fold.start, 0), Vector(*fold.end, 0)
    return start, end, (end - start).normalize().cross(UP)


def axis(fold, angle):
    """The point and direction that a fold's bend turns around."""
    start, _, out = line(fold)
    return start - out * (ALLOWANCE * angle / 2) + UP * INSIDE_RADIUS, out.cross(UP)


def carried_by(fold, folds):
    """The folds that move this fold's line, in order."""
    middle = (line(fold)[0] + line(fold)[1]) / 2
    return [f for f in folds[folds.index(fold) + 1:] if face(f.side).isInside(middle, 1e-6, True)]


def moves(flat, angle=90.0):
    """For each fold's name, the placement that takes its part of the flat sheet to where it ends up."""
    def turn(fold):
        center, along = axis(fold, angle)
        return Placement(Vector(), Rotation(along, angle), center) * Placement(line(fold)[2] * -ALLOWANCE * angle, Rotation())

    found = {}
    for fold in flat.folds:
        place = turn(fold)
        for other in carried_by(fold, flat.folds):
            place = turn(other) * place
        found[fold.name] = place
    return found


def pieces(flat, angle=90.0):
    """The folded floor and each part that was folded up, with its bend, by name. 90 degrees is square, and less leans out."""
    sheet = face(flat.outline)
    if flat.holes:
        sheet = sheet.cut([Part.makeCylinder(across / 2, 2, Vector(x, y, -1)) for x, y, across in flat.holes])
    if flat.cuts:
        sheet = sheet.cut([face(outline) for outline in flat.cuts])
    places, half = moves(flat, angle), ALLOWANCE * angle / 2
    carriers = {fold.name: [f.name for f in carried_by(fold, flat.folds)] for fold in flat.folds}
    sides, strips = {fold.name: face(fold.side) for fold in flat.folds}, []
    for start, end, out in map(line, flat.folds):
        strips.append(face([(p.x, p.y) for p in (start - out * half, start + out * half, end + out * half, end - out * half)]))

    found = {"floor": sheet.cut([*strips, *sides.values()]).extrude(UP * -SHEET)}
    for fold in flat.folds:
        on_it = [sides[name] for name, others in carriers.items() if fold.name in others]
        flap = sheet.common(sides[fold.name]).cut([*strips, *on_it]).extrude(UP * -SHEET)
        flap.Placement = places[fold.name]
        start, end, out = line(fold)
        a, b = start - out * half, end - out * half
        bend = Part.Face(Part.makePolygon([a, b, b - UP * SHEET, a - UP * SHEET, a])).revolve(*axis(fold, angle), angle)
        if carriers[fold.name]:
            bend.Placement = places[carriers[fold.name][0]] * bend.Placement
        found[fold.name] = flap.fuse(bend).removeSplitter()
    return found


def hook(base, angle, wall=None):
    """The cord's hook on the folded base, bent out by this much. wall is where the long wall at +x goes, if it isn't square."""
    across, along = flat.on_wall([(0, HOOK[2])])[0]
    bend = Placement(Vector(), Rotation(Vector(0, 1, 0), -angle), Vector(across, along, -SHEET))
    bent = face(flat.on_wall(flat.rounded(flat.hook()))).extrude(UP * -SHEET)
    bent.Placement = (wall or moves(base)["long wall +x"]) * bend
    return bent


def joined(pieces):
    """One solid from all of pieces()."""
    floor, *rest = pieces.values()
    return floor.fuse(rest).removeSplitter()


def solid(flat, angle=90.0):
    """A whole flat pattern folded up, with every fold at the same angle."""
    return joined(pieces(flat, angle))


def save(shape, name, folder):
    if len(shape.Solids) != 1 or not shape.isValid():
        raise SystemExit(f"{name} is not one sound solid")
    path = os.path.join(folder, name + ".step")
    shape.Solids[0].exportStep(path)
    # a fixed date and names, so folding the same part gives the same file
    with open(path, encoding="utf8") as file:
        text = file.read()
    text = re.sub(r"FILE_NAME\('[^']*','[^']*'", f"FILE_NAME('{name}','2026-01-01T00:00:00'", text, count=1)
    text = re.sub(r"'Open CASCADE STEP translator [\d.]+ \d+'", f"'{name}'", text)
    with open(path, "w", encoding="utf8", newline="\n") as file:
        file.write(text)
    back = Part.read(path)
    if abs(back.Volume - shape.Volume) > 1e-3 * shape.Volume:
        raise SystemExit(f"{name} changed when saved")
    b = back.optimalBoundingBox(False)
    print(f"{name}: {b.XLength:.1f} x {b.YLength:.1f} x {b.ZLength:.1f} mm folded")


if __name__ == "__main__":
    for part in (flat.base(), flat.lid()):
        save(solid(part), part.name, sys.argv[1])
