# SPDX-License-Identifier: CC-BY-SA-4.0
"""Do any two parts overlap at the typing fold? Tests every pair. FreeCAD's Python: overlaps.py <half>"""
import glob
import itertools
import os
import sys

from common import Half  # comes first, because it lets Python find the next one

from shapes import Part, vec

# these move with the thumb, and the hinge bolt and knob turn in place
ON_THUMB = {"thumb_tray", "thumb_pcb", "thumb_domes", "nuts_t", "heads_thumb"}
# never fitted at the same time: the leg or the flat foot, and the charging puck or the nuts in its place
EITHER_OR = [({"leg", "leg_bolt", "leg_dome"}, {"leg_flat", "bolt_flat", "dome_flat"}), ({"puck"}, {"nuts"})]

half = Half(sys.argv[1])
parts = {}
for path in sorted(glob.glob(f"{half.folder}/m/*.brep")):
    name = os.path.basename(path)[:-5]
    shape = Part.read(path)
    if name in ON_THUMB:
        shape.rotate(vec(half.joint["axis"]), vec(half.joint["along"]), half.sign * (half.typing_fold - half.joint["fold"]))
    parts[name] = shape.Solids

pairs = [(a, b) for a, b in itertools.combinations(parts, 2)
         if not any((a in one and b in other) or (a in other and b in one) for one, other in EITHER_OR)]
overlapping = {}
for a, b in pairs:
    volume = sum(x.common(y).Volume for x in parts[a] for y in parts[b] if x.BoundBox.intersect(y.BoundBox))
    if volume > 0.02:
        overlapping[f"{a} and {b}"] = round(volume, 2)
print(len(pairs), "pairs, overlapping by mm3:", overlapping or "none")
sys.exit(bool(overlapping))
