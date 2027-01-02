# SPDX-License-Identifier: CC-BY-SA-4.0
"""The foam's outlines, in mm, seen from above with the same middle and directions as the flat patterns."""
import json
import math
import os
from typing import NamedTuple

from sizes import (CABLE_CORNER, FINGER_CORNER, FOAM_GAP, FRONT_FINGERS, HINGE_FINGERS, INSIDE, KNOTS, LEFT_CABLE, LID_PAD_GAP,
                   RIGHT_CABLE, SPACER, SPACER_ROOM, STRIP, STRIP_FROM_CORNER, TAB_NOTCH)

HERE = os.path.dirname(os.path.abspath(__file__))


class Opening(NamedTuple):
    name: str
    circle: tuple = None        # middle and diameter
    outline: list = None


def softened(corners, radius):
    """An anticlockwise outline with its outward corners rounded, so what's cut out never gets bigger."""
    points = []
    for (ax, ay), (x, y), (bx, by) in zip(corners[-1:] + corners[:-1], corners, corners[1:] + corners[:1]):
        come, go = math.atan2(y - ay, x - ax), math.atan2(by - y, bx - x)
        turn = (go - come + math.pi) % (2 * math.pi) - math.pi
        if turn < 1e-9:
            points.append((x, y))
            continue
        back = radius * math.tan(turn / 2)                              # from the corner to where the curve starts
        px, py = x - back * math.cos(come) - radius * math.sin(come), y - back * math.sin(come) + radius * math.cos(come)
        pieces = math.ceil(turn / math.radians(6))
        points += [(px + radius * math.sin(come + turn * k / pieces), py - radius * math.cos(come + turn * k / pieces))
                   for k in range(pieces + 1)]
    return [(round(x, 6), round(y, 6)) for x, y in points]


def joined(one, other):
    """The outline around two anticlockwise ones that cross each other twice."""
    def turn(p, q):
        return p[0] * q[1] - p[1] * q[0]

    met = {}
    for i, (a, b) in enumerate(zip(one, one[1:] + one[:1])):
        for k, (c, d) in enumerate(zip(other, other[1:] + other[:1])):
            along, across, apart = (b[0] - a[0], b[1] - a[1]), (d[0] - c[0], d[1] - c[1]), (c[0] - a[0], c[1] - a[1])
            way = turn(along, across)
            if not way:
                continue
            share, part = turn(apart, across) / way, turn(apart, along) / way
            if 0 <= share < 1 and 0 <= part < 1:
                at = tuple(round(p + q * share, 6) for p, q in zip(a, along))
                met.setdefault(way > 0, []).append((i + share, k + part, at))
    if sorted(map(len, met.values())) != [1, 1]:
        raise ValueError("the outlines don't cross twice")

    def run(points, start, end):
        """The points between two places, which are numbers of points from the first one."""
        count = len(points)
        return [points[n % count] for n in range(int(start) + 1, int(end) + 1 + (count if end < start else 0))]

    # follow the first one from where the other goes into it to where that comes out, then the other one
    (enter, come, into), = met[True]
    (leave, go, out), = met[False]
    return [into] + run(one, enter, leave) + [out] + run(other, go, come)


def edge():
    """The outline of the floor's foam, with a notch at each corner for the tabs."""
    x, y = INSIDE[0] / 2 - FOAM_GAP, INSIDE[1] / 2 - FOAM_GAP
    long, deep = TAB_NOTCH
    corner = [(x, y - long), (x - deep, y - long), (x - deep, y)]
    outline = corner + [(-a, b) for a, b in corner[::-1]]
    return [(round(a, 6), round(b, 6)) for a, b in outline + [(-a, -b) for a, b in outline]]


def layout():
    """What layout.py saved."""
    with open(os.path.join(HERE, "layout.json")) as file:
        return json.load(file)


def spacer_holes():
    return [(x, y, round(SPACER[0] + SPACER_ROOM, 6)) for x, y in layout()["feet"]]


def floor():
    """One of the two thick layers of floor foam: its outline, and its openings for the spacers, thumbs, legs, cables and fingers.
    The outline has the pocket for the cord's knots, and each thumb's opening has the finger cutout by its hinge."""
    saved, outline = layout(), edge()
    (deep, along), x = KNOTS, outline[5][0]
    outline[6:6] = [(x, along), (deep, along), (deep, -along), (x, -along)]
    openings = [Opening("spacer", circle=hole) for hole in spacer_holes()]
    openings += [Opening("thumb", outline=joined([tuple(p) for p in points], softened(finger, FINGER_CORNER)))
                 for points, finger in zip(saved["thumbs"], HINGE_FINGERS)]
    openings += [Opening("leg", outline=[tuple(p) for p in points]) for points in saved["legs"]]
    openings += [Opening(name, outline=softened(corners, CABLE_CORNER))
                 for name, corners in (("left cable", LEFT_CABLE), ("right cable", RIGHT_CABLE))]
    openings += [Opening("finger", outline=softened(corners, FINGER_CORNER)) for corners in FRONT_FINGERS]
    return outline, openings


def floor_pad():
    """The soft foam under both layers: its outline, and its holes for the spacers. It's the bottom of everything else."""
    return edge(), spacer_holes()


def lid_pad():
    """The outline of the soft foam inside the lid."""
    x, y = INSIDE[0] / 2 - LID_PAD_GAP, INSIDE[1] / 2 - LID_PAD_GAP
    return [(x, y), (-x, y), (-x, -y), (x, -y)]


def cuts():
    """The floor foam's loops and circles, for export.dxf."""
    outline, openings = floor()
    return [outline] + [o.outline for o in openings if o.outline], [o.circle for o in openings if o.circle]


def strips():
    """The foam along the walls, two of each, as name, length and height. They're plain: nothing on the keyboard reaches them."""
    height = STRIP[2] - STRIP[1]
    return [(name, inside - 2 * STRIP_FROM_CORNER, height) for name, inside in (("long wall", INSIDE[1]), ("short wall", INSIDE[0]))]
