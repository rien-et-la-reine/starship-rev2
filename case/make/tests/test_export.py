# SPDX-License-Identifier: CC-BY-SA-4.0
"""Checks the foam, the DXF files and the PDFs, from the files themselves.

python -m unittest discover case/make/tests. The PDFs need matplotlib and one DXF test needs FreeCAD, so use FreeCAD's Python for
everything.
"""
import importlib.util
import itertools
import json
import math
import os
import re
import shutil
import sys
import tempfile
import unittest
import warnings
import zlib
from typing import NamedTuple
from unittest import mock

MAKE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, MAKE)
sys.path.append(os.path.join(MAKE, "..", "..", "base", "make"))         # last, because it has a sizes.py too
import export
import flat
import foam
import sizes

WORDS = "Print at 100%, not fit to page. Check that this bar is 100 mm."
HAS_FREECAD = bool(shutil.which("freecadcmd", path=os.path.dirname(sys.executable)))
MM = 25.4 / 72              # in a PDF point


def span(points):
    return tuple(round(max(p[i] for p in points) - min(p[i] for p in points), 3) for i in (0, 1))


def to_edge(p, a, b):
    ab, ap = (b[0] - a[0], b[1] - a[1]), (p[0] - a[0], p[1] - a[1])
    share = max(0, min(1, (ap[0] * ab[0] + ap[1] * ab[1]) / ((ab[0] ** 2 + ab[1] ** 2) or 1)))
    return math.dist(p, (a[0] + ab[0] * share, a[1] + ab[1] * share))


def edges(outline):
    return list(zip(outline, outline[1:] + outline[:1]))


def area(outline):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in edges(outline)) / 2


def within(p, outline):
    crossed = [a[0] + (p[1] - a[1]) / (b[1] - a[1]) * (b[0] - a[0]) for a, b in edges(outline) if (a[1] > p[1]) != (b[1] > p[1])]
    return sum(x > p[0] for x in crossed) % 2 == 1


def between(one, other):
    """The distance between two outlines that don't cross."""
    return min(to_edge(p, *e) for a, b in ((one, other), (other, one)) for p in a for e in edges(b))


def ring(x, y, across):
    return [(x + across / 2 * math.cos(math.radians(k)), y + across / 2 * math.sin(math.radians(k))) for k in range(0, 360, 2)]


def drawn(opening):
    return opening.outline or ring(*opening.circle)


class Foam(unittest.TestCase):
    def setUp(self):
        self.outline, self.openings = foam.floor()

    def test_floor_size(self):
        self.assertEqual(span(self.outline), (137.4, 228.4))
        self.assertAlmostEqual(max(x for x, _ in self.outline), 68.7)
        self.assertAlmostEqual(max(y for _, y in self.outline), 114.2)

    def test_notch_at_each_corner(self):
        want = {(sx * x, sy * y) for x, y in ((66.2, 114.2), (66.2, 98.2), (68.7, 98.2)) for sx in (1, -1) for sy in (1, -1)}
        self.assertEqual({p for p in self.outline if abs(p[1]) > 12}, want)
        self.assertEqual(len(self.outline), 16)
        self.assertAlmostEqual(area(self.outline), 137.4 * 228.4 - 4 * 16 * 2.5 - 24 * 11.7)    # positive: it runs anticlockwise

    def test_knot_pocket(self):
        """Open to the edge, and behind both grommets."""
        self.assertEqual([p for p in self.outline if abs(p[1]) <= 12], [(-68.7, 12), (-57, 12), (-57, -12), (-68.7, -12)])
        pocket = [(-69, -12), (-57, -12), (-57, 12), (-69, 12)]
        self.assertGreaterEqual(min(between(pocket, drawn(o)) for o in self.openings), 3.5)
        self.assertLess(5.5 + sizes.GROMMET[0] / 2, 12)

    def test_floor_pad(self):
        """In one piece under the whole floor foam, with only the spacers' holes."""
        outline, holes = foam.floor_pad()
        self.assertEqual(span(outline), (137.4, 228.4))
        self.assertAlmostEqual(area(outline), 137.4 * 228.4 - 4 * 16 * 2.5)
        self.assertLessEqual(set(outline), set(self.outline))
        self.assertEqual(holes, [o.circle for o in self.openings if o.circle])

    def test_foam_is_level_with_the_spacers(self):
        self.assertEqual(sizes.PAD + 2 * sizes.FOAM_LAYER, sizes.SPACER[1])

    def test_lid_pad(self):
        """Over the whole keyboard, and clear of the base's walls when the lid is pushed to one side and they lean in."""
        pad = foam.lid_pad()
        across, along = span(pad)
        self.assertAlmostEqual(area(pad), across * along)
        with open(os.path.join(MAKE, "layout.json")) as file:
            keyboard = json.load(file)["keyboard"]
        self.assertGreater(across, keyboard[0])
        self.assertGreater(along, keyboard[1])
        lean = 59.8 * math.sin(math.radians(1))
        for size, inside in ((across, 138), (along, 229)):
            self.assertGreater(inside / 2 - lean - sizes.LID_ROOM - size / 2, 0.5)
        self.assertLess(across / 2, 138 / 2 - sizes.TAB_ROOM - sizes.SHEET)                     # inside the tabs,
        self.assertGreater(59.8 - sizes.PAD, sizes.TAB_START + sizes.TAB[1] - sizes.SHEET + 5)  # and well above them

    def test_notches_clear_the_tabs_and_screws(self):
        tab_face = 138 / 2 - sizes.TAB_ROOM - sizes.SHEET
        screw_tip = 138 / 2 + sizes.SHEET - 4                               # M3 x 4, from outside the long wall
        self.assertLess(66.2, min(tab_face, screw_tip))
        self.assertLess(98.2, 229 / 2 + sizes.SHEET - sizes.TAB[0])

    def test_openings(self):
        self.assertEqual([o.name for o in self.openings], ["spacer"] * 6 + ["thumb"] * 2 + ["leg"] * 2
                         + ["left cable", "right cable"] + ["finger"] * 2)
        with open(os.path.join(MAKE, "layout.json")) as file:
            saved = json.load(file)
        self.assertEqual([o.circle for o in self.openings[:6]], [(x, y, 12.4) for x, y in saved["feet"]])
        self.assertEqual([[list(p) for p in o.outline] for o in self.openings[8:10]], saved["legs"])
        for o, thumb in zip(self.openings[6:8], saved["thumbs"]):           # joined to the finger cutout by the hinge
            self.assertTrue(all(within(p, o.outline) or min(to_edge(p, *e) for e in edges(o.outline)) < 1e-5 for p in thumb))
            self.assertGreater(area(o.outline), area([tuple(p) for p in thumb]) + 300)

    def test_cable_pockets(self):
        """Only the corners that stick out are rounded, so a pocket is never bigger than its shape in sizes.py."""
        left, right = (o.outline for o in self.openings[10:12])
        for pocket, shape, size in ((left, sizes.LEFT_CABLE, (111, 60.2)), (right, sizes.RIGHT_CABLE, (84, 34))):
            self.assertEqual(span(pocket), size)
            self.assertTrue(all(within(p, shape) or min(to_edge(p, *e) for e in edges(shape)) < 1e-5 for p in pocket))
        self.assertAlmostEqual(area(right), 84 * 34 - (4 - math.pi) * 9, delta=0.2)     # positive, so it runs anticlockwise
        for corner in ((-17, 86), (-5, 86), (37, 86), (42, 85), (37, 90)):           # foam that sticks into the pocket
            self.assertIn(corner, left)

    def test_foam_around_the_cable_pockets(self):
        """At least 3.5 mm to every other opening, to each other and to the edge."""
        shapes = [drawn(o) for o in self.openings]
        for k in (10, 11):
            others = shapes[:k] + shapes[k + 1:] + [self.outline]
            self.assertGreaterEqual(min(between(shapes[k], other) for other in others), 3.5)

    def test_foam_around_the_finger_cutouts(self):
        """At least 3.5 mm to the spacers, legs, cables, knots and edge. The ones by the hinges open into the thumbs' openings."""
        front = [o.outline for o in self.openings[12:]]
        others = [drawn(o) for o in self.openings[:6] + self.openings[8:12]] + [self.outline]
        for shape in front + [foam.softened(corners, sizes.FINGER_CORNER) for corners in sizes.HINGE_FINGERS]:
            self.assertGreaterEqual(min(between(shape, other) for other in others), 3.5)
        for o, shape in zip(self.openings[6:8], sizes.HINGE_FINGERS):
            self.assertGreaterEqual(min(between(o.outline, other) for other in others), 3.5)
            outer = [p for p in foam.softened(shape, sizes.FINGER_CORNER) if p in o.outline]
            self.assertGreater(len(outer), 10)                              # its rounded corners are in the joined outline

    def test_joined(self):
        """Two squares that overlap, whichever corner each one starts at."""
        one, other = [(0, 0), (4, 0), (4, 4), (0, 4)], [(3, 1), (7, 1), (7, 3), (3, 3)]
        want = [(4, 1), (7, 1), (7, 3), (4, 3), (4, 4), (0, 4), (0, 0), (4, 0)]
        for i, k in itertools.product(range(4), repeat=2):
            for a, b in ((one[i:] + one[:i], other[k:] + other[:k]), (other[k:] + other[:k], one[i:] + one[:i])):
                got = foam.joined(a, b)
                self.assertEqual(got[got.index((4, 1)):] + got[:got.index((4, 1))], want)
        with self.assertRaises(ValueError):
            foam.joined(one, [(10, 0), (11, 0), (11, 1)])

    def test_at_least_2_mm_of_foam_everywhere(self):
        shapes = [drawn(o) for o in self.openings]
        for shape in shapes:
            self.assertTrue(all(within(p, self.outline) for p in shape))
        for one, other in itertools.combinations(shapes, 2):
            self.assertFalse(within(one[0], other) or within(other[0], one))
        self.assertGreaterEqual(min(between(a, b) for a, b in itertools.combinations(shapes + [self.outline], 2)), 2.0)

    def test_strips(self):
        """From the top of the floor foam to 48 up, so nothing is left open behind the hook."""
        self.assertEqual(sizes.STRIP[1:], (22, 48))
        self.assertEqual(sizes.STRIP[1], sizes.PAD + 2 * sizes.FOAM_LAYER)
        self.assertGreater(sizes.STRIP[2], sizes.HOOK[2] - sizes.SHEET)
        self.assertEqual([tuple(strip[1:]) for strip in foam.strips()], [(195, 26), (104, 26)])

    def test_strips_clear_the_keyboard_without_openings(self):
        """The ports are inside the keyboard's outer size, so plain strips clear them too."""
        with open(os.path.join(MAKE, "layout.json")) as file:
            across, along, _ = json.load(file)["keyboard"]
        self.assertGreater(138 / 2 - sizes.STRIP[0], across / 2)
        self.assertGreater(229 / 2 - sizes.STRIP[0], along / 2)


def pairs(path):
    with open(path, encoding="ascii") as file:
        lines = file.read().splitlines()
    return [(int(code), value) for code, value in zip(lines[::2], lines[1::2])]


def sections(path):
    found, name = {}, None
    everything = pairs(path)
    for (code, value), (_, following) in zip(everything, everything[1:] + [(0, "")]):
        if (code, value) == (0, "SECTION"):
            name = following
            found[name] = []
        elif (code, value) == (0, "ENDSEC"):
            name = None
        elif name:
            found[name].append((code, value))
    return found


def records(section):
    found = []
    for code, value in section:
        if code == 0:
            found.append([])
        if found:
            found[-1].append((code, value))
    return found


def value(record, code):
    return next(v for c, v in record if c == code)


def vertices(record):
    """An LWPOLYLINE's points, each with its bulge."""
    found = []
    for code, v in record:
        if code == 10:
            found.append([float(v), None, 0.0])
        elif code == 20:
            found[-1][1] = float(v)
        elif code == 42:
            found[-1][2] = float(v)
    return found


def followed(points):
    """The line through some points with bulges, with each arc in small pieces. A positive bulge turns anticlockwise."""
    path = []
    for (ax, ay, bulge), (bx, by, _) in zip(points, points[1:] + points[:1]):
        path.append((ax, ay))
        if bulge:
            turn = 4 * math.atan(bulge)
            chord = complex(bx - ax, by - ay)
            center = complex(ax, ay) + chord / 2 + chord * 1j / (2 * math.tan(turn / 2))
            for k in range(1, 90):
                spoke = (complex(ax, ay) - center) * complex(math.cos(turn * k / 90), math.sin(turn * k / 90))
                path.append(((center + spoke).real, (center + spoke).imag))
    return path


def read_by_freecad(path):
    """The size and the joined-up wires of a DXF, from FreeCAD's importer."""
    import find_freecad  # noqa: F401
    import FreeCAD
    warnings.filterwarnings("ignore", "FemMigrateApp", ImportWarning)       # an import hook FreeCAD leaves behind
    import Import
    import Part
    # our own settings, because Draft layers need FreeCAD's window and the user's settings could change the scale
    parent, group = "User parameter:BaseApp/Preferences", "CaseTest"
    FreeCAD.ParamGet(f"{parent}/{group}").SetBool("dxfUseDraftVisGroups", False)
    doc = FreeCAD.newDocument()
    try:
        Import.readDXF(path, doc.Name, True, f"{parent}/{group}")
        edges = [e for o in doc.Objects for e in o.Shape.Edges]
        box = Part.Compound(edges).BoundBox
        return (box.XLength, box.YLength), [Part.Wire(run) for run in Part.sortEdges(edges)]
    finally:
        FreeCAD.closeDocument(doc.Name)
        FreeCAD.ParamGet(parent).RemGroup(group)


class Dxf(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.flats = [flat.base(), flat.lid(), flat.test_strip()]
        cls.paths = {f.name: f"{folder.name}/{f.name}.dxf" for f in cls.flats}
        for f in cls.flats:
            export.dxf(cls.paths[f.name], *export.cuts(f))
        cls.paths["Foam_floor"] = f"{folder.name}/Foam_floor.dxf"
        export.dxf(cls.paths["Foam_floor"], *foam.cuts())
        cls.sizes = {"Case_base": (259.4, 350.4), "Case_lid": (181.4, 272.4), "Fold_test": (40, 80), "Foam_floor": (137.4, 228.4)}

    def entities(self, name, kind):
        return [r for r in records(sections(self.paths[name])["ENTITIES"]) if r[0][1] == kind]

    def test_header_says_mm(self):
        for path in self.paths.values():
            header = sections(path)["HEADER"]
            after = {v: header[i + 1] for i, (code, v) in enumerate(header) if code == 9}
            self.assertEqual(after["$ACADVER"], (1, "AC1015"))
            self.assertEqual(after["$INSUNITS"], (70, "4"))
            self.assertEqual(after["$MEASUREMENT"], (70, "1"))

    def test_only_closed_loops_and_circles_on_one_layer(self):
        """So no fold lines, which a shop would cut."""
        for path in self.paths.values():
            for record in records(sections(path)["ENTITIES"]):
                self.assertIn(record[0][1], ("LWPOLYLINE", "CIRCLE"))
                self.assertEqual(value(record, 8), "CUT")
                if record[0][1] == "LWPOLYLINE":
                    self.assertEqual(value(record, 70), "1")
                    self.assertEqual(int(value(record, 90)), len(vertices(record)))

    def test_outline_slots_and_holes(self):
        for part in self.flats:
            outline, *slots = [vertices(r) for r in self.entities(part.name, "LWPOLYLINE")]
            self.assertEqual(len(slots), len(part.slots) + len(part.cuts))
            slots, others = slots[:len(part.slots)], slots[len(part.slots):]
            self.assertEqual([[(x, y) for x, y, _ in cut] for cut in others], part.cuts)
            self.assertFalse(any(bulge for cut in others for *_, bulge in cut))
            self.assertEqual(span(outline), self.sizes[part.name])
            self.assertEqual(len(outline), len(part.outline))
            self.assertFalse(any(bulge for _, _, bulge in outline))
            for (x, y, length, angle), slot in zip(part.slots, slots):
                path = followed(slot)
                along = (math.cos(math.radians(angle)), math.sin(math.radians(angle)))
                turned = [((px - x) * along[0] + (py - y) * along[1], (py - y) * along[0] - (px - x) * along[1]) for px, py in path]
                for got, want in zip((min(u for u, _ in turned), max(u for u, _ in turned), min(v for _, v in turned),
                                      max(v for _, v in turned)), (-length / 2, length / 2, -0.6, 0.6)):
                    self.assertAlmostEqual(got, want, places=4)
                self.assertAlmostEqual(area(path), (length - 1.2) * 1.2 + math.pi * 0.36, places=2)     # round ends, not hollow ones
            circles = [(float(value(r, 10)), float(value(r, 20)), 2 * float(value(r, 40))) for r in self.entities(part.name, "CIRCLE")]
            self.assertEqual(circles, part.holes)

    def test_strip_hanging_hole(self):
        outline = [p[:2] for p in vertices(self.entities("Fold_test", "LWPOLYLINE")[0])]
        hole, = self.entities("Fold_test", "CIRCLE")
        x, y, radius = (float(value(hole, code)) for code in (10, 20, 40))
        self.assertEqual((x, y, radius), (0, 34, 1.25))
        self.assertAlmostEqual(min(to_edge((x, y), *edge) for edge in edges(outline)), 6)

    def test_floor_foam(self):
        outline, *openings = [vertices(r) for r in self.entities("Foam_floor", "LWPOLYLINE")]
        circles = self.entities("Foam_floor", "CIRCLE")
        self.assertEqual(span(outline), (137.4, 228.4))
        self.assertEqual((len(openings), len(circles)), (8, 6))
        self.assertEqual({float(value(r, 40)) for r in circles}, {6.2})

    def test_handles_and_owners(self):
        """A strict reader wants the tables, blocks and root dictionary, a handle on everything and no dead links."""
        for path in self.paths.values():
            found = sections(path)
            self.assertEqual(list(found), ["HEADER", "CLASSES", "TABLES", "BLOCKS", "ENTITIES", "OBJECTS"])
            tables = records(found["TABLES"])
            self.assertEqual([value(r, 2) for r in tables if r[0][1] == "TABLE"],
                             ["VPORT", "LTYPE", "LAYER", "STYLE", "VIEW", "UCS", "APPID", "DIMSTYLE", "BLOCK_RECORD"])
            self.assertEqual([value(r, 2) for r in tables if r[0][1] == "LAYER"], ["0", "CUT"])
            everything = [r for name in ("TABLES", "BLOCKS", "ENTITIES", "OBJECTS") for r in records(found[name]) if r[0][1] != "ENDTAB"]
            handles = [value(r, 105 if r[0][1] == "DIMSTYLE" else 5) for r in everything]
            self.assertEqual(len(handles), len(set(handles)))
            links = {v for r in everything for code, v in r if code in (330, 340, 350)} - {"0"}
            self.assertLessEqual(links, set(handles))
            seed = next(found["HEADER"][i + 1][1] for i, pair in enumerate(found["HEADER"]) if pair == (9, "$HANDSEED"))
            self.assertGreater(int(seed, 16), max(int(h, 16) for h in handles))

    @unittest.skipUnless(HAS_FREECAD, "needs FreeCAD's Python")
    def test_freecad_reads_them_at_the_right_size(self):
        """FreeCAD's own reader, which is C++ and shares nothing with our writer."""
        for name, path in self.paths.items():
            loops = len(self.entities(name, "LWPOLYLINE")) + len(self.entities(name, "CIRCLE"))
            box, wires = read_by_freecad(path)
            for got, want in zip(box, self.sizes[name]):
                self.assertAlmostEqual(got, want, places=3)
            self.assertEqual((len(wires), all(w.isClosed() for w in wires)), (loops, True), name)

    @unittest.skipUnless(HAS_FREECAD, "needs FreeCAD's Python")
    def test_freecad_goes_by_the_units_in_the_file(self):
        """The same file marked as inches comes out 25.4 times as big, so the size above does depend on the header."""
        with open(self.paths["Fold_test"]) as file:
            text = file.read()
        with tempfile.TemporaryDirectory() as folder:
            with open(f"{folder}/inches.dxf", "w") as file:
                file.write(text.replace("$INSUNITS\n70\n4\n", "$INSUNITS\n70\n1\n"))
            self.assertAlmostEqual(read_by_freecad(f"{folder}/inches.dxf")[0][0], 40 * 25.4, places=3)


class Line(NamedTuple):
    points: list            # in mm from the page's bottom left corner
    dashed: bool
    clip: tuple             # left, bottom, right and top of the part of the page it shows in


class Page(NamedTuple):
    size: tuple
    lines: list
    words: str


def read_pdf(path):
    """Each page's size, lines and words, worked out from the PDF's own drawing commands."""
    with open(path, "rb") as file:
        data = file.read()
    objects = {int(n): body for n, body in re.findall(rb"(?ms)^(\d+) 0 obj\n(.*?)\nendobj", data)}
    kids = next(body for body in objects.values() if b"/Type /Pages" in body)
    pages = []
    for n in re.findall(rb"(\d+) 0 R", re.search(rb"/Kids \[(.*?)\]", kids, re.S)[1]):
        body = objects[int(n)]
        assert b"/UserUnit" not in body and b"/Rotate" not in body
        x0, y0, x1, y1 = map(float, re.search(rb"/MediaBox \[(.*?)\]", body)[1].split())
        stream = objects[int(re.search(rb"/Contents (\d+) 0 R", body)[1])].split(b"stream\n", 1)[1]
        drawing = zlib.decompressobj().decompress(stream).decode("latin-1")
        pages.append(Page(((x1 - x0) * MM, (y1 - y0) * MM), *follow_drawing(drawing)))
    return pages


def follow_drawing(text):
    state = {"at": (1, 0, 0, 1, 0, 0), "dashed": False, "clip": (-math.inf, -math.inf, math.inf, math.inf)}
    saved, stack, path, lines, words, clipping = [], [], [], [], [], False

    def at(x, y):
        a, b, c, d, e, f = state["at"]
        return ((a * x + c * y + e) * MM, (b * x + d * y + f) * MM)

    for token in re.findall(r"\((?:\\.|[^\\)])*\)|[\[\]]|[^\s\[\]()]+", text):
        if token[0] in "([]/" or re.fullmatch(r"[-+.\d]+", token):
            stack.append(token)
            continue
        numbers = [float(t) for t in stack if re.fullmatch(r"[-+.\d]+", t)]
        if token == "q":
            saved.append(dict(state))
        elif token == "Q":
            state = saved.pop()
        elif token == "cm":
            a, b, c, d, e, f = numbers
            A, B, C, D, E, F = state["at"]
            state["at"] = (a * A + b * C, a * B + b * D, c * A + d * C, c * B + d * D, e * A + f * C + E, e * B + f * D + F)
        elif token == "d":
            state["dashed"] = len(numbers) > 1
        elif token == "m":
            path.append([at(*numbers)])
        elif token in ("l", "c"):
            path[-1].append(at(*numbers[-2:]))
        elif token == "re":
            x, y, w, h = numbers
            path.append([at(x, y), at(x + w, y), at(x + w, y + h), at(x, y + h)])
        elif token == "W":
            clipping = True
        elif token in ("S", "s", "f", "B", "b", "n"):
            if clipping:
                xs, ys = zip(*path[0])
                old = state["clip"]
                state["clip"] = (max(old[0], min(xs)), max(old[1], min(ys)), min(old[2], max(xs)), min(old[3], max(ys)))
            elif token != "n":
                lines += [Line(points, state["dashed"], state["clip"]) for points in path]
            path, clipping = [], False
        elif token == "BT":
            words.append("")
        elif token in ("Tj", "TJ"):
            words[-1] += "".join(re.sub(r"\\(.)", r"\1", t[1:-1]) for t in stack if t[0] == "(")
        stack = []
    return lines, "\n".join(words)


@unittest.skipUnless(importlib.util.find_spec("matplotlib"), "needs matplotlib, which FreeCAD's Python has")
class Pdf(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.flats = [flat.base(), flat.lid(), flat.test_strip()]
        export.template(f"{folder.name}/template.pdf")
        export.mockup(f"{folder.name}/mockup.pdf", cls.flats)
        cls.template, cls.mockup = (read_pdf(f"{folder.name}/{name}.pdf") for name in ("template", "mockup"))

    def test_page_size_and_words(self):
        for page in self.template + self.mockup:
            for got, want in zip(page.size, (210, 279)):
                self.assertAlmostEqual(got, want, places=2)
            self.assertIn(WORDS, page.words)

    def test_bar_is_100_mm(self):
        for page in self.template + self.mockup:
            bars = [line.points for line in page.lines
                    if len(line.points) == 2 and line.points[0][1] == line.points[1][1] and line.points[0][1] < 20]
            self.assertEqual(len(bars), 1)
            self.assertAlmostEqual(abs(bars[0][1][0] - bars[0][0][0]), 100, places=3)

    def test_everything_drawn_is_10_mm_from_the_edge(self):
        for page in self.template + self.mockup:
            for line in page.lines:
                xs, ys = zip(*line.points)
                self.assertGreaterEqual(max(min(xs), line.clip[0]), 10 - 1e-3)
                self.assertGreaterEqual(max(min(ys), line.clip[1]), 10 - 1e-3)
                self.assertLessEqual(min(max(xs), line.clip[2]), 200 + 1e-3)
                self.assertLessEqual(min(max(ys), line.clip[3]), 269 + 1e-3)

    def assert_drawn(self, page, outline):
        """The outline is on the page at its real size, moved but not turned or stretched."""
        low = [min(p[i] for p in outline) for i in (0, 1)]
        want = [(x - low[0], y - low[1]) for x, y in outline]
        for line in page.lines:
            if len(line.points) < 4:
                continue
            left, bottom = min(x for x, _ in line.points), min(y for _, y in line.points)
            got = [(x - left, y - bottom) for x, y in line.points]
            if all(min(math.dist(p, q) for q in got) < 0.01 for p in want) and all(
                    min(to_edge(p, *e) for e in edges(want)) < 0.01 for p in got):
                return (left - low[0], bottom - low[1])
        self.fail(f"no {span(outline)} outline on the page")

    def test_template_is_full_size(self):
        floor, _, _, *strips = self.template
        outline, openings = foam.floor()
        moved = [self.assert_drawn(floor, outline)] + [self.assert_drawn(floor, o.outline) for o in openings if o.outline]
        for place in moved[1:]:
            self.assertLess(math.dist(place, moved[0]), 0.01)
        circles = [line.points for line in floor.lines if span(line.points) == (12.4, 12.4)]
        middles = [((min(x for x, _ in c) + max(x for x, _ in c)) / 2, (min(y for _, y in c) + max(y for _, y in c)) / 2) for c in circles]
        self.assertEqual(len(circles), 6)
        for o in openings[:6]:
            want = (o.circle[0] + moved[0][0], o.circle[1] + moved[0][1])
            self.assertLess(min(math.dist(want, middle) for middle in middles), 0.01)
        self.assertEqual(len(strips), 2)
        for page, (_, length, height) in zip(strips, foam.strips()):
            self.assert_drawn(page, [(0, 0), (height, 0), (height, length), (0, length)])

    def test_pads_are_full_size(self):
        """A page for each, with its name, and no openings but the spacers'."""
        for page, name, outline, holes in zip(self.template[1:3], ("floor pad", "lid pad"), (foam.floor_pad()[0], foam.lid_pad()),
                                              (foam.floor_pad()[1], [])):
            place = self.assert_drawn(page, outline)
            self.assertIn(name, page.words.split("\n"))
            self.assertIn("2 mm thick", page.words)
            shapes = [line.points for line in page.lines if len(line.points) > 3]
            middles = [[(min(v) + max(v)) / 2 for v in zip(*points)] for points in shapes if span(points) == (12.4, 12.4)]
            self.assertEqual((len(shapes), len(middles)), (1 + len(holes), len(holes)))
            for x, y, _ in holes:
                self.assertLess(min(math.dist((x + place[0], y + place[1]), middle) for middle in middles), 0.01)

    def test_floor_page_says_its_size(self):
        self.assertIn("The whole shape is 137.4 x 228.4 mm.", self.template[0].words)
        self.assertEqual(sum(span(line.points) == (137.4, 228.4) for line in self.template[0].lines), 1)

    def test_template_labels(self):
        words = self.template[0].words.split("\n")
        self.assertEqual([words.count(name) for name in ("spacer", "thumb", "leg", "tab", "left cable", "right cable", "knots",
                                                         "finger")], [6, 2, 2, 4, 1, 1, 1, 4])

    def test_template_says_where_the_left_half_goes(self):
        """In the foam itself, clear of every opening, so it isn't cut off."""
        self.assertIn("left half at the top", self.template[0].words.split("\n"))
        with mock.patch.object(export, "save") as save:
            export.template("")
        floor = save.call_args.args[1][0]
        label, = (text for text in floor.texts if text.get_text() == "left half at the top")
        outline, openings = foam.floor()
        x, y = label.get_position()[0] - 105, label.get_position()[1] - 34 - max(y for _, y in outline)
        self.assertEqual(label.get_rotation(), 90)
        words = [(x + a, y + b) for a, b in ((-2, -18), (2, -18), (2, 18), (-2, 18))]
        self.assertGreater(min(between(words, drawn(o)) for o in openings), 2)
        self.assertFalse(any(within((x, y), drawn(o)) for o in openings))
        self.assertGreater(min(y for _, y in openings[6].outline), 0)     # the left thumb's opening is at that end

    def test_every_sheet_is_labelled(self):
        found = [re.search(r"(\w+), row (\d) of (\d), column (\d) of (\d)", page.words).groups() for page in self.mockup]
        want = [(name, str(row), str(rows), str(column), str(columns))
                for name, rows, columns in (("Case_base", 2, 2), ("Case_lid", 1, 2), ("Fold_test", 1, 1))
                for row in range(1, rows + 1) for column in range(1, columns + 1)]
        self.assertEqual(found, want)

    def test_sheets_join_up(self):
        """Put side by side with 10 mm overlaps, the sheets' windows show the whole pattern in the right place, with its cuts and holes."""
        for part in self.flats:
            shown, folds = set(), set()
            pages = [page for page in self.mockup if f"{part.name}, row" in page.words]
            lid = part.name == "Case_lid"                   # drawn a quarter turn round, to fit on two sheets

            def turned(x, y):
                return (-y, x) if lid else (x, y)
            outline = [turned(*p) for p in part.outline + [p for cut in part.cuts for p in cut]]
            holes = {turned(x, y): across for x, y, across in part.holes}
            for page in pages:
                row, rows, column, columns = map(int, re.search(r"row (\d) of (\d), column (\d) of (\d)", page.words).groups())
                left, bottom, right, top = next(line.clip for line in page.lines if line.dashed)
                wide, high = right - left - 10, top - bottom - 10
                # where the pattern's middle is on this page, if the windows are centered on it
                middle = ((left + right) / 2 + ((columns + 1) / 2 - column) * wide, (bottom + top) / 2 + (row - (rows + 1) / 2) * high)
                solid = [p for line in page.lines if not line.dashed for p in line.points]
                for i, (x, y) in enumerate(outline):
                    at = (x + middle[0], y + middle[1])
                    if left < at[0] < right and bottom < at[1] < top:
                        self.assertLess(min(math.dist(at, p) for p in solid), 0.01, (part.name, row, column))
                        shown.add(i)
                for (x, y), across in list(holes.items()):
                    for points in (line.points for line in page.lines if not line.dashed and span(line.points) == (across, across)):
                        if math.dist([(min(v) + max(v)) / 2 for v in zip(*points)], (x + middle[0], y + middle[1])) < 0.01:
                            holes.pop((x, y), None)
                dashed = [line for line in page.lines if line.dashed]
                for fold in part.folds:
                    ends = [(x + middle[0], y + middle[1]) for x, y in (turned(*fold.start), turned(*fold.end))]
                    if any(all(to_edge(p, *ends) < 0.01 for p in line.points) for line in dashed):
                        folds.add(fold.name)
            self.assertEqual((len(shown), holes), (len(outline), {}))
            self.assertEqual(folds, {fold.name for fold in part.folds})


if __name__ == "__main__":
    unittest.main()
