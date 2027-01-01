# SPDX-License-Identifier: CC-BY-SA-4.0
"""How far one half sinks when a key or the palm area is pressed, standing tented on its five feet.

The trays are simplified to plain plates with their openings, joined to the circuit boards by posts, with the hinge as one solid bar.
FreeCAD's Python: whole.py <half>
"""
import sys

import numpy as np

from fem import FR4, KEYS, NYLON, Mesh, solve  # comes before the rest, because it lets Python find them

from common import Half
from geometry import simplify, unit
from shapes import Part, placement, prism, rod, vec
from sizes import *

half = Half(sys.argv[1])
joint = half.joint
axis, along, line = joint["axis"], joint["along"], joint["line"]
turn = half.typing_fold - joint["fold"]
bottom, top = -BOARD_GAP - PLATE, -BOARD_GAP


def cross_section(board):
    """The outlines of a tray level with the bottom of its screw holes, biggest first."""
    tray = Part.read(f"{half.folder}/m/{board}_tray.brep").transformed(placement(*half.boards[board]).inverse())
    wires = tray.slice(vec(0, 0, 1), top - 1.3)
    return sorted(wires, key=lambda wire: -Part.Face(wire).Area)


def plate(wire, z0, z1, detail):
    return prism(simplify([(p.x, p.y) for p in wire.discretize(Deflection=0.05)], detail), z0, z1)


def post(x, y, z0, z1, radius):
    return rod((x, y, z0), (0, 0, 1), z1 - z0, radius)


# the plates, drawn on their boards
main_outline, *openings = cross_section("main")
main = plate(main_outline, bottom, top, 0.35)
main = main.cut(post(*half.geo["puck"], bottom - 1, top - PUCK_WEB, PUCK_RADIUS + 1.6)).cut(post(*half.geo["puck"], bottom - 1, 0, 3.5))
stowed = [wire for wire in openings if 100 < Part.Face(wire).Area < 400]
assert len(stowed) == 2, "expected two openings for the stowed feet"
for wire in stowed:
    main = main.cut(plate(wire, bottom - 1, 0, 0.1))
thumb = plate(cross_section("thumb")[0], bottom, top, 0.35)
for x, y in PUCK_POSTS:
    main = main.fuse(post(half.geo["puck"][0] + x, half.geo["puck"][1] + y, bottom + 1, 0.01, 2.5))
for x, y in half.geo["thumb_screws"]:
    thumb = thumb.fuse(post(x, y, bottom + 1, 0.01, 3.0))
main, thumb = (tray.fuse(prism(simplify(half.geo[name], 0.3), 0, BOARD)).transformed(placement(*half.boards[name]))
               for tray, name in ((main, "main"), (thumb, "thumb")))
thumb.rotate(vec(axis), vec(along), half.sign * turn)


def web(out, up, w0, w1):
    """Joins a plate to the barrel."""
    corners = [axis + up * (BARREL - h) + out * x + along * w0 for h, x in ((PLATE, 0), (PLATE, 13), (0, 13), (0, 0))]
    return Part.Face(Part.makePolygon([vec(p) for p in corners + corners[:1]])).extrude(vec(along * (w1 - w0)))


start, end = BARREL_ENDS
thumb_out, thumb_up = (half.swing(axis + joint[k], turn) - axis for k in ("thumb_out", "thumb_up"))
barrel = rod(axis + along * start, along, end - start, BARREL).cut(rod(axis + along * (start - 4), along, 60, 2.2))
whole = main.fuse(thumb).fuse(web(joint["main_out"], joint["main_up"], 0, end)).fuse(web(thumb_out, thumb_up, start, -FACE_GAP))
whole = whole.cut(rod(axis + along * start, along, end - start, BARREL - 0.1)).fuse(barrel).removeSplitter()
assert whole.isValid() and len(whole.Solids) == 1, "the simplified base came out in pieces"
mesh = Mesh(whole.Solids[0], 5.5, 1.2)

# which points and cells belong to what
points = mesh.points
unfolded = half.swing(points, -turn)
on_main, on_thumb = half.to_board(points, "main"), half.to_board(unfolded, "thumb")
middles = points[mesh.cells[:, :4]].mean(1)
height = np.where((middles - axis) @ joint["main_out"] > 0, half.to_board(middles, "main")[:, 2],
                  half.to_board(half.swing(middles, -turn), "thumb")[:, 2])
circuit = (height > 0) & (height < BOARD)
standing = np.zeros(len(points), bool)
for place, radius in [(p, CORNER) for p in joint["outer_feet"]] + [(LEG_AT, LEG_RADIUS)]:
    standing |= (np.linalg.norm(on_main[:, :2] - place, axis=1) < radius) & (abs(on_main[:, 2] - bottom) < 0.05)
from_fold = (unfolded - line) @ np.array([joint["thumb_out"], along, joint["thumb_up"]]).T
main_feet = np.where(standing)[0]
for foot in joint["thumb_feet"]:
    standing |= (np.linalg.norm(from_fold[:, :2] - foot, axis=1) < PEG) & (abs(from_fold[:, 2]) < 0.05)

# turn everything so the desk is level, then hold the feet up, and one spot at each end so the model can't slide or turn
desk_up = joint["stances"]["normal"]["n"]
across = unit(np.cross((0, 1, 0), desk_up))
level = np.array([across, np.cross(desk_up, across), desk_up])
mesh.points = points @ level.T
first = main_feet[0]
last = main_feet[np.argmax(abs(on_main[main_feet, 1] - on_main[first, 1]))]
numbers = np.arange(len(points))
fixed = [(standing, "z"), (numbers == first, "xy"), (numbers == last, "x")]

presses = {}
for name, newtons in [(key, 5) for key in KEYS] + [("palm", 50)]:
    spots, up = (on_thumb, thumb_up) if name == "S323" else (on_main, joint["main_up"])
    on_top = abs(spots[:, 2] - BOARD) < 0.05
    if name == "palm":
        pressed = on_top & (np.linalg.norm(spots[:, :2] - half.geo["puck"], axis=1) < 32)
    else:
        pressed = on_top & (abs(spots[:, :2] - KEYS[name]) < 7).all(1)
    presses[name] = (newtons, pressed, level @ -up)
loads = [np.outer(pressed / pressed.sum(), down * newtons) for newtons, pressed, down in presses.values()]

nylon = np.isin(numbers, mesh.cells[~circuit][:, :4]) & ~np.isin(numbers, mesh.cells[circuit]) & ~standing
print(len(points), "points,", standing.sum(), "on the feet,", circuit.sum(), "of", len(circuit), "cells in the circuit boards")
results = solve(mesh, [(~circuit, NYLON), (circuit, FR4)], fixed, loads)
for (name, (newtons, pressed, down)), (moved, stress) in zip(presses.items(), results):
    print(f"{name}, {newtons} N: sinks {(moved[pressed] @ down).mean():.2f} mm,",
          f"highest nylon stress {np.percentile(stress[nylon], 99.95):.1f} MPa")
