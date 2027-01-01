# SPDX-License-Identifier: CC-BY-SA-4.0
"""Do any switches, sockets or other board parts poke into the trays, as drawn? KiCad's Python: fit.py <half>"""
import sys
from collections import Counter

import numpy as np

from common import Half, inside

half = Half(sys.argv[1])
trays = {name: half.printed(name) for name in ("main_tray", "thumb_tray")}
for board in ("main", "thumb"):
    parts = [(name, np.unique(points.round(2), axis=0)) for name, points, _, _ in half.on_board(board, "parts")]
    names = np.repeat([name for name, _ in parts], [len(points) for _, points in parts])
    points = np.vstack([points for _, points in parts])
    for tray, triangles in trays.items():
        # near the tray of its own board, only what reaches below the top of the board matters
        near = points[:, 2] < (2.2 if tray.startswith(board) else np.inf)
        poking = near.copy()
        poking[near] = inside(triangles, half.placed(points[near], board))
        print(f"{board} board parts inside {tray}:", dict(Counter(names[poking].tolist())) or "none")
