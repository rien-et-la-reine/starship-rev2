# SPDX-License-Identifier: CC-BY-SA-4.0
"""Wall thickness of the printed parts, measured straight in from thousands of spots. KiCad's Python: walls.py <half>"""
import sys

import numpy as np

from common import Half, cast

THIN = 0.95

half = Half(sys.argv[1])
for name in ("main_tray", "thumb_tray", "leg"):
    triangles = half.printed(name)
    a, b, c = np.moveaxis(triangles, 1, 0)
    normals = np.cross(b - a, c - a)
    area = np.linalg.norm(normals, axis=1) / 2
    real = area > 1e-6
    triangles, area, normals = triangles[real], area[real], normals[real] / (2 * area[real, None])

    # 4000 random spots, and one on every triangle that isn't tiny
    random = np.random.default_rng(1)
    chosen = np.r_[random.choice(len(area), 4000, p=area / area.sum()), np.where(area > 0.05)[0]]
    spots = np.einsum("ij,ijk->ik", random.dirichlet((1, 1, 1), len(chosen)), triangles[chosen])
    inwards = -normals[chosen]
    _, thickness, behind = cast(triangles, spots + inwards * 1e-3, inwards, 4)
    facing = (normals[behind] * inwards).sum(1) > 0.8       # only between walls that face away from each other, not at edges
    thin = facing & (thickness < THIN)
    print(f"{name}: thinnest wall {thickness[facing].min():.2f} mm, {thin.sum()} of {len(spots)} spots under {THIN} mm")

    places = {}
    for spot, t in zip(half.to_board(spots[thin], "thumb" if name == "thumb_tray" else "main"), thickness[thin]):
        places.setdefault(tuple((spot // 6 * 6 + 3).astype(int).tolist()), []).append(t)
    for place, found in sorted(places.items(), key=lambda p: -len(p[1]))[:6]:
        print(f"    near {place} on the board: {len(found)} spots, down to {min(found):.2f} mm")
