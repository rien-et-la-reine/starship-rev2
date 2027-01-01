# SPDX-License-Identifier: CC-BY-SA-4.0
"""Stress in the hinge teeth, or in the walls of their notches, with 1 kg (10 N) pushing down on the outer thumb key.

FreeCAD's Python: teeth.py <half> teeth, or notches
"""
import sys

import numpy as np

from fem import KEYS, NYLON, Mesh, solve  # comes before the rest, because it lets Python find them

from common import Half
from shapes import Part, largest, rod
from sizes import BOARD, TOOTH_INSIDE, TOOTH_SLOPE, TOOTH_WIDTH

half, on_main = Half(sys.argv[1]), sys.argv[2] == "teeth"
joint = half.joint
axis, along, out, up = (joint[k] for k in ("axis", "along", "main_out", "main_up"))
key = half.placed(np.array([*KEYS["S323"], BOARD]), "thumb")
twist = np.cross(key - axis, -10 * joint["thumb_up"]) @ along           # N mm around the hinge
push = np.sign(twist) * (1 if on_main else -1)                         # which way this part gets pushed round

# a short slice of the barrel, held at the end away from the teeth
start, end, held = (-1.7, 5.0, 5.0) if on_main else (-6.0, 0.3, -6.0)
middles = np.array(joint["teeth"]) - (0 if on_main else half.typing_fold - joint["fold"])
tray = Part.read(f"{half.folder}/m/{'main_tray' if on_main else 'thumb_tray'}.brep")
mesh = Mesh(largest(tray.common(rod(axis + along * start, along, end - start, 6.12)).Solids).removeSplitter(), 0.75, 0.3, 16)


def around(points):
    """Distance along the hinge, radius and angle of some points."""
    points = points - axis
    x, y = points @ out, points @ up
    return points @ along, np.hypot(x, y), np.degrees(np.arctan2(y, x))


# only the sloped sides of the teeth that get pushed on carry the load
faces, area, centre, normal = mesh.skin()
w, radius, angle = around(centre)
sideways = np.cross(along, centre - axis)
side = (normal * sideways).sum(1) / np.linalg.norm(sideways, axis=1)
sloped = (w > -1.8) & (w < -0.13) & (radius > TOOTH_INSIDE - 0.1) & (abs(normal @ along) > 0.4)
sloped &= (abs(abs(side) - np.cos(np.radians(TOOTH_SLOPE))) < 0.12) & (side * push < 0)
touching = [np.where(sloped & (abs((angle - m + 180) % 360 - 180) < TOOTH_WIDTH / 2 + 0.3))[0] for m in middles]


def force(sides):
    """The twist shared equally between some teeth, pressing harder further from the hinge line."""
    total = np.zeros_like(mesh.points)
    for side in sides:
        pressure = -normal[side] * (area[side] * radius[side])[:, None]
        pressure *= abs(twist) / len(sides) / abs((np.cross(centre[side] - axis, pressure) @ along).sum())
        for corner in (3, 4, 5):                                        # an even push on a curved-edge triangle acts on its edges
            np.add.at(total, faces[side, corner], pressure / 3)
    return total


loads = {"both touching": force(touching), "one touching": force(touching[:1])}
w, radius, _ = around(mesh.points)
print(f"{len(mesh.points)} points, twist {abs(twist) / 1000:.2f} N m, touching areas",
      [round(float(area[s].sum()), 1) for s in touching], "mm2")
counted = np.isin(np.arange(len(w)), mesh.cells[:, :4]) & (abs(w - held) > 1.2)
results = solve(mesh, [(np.ones(len(mesh.cells), bool), NYLON)], [(abs(w - held) < 1e-3, "xyz")], list(loads.values()))
for (name, pushed), (_, stress) in zip(loads.items(), results):
    worst = np.sort(stress[counted])[::-1]
    print(f"{sys.argv[2]}, {name}: peak {worst[0]:.0f} MPa in a sharp corner, {worst[int(len(worst) * 0.005)]:.0f} MPa over the "
          f"hardest-worked 0.5%, {worst[int(len(worst) * 0.02)]:.0f} over 2%. The bolt must hold {abs((pushed @ along).sum()):.0f} N")
