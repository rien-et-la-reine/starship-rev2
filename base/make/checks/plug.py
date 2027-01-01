# SPDX-License-Identifier: CC-BY-SA-4.0
"""Room around the right-angle cable plug at every fold.

KiCad's Python: plug.py <half> [how far the plug sticks out of the jack, 11.3 mm unless given]
"""
import sys

import numpy as np

from common import Half, sample

from sizes import BOARD, BOARD_GAP, PLATE

# from the fold: the jack's mouth faces the fold, and its middle is 2.5 mm above the thumb board
MOUTH_OUT, MOUTH_ALONG, MOUTH_UP = -0.45, -21.4, PLATE + BOARD_GAP + BOARD + 2.5
OUT = float(sys.argv[2]) if len(sys.argv) > 2 else 11.3
THICK = 4.5         # half of the plug's width
# the end that goes in the jack, and the rest with the start of the cable, which point along the hinge. As (out, along, up) corners
PLUG = [np.array([(MOUTH_OUT - OUT, MOUTH_ALONG - THICK, MOUTH_UP - THICK), (MOUTH_OUT, MOUTH_ALONG + THICK, MOUTH_UP + THICK)]),
        np.array([(MOUTH_OUT - OUT, MOUTH_ALONG - 22, MOUTH_UP - THICK), (MOUTH_OUT - 0.8, MOUTH_ALONG + 1.4, MOUTH_UP + THICK)])]
JACKS = ("J301", "J501")

half = Half(sys.argv[1])
axes = np.array([half.joint[k] for k in ("thumb_out", "along", "thumb_up")])
middle = half.joint["line"] + np.array([MOUTH_OUT - OUT / 2, MOUTH_ALONG, MOUTH_UP]) @ axes


def close(triangles, reach=90):
    return triangles[np.linalg.norm(triangles.mean(1) - middle, axis=1) < reach]


things = {name: sample(close(half.printed(name)), 0.9)
          for name in ("main_pcb", "main_tray", "thumb_tray", "thumb_pcb", "screw", "knob", "leg", "leg_flat", "puck")}
for board in ("main", "thumb"):
    triangles = [half.placed(points, board)[corners] for kind in ("parts", "plinth")
                 for part, points, corners, _ in half.on_board(board, kind) if part not in JACKS]
    things[f"{board} board parts"] = sample(close(np.vstack(triangles), 60), 0.9)

for fold in (0, half.typing_fold, 180):
    gaps = {}
    for name, points in things.items():
        if not len(points):
            continue
        if not name.startswith("thumb") and name not in ("screw", "knob"):      # those two are in line with the hinge
            points = half.swing(points, half.joint["fold"] - fold)              # the main side, seen from the thumb
        points = (points - half.joint["line"]) @ axes.T
        gaps[name] = min(np.linalg.norm(np.maximum(np.maximum(low - points, points - high), 0), axis=1).min() for low, high in PLUG)
    nearest = sorted(gaps.items(), key=lambda item: item[1])[:6]
    print(f"fold {fold:g}, from the plug to:", ", ".join(f"{name} {gap:.1f} mm" for name, gap in nearest))
