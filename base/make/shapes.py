# SPDX-License-Identifier: CC-BY-SA-4.0
"""Drawing helpers on top of FreeCAD, shared by the build and the checks that run in FreeCAD's Python."""
import math

import find_freecad  # has to come before FreeCAD
import FreeCAD
import Part
import numpy as np


def vec(*xyz):
    """A FreeCAD vector from three numbers, or from one list or array of them."""
    return FreeCAD.Vector(*map(float, xyz[0] if len(xyz) == 1 else xyz))


def placement(rotation, origin):
    """The matrix that takes a shape from a board's own frame to where that board is."""
    return FreeCAD.Matrix(*map(float, (*np.c_[rotation, origin].ravel(), 0, 0, 0, 1)))


def face(outline):
    """A flat face from its corners, which can be x, y or x, y, z. A pair of points is where an arc starts and its middle."""
    starts, middles = [], []
    for spot in outline:
        points = [vec(*p, 0) if len(p) == 2 else vec(p) for p in (spot if np.ndim(spot) == 2 else [spot])]
        starts.append(points[0])
        middles.append(points[1] if len(points) == 2 else None)
    ends = starts[1:] + starts[:1]
    return Part.Face(Part.Wire([Part.Arc(a, m, b).toShape() if m else Part.makeLine(a, b) for a, m, b in zip(starts, middles, ends)]))


def moved(outline, move):
    """An outline, as face() takes it, with every point put through a function."""
    return [[move(p) for p in spot] if np.ndim(spot) == 2 else move(spot) for spot in outline]


def disc(x, y, radius):
    return Part.Face(Part.Wire(Part.makeCircle(radius, vec(x, y, 0))))


def rounded_box(x0, x1, y0, y1, radii):
    """The outline of a rectangle with round corners, as face() takes it. radii go round from x1, y0 to x1, y1 and so on."""
    outline = []
    for x, y, a, r in zip((x1, x1, x0, x0), (y0, y1, y1, y0), (-90, 0, 90, 180), radii):
        cx, cy = x + (r if x == x0 else -r), y + (r if y == y0 else -r)
        start, middle, end = ((cx + r * math.cos(math.radians(b)), cy + r * math.sin(math.radians(b))) for b in (a, a + 45, a + 90))
        outline += [[start, middle], end]
    return outline


def joined(flat, *others):
    """Overlapping faces on z = 0 merged into one."""
    up = [f if f.normalAt(0, 0).z > 0 else f.reversed() for f in (flat, *others)]       # they only merge when they face the same way
    return largest(up[0].fuse(up[1:]).removeSplitter().Faces)


def prism(flat, z0, z1):
    """A face on z = 0, or its corners, made into a solid from z0 to z1."""
    flat = face(flat) if isinstance(flat, (list, np.ndarray)) else flat.copy()
    flat.translate(vec(0, 0, z0))
    return flat.extrude(vec(0, 0, z1 - z0))


def rod(start, direction, length, radius, seam=None):
    """A cylinder. seam is the side for its seam, the line where its wall starts and ends, if that would cut up something else."""
    cylinder = Part.makeCylinder(radius, length, vec(start), vec(direction))
    if seam is not None:
        direction = np.array(direction)
        wall = next(f for f in cylinder.Faces if f.Surface.TypeId == "Part::GeomCylinder")
        now = np.array(wall.valueAt(0, 0) - vec(start))
        cylinder.rotate(vec(start), vec(direction), math.degrees(math.atan2(np.cross(now, seam) @ direction, now @ seam)))
    return cylinder


def hexagon(across_flats, x=0.0, y=0.0, turn=0.0):
    """The corners of a hexagon, with the first one at the angle turn, in radians."""
    r = across_flats / math.sqrt(3)
    angles = [turn + math.pi / 3 * k for k in range(6)]
    return [(x + r * math.cos(a), y + r * math.sin(a)) for a in angles]


def circle(radius, count):
    """Points around a circle."""
    angles = np.linspace(0, 2 * math.pi, count, endpoint=False)
    return np.c_[radius * np.cos(angles), radius * np.sin(angles)]


def round_corners(flat, radius, inside=False, where=lambda corner: True):
    """A face on z = 0 with its sharp outside corners rounded, or its sharp inside ones. where(corner) can leave some out."""
    solid = prism(flat, 0, 1)
    sharp = []
    for edge in solid.Edges:
        sides = solid.ancestorsOfType(edge, Part.Face)
        if edge.BoundBox.ZLength < 0.5 or len(sides) != 2:
            continue
        corner = vec(edge.CenterOfMass)
        a, b = (side.normalAt(*side.Surface.parameter(corner)) for side in sides)
        # stepping off one side and under the other ends up inside the shape only at an inside corner
        if math.degrees(a.getAngle(b)) > 1 and solid.isInside(corner + (b - a) * 0.01, 1e-6, False) == inside and where(corner):
            sharp.append(edge)
    if not sharp:
        return flat
    rounded = largest([f for f in solid.makeFillet(radius, sharp).Faces if f.BoundBox.ZMax < 1e-6])
    # FreeCAD stores some of the new arcs as freeform curves, so draw the outline again with true arcs
    edges, outline = Part.sortEdges(rounded.OuterWire.Edges)[0], []
    for edge, following in zip(edges, edges[1:] + edges[:1]):
        first, middle, last = (edge.valueAt(p) for p in np.linspace(edge.FirstParameter, edge.LastParameter, 3))
        touching = [v.Point for v in following.Vertexes]
        start = first if min(last.distanceToPoint(p) for p in touching) < min(first.distanceToPoint(p) for p in touching) else last
        outline.append([start] if edge.Curve.TypeId == "Part::GeomLine" else [start, middle])
    return face(outline)


def largest(pieces):
    """The biggest of some faces or solids."""
    return max(pieces, key=lambda p: p.Volume if p.ShapeType == "Solid" else p.Area)


def tidy(shape):
    """A copy with split faces merged, or None if merging breaks it. FreeCAD can damage the original too, hence the copy."""
    try:
        merged = shape.copy().removeSplitter()
    except Part.OCCError:
        return None
    return merged if merged.isValid() and len(merged.Solids) == 1 else None


def specks(shape, size=0.05):
    """The faces narrower than size and the edges shorter than it, in mm. Parts shouldn't have any."""
    narrow = [f for f in shape.Faces if 2 * f.Area < size * f.OuterWire.Length]
    return narrow + [e for e in shape.Edges if not e.Degenerated and e.Length < size]


def spans(edge, measure):
    """The largest value of measure along an edge."""
    return max(measure(np.array(p)) for p in edge.discretize(9))


def round_inside_corner(shape, centre, normal, radius):
    """Rounds the edge where a foot meets the flat face through centre."""
    reach = 10.5        # further than the foot's own edge, and closer than anything else's
    edges = [e for e in shape.Edges
             if spans(e, lambda p: abs((p - centre) @ normal)) < 1e-4 and spans(e, lambda p: np.linalg.norm(p - centre)) < reach]
    assert edges, "no edge to round"
    rounded = shape.makeFillet(radius, edges)
    assert rounded.isValid() and len(rounded.Solids) == 1, "the rounding failed"
    return rounded.Solids[0]
