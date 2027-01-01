# SPDX-License-Identifier: CC-BY-SA-4.0
"""Does the hinge lock where it should, only there, and swing freely in between?

FreeCAD's Python: hinge.py <half> [tests, such as seated:57 loose:90 wrong:20]
seated: locked at that fold, where nothing may touch. loose: slid out to turn, where nothing may touch.
wrong: a fold where the teeth must stop it from locking.
"""
import sys

from common import Half  # comes first, because it lets Python find the next two

from shapes import Part, rod, vec
from sizes import SLIDE

half = Half(sys.argv[1])
axis, along = half.joint["axis"], half.joint["along"]
typing = half.typing_fold
tests = sys.argv[2:] or ["seated:0", f"seated:{typing:g}", "seated:180", "loose:20", "loose:90", "loose:140", "wrong:20",
                         f"wrong:{typing + 3:g}"]


def read(name):
    return Part.read(f"{half.folder}/m/{name}.brep")


def around_hinge(radius):
    return rod(axis - along * 40, along, 80, radius)


# the barrels are compared on their own, and the rest of the trays without them
barrels = [read(name).common(around_hinge(12.5)) for name in ("thumb_tray", "main_tray")]
thumb = {"thumb tray": read("thumb_tray").cut(around_hinge(7.5)), "thumb board": read("thumb_pcb")}
main = {"main tray": read("main_tray").cut(around_hinge(7.5))}
main.update({name: read(file) for name, file in (("main board", "main_pcb"), ("puck", "puck"), ("leg", "leg"), ("flat foot", "leg_flat"))})

failed = False
for test in tests:
    kind, fold = test.split(":")
    fold = float(fold)
    pairs = [("teeth", *barrels)]
    if kind != "wrong":
        legs = ("flat foot",) if fold < 20 else ("leg",) if fold <= 140 else ("leg", "flat foot")
        pairs += [(f"{t} and {m}", thumb[t], main[m]) for t in thumb for m in ("main tray", "main board", "puck") + legs]
    touching = []
    for name, moving, still in pairs:
        moving = moving.copy()
        moving.rotate(vec(axis), vec(along), half.sign * (fold - half.joint["fold"]))
        moving.translate(vec(along * (-SLIDE if kind == "loose" else 0)))
        if moving.BoundBox.intersect(still.BoundBox):
            volume = moving.common(still).Volume
            if volume > 0.02:
                touching.append(f"{name} overlap by {volume:.1f} mm3")
    good = bool(touching) == (kind == "wrong")
    failed |= not good
    print(f"{kind} at {fold:g}:", ", ".join(touching) or "clear", "" if good else "<- WRONG", flush=True)
sys.exit(failed)
