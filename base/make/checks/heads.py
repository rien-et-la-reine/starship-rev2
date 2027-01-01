# SPDX-License-Identifier: CC-BY-SA-4.0
"""Room around the M2 screw heads, beside the switches and under fully pressed keycaps. KiCad's Python: heads.py <half>"""
import sys

import numpy as np

from common import Half, sample

from sizes import BOARD, PUCK_POSTS

HEAD_RADIUS, HEAD_HEIGHT = 1.9, 2.0
PLATE_TOP = BOARD + 2.2         # the thumb's screws sit on the switch plate
KEY_TRAVEL = 3.45

half = Half(sys.argv[1])
x, y = half.geo["puck"]


def nearby(board, kind, screw):
    """Points on the parts within 6 mm of a screw, by part."""
    found = {}
    for part, points, corners, _ in half.on_board(board, kind):
        triangles = points[corners]
        flat = triangles[:, :, :2]
        close = ((flat.min(1) < screw + 6) & (flat.max(1) > screw - 6)).all(1)
        if close.any():
            found.setdefault(part, []).append(sample(triangles[close], 0.12))
    return {part: np.vstack(points) for part, points in found.items()}


for board, seat, screws in (("main", BOARD, [(x + a, y + b) for a, b in PUCK_POSTS]), ("thumb", PLATE_TOP, half.geo["thumb_screws"])):
    for screw in np.array(screws):
        beside = []
        for part, points in nearby(board, "parts", screw).items():
            level = points[(points[:, 2] > seat + 0.02) & (points[:, 2] < seat + HEAD_HEIGHT)]
            if len(level):
                beside.append((np.linalg.norm(level[:, :2] - screw, axis=1).min() - HEAD_RADIUS, part))
        caps = nearby(board, "plinth", screw).values()
        above = [points[np.linalg.norm(points[:, :2] - screw, axis=1) < HEAD_RADIUS][:, 2] for points in caps]
        above = [z.min() - seat - HEAD_HEIGHT - KEY_TRAVEL for z in above if len(z)]
        print(f"{board} screw at ({screw[0]:.1f}, {screw[1]:.1f}):",
              "{1} {0:.2f} mm beside the head".format(*min(beside)) if beside else "nothing beside the head",
              f"| pressed keycap {min(above):.2f} mm above it" if above else "| no keycap above it")
