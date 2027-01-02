# SPDX-License-Identifier: CC-BY-SA-4.0
"""The flat patterns of the base, the lid and a test strip, in mm.

They're seen from the inside, so every fold comes up towards you. The origin is in the middle, x runs across the box and y along
it. Outlines run anticlockwise, and so does each fold's start and end, which puts the part that moves on the right of the line.

Across a floor, the outside size is the distance between its two fold lines plus the deduction. A wall's outside height is its
flat length from the fold line plus half the deduction.
"""
import math
from typing import NamedTuple

from sizes import (BEND_DEDUCTION, BRIDGE, CORD_HOLE, CORD_NOTCH, CORNER, FINGER_NOTCH, HANG_AT, HANG_HOLE, HOOK, HOOK_CORNER,
                   INSIDE, LID_DEPTH, LID_ROOM, RELIEF, SCREW_FROM_END, SCREW_HEIGHTS, SCREW_HOLE, SHEET, SLOT_LENGTH, SLOT_WIDTH,
                   TAB, TAB_ROOM, TAB_START, TAP_HOLE, WIDEN_AT)

OFF_CURVE = 0.01            # how far the straight pieces of a curve may be from it


class Fold(NamedTuple):
    name: str
    start: tuple
    end: tuple
    side: list              # the outline of the part that moves, along with anything already folded on it


class Flat(NamedTuple):
    name: str
    outline: list
    slots: list             # middle, overall length and angle in degrees
    holes: list             # middle and diameter
    cuts: list              # the outlines of any other cuts inside the sheet
    folds: list             # in the order they're made


def fold_slots(start, end):
    """The slots along a fold line, with BRIDGE of metal between them and at both ends."""
    line = math.dist(start, end)

    def length(count):
        return (line - BRIDGE * (count + 1)) / count

    most = int((line - BRIDGE) / (SLOT_WIDTH + BRIDGE))
    count = min(range(1, most + 1), key=lambda n: abs(length(n) - SLOT_LENGTH))
    angle = round(math.degrees(math.atan2(end[1] - start[1], end[0] - start[0])), 6) % 180
    slots = []
    for n in range(count):
        share = (BRIDGE + length(count) / 2 + n * (length(count) + BRIDGE)) / line
        slots.append((*(round(a + (b - a) * share, 6) + 0.0 for a, b in zip(start, end)), round(length(count), 6), angle))
    return slots


def rounded(path):
    """A path of (x, y, radius) with right-angled corners, as points. Ends without a radius stay as they are, and if they have
    one, the path is closed."""
    points = []
    for i, (x, y, radius) in enumerate(path):
        if not radius:
            points.append((x, y))
            continue
        (ax, ay, _), (bx, by, _) = path[i - 1], path[(i + 1) % len(path)]
        before, after = math.dist((ax, ay), (x, y)), math.dist((x, y), (bx, by))
        come, go = ((x - ax) / before, (y - ay) / before), ((bx - x) / after, (by - y) / after)
        pieces = math.ceil(math.pi / 4 / math.acos(1 - OFF_CURVE / radius))
        for k in range(pieces + 1):
            s, c = radius * (1 - math.sin(math.pi / 2 * k / pieces)), radius * (1 - math.cos(math.pi / 2 * k / pieces))
            points.append((x - s * come[0] + c * go[0], y - s * come[1] + c * go[1]))
    return [p for i, p in enumerate(points) if not i or math.dist(p, points[i - 1]) > 1e-6]


def notch(along, edge, size):
    """A notch in a free edge, as a path."""
    (width, depth), a, b = size, along - size[0] / 2, along + size[0] / 2
    radius = min(CORNER, width / 2, depth / 2)
    return [(a, edge, radius), (a, edge - depth, radius), (b, edge - depth, radius), (b, edge, radius)]


def mirrored(path):
    """A path with its mirror image in front, so it runs from one end of a wall to the other."""
    return [(-u, v, r) for u, v, r in path] + path[::-1]


def placed(points, turns, out):
    """Points along and out from a fold line, put on the side of the floor that's this many quarter turns from +x."""
    placed = []
    for u, v in points:
        x, y = out + v, u
        for _ in range(turns):
            x, y = -y, x
        placed.append((round(x, 6) + 0.0, round(y, 6) + 0.0))
    return placed


def box(name, outside, height, deduction, walls, tabs=None, long_notch=(), short_notch=()):
    """A floor with four walls. outside is the outside size across and along the folded box."""
    half = deduction / 2
    across, along = outside[0] / 2 - half, outside[1] / 2 - half                # the fold lines
    top, widen = height - half, WIDEN_AT - half
    beside = outside[0] / 2 - SHEET - TAB_ROOM                                  # half a short wall, between the long ones

    long_low, short_low = along - RELIEF, across - RELIEF
    long_up = [(long_low, 0, 0), (long_low, widen, 0), (outside[1] / 2, widen, 0), (outside[1] / 2, top, CORNER)]
    if tabs:
        reach, tall = tabs
        tab_fold, low = beside - half, TAB_START - half
        tab = [(tab_fold, low, 0), (tab_fold + reach - half, low, CORNER), (tab_fold + reach - half, low + tall, CORNER),
               (tab_fold, low + tall, 0)]
        cut, below, above = tab_fold - RELIEF, low - SLOT_WIDTH, low + tall + SLOT_WIDTH     # so the tab folds without tearing
        short_up = [(short_low, 0, 0), (short_low, below, 0), (cut, below, 0), (cut, low, 0), *tab[1:3],
                    (cut, low + tall, 0), (cut, above, 0), (beside, above, 0), (beside, top, CORNER)]
    else:
        short_low = beside
        short_up = [(beside, 0, 0), (beside, top, CORNER)]

    def wall(path, notches):
        cut = len(path)
        path = mirrored(path)
        return rounded(path[:cut] + [p for n in notches for p in n] + path[cut:])

    outline, folds = [], {}
    for turns, sign in enumerate(("+x", "+y", "-x", "-y")):
        short = turns % 2
        out = along if short else across
        path = wall(short_up, short_notch) if short else wall(long_up, long_notch)
        points = placed(path, turns, out)
        outline += points[1:-1] + placed([(short_low, -RELIEF) if short else (long_low, short_low - across)], turns, out)
        folds[sign] = Fold(f"{walls[short]} {sign}", points[0], points[-1], points)
    order = []
    if tabs:
        for turns, sign in ((1, "+y"), (3, "-y")):
            for path in ([(-u, v, r) for u, v, r in tab], tab[::-1]):
                points = placed(rounded(path), turns, along)
                order.append(Fold(f"tab {sign} {'+x' if points[0][0] > 0 else '-x'}", points[0], points[-1], points))
    order += [folds[sign] for sign in ("+y", "-y", "+x", "-x")]
    return Flat(name, outline, [slot for fold in order for slot in fold_slots(fold.start, fold.end)], [], [], order)


def hook():
    """The hook itself, before it's bent, as a path along the wall and up from the outside of the floor."""
    width, length, top = HOOK
    return [(-width / 2, top, 0), (-width / 2, top - length, HOOK_CORNER), (width / 2, top - length, HOOK_CORNER),
            (width / 2, top, 0)]


def hook_cut():
    """The cut around the hook's sides and end, along the wall and up from the outside of the floor. It's the same width all the
    way round, with round ends, and leaves the hook joined to the wall at the top."""
    (side, top, _), one, other, _ = hook()
    side, low, out, end = -side + SLOT_WIDTH, one[1] - SLOT_WIDTH, HOOK_CORNER + SLOT_WIDTH, SLOT_WIDTH / 2
    return rounded([(-side, low, out), (-side, top, end), (one[0], top, end), one, other, (other[0], top, end), (side, top, end),
                    (side, low, out)])


def on_wall(points, deduction=BEND_DEDUCTION):
    """Points along the base's long wall at +x and up from the outside of the floor, in the flat pattern."""
    half = deduction / 2
    return placed([(along, up - half) for along, up in points], 0, INSIDE[0] / 2 + SHEET - half)


def base(deduction=BEND_DEDUCTION):
    """The floor and four walls. The short walls carry the tabs, which are screwed inside the long walls. The cord's holes are in
    the long wall at -x, and its hook is in the one at +x."""
    outside = (INSIDE[0] + 2 * SHEET, INSIDE[1] + 2 * SHEET)
    flat = box("Case_base", outside, INSIDE[2] + SHEET, deduction, ("long wall", "short wall"), TAB)
    half = deduction / 2
    tab_fold = INSIDE[0] / 2 - TAB_ROOM - half
    for up in SCREW_HEIGHTS:
        clear = (outside[0] / 2 - half + up - half, outside[1] / 2 - SCREW_FROM_END, SCREW_HOLE)
        tapped = (tab_fold + SCREW_FROM_END - half, outside[1] / 2 - half + up - half, TAP_HOLE)
        flat.holes.extend((round(sx * x, 6), round(sy * y, 6), d) for x, y, d in (clear, tapped)
                          for sx in (1, -1) for sy in (1, -1))
    across, apart, up = CORD_HOLE
    flat.holes.extend((round(half - outside[0] / 2 - up + half, 6), side * apart / 2, across) for side in (1, -1))
    flat.cuts.append(on_wall(hook_cut(), deduction))
    return flat


def lid(deduction=BEND_DEDUCTION):
    """The top and its four sides. The cord's notches are in the middle of the long sides, and the hole for hanging it is at +x."""
    outside = tuple(inside + 2 * (SHEET + LID_ROOM + SHEET) for inside in INSIDE[:2])
    free = LID_DEPTH - deduction / 2
    flat = box("Case_lid", outside, LID_DEPTH, deduction, ("long side", "short side"), None, [notch(0, free, CORD_NOTCH)],
               [notch(0, free, FINGER_NOTCH)])
    flat.holes.append((round(outside[0] / 2 - deduction / 2 + LID_DEPTH / 2 - deduction / 2, 6), float(HANG_AT), HANG_HOLE))
    return flat


def test_strip():
    """40 x 80 with one fold across the middle, and a hole near one end for hanging it while it's anodized.

    Fold it, add the two outside lengths and take off 80: that's the deduction.
    """
    half = rounded([(20, 0, 0), (20, 40, CORNER), (-20, 40, CORNER), (-20, 0, 0)])
    side = [(round(x, 6) + 0.0, round(y, 6) + 0.0) for x, y in half]
    outline = side[1:-1] + [(-x + 0.0, -y + 0.0) for x, y in side[1:-1]]
    fold = Fold("strip", side[0], side[-1], side)
    return Flat("Fold_test", outline, fold_slots(fold.start, fold.end), [(0.0, 34.0, HANG_HOLE)], [], [fold])


def folded_inside(flat, deduction):
    """The inside size of a folded base or lid, across, along and up, if the real deduction is this."""
    short, _, long, _ = flat.folds[-4:]
    top = min(max(y for _, y in short.side) - short.start[1], max(x for x, _ in long.side) - long.start[0])
    return (2 * long.start[0] + deduction - 2 * SHEET, 2 * short.start[1] + deduction - 2 * SHEET, top + deduction / 2 - SHEET)
