# SPDX-License-Identifier: CC-BY-SA-4.0
"""Measures where the stowed keyboard and its legs go in the case, and saves layout.json. KiCad's Python: layout.py

x and y are the main board's, with the pair centered, the left half at positive y and the keycaps up.

KiCad leaves a part out of its export if it can't find the part's 3D model, and doesn't count that as an error. So the keyboard's
parts are counted first, because a layout measured without some of them would be too small.
"""
import json
import math
import os
import re
import struct
import sys
from typing import NamedTuple

from sizes import FOAM_ROOM, HALF_GAP, THUMB_ROOM

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "..", "..", "base")
HINT = ("Build the base first: python base/make/build.py, then run base/make/export_models.py base/out "
        "with KiCad's Python")

FEET = [(44.1, -55.8), (44.1, -132.7), (148.7, -60.2)]      # on the left main board: the two outer feet and the flat one
LEG_MIDDLE = (70, -95)                                      # where a loose leg lies, on the left main board
MAIN = ("main_tray", "outer_domes", "main_pcb", "heads_main", "puck", "leg_flat", "dome_flat", "knob", "screw")
THUMB = ("thumb_tray", "thumb_domes", "thumb_pcb", "heads_thumb")       # these swing
LEG = ("leg", "leg_dome", "leg_bolt", "leg_nut")
NEEDED = ([f"m/{name}.stl" for name in MAIN + THUMB + LEG] + ["m/geo.json", "m/joint.json"]
          + [f"models/{board}_{kind}.glb" for board in ("main", "thumb") for kind in ("parts", "plinth")])

# what each half's exports have to contain: how many, and the board, the kind of export, the footprint's name and the model's
PARTS = (("switches", 18, r"\w+ parts S\d+ Choc"),
         ("keycaps", 18, r"\w+ plinth S\d+ "),
         ("controller", 1, r"main parts U\d+ (?!Battery)"),     # the battery is in the same footprint
         ("battery", 1, r"main parts U\d+ Battery"),
         ("battery jack", 1, r"main parts J\d+ JST"),
         ("main audio jack", 1, r"main parts J\d+ TRRS"),
         ("thumb jack", 1, r"thumb parts J\d+ TRRS"),
         ("power switch", 1, r"main parts SW\d+ SW_SPDT"),
         ("reset button", 1, r"main parts SW\d+ Panasonic"),
         ("thumb plate", 1, r"thumb parts S\d+ thumb_plate"),
         ("stabilizer", 1, r"thumb parts S\d+ Stabilizer"))
INCOMPLETE = ("The keyboard's models aren't complete. Run base/make/export_models.py base/out again with KiCad's Python, and check "
              "that the board's 3D models are all there")


def models(path):
    """The footprint and the model's name for every 3D model in one of KiCad's .glb exports."""
    with open(path, "rb") as file:
        data = file.read(20)
        scene = json.loads(file.read(struct.unpack("<I", data[12:16])[0]))

    def walk(index, footprint):
        node = scene["nodes"][index]
        name = node.get("name", "")
        footprint = footprint or ("" if name.startswith("=>") else name.split("=>")[0].strip("/"))
        if "mesh" in node:
            yield footprint, scene["meshes"][node["mesh"]].get("name", "")
        for child in node.get("children", ()):
            yield from walk(child, footprint)

    for root in scene["scenes"][scene.get("scene", 0)]["nodes"]:
        yield from walk(root, "")


def missing_parts():
    """What's wrong with the parts in base/out, a line for each."""
    return [line for side, half in (("L", "left"), ("R", "right")) for line in missing_from(f"{BASE}/out/{side}", half)]


def missing_from(folder, half):
    """What's wrong with the parts in one half's output folder, a line for each."""
    found = [f"{board} {kind} {footprint} {model}" for board in ("main", "thumb") for kind in ("parts", "plinth")
             for footprint, model in models(f"{folder}/models/{board}_{kind}.glb")]
    there = {name: [line.split()[2] for line in found if re.match(pattern, line)] for name, _, pattern in PARTS}
    switches, keycaps = set(there["switches"]), set(there["keycaps"])
    lines = []
    for name, want, _ in PARTS:
        without = {"switches": keycaps - switches, "keycaps": switches - keycaps}.get(name)
        if len(there[name]) != want or without:
            line = f"{half} half: {len(there[name])} of {want} {name}"
            if without:
                line += f", with none {'on' if name == 'keycaps' else 'under the keycap on'} {', '.join(sorted(without))}"
            lines.append(line)
    return lines


def hull(points):
    """The convex hull of some x and y, anticlockwise."""
    points = sorted(set((round(float(x), 3), round(float(y), 3)) for x, y in points))

    def chain(run):
        kept = []
        for p in run:
            while len(kept) > 1 and ((kept[-1][0] - kept[-2][0]) * (p[1] - kept[-2][1])
                                     <= (kept[-1][1] - kept[-2][1]) * (p[0] - kept[-2][0])):
                kept.pop()
            kept.append(p)
        return kept[:-1]

    return chain(points) + chain(points[::-1])


def grown(points, room):
    """The convex outline that keeps at least this far outside some x and y."""
    steps = 16
    reach = room / math.cos(math.pi / steps)
    ring = [(reach * math.cos(2 * math.pi * k / steps), reach * math.sin(2 * math.pi * k / steps)) for k in range(steps)]
    return hull((x + dx, y + dy) for x, y in hull(points) for dx, dy in ring)


class Stowed(NamedTuple):
    """One half, level on its main board and in the left's frame. Triangles are arrays of shape (count, 3 corners, xyz)."""
    keyboard: object        # triangles, with the thumb stowed
    floor: float            # how high the bottoms of its feet are
    low: object             # x and y of its points below its feet
    leg: object             # triangles of its loose leg, lying down with its lowest point at 0


def stowed(folder):
    """Loads one half from its output folder, as Stowed."""
    import numpy as np
    sys.path.append(os.path.join(BASE, "make", "checks"))
    from common import Half

    half = Half(folder)
    swung = 180 - half.joint["fold"]

    def level(points):
        return half.to_board(points.reshape(-1, 3), "main").reshape(points.shape)

    def printed(*names):
        return np.vstack([half.printed(name) for name in names])

    def boards(board):
        return np.vstack([half.placed(points, board)[corners]
                          for kind in ("parts", "plinth") for _, points, corners, _ in half.on_board(board, kind)])

    main = level(np.vstack([printed(*MAIN), boards("main")]))
    thumb = level(half.swing(np.vstack([printed(*THUMB), boards("thumb")]).reshape(-1, 3), swung).reshape(-1, 3, 3))
    floor = level(printed("outer_domes", "dome_flat"))[..., 2].min()

    # the corners below the feet, and where the triangles' sides pass through that height
    start, end = thumb.reshape(-1, 3), np.roll(thumb, -1, 1).reshape(-1, 3)
    through = (start[:, 2] < floor) != (end[:, 2] < floor)
    share = ((floor - start[through, 2]) / (end[through, 2] - start[through, 2]))[:, None]
    low = np.vstack([start[start[:, 2] < floor], start[through] + (end[through] - start[through]) * share])

    leg = level(printed(*LEG))[..., [0, 2, 1]] * (1, 1, -1)     # lying down, so its length runs along y
    middle, bottom = (leg.min((0, 1)) + leg.max((0, 1))) / 2, leg[..., 2].min()
    leg += np.array([*LEG_MIDDLE, 0]) - (middle[0], middle[1], bottom)
    return Stowed(np.vstack([main, thumb]), floor, low[:, :2], leg)


def check_built(left, right):
    """Stops with what to run if either half's output folder isn't complete."""
    if not all(os.path.exists(os.path.join(folder, name)) for folder in (left, right) for name in NEEDED):
        raise SystemExit(HINT)


def load(left, right):
    """Both halves as Stowed, from their output folders."""
    check_built(left, right)
    return [stowed(left), stowed(right)]


def arrange(halves):
    """Where the pair goes: which way round x is for each half and how far it moves across and along, then both halves' boxes."""
    # the right half is mirrored back, then the left goes above it and the pair is centered
    sides = (1, -1)
    boxes = []
    for half, side in zip(halves, sides):
        flipped = half.keyboard.reshape(-1, 3) * (side, 1, 1)
        boxes.append((flipped.min(0), flipped.max(0)))
    shifts = []
    for (low, high), up in zip(boxes, (HALF_GAP / 2 - boxes[0][0][1], -HALF_GAP / 2 - boxes[1][1][1])):
        shifts.append((-(low[0] + high[0]) / 2, up))
    bottom = min(low[1] + up for (low, _), (_, up) in zip(boxes, shifts))
    top = max(high[1] + up for (_, high), (_, up) in zip(boxes, shifts))
    return [(side, across, up - (bottom + top) / 2) for side, (across, up) in zip(sides, shifts)], boxes


def measure(left: str, right: str) -> dict:
    """What goes in layout.json, from the left and right halves' output folders."""
    halves = load(left, right)
    places, boxes = arrange(halves)

    def place(points, k):
        side, across, up = places[k]
        return [(float(x) * side + across, float(y) + up) for x, y in points]

    def rounded(points):
        return [[round(x, 3), round(y, 3)] for x, y in points]

    width = max(high[0] - low[0] for low, high in boxes)
    length = sum(high[1] - low[1] for low, high in boxes) + HALF_GAP
    height = max(high[2] for _, high in boxes) - min(low[2] for low, _ in boxes)
    return {"keyboard": [round(float(v), 3) for v in (width, length, height)],
            "feet": [p for k in (0, 1) for p in rounded(place(FEET, k))],
            "thumbs": [rounded(grown(place(half.low, k), THUMB_ROOM)) for k, half in enumerate(halves)],
            "legs": [rounded(grown(place(half.leg.reshape(-1, 3)[:, :2], k), FOAM_ROOM)) for k, half in enumerate(halves)]}


def main():
    """Saves layout.json, or stops and leaves the old one if the keyboard isn't all there."""
    check_built(f"{BASE}/out/L", f"{BASE}/out/R")
    missing = missing_parts()
    if missing:
        raise SystemExit("\n".join([INCOMPLETE + ":", *missing]))
    found = measure(f"{BASE}/out/L", f"{BASE}/out/R")
    with open(os.path.join(HERE, "layout.json"), "w", newline="\n") as file:
        json.dump(found, file, separators=(",", ":"))
        file.write("\n")
    x, y, z = found["keyboard"]
    print(f"both halves, stowed: {x:.1f} x {y:.1f} x {z:.1f}")
    for name in ("thumbs", "legs"):
        spans = [[max(values) - min(values) for values in zip(*outline)] for outline in found[name]]
        print(f"{name}:", ", ".join(f"{a:.1f} x {b:.1f}" for a, b in spans))


if __name__ == "__main__":
    main()
