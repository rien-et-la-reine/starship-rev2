# SPDX-License-Identifier: CC-BY-SA-4.0
"""Reads the board outlines, puck and thumb screw positions from starship.kicad_pcb, in mm with y upwards.

The right half is mirrored onto the left one, so both are drawn the same way.
KiCad's Python, from the repo folder: outlines.py <output folder>
"""
import json
import os
import sys

import numpy as np
import pcbnew

import boards
from geometry import mirror_to_left

PUCK = {"L": "H206", "R": "H406"}
THUMB_SCREWS = {"L": ("H303", "H304", "H305", "H306"), "R": ("H501", "H504", "H505", "H506")}


def xy(point):
    return pcbnew.ToMM(point.x), -pcbnew.ToMM(point.y)


def clockwise(points):
    x, y = points.T
    return points if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() < 0 else points[::-1]


def which_board(box):
    """The half and the name of the board with these limits."""
    half = "L" if pcbnew.ToMM(box.GetLeft()) < 210 else "R"
    return half, "main" if pcbnew.ToMM(box.GetWidth()) > 100 else "thumb"


def edge_loops(board):
    """The lines and arcs of each board's edge in order, each as its start and, for an arc, its middle. It ends where the next starts."""
    def gap(a, b):
        return (a - b).EuclideanNorm()

    left = [d for d in board.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
    while left:
        edge = left.pop(0)
        first, end, box = edge.GetStart(), edge.GetEnd(), edge.GetBoundingBox()
        loop = [(first, edge)]
        while gap(end, first) > pcbnew.FromMM(0.01):
            edge = min(left, key=lambda d: min(gap(d.GetStart(), end), gap(d.GetEnd(), end)))
            left.remove(edge)
            start, end = sorted((edge.GetStart(), edge.GetEnd()), key=lambda p: gap(p, end))
            if gap(start, loop[-1][1].GetStart()) > pcbnew.FromMM(0.01) < gap(start, loop[-1][1].GetEnd()):
                raise SystemExit(f"the board's edge has a gap near {xy(start)}")
            loop.append((start, edge))
            box.Merge(edge.GetBoundingBox())
        yield which_board(box), [[xy(start)] + ([xy(d.GetArcMid())] if d.GetShape() == pcbnew.SHAPE_T_ARC else []) for start, d in loop]


def same_points(a, b):
    """Whether two lists of points are in the same places, in any order, give or take KiCad's rounding."""
    a, b = (np.array([point for group in groups for point in group]) for groups in (a, b))
    apart = np.linalg.norm(a[:, None] - b[None], axis=2)
    return max(apart.min(0).max(), apart.min(1).max()) < 0.01


def main(out):
    board = boards.load("starship.kicad_pcb")
    shapes = pcbnew.SHAPE_POLY_SET()
    board.GetBoardPolygonOutlines(shapes, False)
    places = {f.GetReference(): xy(f.GetPosition()) for f in board.GetFootprints()}

    halves = {"L": {}, "R": {}}

    def to_left(points, half, name):
        return mirror_to_left(points, name) if half == "R" else np.array(points)

    for (half, name), loop in edge_loops(board):
        halves[half][f"{name}_edges"] = [to_left(edge, half, name).tolist() for edge in loop]
    for i in range(shapes.OutlineCount()):
        half, name = which_board(shapes.Outline(i).BBox())

        def outline(line):
            return clockwise(to_left([xy(line.CPoint(k)) for k in range(line.PointCount())], half, name)).tolist()

        halves[half][name] = outline(shapes.Outline(i))
        if name == "thumb":
            halves[half]["thumb_holes"] = [outline(shapes.Hole(i, k)) for k in range(shapes.HoleCount(i))]

    for half, found in halves.items():
        found["puck"] = to_left([places[PUCK[half]]], half, "main")[0].tolist()
        found["thumb_screws"] = to_left([places[name] for name in THUMB_SCREWS[half]], half, "thumb").tolist()
        print(half, "puck", np.round(found["puck"], 2), "thumb screws", np.round(found["thumb_screws"], 1).tolist())

    # KiCad's rounding can put the halves a few thousandths of a mm apart. Use the same numbers, so the trays match exactly
    left, right = halves["L"], halves["R"]
    shared = [(left[k], right[k]) for k in ("main_edges", "thumb_edges")]
    shared.append(tuple([[half["puck"], *half["thumb_screws"]]] for half in (left, right)))
    if all(same_points(a, b) for a, b in shared):
        right.update({k: v for k, v in left.items() if k != "thumb_holes"})
    else:
        print("the two halves of the board aren't mirror images, so their trays will differ")
    for half, found in halves.items():
        os.makedirs(f"{out}/{half}/m", exist_ok=True)
        with open(f"{out}/{half}/m/board.json", "w") as file:
            json.dump(found, file)


if __name__ == "__main__":
    main(sys.argv[1])
