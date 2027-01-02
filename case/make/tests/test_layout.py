# SPDX-License-Identifier: CC-BY-SA-4.0
"""Checks the saved layout.json. Any Python: python -m unittest discover case/make/tests"""
import json
import math
import os
import sys
import tempfile
import unittest

MAKE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, MAKE)
import layout
import sizes

HINT = ("Build the base first: python base/make/build.py, then run base/make/export_models.py base/out "
        "with KiCad's Python")


def points(saved):
    return saved["feet"] + [p for outline in saved["thumbs"] + saved["legs"] for p in outline]


def edges(outline):
    return list(zip(outline, outline[1:] + outline[:1]))


def to_edge(p, a, b):
    ab, ap = (b[0] - a[0], b[1] - a[1]), (p[0] - a[0], p[1] - a[1])
    share = max(0, min(1, (ap[0] * ab[0] + ap[1] * ab[1]) / (ab[0] ** 2 + ab[1] ** 2)))
    return math.dist(p, (a[0] + ab[0] * share, a[1] + ab[1] * share))


def within(p, outline):
    crossed = [a[0] + (p[1] - a[1]) / (b[1] - a[1]) * (b[0] - a[0]) for a, b in edges(outline) if (a[1] > p[1]) != (b[1] > p[1])]
    return sum(x > p[0] for x in crossed) % 2 == 1


def crosses(a, b, c, d):
    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0


def apart(one, other):
    """The distance between two shapes, each an outline and how far it reaches beyond it. A spacer hole is one point."""
    (a, reach_a), (b, reach_b) = one, other
    if any(within(p, b) for p in a) or any(within(p, a) for p in b) or any(crosses(*e, *f) for e in edges(a) for f in edges(b)):
        return 0
    nearest = min(to_edge(p, *e) if e[0] != e[1] else math.dist(p, e[0])
                  for first, second in ((a, b), (b, a)) for p in first for e in edges(second))
    return nearest - reach_a - reach_b


def closest_pair(saved):
    shapes = [([foot], sizes.SPACER[0] / 2) for foot in saved["feet"]]
    shapes += [(outline, 0) for outline in saved["thumbs"] + saved["legs"]]
    return min(apart(a, b) for i, a in enumerate(shapes) for b in shapes[i + 1:])


def span(outline):
    return [max(values) - min(values) for values in zip(*outline)]


class Layout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(MAKE, "layout.json")) as file:
            cls.saved = json.load(file)

    def test_keyboard_size(self):
        for got, want in zip(self.saved["keyboard"], (130.7, 221.6, 52.6)):
            self.assertAlmostEqual(got, want, delta=0.3)

    def test_counts(self):
        self.assertEqual((len(self.saved["feet"]), len(self.saved["thumbs"]), len(self.saved["legs"])), (6, 2, 2))

    def test_everything_is_inside(self):
        for x, y in points(self.saved):
            self.assertTrue(abs(x) < 69 and abs(y) < 114.5, (x, y))

    def test_openings_keep_apart(self):
        """At least 3 mm of foam between any two openings or spacer holes."""
        self.assertGreaterEqual(closest_pair(self.saved), 3.0)

    def test_left_half_is_at_positive_y_and_the_right_mirrors_it(self):
        left, right = self.saved["feet"][:3], self.saved["feet"][3:]
        for (x, y), (other_x, other_y) in zip(left, right):
            self.assertGreater(y, 0)
            self.assertLess(other_y, 0)
            self.assertAlmostEqual(x, -other_x, delta=0.1)
        for outlines in (self.saved["thumbs"], self.saved["legs"]):
            self.assertGreater(min(y for _, y in outlines[0]), 0)
            self.assertLess(max(y for _, y in outlines[1]), 0)

    def test_thumb_openings_match_the_mockup(self):
        for outline in self.saved["thumbs"]:
            for got, want in zip(span(outline), (62, 64)):
                self.assertAlmostEqual(got, want, delta=2)


class MissingBase(unittest.TestCase):
    def assert_stops(self, left, right):
        with self.assertRaises(SystemExit) as stop:
            layout.measure(left, right)
        self.assertEqual(str(stop.exception), HINT)

    def test_missing_base(self):
        with tempfile.TemporaryDirectory() as empty:
            self.assert_stops(empty, empty)

    def test_half_built_base(self):
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(f"{folder}/models")
            os.makedirs(f"{folder}/m")
            self.assert_stops(folder, folder)


if __name__ == "__main__":
    unittest.main()
