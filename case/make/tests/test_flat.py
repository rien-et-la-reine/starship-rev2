# SPDX-License-Identifier: CC-BY-SA-4.0
"""Checks the flat patterns. Any Python: python -m unittest discover case/make/tests"""
import itertools
import math
import os
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import flat
import sizes

SHEET, BRIDGE, DEDUCTION = 1.6, 3.0, 2.3
SMALLEST_OPENING = 1.02     # the shop's limit for powder coating


def size(part):
    return tuple(round(max(p[i] for p in part.outline) - min(p[i] for p in part.outline), 6) for i in (0, 1))


def edges(outline):
    return list(zip(outline, outline[1:] + outline[:1]))


def area(outline):
    """Positive if it runs anticlockwise."""
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in edges(outline)) / 2


def turn(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def crosses(a, b, c, d):
    return turn(a, b, c) * turn(a, b, d) < 0 and turn(c, d, a) * turn(c, d, b) < 0


def to_edge(p, a, b):
    ab, ap = (b[0] - a[0], b[1] - a[1]), (p[0] - a[0], p[1] - a[1])
    share = max(0, min(1, (ap[0] * ab[0] + ap[1] * ab[1]) / ((ab[0] ** 2 + ab[1] ** 2) or 1)))
    return math.dist(p, (a[0] + ab[0] * share, a[1] + ab[1] * share))


def between(a, b, c, d):
    """The distance between the lines a-b and c-d."""
    return 0 if crosses(a, b, c, d) else min(to_edge(a, c, d), to_edge(b, c, d), to_edge(c, a, b), to_edge(d, a, b))


def within(p, outline):
    crossed = [a[0] + (p[1] - a[1]) / (b[1] - a[1]) * (b[0] - a[0]) for a, b in edges(outline) if (a[1] > p[1]) != (b[1] > p[1])]
    return sum(x > p[0] for x in crossed) % 2 == 1


def cuts(part):
    """Every slot, hole and cut as its lines and how far it reaches beyond them. A slot or hole has one line, in its middle."""
    found = []
    for x, y, length, angle in part.slots:
        reach = (length - sizes.SLOT_WIDTH) / 2
        dx, dy = reach * math.cos(math.radians(angle)), reach * math.sin(math.radians(angle))
        found.append(([((x - dx, y - dy), (x + dx, y + dy))], sizes.SLOT_WIDTH / 2))
    found += [([((x, y), (x, y))], across / 2) for x, y, across in part.holes]
    return found + [(edges(outline), 0) for outline in part.cuts]


def nearest(p, a, b):
    ab = (b[0] - a[0], b[1] - a[1])
    share = max(0, min(1, ((p[0] - a[0]) * ab[0] + (p[1] - a[1]) * ab[1]) / (ab[0] ** 2 + ab[1] ** 2)))
    return a[0] + ab[0] * share, a[1] + ab[1] * share


def gaps(outline):
    """The width and middle of every gap between two edges that face each other across open air, corners included."""
    found = []
    for (a, b), (c, d) in itertools.combinations(edges(outline), 2):
        one, other = (b[1] - a[1], a[0] - b[0]), (d[1] - c[1], c[0] - d[0])         # both point out of the metal
        if one[0] * other[0] + one[1] * other[1] >= 0:
            continue
        pairs = [(a, nearest(a, c, d)), (b, nearest(b, c, d)), (nearest(c, a, b), c), (nearest(d, a, b), d)]
        width = min(math.dist(*pair) for pair in pairs)
        ties = [pair for pair in pairs if math.dist(*pair) < width + 1e-6]          # two parallel edges tie at both ends
        p, q = ([sum(pair[i][k] for pair in ties) / len(ties) for k in (0, 1)] for i in (0, 1))
        across, middle = (q[0] - p[0], q[1] - p[1]), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        facing = across[0] * one[0] + across[1] * one[1] > 1e-9 and across[0] * other[0] + across[1] * other[1] < -1e-9
        if facing and not within(middle, outline):
            found.append((round(math.dist(p, q), 4), middle))
    return found


def tab_to_wall(part):
    tabs = [f.side for f in part.folds if f.name.startswith("tab")]
    walls = [f.side for f in part.folds if f.name.startswith("long")]
    return min(between(*a, *b) for tab in tabs for wall in walls for a in edges(tab) for b in edges(wall))


def fold_up(part, p, height=0, deduction=DEDUCTION):
    """Where a point of the flat sheet ends up, in x, y and z from the outside of the floor. height is 0 on the outside face
    and SHEET on the inside. Turning 90 degrees about a line half the deduction above the outside face is what makes an
    outside size the flat size plus half the deduction."""
    at = (*p, height)
    for fold in part.folds:
        if not (p in fold.side or within(p, fold.side)):
            continue
        (x, y), end = fold.start, fold.end
        length = math.dist(fold.start, end)
        out = ((end[1] - y) / length, (x - end[0]) / length)        # across the fold, towards the part that moves
        away = (at[0] - x) * out[0] + (at[1] - y) * out[1]
        up = at[2] - deduction / 2
        at = (at[0] - (away + up) * out[0], at[1] - (away + up) * out[1], deduction / 2 + away)
    return at


def spans(points):
    return [(round(min(p[i] for p in points), 4), round(max(p[i] for p in points), 4)) for i in range(3)]


def all_parts():
    return flat.base(), flat.lid(), flat.test_strip()


class Sheets(unittest.TestCase):
    def test_sheet_sizes(self):
        self.assertEqual(size(flat.base()), (259.4, 350.4))
        self.assertEqual(size(flat.lid()), (181.4, 272.4))
        self.assertEqual(size(flat.test_strip()), (40, 80))

    def test_origin_is_in_the_middle(self):
        for part in all_parts():
            for i in (0, 1):
                self.assertAlmostEqual(max(p[i] for p in part.outline), -min(p[i] for p in part.outline))

    def test_outlines_do_not_cross_themselves(self):
        for part in all_parts():
            for sides in map(edges, [part.outline, *part.cuts]):
                for (i, one), (j, other) in itertools.combinations(enumerate(sides), 2):
                    if j - i in (1, len(sides) - 1):
                        continue
                    self.assertGreater(between(*one, *other), 0.01, (part.name, one, other))

    def test_outlines_have_no_tiny_steps(self):
        """Or repeated points. Some shops' file checks trip over them. The pieces of the smallest curve, 0.6, are 0.19 long."""
        for part in all_parts():
            self.assertGreater(min(math.dist(a, b) for a, b in edges(part.outline)), 0.2, part.name)
            for outline in part.cuts:
                self.assertGreater(min(math.dist(a, b) for a, b in edges(outline)), 0.18, part.name)

    def test_lid_short_sides_are_one_width(self):
        """142 from the cuts at the floor's corners to the rounded corners."""
        straight = [(a, b) for a, b in edges(flat.lid().outline) if abs(a[0]) == abs(b[0]) == 71 and abs(a[1] - b[1]) > 10]
        self.assertEqual(len(straight), 4)
        for a, b in straight:
            self.assertEqual(sorted(round(abs(y), 4) for y in (a[1], b[1])), [116.55, 133.2])

    def test_outlines_run_anticlockwise(self):
        for part in all_parts():
            for outline in (part.outline, *part.cuts):
                self.assertGreater(area(outline), 0, part.name)

    def test_tabs_clear_long_walls_when_flat(self):
        self.assertGreaterEqual(tab_to_wall(flat.base()), 2.0)

    def test_gaps_are_wide_enough_to_coat(self):
        for part in (flat.base(), flat.lid()):
            found = gaps(part.outline)
            self.assertGreaterEqual(min(found)[0], SMALLEST_OPENING, (part.name, min(found)))
            long = next(f for f in part.folds if f.name.startswith("long"))
            for sx, sy in itertools.product((1, -1), repeat=2):         # and the check does see the gap at each corner of the floor
                near = [width for width, (x, y) in found
                        if 0 < sx * x - long.start[0] < 3 and 0 < sy * y - abs(long.start[1]) < 2]
                self.assertTrue(near, (part.name, sx, sy))
                self.assertGreaterEqual(min(near), 2)

    def test_cuts_beside_the_tabs(self):
        """1.2 wide, away from the tab, and 0.8 deeper than its fold line."""
        for sx, sy in itertools.product((1, -1), repeat=2):
            corners = {(round(sx * x, 4), round(sy * y, 4)) for x, y in flat.base().outline}
            for corner in ((66.65, 118.8), (66.65, 117.6), (68.65, 117.6), (66.65, 162.8), (66.65, 164), (68.6, 164)):
                self.assertIn(corner, corners)

    def test_rounded_corners(self):
        """Every curve is within 0.02 of a true arc, and both halves of each free edge end in a 3 mm radius."""
        for part, corner in ((flat.base(), (129.7, 116.1)), (flat.base(), (68.6, 175.2)), (flat.base(), (80.3, 162.8)),
                             (flat.base(), (80.3, 118.8)), (flat.lid(), (90.7, 118.5)), (flat.lid(), (71, 136.2)),
                             (flat.test_strip(), (20, 40))):
            up = -1 if corner == (80.3, 118.8) else 1
            middle = (corner[0] - 3, corner[1] - 3 * up)
            arc = [(a, b) for a, b in edges(part.outline)
                   if all(p[0] >= middle[0] - 1e-6 and (p[1] - middle[1]) * up >= -1e-6 for p in (a, b))
                   and all(abs(math.dist(p, middle) - 3) < 1e-4 for p in (a, b))]
            self.assertGreater(len(arc), 4, (part.name, corner))
            for a, b in arc:
                self.assertLess(3 - math.dist(middle, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)), 0.02)


class Cuts(unittest.TestCase):
    def test_slots(self):
        slots = flat.fold_slots((0, 0), (228.3, 0))
        self.assertEqual(len(slots), 11)
        for x, y, length, angle in slots:
            self.assertTrue(16 <= length <= 20)
            self.assertEqual((y, angle), (0, 0))
        ends = [0] + [e for x, _, length, _ in slots for e in (x - length / 2, x + length / 2)] + [228.3]
        for a, b in zip(ends[::2], ends[1::2]):
            self.assertAlmostEqual(b - a, BRIDGE, 4)

    def test_every_fold_has_its_slots(self):
        for part in all_parts():
            expected = [slot for fold in part.folds for slot in flat.fold_slots(fold.start, fold.end)]
            self.assertEqual(sorted(part.slots), sorted(expected))

    def test_fold_lines_end_on_the_outline(self):
        """Or the end bridges would not be BRIDGE wide."""
        for part in all_parts():
            for fold in part.folds:
                for end in (fold.start, fold.end):
                    self.assertLess(min(to_edge(end, a, b) for a, b in edges(part.outline)), 1e-6, (part.name, fold.name))

    def test_holes(self):
        self.assertEqual(Counter(d for *_, d in flat.base().holes), {3.4: 8, 2.5: 8, 6.35: 2})
        self.assertEqual(len(flat.lid().holes), 1)
        self.assertEqual(len(flat.test_strip().holes), 1)

    def test_cuts_keep_their_distance(self):
        for part in all_parts():
            found = cuts(part)
            for lines, radius in found:
                self.assertTrue(all(within(p, part.outline) for line in lines for p in line), (part.name, lines[0]))
                room = min(between(*line, *edge) for line in lines for edge in edges(part.outline)) - radius
                self.assertGreaterEqual(room, SHEET, (part.name, lines[0]))
            for (lines, r), (others, s) in itertools.combinations(found, 2):
                room = min(between(*a, *b) for a in lines for b in others) - r - s
                self.assertGreaterEqual(room, SHEET, (part.name, lines[0], others[0]))

    def test_notches(self):
        """Measured straight across, half way down: 26 and 16 wide. Their bottoms are 8 and 3 from the free edge."""
        lid = flat.lid()
        for down, wide, deep, axis, edge, middle in ((4, 26, 8, 0, 136.2, 0), (1.5, 16, 3, 1, 90.7, 0)):
            for way in (1, -1):
                level = way * (edge - down)
                met = [a[axis] + (level - a[1 - axis]) / (b[1 - axis] - a[1 - axis]) * (b[axis] - a[axis])
                       for a, b in edges(lid.outline) if (a[1 - axis] > level) != (b[1 - axis] > level)]
                near = sorted(met, key=lambda v: abs(v - middle))[:2]
                self.assertAlmostEqual(abs(near[0] - near[1]), wide, 3)
                self.assertAlmostEqual(sum(near) / 2, middle, 3)
                bottom = [p for p in lid.outline if abs(p[axis] - middle) < wide / 2 and p[1 - axis] * way > 75]
                self.assertAlmostEqual(min(p[1 - axis] * way for p in bottom), edge - deep, 4)


class Folded(unittest.TestCase):
    def test_outside_sizes_when_folded(self):
        for deduction in (2.0, DEDUCTION, 2.8):
            for part, expected in ((flat.base(deduction), [(-70.6, 70.6), (-116.1, 116.1), (0, 61.4)]),
                                   (flat.lid(deduction), [(-73, 73), (-118.5, 118.5), (0, 20)])):
                self.assertEqual(spans([fold_up(part, p, 0, deduction) for p in part.outline]), expected)

    def test_short_walls_fit_between_long_ones(self):
        """From 4 mm up, where the long walls are beside them, they're 137.2 and 142 wide."""
        for part, wide in ((flat.base(), 137.2), (flat.lid(), 142)):
            for fold in part.folds:
                if fold.name.startswith("short"):
                    folded = [fold_up(part, p) for p in fold.side if p not in (fold.start, fold.end)]
                    x, _, _ = spans([p for p in folded if p[2] > 4 + 1e-6])
                    self.assertEqual(x, (-wide / 2, wide / 2))

    def test_room_beside_short_walls_if_the_deduction_is_small(self):
        """At least 0.2 is left for the coating between the long walls and every edge and tab of the short ones."""
        for part in (flat.base(), flat.lid()):
            longs = [f for f in part.folds if f.name.startswith("long")]
            shorts = [f for f in part.folds if f.name.startswith("short")]
            faces = [abs(fold_up(part, p, SHEET, 2.0)[0]) for f in longs for p in f.side if p not in (f.start, f.end)]
            reach = [abs(fold_up(part, p, 0, 2.0)[0]) for f in shorts for p in f.side]
            self.assertEqual((len(longs), len(shorts)), (2, 2))
            self.assertGreaterEqual(round(min(faces) - max(reach), 4), 0.2, part.name)

    def test_tabs_when_folded(self):
        """Their outside face is flat against the long wall, 14 back from the end of the box and 5 to 49 up."""
        base = flat.base()
        tabs = [f for f in base.folds if f.name.startswith("tab")]
        self.assertEqual(len(tabs), 4)
        for fold in tabs:
            x, y, z = spans([fold_up(base, p) for p in fold.side if p not in (fold.start, fold.end)])
            self.assertEqual({abs(v) for v in x}, {68.6})
            self.assertEqual(min(abs(v) for v in y), 102.1)
            self.assertEqual(z, (5, 49))

    def test_long_walls_cover_the_tab_folds(self):
        for part, end in ((flat.base(), 116.1), (flat.lid(), 118.5)):
            for fold in part.folds:
                if fold.name.startswith("long"):
                    up = [fold_up(part, p) for p in fold.side if p not in (fold.start, fold.end)]
                    self.assertEqual(round(min(p[2] for p in up if abs(abs(p[1]) - end) < 1e-4), 4), 4)

    def test_holes_line_up_when_folded(self):
        for real in (2.0, DEDUCTION, 2.8):
            base = flat.base()
            tabs = [f.side for f in base.folds if f.name.startswith("tab")]
            clear = [h for h in base.holes if h[2] == 3.4]
            tapped = [h for h in base.holes if h[2] == 2.5]
            pairs = set()
            for x, y, _ in tapped:
                self.assertTrue(any(within((x, y), tab) for tab in tabs))
                outer, inner = (fold_up(base, (x, y), h, real) for h in (0, SHEET))
                self.assertLess(math.dist(outer[1:], inner[1:]), 1e-6)     # the screw runs straight across the box
                found = [(a, b) for a, b, _ in clear
                         if math.dist(fold_up(base, (a, b), SHEET, real), outer) < 1]
                self.assertEqual(len(found), 1)
                wall = fold_up(base, found[0], SHEET, real)
                self.assertLess(math.dist(wall[1:], outer[1:]), 0.05)
                self.assertAlmostEqual(abs(wall[0]) - abs(outer[0]), 0.4, 4)
                pairs.add(found[0])
            self.assertEqual(len(pairs), 8)

    def test_screws_are_where_sizes_says(self):
        base = flat.base()
        for x, y, across in base.holes:
            if across == 6.35:
                continue
            _, along, up = fold_up(base, (x, y))
            self.assertAlmostEqual(116.1 - abs(along), 9, 4)
            self.assertIn(round(up, 4), (12, 30))

    def test_cord_holes_when_folded(self):
        """11 apart and 12 up, straight through the long wall at -x."""
        base = flat.base()
        found = [(fold_up(base, h[:2]), fold_up(base, h[:2], SHEET)) for h in base.holes if h[2] == 6.35]
        self.assertEqual(sorted(tuple(round(v, 4) for v in outer) for outer, _ in found), [(-70.6, -5.5, 12), (-70.6, 5.5, 12)])
        for outer, inner in found:
            self.assertLess(math.dist(outer[1:], inner[1:]), 1e-6)

    def test_grommets_have_room(self):
        """They're 8.7 wide, and the lid's sides stop 43 up."""
        self.assertEqual(sizes.GROMMET, (8.7, 1.6))
        (_, one, up), (_, other, _) = (fold_up(flat.base(), h[:2]) for h in flat.base().holes if h[2] == 6.35)
        self.assertGreater(abs(one - other) - 8.7, 2)
        self.assertLess(up + 8.7 / 2, 61.4 + SHEET - 20 - 20)
        self.assertGreater(up - 8.7 / 2, SHEET + sizes.PAD)

    def test_cord_runs_through_the_notches(self):
        """Its two strands are 3 thick and as far apart as the holes."""
        self.assertLess(5.5 + 3 / 2, sizes.CORD_NOTCH[0] / 2)
        self.assertGreaterEqual(5.5 - 3 / 2, sizes.HOOK[0] / 2)             # and they pass on either side of the hook

    def test_hook(self):
        """A cut 1.2 wide around a tab that's 8 wide and hangs from 30 up to 15 up, in the long wall at +x."""
        base = flat.base()
        cut, = base.cuts
        self.assertEqual(spans([fold_up(base, p) for p in cut]), [(70.6, 70.6), (-5.2, 5.2), (13.8, 30)])
        middle = 2 * (30 - 0.6 - 17) + math.pi * 2.6 + 4                        # its length without the round ends
        self.assertAlmostEqual(area(cut), 1.2 * middle + math.pi * 0.36, delta=0.1)
        up = 68.3                                                               # from x to the height when folded
        for along, height, gone in ((4.1, 24, True), (5.1, 24, True), (3.9, 24, False), (5.3, 24, False), (0, 14.9, True),
                                    (0, 13.9, True), (0, 15.1, False), (0, 29.9, False), (3.8, 15.2, True), (5, 14, False)):
            for side in (1, -1):
                self.assertEqual(within((up + height, side * along), cut), gone, (along, height))

    def test_lid_and_strip_have_no_cuts(self):
        self.assertEqual((flat.lid().cuts, flat.test_strip().cuts), ([], []))

    def test_hanging_hole_is_in_a_long_side(self):
        """Clear of the cord."""
        lid = flat.lid()
        (x, y, across), = lid.holes
        self.assertEqual(across, 2.5)
        along, up = fold_up(lid, (x, y))[1:]
        self.assertAlmostEqual(along, 40)
        self.assertAlmostEqual(up, 10)

    def test_strip_has_a_hanging_hole_near_one_end(self):
        strip = flat.test_strip()
        (x, y, across), = strip.holes
        self.assertEqual((x, across), (0, 2.5))
        self.assertAlmostEqual(max(b for _, b in strip.outline) - y, 6)
        room = min(to_edge((x, y), *edge) for edge in edges(strip.outline)) - across / 2
        self.assertAlmostEqual(room, 4.75)                                  # of metal, from the hole to the nearest edge
        self.assertGreater(to_edge((x, y), strip.folds[0].start, strip.folds[0].end), 30)

    def test_folded_inside(self):
        for part, expected in ((flat.base(), (138, 229, 59.8)), (flat.lid(), (142.8, 233.8, 18.4))):
            for got, want in zip(flat.folded_inside(part, DEDUCTION), expected):
                self.assertAlmostEqual(got, want)

    def test_wrong_deduction_still_fits(self):
        for real in (2.0, 2.8):
            x, y, z = flat.folded_inside(flat.base(), real)
            self.assertGreater(x - 2 * 1.6 - 130.7, 2)
            self.assertGreater(y - 221.6, 2)
            self.assertGreater(z - 2 * sizes.PAD - 1.4 - 52.6, 1)
            lid = flat.folded_inside(flat.lid(), real)
            self.assertAlmostEqual(lid[0] - (x + 2 * SHEET), 1.6)
            self.assertAlmostEqual(lid[1] - (y + 2 * SHEET), 1.6)

    def test_fold_order(self):
        kinds = [[f.name.split()[0] for f in part.folds] for part in (flat.base(), flat.lid())]
        self.assertEqual(kinds, [["tab"] * 4 + ["short"] * 2 + ["long"] * 2, ["short"] * 2 + ["long"] * 2])

    def test_nothing_is_joined_across_a_fold_it_does_not_move_with(self):
        """Just past a fold line's ends there has to be open air, or the metal tears there."""
        for part in all_parts():
            for fold in part.folds:
                (x, y), end = fold.start, fold.end
                length = math.dist(fold.start, end)
                along = ((end[0] - x) / length, (end[1] - y) / length)
                out = (along[1], -along[0])
                for (px, py), way in ((fold.start, -1), (end, 1)):
                    for across in (0.01, 0.5, 0.99):
                        spot = (px + way * 0.4 * along[0] + across * out[0], py + way * 0.4 * along[1] + across * out[1])
                        self.assertFalse(within(spot, part.outline), (part.name, fold.name, spot))


if __name__ == "__main__":
    unittest.main()
