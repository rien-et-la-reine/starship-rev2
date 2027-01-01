# SPDX-License-Identifier: CC-BY-SA-4.0
"""Calculations shared by the build and the checks. Needs only numpy, so both KiCad's and FreeCAD's Python can use it."""
import numpy as np

# x and y that bring a point on the right half's boards onto the left half's: x becomes MIRROR x - x, and y becomes y + MIRROR y
MIRROR = {"main": (419.631, -0.3565), "thumb": (420.981, -0.601)}


def mirror_to_left(points, board):
    """Right half board positions, as rows of x, y and maybe z, moved onto the left half."""
    points = np.array(points, float)
    across, up = MIRROR[board]
    points[:, 0] = across - points[:, 0]
    points[:, 1] += up
    return points


def unit(v):
    return v / np.linalg.norm(v)


def nearest_rotation(matrix):
    """The exact rotation closest to one with rounding errors, which FreeCAD would refuse."""
    u, _, w = np.linalg.svd(np.array(matrix))
    return u @ w


def rotation(axis, angle):
    """The matrix that turns things by an angle in radians."""
    x, y, z = axis
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(angle) * k + (1 - np.cos(angle)) * k @ k


def spin(points, centre, axis, degrees):
    """One point or rows of them, turned around a line through centre."""
    return centre + (points - centre) @ rotation(axis, np.radians(degrees)).T


def fold_sign(along, thumb_out, thumb_up):
    """+1 if turning around the hinge by a positive angle folds the thumb further, otherwise -1."""
    return 1 if np.cross(along, thumb_out) @ thumb_up < 0 else -1


def simplify(points, tolerance=0.03):
    """A closed outline with the points that hardly matter left out."""
    points = np.array(points, float)
    points = points[np.r_[True, np.linalg.norm(np.diff(points, axis=0), axis=1) > 0.02]]
    if np.linalg.norm(points[0] - points[-1]) < 0.02:
        points = points[:-1]

    def thin(run):
        if len(run) < 3:
            return [run[0]]
        x, y = unit(run[-1] - run[0])
        off_line = np.abs(x * (run[:, 1] - run[0, 1]) - y * (run[:, 0] - run[0, 0]))
        far = int(off_line.argmax())
        return thin(run[:far + 1]) + thin(run[far:]) if off_line[far] > tolerance else [run[0]]

    half = int(np.argmax(np.linalg.norm(points - points[0], axis=1)))
    return thin(points[:half + 1]) + thin(np.vstack([points[half:], points[:1]]))


def grow(edges, distance):
    """An outline moved outwards: lines and arcs, each as its start and, for an arc, its middle.

    FreeCAD's own offset adds microscopic edges where KiCad's lines and arcs meet a hair off smooth. This doesn't.
    """
    edges = [np.array(edge, float) for edge in edges]
    starts = np.array([edge[0] for edge in edges])
    ends = np.roll(starts, -1, 0)
    x, y = starts.T
    way = np.sign((x * np.roll(y, -1) - np.roll(x, -1) * y).sum())          # +1 if it runs anticlockwise
    outwards, middles = [], []
    for start, edge, end in zip(starts, edges, ends):
        if len(edge) == 1:
            along = unit(end - start)
            outwards.append([way * np.array([along[1], -along[0]])] * 2)
            middles.append([])
            continue
        middle = edge[1]
        sides = np.array([middle - start, end - middle])
        centre = np.linalg.solve(sides, (sides * [(start + middle) / 2, (middle + end) / 2]).sum(1))
        bulges = way * np.sign(sides[0][0] * sides[1][1] - sides[0][1] * sides[1][0])      # -1 for an inside corner
        outwards.append([bulges * unit(start - centre), bulges * unit(end - centre)])
        middles.append([(middle + bulges * unit(middle - centre) * distance).tolist()])
    grown = []
    for start, (_, before), (after, _), middle in zip(starts, outwards[-1:] + outwards[:-1], outwards, middles):
        # a sharp corner moves further than the sides do
        grown.append([(start + (before + after) / (1 + before @ after) * distance).tolist()] + middle)
    return grown


def square_corners(edges, near):
    """An outline of lines and arcs with some of its round corners made sharp again: those where near(start of the arc) is true."""
    square = []
    for k, edge in enumerate(edges):
        if len(edge) == 1 or not near(edge[0]):
            square.append(edge)
            continue
        before, start, end, after = (np.array(edges[(k + i) % len(edges)][0]) for i in (-1, 0, 1, 2))
        a, b = start - before, after - end
        share = np.linalg.solve(np.c_[a, -b], end - start)[0]
        square.append([(start + a * share).tolist()])
    # where an arc was, the line after it now starts at the corner itself
    return [edge for k, edge in enumerate(square) if len(edges[k - 1]) == 1 or len(square[k - 1]) == 2]


def nearest_on_outline(point, outline):
    """The closest spot to a point on a closed outline of straight edges."""
    start = np.array(outline)
    edge = np.roll(start, -1, 0) - start
    share = np.clip(((point - start) * edge).sum(1) / (edge * edge).sum(1), 0, 1)
    spots = start + edge * share[:, None]
    return spots[np.linalg.norm(point - spots, axis=1).argmin()]
