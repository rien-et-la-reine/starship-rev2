# SPDX-License-Identifier: CC-BY-SA-4.0
"""Folds the base and lid and checks their sizes, then checks that the fit check measures right and fails when it should.

FreeCAD's Python: -m unittest discover case/make/tests. Any other Python skips all of this, and the tests with the real keyboard
need base/out too.
"""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

MAKE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, MAKE)
sys.path.append(os.path.join(MAKE, "..", "..", "base", "make"))         # last, because it has a sizes.py too
import find_freecad  # noqa: F401, has to come before FreeCAD
import flat
import foam
import layout
import sizes

HAS_FREECAD = bool(importlib.util.find_spec("FreeCAD"))
if HAS_FREECAD:
    import check_fit  # before Part, which needs FreeCAD first
    import fold
    import numpy as np
    import Part
    from FreeCAD import Vector

BUILT = [f"{layout.BASE}/out/{side}" for side in "LR"]
HAS_BASE = all(os.path.exists(f"{folder}/{name}") for folder in BUILT for name in layout.NEEDED)


def box(shape):
    b = shape.optimalBoundingBox(False)
    return [(round(low, 3) + 0.0, round(high, 3) + 0.0) for low, high in ((b.XMin, b.XMax), (b.YMin, b.YMax), (b.ZMin, b.ZMax))]


def without(path, footprint, model=""):
    """Takes a footprint's models out of a .glb, which is how KiCad's export comes out when it can't find a model's file."""
    with open(path, "rb") as file:
        data = file.read()
    size = struct.unpack("<I", data[12:16])[0]
    scene = json.loads(data[20:20 + size])
    nodes, removed = scene["nodes"], 0
    for node in nodes:
        for child in list(node.get("children", ())):
            within = [nodes[i] for i in nodes[child].get("children", ())]
            inside = [scene["meshes"][n["mesh"]]["name"] for n in within if "mesh" in n]
            if nodes[child].get("name", "").startswith(footprint) and any(name.startswith(model) for name in inside):
                node["children"].remove(child)
                removed += 1
    text = json.dumps(scene).encode()
    text += b" " * (-len(text) % 4)
    with open(path, "wb") as file:
        file.write(data[:8] + struct.pack("<II", len(data) - size + len(text), len(text)) + data[16:20] + text + data[20 + size:])
    return removed


@unittest.skipUnless(HAS_FREECAD, "needs FreeCAD's Python")
class Folded(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base, cls.lid = fold.solid(flat.base()), fold.solid(flat.lid())

    def test_each_is_one_valid_solid(self):
        leaning = [fold.solid(part, angle) for part in (flat.base(), flat.lid()) for angle in (89, 91)]
        for shape in (self.base, self.lid, *leaning):
            self.assertEqual((len(shape.Solids), shape.isValid()), (1, True))

    def test_sizes(self):
        """The inside of the floor is at z = 0 and the middle of the box at x = y = 0."""
        self.assertEqual(box(self.base), [(-70.6, 70.6), (-116.1, 116.1), (-1.6, 59.8)])
        self.assertEqual(box(self.lid), [(-73, 73), (-118.5, 118.5), (-1.6, 18.4)])

    def test_strip_adds_up(self):
        """The two outside lengths are the flat length and the deduction."""
        _, (low, high), (bottom, top) = box(fold.solid(flat.test_strip()))
        self.assertAlmostEqual(high - low + top - bottom, 80 + 2.3, 3)

    def test_volume(self):
        """The sheet's area times its thickness, apart from the folds, where the deduction isn't quite the metal's own length."""
        for part, shape in ((flat.base(), self.base), (flat.lid(), self.lid)):
            area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(part.outline, part.outline[1:] + part.outline[:1]))) / 2
            area -= sum(np.pi * across ** 2 / 4 for *_, across in part.holes)
            area -= sum(Part.Face(Part.makePolygon([Vector(*p, 0) for p in [*cut, cut[0]]])).Area for cut in part.cuts)
            length = sum(np.hypot(f.end[0] - f.start[0], f.end[1] - f.start[1]) for f in part.folds)
            self.assertAlmostEqual(shape.Volume, 1.6 * area + length * (np.pi / 4 * (1.7 ** 2 - 0.1 ** 2) - 1.6 * 1.1), delta=1)

    def test_closed(self):
        lid = check_fit.closed(self.lid, self.base)
        self.assertEqual(box(Part.makeCompound([self.base, lid]))[2], (-1.6, 61.4))
        self.assertLess(self.base.common(lid).Volume, 1e-6)
        self.assertEqual(box(self.base.cut(Part.makeBox(200, 300, 63, Vector(-100, -150, -2))).fuse(lid))[2], (41.4, 61.4))

    def test_screws_run_straight_through(self):
        """Every clearance hole has a tapped hole behind it on the same line."""
        pieces = fold.pieces(flat.base())
        round_faces = [f for shape in pieces.values() for f in shape.Faces if isinstance(f.Surface, Part.Cylinder)
                       and abs(f.Surface.Axis.x) > 0.9 and f.CenterOfMass.z > 5]       # not the bends at the floor
        axes = {d: {(round(c.y, 2), round(c.z, 2), c.x > 0) for f in round_faces if abs(f.Surface.Radius - d / 2) < 1e-6
                    for c in [f.CenterOfMass]} for d in (3.4, 2.5)}
        want = {(y, z, right) for y in (107.1, -107.1) for z in (10.4, 28.4) for right in (True, False)}    # 12 and 30 outside
        self.assertEqual(axes, {3.4: want, 2.5: want})

    def test_cord_holes_are_in_the_folded_wall(self):
        """Both at -x, 12 up from the outside of the floor."""
        found = {(round(c.x), round(c.y, 2), round(c.z, 2)) for f in self.base.Faces if isinstance(f.Surface, Part.Cylinder)
                 and abs(f.Surface.Radius - 6.35 / 2) < 1e-6 for c in [f.CenterOfMass]}
        self.assertEqual(found, {(-70, -5.5, 10.4), (-70, 5.5, 10.4)})

    def test_hook(self):
        """It's 8 x 15, flat in its window until it's bent, and then its end stands out 15 sin 25 degrees."""
        flat_hook, bent = (box(fold.hook(flat.base(), angle)) for angle in (0, 25))
        self.assertEqual(flat_hook, [(69, 70.6), (-4, 4), (13.4, 28.4)])
        self.assertEqual(bent[1], (-4, 4))
        self.assertAlmostEqual(bent[0][1] - 70.6, 15 * np.sin(np.radians(25)), 2)
        self.assertGreater(bent[2][0], 13.4)
        self.assertLess(bent[2][1], 28.5)
        inside = fold.hook(flat.base(), 0)
        self.assertAlmostEqual(inside.common(self.base).Volume, inside.Volume, 3)      # the metal that the cut leaves

    def test_walls_lean_out_at_89_and_in_at_91(self):
        """By 1 in 57 of their height. Each wall's furthest point out and furthest in are both at its top."""
        for part, outside, inside, tall in ((flat.base(), (70.6, 116.1), (69, 114.5), 59.8),
                                            (flat.lid(), (73, 118.5), (71.4, 116.9), 18.4)):
            out, into = fold.pieces(part, 89), fold.pieces(part, 91)
            walls = [name for name in out if not name.startswith(("tab", "floor"))]
            self.assertEqual(len(walls), 4)
            for name in walls:
                axis, lean = "xy".index(name[-1]), tall * np.sin(np.radians(1))
                self.assertAlmostEqual(max(map(abs, box(out[name])[axis])), outside[axis] + lean, delta=0.04)
                self.assertAlmostEqual(min(map(abs, box(into[name])[axis])), inside[axis] - lean, delta=0.04)

    def test_steps_are_the_same_every_time(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            files = []
            for name in ("one", "two"):
                os.mkdir(f"{folder}/{name}")
                fold.save(fold.solid(flat.test_strip()), "Strip", f"{folder}/{name}")
                with open(f"{folder}/{name}/Strip.step", "rb") as file:
                    files.append(file.read())
            self.assertEqual(files[0], files[1])
            self.assertIn(b"FILE_NAME('Strip','2026-01-01T00:00:00'", files[0])
            self.assertNotIn(b"STEP translator", files[0])
            self.assertEqual(box(Part.read(f"{folder}/one/Strip.step")), box(fold.solid(flat.test_strip())))


@unittest.skipUnless(HAS_FREECAD, "needs FreeCAD's Python")
class Measuring(unittest.TestCase):
    """The gaps between a 20 mm cube and some triangles whose distance from it is known."""

    def setUp(self):
        self.cube = check_fit.triangles(Part.makeBox(20, 20, 20))

    def gap(self, *corners):
        return check_fit.gap(np.array([corners], float), self.cube)

    def test_over_a_face(self):
        self.assertAlmostEqual(self.gap((5, 5, 21.5), (9, 5, 21.5), (5, 9, 21.5)), 1.5, delta=0.01)

    def test_a_long_triangle_past_an_edge(self):
        """Its nearest point is in the middle of a 400 mm side, far from any corner."""
        self.assertAlmostEqual(self.gap((220, -180, 10), (-180, 220, 10), (300, 300, 10)), 0, delta=1e-9)
        far, near = 220 + 2 ** 0.5, -180 + 2 ** 0.5
        self.assertAlmostEqual(self.gap((far, near, 10), (near, far, 10), (300, 300, 10)), 2, delta=0.02)

    def test_a_corner_over_the_middle_of_a_triangle(self):
        x = 21 + 1 / 3
        self.assertAlmostEqual(self.gap((3 * x, 0, 0), (0, 3 * x, 0), (0, 0, 3 * x)), 4 / 3 ** 0.5, delta=0.02)

    def test_through_it(self):
        self.assertEqual(self.gap((-50, -50, 10), (80, -50, 10), (10, 90, 10)), 0)
        self.assertEqual(self.gap((10, 10, 19.99), (10, 10, 60), (10, 12, 60)), 0)

    def test_it_never_reads_high(self):
        for x in np.linspace(0, 0.25, 6):
            self.assertLessEqual(self.gap((-9 + x, 3, 20.5), (40 + x, 11, 20.5), (7 + x, 60, 20.5)), 0.5)
            self.assertLessEqual(self.gap((20.4, 10 + x, -7.3), (20.4, 10.1 + x, 33), (30, 40 + x, 10)), 0.4)

    def test_nothing_to_measure_is_an_error(self):
        """Or a missing part would look like plenty of room."""
        some, none = np.array([[(0, 0, 30), (1, 0, 30), (0, 1, 30)]], float), np.zeros((0, 3, 3))
        for mesh, metal in ((none, [self.cube]), (some, []), (some, [none]), (some, [self.cube, none])):
            for measure in (check_fit.gap, check_fit.shadow_gap):
                with self.assertRaises(ValueError):
                    measure(mesh, *metal)

    def test_far_away(self):
        self.assertEqual(self.gap((90, 0, 0), (91, 0, 0), (90, 1, 0)), check_fit.REACH)

    def test_on_the_way_up(self):
        """Something below the cube and beside it misses it, and something under any part of it doesn't."""
        beside = np.array([[(22, 0, -50), (30, 0, -50), (22, 9, -50)]], float)
        small = np.array([[(9, 9, -50), (10, 9, -50), (9, 10, -50)]], float)
        self.assertAlmostEqual(check_fit.shadow_gap(beside, self.cube), 2, delta=0.01)
        self.assertEqual(check_fit.shadow_gap(beside - (4, 0, 0), self.cube), 0)
        self.assertEqual(check_fit.shadow_gap(small, self.cube), 0)


@unittest.skipUnless(HAS_FREECAD, "needs FreeCAD's Python")
class MissingBase(unittest.TestCase):
    def test_says_what_to_run(self):
        with tempfile.TemporaryDirectory() as empty, mock.patch.object(layout, "BASE", empty):
            with self.assertRaises(SystemExit) as stop:
                check_fit.main()
        self.assertIn("python base/make/build.py", str(stop.exception))


@unittest.skipUnless(HAS_FREECAD, "needs FreeCAD's Python")
@unittest.skipUnless(HAS_BASE, "needs base/out: run base/make/build.py, then base/make/export_models.py")
class Fit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keyboard = check_fit.Keyboard()

    def failing(self, keyboard=None, angle=90):
        """The rows that fail, by name."""
        keyboard, box = keyboard or self.keyboard, check_fit.Box()
        return [row.name for row in check_fit.fits(keyboard, angle, box) + check_fit.fixed(keyboard, box) if not row.passes]

    def test_everything_fits(self):
        self.assertEqual(self.failing(), [])

    def test_everything_fits_with_walls_1_degree_out(self):
        self.assertEqual(self.failing(angle=89), [])

    def test_everything_fits_with_walls_1_degree_in(self):
        self.assertEqual(self.failing(angle=91), [])

    def test_keyboard_is_where_the_layout_says(self):
        points = self.keyboard.both.reshape(-1, 3)
        for got, want in zip(points.max(0) - points.min(0), self.keyboard.saved["keyboard"]):
            self.assertAlmostEqual(got, want, places=3)
        self.assertAlmostEqual(points[:, 2].min(), 2 + 1.4, delta=0.1)

    def test_coiled_cables_fit_under_the_keyboard(self):
        """A straight coil 24 thick and 78 long, lying on the pad in each pocket. In the right one it's on the right half's side."""
        pockets = {o.name: o.outline for o in foam.floor()[1]}
        for name, middle in (("left cable", (-5, 98.1)), ("right cable", (5, -13.5))):
            x, y = middle
            seen = [(x + a, y + b) for a, b in ((-39, -12), (39, -12), (39, 12), (-39, 12))]
            area = Part.Face(Part.makePolygon([Vector(*p, 0) for p in [*pockets[name], pockets[name][0]]]))
            for p in seen:
                self.assertLess(area.distToShape(Part.Vertex(*p, 0))[0], 1e-6, name)
            coil = check_fit.triangles(Part.makeCylinder(12, 78, Vector(x - 39, y, 2 + 12), Vector(1, 0, 0)))
            for half in self.keyboard.halves:
                self.assertGreater(check_fit.gap(half[half[..., 2].min(1) < 30], coil), 3, name)

    def finger(self, x, y, across, up):
        """A straight finger, from this high above the metal floor to above the box."""
        return check_fit.triangles(Part.makeCylinder(across / 2, 65 - up, Vector(x, y, up)))

    def test_a_finger_fits_beside_each_hinge(self):
        """18 wide, all the way down to the pad. Its tip has 14 of height over the pad, 8.5 in under the hinge."""
        thumbs = [o.outline for o in foam.floor()[1] if o.name == "thumb"]
        for half, outline, (x, y), side in zip(self.keyboard.halves, thumbs, ((54.7, 18.7), (-53.1, -94.7)), (1, -1)):
            hole = Part.Face(Part.makePolygon([Vector(*p, 0) for p in [*outline, outline[0]]]))
            self.assertLess(Part.Face(Part.Wire(Part.makeCircle(9, Vector(x, y, 0)))).cut(hole).Area, 0.01)
            self.assertGreater(check_fit.gap(half, self.finger(x, y, 18, 2)), 0)
            self.assertTrue(all(abs(wall) - 9 > abs(v) for wall, v in ((69, x), (114.5, y))))

            # straight in towards the hinge, which runs at 50 degrees
            points = check_fit.sample(check_fit.halved(half, 2), 0.25)
            into = np.array([-side * np.sin(np.radians(50)), np.cos(np.radians(50))])
            along = (points[:, :2] - (x, y)) @ into
            across = (points[:, :2] - (x, y)) @ (into[1], -into[0])
            near = (np.abs(across) < 8) & (along > 0) & (along < 30)
            edge = along[near].min()
            self.assertLess(edge, 11)
            self.assertGreaterEqual(points[near & (along < edge + 8.5), 2].min(), 2 + 14)

    def test_a_finger_fits_under_each_front_edge(self):
        """16 wide, down to the top of the foam between the half and whatever is in front of it. Its tip has 14 of height over the
        pad, all the way across the cutout and 12 in."""
        fronts = [o.outline for o in foam.floor()[1] if o.name == "finger"]
        for half, outline, (x, y), before in zip(self.keyboard.halves, fronts, ((-34, 7.3), (34, -104.8)),
                                                 (self.keyboard.halves[1][..., 1].max(), -114.5)):
            self.assertGreater(check_fit.gap(self.keyboard.both, self.finger(x, y, 16, 22)), 0)
            self.assertGreater(y - 8, before)
            left, right, top = min(a for a, _ in outline), max(a for a, _ in outline), max(b for _, b in outline)
            points = check_fit.sample(check_fit.halved(half, 2), 0.25)
            points = points[(points[:, 0] > left) & (points[:, 0] < right)]
            edge = points[:, 1].min()
            self.assertGreater(top - edge, 12)
            self.assertLess(min(b for _, b in outline), edge)
            self.assertGreaterEqual(points[points[:, 1] < top, 2].min(), 2 + 14)

    def test_grommets_that_stand_out_too_far_fail(self):
        """These are much wider too, because nothing of the keyboard is as low as the real ones."""
        with mock.patch.object(check_fit, "GROMMET", (44, 8)):
            self.assertIn("Grommets to the keyboard", self.failing())

    def test_a_hook_as_high_as_the_lid_fails(self):
        for module in (flat, fold):
            patch = mock.patch.object(module, "HOOK", (8, 15, 46))
            patch.start()
            self.addCleanup(patch.stop)
        self.assertEqual(self.failing(), ["Bent hook to the lid"])

    def test_a_box_2_lower_fails(self):
        with mock.patch.object(flat, "INSIDE", (138, 229, 57.8)):
            self.assertEqual(self.failing(), ["Keycaps to the lid's pad"])

    def test_a_box_4_narrower_fails(self):
        with mock.patch.object(flat, "INSIDE", (134, 229, 59.8)):
            self.assertEqual(self.failing(), ["Keyboard to walls", "Keyboard to tabs and screw tips"])

    def test_spacers_2_shorter_fail(self):
        self.assertEqual(self.failing(check_fit.Keyboard(up=20)), ["Thumb keycaps to the floor's pad"])

    def test_one_bad_row_fails_the_whole_check(self):
        good, bad = check_fit.Row("one", 1.5, 1.5), check_fit.Row("two", 1.49, 1.5)
        for name, rows, want in (("fits", [good], 0), ("fits", [good, bad], 1), ("fixed", [bad], 1)):
            both = {"fits": [good], "fixed": [good], name: rows}
            complete = mock.Mock(return_value=mock.Mock(missing=[]))
            with mock.patch.multiple(check_fit, Keyboard=complete, Box=mock.Mock(),
                                     **{k: mock.Mock(return_value=v) for k, v in both.items()}):
                with contextlib.redirect_stdout(io.StringIO()) as said:
                    self.assertEqual(check_fit.main(), want)
                self.assertIn("Doesn't fit: two" if want else "Everything fits", said.getvalue())

    def test_feet_that_moved_fail(self):
        moved = dict(self.keyboard.saved, feet=[[x + 0.3, y] for x, y in self.keyboard.saved["feet"]])
        with mock.patch.object(self.keyboard, "saved", moved):
            self.assertEqual([row.name for row in check_fit.fixed(self.keyboard) if not row.passes], ["Feet off their spacers"])

    def test_a_keyboard_of_another_size_fails(self):
        for i in range(3):
            for change, passes in ((0.09, True), (0.11, False), (-0.11, False)):
                size = list(self.keyboard.saved["keyboard"])
                size[i] += change
                with mock.patch.object(self.keyboard, "saved", dict(self.keyboard.saved, keyboard=size)):
                    self.assertEqual(self.keyboard.size_off() <= check_fit.SAME_SIZE, passes)


@unittest.skipUnless(HAS_FREECAD, "needs FreeCAD's Python")
@unittest.skipUnless(HAS_BASE, "needs base/out: run base/make/build.py, then base/make/export_models.py")
class MissingParts(unittest.TestCase):
    """Copies of base/out with some of its models taken out."""

    def copy(self, folder, *taken):
        for side, name in ((side, name) for side in "LR" for name in layout.NEEDED):
            copy = f"{folder}/out/{side}/{name}"
            os.makedirs(os.path.dirname(copy), exist_ok=True)
            shutil.copyfile(f"{layout.BASE}/out/{side}/{name}", copy)
        for side, name, footprint, model, count in taken:
            self.assertEqual(without(f"{folder}/out/{side}/models/{name}.glb", footprint, model), count)

    def test_measuring_keeps_the_old_layout_if_a_part_is_missing(self):
        """Then the whole build stops, because it stops at the first step that fails."""
        with tempfile.TemporaryDirectory() as folder:
            self.copy(folder, ("L", "thumb_plinth", "S", "", 2))
            with open(f"{folder}/layout.json", "w") as file:
                file.write("old")
            done = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import layout; "
                                   "layout.BASE = layout.HERE = sys.argv[2]; layout.main()", MAKE, folder],
                                  capture_output=True, text=True)
            with open(f"{folder}/layout.json") as file:
                self.assertEqual(file.read(), "old")
        self.assertEqual(done.returncode, 1)
        self.assertIn("left half: 16 of 18 keycaps, with none on", done.stderr)
        self.assertIn("export_models.py", done.stderr)

    def test_measuring_a_whole_keyboard_saves_it(self):
        """And it comes out as it is in the repo."""
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.object(layout, "HERE", folder), contextlib.redirect_stdout(io.StringIO()) as said:
                layout.main()
            with open(f"{folder}/layout.json") as new, open(os.path.join(MAKE, "layout.json")) as old:
                self.assertEqual(new.read(), old.read())
        self.assertIn("both halves, stowed: 130.7 x 221.6 x 52.6", said.getvalue())

    def check(self, *taken):
        """What's said to be missing, how far off the size is, and what the whole check says and returns.
        taken is the half, the file, the start of the footprint's name and of the model's, and how many that should take out."""
        with tempfile.TemporaryDirectory() as folder:
            self.copy(folder, *taken)
            with mock.patch.object(layout, "BASE", folder):
                keyboard = check_fit.Keyboard()
            with mock.patch.object(check_fit, "Keyboard", return_value=keyboard):
                with contextlib.redirect_stdout(io.StringIO()) as said:
                    result = check_fit.main()
        return keyboard.missing, keyboard.size_off(), result, said.getvalue()

    def test_nothing_missing(self):
        self.assertEqual(check_fit.Keyboard().missing, [])

    def test_all_keycaps(self):
        missing, size_off, result, said = self.check(*((side, f"{board}_plinth", "S", "", count) for side in "LR"
                                                       for board, count in (("main", 16), ("thumb", 2))))
        self.assertEqual([line.split(",")[0] for line in missing], ["left half: 0 of 18 keycaps", "right half: 0 of 18 keycaps"])
        self.assertAlmostEqual(size_off, 52.567 - 41.19, delta=0.01)
        self.assertEqual(result, 1)
        for line in missing:
            self.assertIn(line, said)

    def test_one_keycap_in_the_middle(self):
        missing, size_off, result, said = self.check(("R", "main_plinth", "S410", "", 1))
        self.assertEqual(missing, ["right half: 17 of 18 keycaps, with none on S410"])
        self.assertLess(size_off, 0.001)                # so only the count finds it
        self.assertEqual(result, 1)
        self.assertIn(missing[0], said)

    def test_controller(self):
        """The battery is part of the same footprint, so its name is still there."""
        missing, _, result, said = self.check(("L", "main_parts", "U201", "Open CASCADE", 1))
        self.assertEqual(missing, ["left half: 0 of 1 controller"])
        self.assertEqual(result, 1)
        self.assertIn(missing[0], said)

    def test_jacks_and_a_switch(self):
        missing, _, result, _ = self.check(("L", "main_parts", "J201", "", 1), ("L", "thumb_parts", "J301", "", 1),
                                           ("R", "main_parts", "J402", "", 1), ("R", "thumb_parts", "S523", "Choc", 1))
        self.assertEqual(missing, ["left half: 0 of 1 battery jack", "left half: 0 of 1 thumb jack",
                                   "right half: 17 of 18 switches, with none under the keycap on S523",
                                   "right half: 0 of 1 main audio jack"])
        self.assertEqual(result, 1)


if __name__ == "__main__":
    unittest.main()
