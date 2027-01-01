# SPDX-License-Identifier: CC-BY-SA-4.0
"""Do the switches, keycaps, domes or trays of one side hit the other while the thumb folds?

KiCad's Python: swing.py <half> [folds, such as 0 57 100 180]. Between the three locked positions the thumb is slid out.
"""
import sys

import numpy as np

from common import Half, inside, sample

from sizes import SLIDE

half = Half(sys.argv[1])
folds = [float(a) for a in sys.argv[2:]] or [0, 30, half.typing_fold, 100, 140, 180]


def board_points(board):
    points = np.vstack([p for kind in ("parts", "plinth") for _, p, _, _ in half.on_board(board, kind)])
    return half.placed(np.unique(points.round(2), axis=0), board)


def hits(points, names):
    counts = {name: int(inside(solids[name], points).sum()) for name in names}
    return ", ".join(f"{count} points in {name}" for name, count in counts.items() if count) or "clear"


MAIN, THUMB = ("main_tray", "main_pcb", "puck", "leg"), ("thumb_tray", "thumb_pcb")
solids = {name: half.printed(name) for name in MAIN + THUMB}
main, thumb = board_points("main"), board_points("thumb")
domes = np.unique(sample(half.printed("thumb_domes"), 0.5).round(2), axis=0)
pins = main[half.to_board(main, "main")[:, 2] < -0.05]
for fold in folds:
    locked = any(abs(fold - f) < 0.01 for f in (0, half.typing_fold, 180))
    slide = half.joint["along"] * (0 if locked else -SLIDE)
    turn = fold - half.joint["fold"]
    back = half.swing(main - slide, -turn)          # the main board's parts, seen from the thumb
    swung = half.swing(domes, turn) + slide
    gap = min(float(np.linalg.norm(pins - p, axis=1).min()) for p in swung[::25])
    print(f"fold {fold:g}: thumb board parts {hits(half.swing(thumb, turn) + slide, MAIN)} | main board parts {hits(back, THUMB)} | "
          f"thumb domes {hits(swung, MAIN)}, {gap:.1f} mm from the nearest socket or pin", flush=True)
