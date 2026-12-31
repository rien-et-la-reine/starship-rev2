# SPDX-License-Identifier: CC-BY-SA-4.0
# Saves the printed parts as STEP files, lying flat, with the right half mirrored.
# FreeCAD's python: print_files.py <output folder> <folder to save in> [ending for the parts that depend on the typing fold]
import json, os, re, sys

FREECAD = "C:/Program Files/FreeCAD 1.0"
sys.path += [FREECAD + "/bin", FREECAD + "/lib"]
import FreeCAD
import Part
import numpy as np

out, dest = sys.argv[1:3]
ending = sys.argv[3] if len(sys.argv) > 3 else ""
os.makedirs(dest, exist_ok=True)


def moved(shape, matrix):
    """Move the geometry itself, not just its placement, which mirroring and saving would otherwise ignore."""
    s = shape.copy()
    s.Placement = FreeCAD.Placement()
    return s.transformed(matrix.multiply(shape.Placement.toMatrix()), True)


def to_origin(shape):
    b = shape.optimalBoundingBox(False)
    m = FreeCAD.Matrix()
    m.move(FreeCAD.Vector(-b.XMin, -b.YMin, -b.ZMin))
    return moved(shape, m)


def lie_flat(shape, rotation, offset):
    """Turn a part from the drawing's pose to its own board's frame, then set it on z = 0 at the origin."""
    u, _, w = np.linalg.svd(np.array(rotation))
    q, t = u @ w, offset
    m = FreeCAD.Matrix(*[float(x) for x in (*q[0], t[0], *q[1], t[1], *q[2], t[2], 0, 0, 0, 1)])
    return to_origin(moved(shape, m.inverse()))


sizes = {}


def save(shape, name):
    if len(shape.Solids) != 1 or not shape.isValid():
        raise SystemExit(f"{name} is not one sound solid")
    path = os.path.join(dest, name + ".step")
    shape.Solids[0].exportStep(path)
    # a fixed date and name, so rebuilding the same part gives the same file
    text = open(path, encoding="utf8").read()
    text = re.sub(r"FILE_NAME\('[^']*','[^']*'", f"FILE_NAME('{name}','2026-01-01T00:00:00'", text, count=1)
    open(path, "w", encoding="utf8", newline="\n").write(text)
    back = Part.read(path)
    b = back.optimalBoundingBox(False)
    if abs(back.Volume - shape.Volume) > 1e-3 * shape.Volume:
        raise SystemExit(f"{name} changed when saved")
    sizes[name] = (b.XLength, b.YLength, b.ZLength)
    print(f"{name}: {b.XLength:.1f} x {b.YLength:.1f} x {b.ZLength:.1f} mm, {back.Volume / 1000:.1f} cm3")


def part(half, name):
    return Part.read(f"{out}/{half}/m/{name}.brep")


for half, side in (("L", "left"), ("R", "right")):
    g = json.load(open(f"{out}/{half}/m/geo.json"))
    for name, r, t, end in (("main_tray", "Rm", "tm", ""), ("thumb_tray", "Rt", "tt", ending)):
        if ending and not end:
            continue  # another typing fold only needs a new thumb tray and leg
        s = lie_flat(part(half, name), g[r], g[t])
        if half == "R":
            s = to_origin(s.mirror(FreeCAD.Vector(0, 0, 0), FreeCAD.Vector(1, 0, 0)))
        save(s, f"{name.capitalize()}_{side}{end}")

for name in ("Main_tray", "Thumb_tray"):
    a, b = sizes.get(f"{name}_left{ending}"), sizes.get(f"{name}_right{ending}")
    if a and max(abs(x - y) for x, y in zip(a, b)) > 0.1:
        raise SystemExit(f"{name}: the two halves don't match in size, {a} and {b}")

# these are the same for both halves
g = json.load(open(f"{out}/L/m/geo.json"))
save(lie_flat(part("L", "leg"), g["Rm"], g["tm"]), "Leg" + ending)
if not ending:
    save(lie_flat(part("L", "leg_flat"), g["Rm"], g["tm"]), "Flat_foot")
    j = json.load(open(f"{out}/L/m/joint.json"))
    k = part("L", "knob")
    save(to_origin(moved(k, FreeCAD.Rotation(FreeCAD.Vector(*j["d"]), FreeCAD.Vector(0, 0, -1)).toMatrix())), "Hinge_knob")
