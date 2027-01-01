# SPDX-License-Identifier: CC-BY-SA-4.0
"""Places the boards in the pose that everything is drawn in, starting from the hinge line in start/pose.json.

KiCad's or FreeCAD's Python: position.py <output folder>/L
"""
import json
import math
import os
import sys

import numpy as np

from geometry import fold_sign, rotation

OUT = 3.3       # how much further the thumb board sits from the fold than it does in pose.json
# the pose only has to be close to real. It is not the typing angle: parts.py works that out from the feet
FOLD, TENT = 40.0, 11.098


def main(folder):
    here = os.path.dirname(os.path.abspath(__file__))
    with open(f"{here}/start/pose.json") as file:
        start = {k: np.array(v) for k, v in json.load(file).items()}
    line, along = start["line"], start["along"]
    main_up, thumb_up, thumb_out = start["main_up"], start["thumb_up"], start["thumb_out"]

    # open the fold to the angle everything is drawn at
    fold = rotation(along, fold_sign(along, thumb_out, thumb_up) * math.radians(FOLD - start["fold"]))
    thumb_turn = fold @ start["thumb_rotation"]
    thumb_origin = line + fold @ (start["thumb_origin"] - line + thumb_out * OUT)
    assert abs(math.degrees(math.acos((fold @ thumb_up) @ main_up)) - FOLD) < 1e-3

    # then tent the whole half around a spot near the outer edge of the main board
    lean = math.atan2(main_up[0], main_up[2])
    tent = rotation((0, 1, 0), math.copysign(math.radians(TENT), lean) - lean)
    centre = start["main_rotation"] @ np.array([45, -94, -7.3]) + start["main_origin"]
    print("tent", round(math.degrees(math.acos((tent @ main_up)[2])), 3))

    def tented(point):
        return (tent @ (point - centre) + centre).tolist()

    with open(f"{folder}/m/board.json") as file:
        half = json.load(file)
    half.update(Rm=(tent @ start["main_rotation"]).tolist(), tm=tented(start["main_origin"]),
                Rt=(tent @ thumb_turn).tolist(), tt=tented(thumb_origin), hinge_middle=tented(line))
    with open(f"{folder}/m/geo.json", "w") as file:
        json.dump(half, file)


if __name__ == "__main__":
    main(sys.argv[1])
