# SPDX-License-Identifier: CC-BY-SA-4.0
"""Writes the DXF files for the laser cutter, and the full-size PDFs for cutting by hand.

FreeCAD's Python: export.py <folder to save in>. Only the PDFs need it, for matplotlib.
"""
import math
import os
import sys

import flat as patterns
import foam
from sizes import FOAM_LAYER, HINGE_FINGERS, KNOTS, LEFT_CABLE, PAD, SLOT_WIDTH, STRIP, STRIP_FROM_CORNER, TAB_NOTCH

LAYER = "CUT"

PAGE = (210, 279)           # the PDFs' pages, which fit on both A4 and Letter
WORDS = "Print at 100%, not fit to page. Check that this bar is 100 mm."
WINDOW = (16, 42, 178, 221) # the part of a mockup sheet that shows the pattern: left, bottom, width and height
OVERLAP = 10                # of two mockup sheets
MARK = 4.5                  # length of a crop mark


def slot(x, y, length, angle):
    """A slot with round ends as a loop: x, y and bulge. A bulge of 1 makes the side that starts there a half circle."""
    reach, half = (length - SLOT_WIDTH) / 2, SLOT_WIDTH / 2
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return [(x + u * c - v * s, y + u * s + v * c, bulge)
            for u, v, bulge in ((-reach, -half, 0), (reach, -half, 1), (reach, half, 0), (-reach, half, 1))]


def cuts(flat):
    """A flat pattern's loops and circles, for dxf(). Its fold lines are left out, or they would be cut."""
    return [flat.outline] + [slot(*s) for s in flat.slots] + flat.cuts, flat.holes


def dxf(path, loops, circles):
    """Saves an R2000 DXF in mm. Loops are lists of x, y and maybe a bulge, and circles are x, y and diameter."""
    lines, handles = [], iter(range(1, 1 << 30))

    def put(*pairs):
        for code, value in pairs:
            lines.extend((str(code), f"{round(value, 6) + 0.0:.6f}" if isinstance(value, float) else str(value)))

    def new():
        return f"{next(handles):X}"

    points = [(float(p[0]), float(p[1])) for loop in loops for p in loop]
    points += [(x + side * d / 2, y + side * d / 2) for x, y, d in circles for side in (1, -1)]
    low, high = ([pick(p[i] for p in points) for i in (0, 1)] for pick in (min, max))
    model, paper, root, groups = (new() for _ in range(4))
    blocks = (("*Model_Space", model), ("*Paper_Space", paper))

    tables = {          # each table's kind of record, then each record's name, handle and contents
        "VPORT": ("", []),
        "LTYPE": ("AcDbLinetypeTableRecord", [(name, new(), [(70, 0), (3, text), (72, 65), (73, 0), (40, 0.0)]) for name, text in
                                              (("ByBlock", ""), ("ByLayer", ""), ("Continuous", "Solid line"))]),
        "LAYER": ("AcDbLayerTableRecord", [(name, new(), [(70, 0), (62, 7), (6, "Continuous")]) for name in ("0", LAYER)]),
        "STYLE": ("AcDbTextStyleTableRecord", [("Standard", new(), [(70, 0), (40, 0.0), (41, 1.0), (50, 0.0), (71, 0), (42, 2.5),
                                                                    (3, "txt"), (4, "")])]),
        "VIEW": ("", []),
        "UCS": ("", []),
        "APPID": ("AcDbRegAppTableRecord", [("ACAD", new(), [(70, 0)])]),
        "DIMSTYLE": ("AcDbDimStyleTableRecord", [("Standard", new(), [(70, 0)])]),
        "BLOCK_RECORD": ("AcDbBlockTableRecord", [(name, handle, [(340, "0")]) for name, handle in blocks])}
    put((0, "SECTION"), (2, "TABLES"))
    for table, (kind, entries) in tables.items():
        owner = new()
        put((0, "TABLE"), (2, table), (5, owner), (330, "0"), (100, "AcDbSymbolTable"), (70, len(entries)))
        if table == "DIMSTYLE":
            put((100, "AcDbDimStyleTable"))
        for name, handle, contents in entries:
            put((0, table), (105 if table == "DIMSTYLE" else 5, handle), (330, owner), (100, "AcDbSymbolTableRecord"), (100, kind),
                (2, name), *contents)
        put((0, "ENDTAB"))
    put((0, "ENDSEC"))

    put((0, "SECTION"), (2, "BLOCKS"))
    for name, owner in blocks:
        for kind, subclass in (("BLOCK", "AcDbBlockBegin"), ("ENDBLK", "AcDbBlockEnd")):
            put((0, kind), (5, new()), (330, owner), (100, "AcDbEntity"), (8, "0"), (100, subclass))
            if kind == "BLOCK":
                put((2, name), (70, 0), (10, 0.0), (20, 0.0), (30, 0.0), (3, name), (1, ""))
    put((0, "ENDSEC"))

    put((0, "SECTION"), (2, "ENTITIES"))
    for loop in loops:
        put((0, "LWPOLYLINE"), (5, new()), (330, model), (100, "AcDbEntity"), (8, LAYER), (100, "AcDbPolyline"),
            (90, len(loop)), (70, 1), (43, 0.0))
        for x, y, *bulge in loop:
            put((10, float(x)), (20, float(y)))
            if bulge and bulge[0]:
                put((42, float(bulge[0])))
    for x, y, across in circles:
        put((0, "CIRCLE"), (5, new()), (330, model), (100, "AcDbEntity"), (8, LAYER), (100, "AcDbCircle"),
            (10, float(x)), (20, float(y)), (30, 0.0), (40, across / 2))
    put((0, "ENDSEC"))

    put((0, "SECTION"), (2, "OBJECTS"))
    put((0, "DICTIONARY"), (5, root), (330, "0"), (100, "AcDbDictionary"), (281, 1), (3, "ACAD_GROUP"), (350, groups))
    put((0, "DICTIONARY"), (5, groups), (330, root), (100, "AcDbDictionary"), (281, 1))
    put((0, "ENDSEC"), (0, "EOF"))

    body = lines[:]
    lines.clear()
    put((0, "SECTION"), (2, "HEADER"), (9, "$ACADVER"), (1, "AC1015"), (9, "$DWGCODEPAGE"), (3, "ANSI_1252"),
        (9, "$INSBASE"), (10, 0.0), (20, 0.0), (30, 0.0),
        (9, "$EXTMIN"), (10, low[0]), (20, low[1]), (30, 0.0), (9, "$EXTMAX"), (10, high[0]), (20, high[1]), (30, 0.0),
        (9, "$MEASUREMENT"), (70, 1), (9, "$INSUNITS"), (70, 4), (9, "$HANDSEED"), (5, new()),      # metric, and mm
        (0, "ENDSEC"), (0, "SECTION"), (2, "CLASSES"), (0, "ENDSEC"))
    with open(path, "w", encoding="ascii", newline="\n") as file:
        file.write("\n".join(lines + body) + "\n")


def blank(title, *notes):
    """A page to draw on, in mm from its bottom left corner, with the 100 mm bar and the words."""
    from matplotlib.figure import Figure
    figure = Figure([size / 25.4 for size in PAGE])
    figure.patch.set_visible(False)
    page = figure.add_axes((0, 0, 1, 1), xlim=(0, PAGE[0]), ylim=(0, PAGE[1]))
    page.set_axis_off()
    left, right = PAGE[0] / 2 - 50, PAGE[0] / 2 + 50
    page.plot((left, right), (12, 12), "k", lw=1, solid_capstyle="butt")
    for x in (left, right):
        page.plot((x, x), (10.5, 13.5), "k", lw=0.5, solid_capstyle="butt")
    page.text(PAGE[0] / 2, 14.5, WORDS, size=9, ha="center")
    for up, note in zip((23.5, 19.5), notes):
        page.text(PAGE[0] / 2, up, note, size=8, ha="center")
    page.text(PAGE[0] / 2, 28, title, size=11, weight="bold", ha="center")
    return page


def span(points):
    """The size across and along."""
    return [round(max(values) - min(values), 3) for values in zip(*points)]


def shape(axes, points, **style):
    from matplotlib.patches import Polygon
    axes.add_patch(Polygon(points, fill=False, **{"ec": "k", "lw": 0.7, **style}))


def ring(axes, x, y, across):
    from matplotlib.patches import Circle
    axes.add_patch(Circle((x, y), across / 2, fill=False, ec="k", lw=0.7))


def save(path, pages):
    from matplotlib.backends.backend_pdf import PdfPages
    with PdfPages(path, metadata={"CreationDate": None}) as file:       # so the same sizes give the same file
        for page in pages:
            file.savefig(page.figure)


def template(path):
    """The foam at full size, one page for each shape."""
    outline, openings = foam.floor()
    size = "The whole shape is {:g} x {:g} mm."
    page = blank(f"Floor foam, {FOAM_LAYER} mm thick: cut 2 the same", "Seen from above. Cut along every line, and keep this side up.",
                 size.format(*span(outline)))
    x, y = PAGE[0] / 2, 34 + max(b for _, b in outline)                 # the middle of the foam
    shape(page, [(x + a, y + b) for a, b in outline])
    for o in openings:
        if o.circle:
            a, b, across = o.circle
            ring(page, x + a, y + b, across)
        else:
            shape(page, [(x + a, y + b) for a, b in o.outline])
            a, b = ((min(values) + max(values)) / 2 for values in zip(*o.outline))
            b = (LEFT_CABLE[0][1] + LEFT_CABLE[-1][1]) / 2 if o.name == "left cable" else b       # in its wide part
        page.text(x + a, y + b, o.name, size=7 if o.circle else 10, ha="center", va="center")
    for corners in HINGE_FINGERS:                                       # these are part of the thumbs' openings
        a, b = ((min(values) + max(values)) / 2 for values in zip(*corners))
        page.text(x + a, y + b, "finger", size=8, ha="center", va="center")
    across, along = (max(values) for values in zip(*outline))
    page.text(x + (KNOTS[0] - across) / 2, y, "knots", size=8, ha="center", va="center")
    page.text(x - 56, y + 60, "left half at the top", size=10, ha="center", va="center", rotation=90)
    for a in (-1, 1):
        for b in (-1, 1):
            page.text(x + a * (across + 1.5), y + b * (along - TAB_NOTCH[0] / 2), "tab", size=8, va="center",
                      ha="left" if a > 0 else "right")
    pages = [page]
    for name, pad, holes, note in (
            ("floor pad", *foam.floor_pad(), "Goes under the floor foam, the same way up. Cut the outline and the round holes."),
            ("lid pad", foam.lid_pad(), [], "Goes in the middle of the lid, on the inside.")):
        page = blank(f"{name.capitalize()}, {PAD} mm thick, soft foam: cut 1", note, size.format(*span(pad)))
        shape(page, [(x + a, y + b) for a, b in pad])
        for a, b, across in holes:
            ring(page, x + a, y + b, across)
        page.text(x, y, name, size=10, ha="center", va="center")
        if holes:
            page.text(x - 56, y + 60, "left half at the top", size=10, ha="center", va="center", rotation=90)
        pages.append(page)
    for name, length, height in foam.strips():
        page = blank(f"{name.capitalize()} strip, {STRIP[0]} mm thick, soft foam: cut 2 the same",
                     f"Goes {STRIP[1]} mm up from the floor and {STRIP_FROM_CORNER} mm from each corner.")
        x, y = (PAGE[0] - height) / 2, 40
        shape(page, [(x, y), (x + height, y), (x + height, y + length), (x, y + length)])
        page.text(PAGE[0] / 2, y + length / 2, f"{name} strip, {length} x {height} mm", size=10, ha="center", va="center", rotation=90)
        pages.append(page)
    save(path, pages)


def tiles(across, along):
    """The sheets for a pattern this big with its middle at 0, 0: row, column, and where the bottom left of its window is."""
    (columns, wide), (rows, high) = ((max(1, math.ceil((size - OVERLAP) / (room - OVERLAP))), room - OVERLAP)
                                     for size, room in ((across, WINDOW[2]), (along, WINDOW[3])))
    return rows, columns, [(row, column, (column - 1 - columns / 2) * wide - OVERLAP / 2, (rows / 2 - row) * high - OVERLAP / 2)
                           for row in range(1, rows + 1) for column in range(1, columns + 1)]


def turned(flat):
    """A flat pattern a quarter turn round."""
    def turn(x, y, *rest):
        return (-y, x, *rest)
    return flat._replace(outline=[turn(*p) for p in flat.outline], holes=[turn(*h) for h in flat.holes],
                         cuts=[[turn(*p) for p in cut] for cut in flat.cuts],
                         slots=[(*turn(x, y), length, angle + 90) for x, y, length, angle in flat.slots],
                         folds=[f._replace(start=turn(*f.start), end=turn(*f.end), side=[turn(*p) for p in f.side]) for f in flat.folds])


def mockup(path, flats):
    """Flat patterns at full size to cut from cardboard, each over as few sheets as it can be."""
    pages = []
    for flat in flats:
        across, along = (max(values) - min(values) for values in zip(*flat.outline))
        if len(tiles(along, across)[2]) < len(tiles(across, along)[2]):
            flat, across, along = turned(flat), along, across
        rows, columns, sheets = tiles(across, along)
        for row, column, x, y in sheets:
            notes = ["Seen from the inside. Cut the solid lines and fold the dashed ones towards you. Don't cut the gray slots."]
            joins = [f"the {edge} on the gray line of {before}" for edge, before, more in
                     (("left edge", f"column {column - 1}", column > 1), ("top edge", f"row {row - 1}", row > 1)) if more]
            if joins:
                notes.append(f"Trim at the crop marks, then lay {' and '.join(joins)}.")
            elif len(sheets) > 1:
                notes.append("The other sheets' edges go on the gray lines.")
            page = blank(f"{flat.name}, row {row} of {rows}, column {column} of {columns}", *notes)
            pages.append(page)
            left, bottom, wide, high = WINDOW
            for a, out in ((left, -1), (left + wide, 1)):
                for b, up in ((bottom, -1), (bottom + high, 1)):
                    page.plot((a + out, a + out * (1 + MARK)), (b, b), "k", lw=0.5, solid_capstyle="butt")
                    page.plot((a, a), (b + up, b + up * (1 + MARK)), "k", lw=0.5, solid_capstyle="butt")

            window = page.figure.add_axes((left / PAGE[0], bottom / PAGE[1], wide / PAGE[0], high / PAGE[1]),
                                          xlim=(x, x + wide), ylim=(y, y + high))
            window.set_axis_off()
            if column < columns:
                window.plot([x + wide - OVERLAP] * 2, (y, y + high), "0.6", lw=0.5)
            if row < rows:
                window.plot((x, x + wide), [y + OVERLAP] * 2, "0.6", lw=0.5)
            for s in flat.slots:                                            # a wide line with round ends, along the middle of the slot
                one, two, three, four = (p[:2] for p in slot(*s))
                ends = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in ((one, four), (two, three))]
                window.plot(*zip(*ends), "0.8", lw=SLOT_WIDTH * 72 / 25.4, solid_capstyle="round")
            for fold in flat.folds:
                window.plot(*zip(fold.start, fold.end), "k--", lw=0.7)
            for hole in flat.holes:
                ring(window, *hole)
            for outline in [flat.outline, *flat.cuts]:
                shape(window, outline)
    save(path, pages)


if __name__ == "__main__":
    folder = sys.argv[1]
    flats = patterns.base(), patterns.lid(), patterns.test_strip()
    for part in flats:
        dxf(os.path.join(folder, f"{part.name}.dxf"), *cuts(part))
        across, along = (max(values) - min(values) for values in zip(*part.outline))
        print(f"{part.name}: {across:.1f} x {along:.1f} mm flat")
    dxf(os.path.join(folder, "Foam_floor.dxf"), *foam.cuts())
    template(os.path.join(folder, "Foam_template.pdf"))
    mockup(os.path.join(folder, "Cardboard_mockup.pdf"), flats)
