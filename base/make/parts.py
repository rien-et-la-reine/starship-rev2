# SPDX-License-Identifier: CC-BY-SA-4.0
"""Draws every part of one half, and stand-ins for the boards and hardware that the checks use.

Stops if a part is broken, loose or too close to the puck. The sizes are in sizes.py.
FreeCAD's Python: parts.py <output folder>/L <typing fold>

Each tray has two sets of directions. On the board, x and y are the board file's and z = 0 is the board's underside.
From the fold, x is the distance from the fold line, z is the height above the tray's underside and w runs along the hinge.
"""
import json
import math
import os
import sys

import find_freecad  # has to come before FreeCAD
import FreeCAD  # has to come before MeshPart, which crashes without it
import MeshPart
import Part
import numpy as np

from geometry import fold_sign, grow, nearest_on_outline, nearest_rotation, spin, square_corners, unit
from shapes import (circle, disc, face, hexagon, joined, largest, moved, placement, prism, rod, round_corners, round_inside_corner,
                    rounded_box, tidy, vec)
from sizes import *

HERE = os.path.dirname(os.path.abspath(__file__))
TRAY_TOP = -BOARD_GAP
TRAY_BOTTOM = TRAY_TOP - PLATE
AXIS_Z = -STOWED_GAP / 2                            # the hinge line is this far below the trays
START, END = BARREL_ENDS
MAIN_BARREL, THUMB_BARREL = (0, END), (START, -FACE_GAP)
# where the other tray's barrel can be, including while it slides
MAIN_KEEPS_OFF = (START - SLIDE - CLEARANCE - 3, 0)
THUMB_KEEPS_OFF = (-FACE_GAP, END + SLIDE + CLEARANCE + 3)
DOME_RADIUS = ((DOME_WIDTH / 2) ** 2 + DOME_HEIGHT ** 2) / (2 * DOME_HEIGHT)
DOME_CENTRE = DOME_RADIUS - DOME_HEIGHT             # how far above its base a dome's centre is
CENTRE_DROP = FOOT_DROP - DOME_CENTRE               # from a tray's underside to the centre of its domes
LEAN = math.radians(THUMB_FOOT_LEAN)
TAPER = FOOT_TAPER / (FOOT_DROP + CUP_DEPTH)          # how much a foot widens per mm
KNOB_SEAM = 200                                     # degrees round the knob, where its seam cuts the marks cleanly
NEAR_HINGE = 10                                     # corners closer to the fold than this are cut and rounded afresh


class Tray:
    """Where one tray and its board are, and ways to draw on it. out points away from the fold and up out of the top."""

    def __init__(self, rotation, origin):
        self.rotation, self.origin = nearest_rotation(rotation), np.array(origin)
        self.up = self.rotation[:, 2]
        self.matrix = placement(self.rotation, self.origin)

    def set_fold(self, line, along, board):
        """Fixes the directions from the fold: a point on the fold line, the hinge's direction and the board's outline."""
        self.line, self.along, self.out = line, along, np.cross(along, self.up)
        if (self.on_board(*np.mean(board, 0), 0) - line) @ self.out < 0:
            self.out = -self.out

    # points
    def on_board(self, x, y, z):
        return self.rotation @ [x, y, z] + self.origin

    def from_fold(self, x, z, w):
        return self.line + self.out * x + self.up * z + self.along * w

    def board_xy(self, x, w):
        """The board position of a spot given from the fold."""
        return (self.rotation.T @ (self.from_fold(x, 0, w) - self.origin))[:2]

    def fold_xw(self, x, y):
        """The reverse of board_xy."""
        offset = self.on_board(x, y, TRAY_BOTTOM) - self.line
        return np.array([offset @ self.out, offset @ self.along])

    def corners(self, test):
        """For round_corners: picks the corners where test(x, w) is true, from the fold."""
        return lambda corner: test(*self.fold_xw(corner.x, corner.y))

    # solids
    def place(self, shape):
        """Moves a shape drawn on the board into place."""
        return shape.transformed(self.matrix)

    def post(self, x, y, z0, z1, radius):
        return self.place(Part.makeCylinder(radius, z1 - z0, vec(x, y, z0)))

    def across_hinge(self, points, w0, w1):
        """A bar along the hinge, from the x and z of its cross-section, as face() takes it."""
        return face(moved(points, lambda p: self.from_fold(*p, w0))).extrude(vec(self.along * (w1 - w0)))

    def hinge_rod(self, w0, w1, radius, seam=None):
        return rod(self.from_fold(self.axis_x, AXIS_Z, w0), self.along, w1 - w0, radius, seam)

    def hinge_hexagon(self, across_flats, w0, w1):
        return self.across_hinge(hexagon(across_flats, self.axis_x, AXIS_Z), w0, w1)


class Half:
    """Both trays of one half in the pose they're drawn in, and where the domes touch the desk."""

    def __init__(self, folder):
        with open(f"{folder}/m/geo.json") as file:
            self.geo = json.load(file)
        self.mirrored = os.path.basename(os.path.normpath(folder)) == "R"
        self.puck, self.thumb_screws = tuple(self.geo["puck"]), [tuple(p) for p in self.geo["thumb_screws"]]
        self.puck_posts = [(self.puck[0] + x, self.puck[1] + y) for x, y in PUCK_POSTS]
        self.main = Tray(self.geo["Rm"], self.geo["tm"])
        self.thumb = Tray(self.geo["Rt"], self.geo["tt"])

        # the fold line is where the undersides of the two trays meet
        along = unit(np.cross(self.main.up, self.thumb.up))
        trays = (self.main, self.thumb)
        line = np.linalg.solve([self.main.up, self.thumb.up, along], [*(t.up @ t.on_board(0, 0, TRAY_BOTTOM) for t in trays), 0])
        line = line + along * ((np.array(self.geo["hinge_middle"]) - line) @ along)
        self.fold = math.degrees(math.acos(self.main.up @ self.thumb.up))
        for tray, name in zip(trays, ("main", "thumb")):
            tray.set_fold(line, along, self.geo[name])
            tray.axis_x = -AXIS_Z * math.tan(math.radians(self.fold / 2))
        self.axis = self.main.from_fold(self.main.axis_x, AXIS_Z, 0)
        self.sign = fold_sign(along, self.thumb.out, self.thumb.up)

    def swing(self, point, degrees):
        """Where a point on the thumb goes when it's folded this much further."""
        return spin(point, self.axis, self.main.along, self.sign * degrees)

    def place_feet(self, outer):
        """Works out how far the far thumb foot sits from the fold, so that it touches the same desk as the other three feet."""
        self.outer_foot_faces, self.outer_feet = outer, [(f.CenterOfMass.x, f.CenterOfMass.y) for f in outer]
        self.outer_domes = [self.main.on_board(x, y, TRAY_BOTTOM) - self.main.up * CENTRE_DROP for x, y in self.outer_feet]

        def dome_centre(x, w):
            return self.thumb.from_fold(x, 0, w) - self.thumb.up * CENTRE_DROP

        # the desk goes through the outer feet and the corner foot
        first, second = self.outer_domes
        desk = np.cross(second - first, dome_centre(*THUMB_CORNER_FOOT) - first)
        near, far = ((dome_centre(x, THUMB_FAR_FOOT) - first) @ desk for x in (0, 1))
        self.thumb_feet = [THUMB_CORNER_FOOT, (float(near / (near - far)), THUMB_FAR_FOOT)]
        self.thumb_domes = [dome_centre(*foot) for foot in self.thumb_feet]

    def stance(self, fold):
        """The desk seen from the main tray at one fold: it touches both outer feet and the corner thumb foot."""
        first, second = self.outer_domes
        turn = fold - self.fold
        thumb = [self.swing(p, turn) for p in self.thumb_domes]
        up = unit(np.cross(second - first, thumb[0] - first))
        up = up * np.sign(up @ self.main.up)
        thumb_up = self.swing(self.axis + self.thumb.up, turn) - self.axis
        leg = self.main.on_board(*LEG_AT, TRAY_BOTTOM)
        return dict(fold=fold, turn=turn, n=up.tolist(), over=first.tolist(),
                    tent=math.degrees(math.acos(min(1, up @ self.main.up))),
                    thumb=math.degrees(math.acos(min(1, up @ thumb_up))),
                    rock=math.degrees(math.atan2(up[0], up[2])),
                    miss=float((thumb[1] - first) @ up),        # how far the far thumb foot is from the desk
                    leg=float((leg - first) @ up / (self.main.up @ up)) + DOME_CENTRE)

    def above_desk(self, stance, points):
        """The height of the lowest of some points."""
        return float(min((p - self.outer_domes[0]) @ stance["n"] for p in points) + DOME_RADIUS)


# ---- tray outlines, drawn on the board
def board_outline(edges, tray, square):
    """A board's edges grown by the overhang, with its round corners made sharp where square(x, w) is true, from the fold."""
    return grow(square_corners(edges, lambda corner: square(*tray.fold_xw(*corner))), OVERHANG)


def main_outline(half):
    """The main tray's outline: the board's with its lower cutouts filled in, trimmed beside the hinge.

    Also returns circles for the outer feet, under its outer corners.
    """
    edges = board_outline(half.geo["main_edges"], half.main, lambda x, w: x < NEAR_HINGE)
    bottom = min(edge[0][1] for edge in edges)
    # the filling ends 3 mm from the fold, which trim_at_hinge cuts away
    at_zero, per_x, per_y = half.main.fold_xw(0, 0)[0], *(half.main.rotation.T @ half.main.out)[:2]
    right = [(3 - at_zero - per_y * y) / per_x for y in (-118, bottom)]
    outline = joined(face(edges), face([(48, bottom), (48, -118), (right[0], -118), (right[1], bottom)]))

    # each circle uses the corner's own arc, because a foot even a millionth of a mm off it would leave slivers
    arcs = [e for e in outline.OuterWire.Edges if e.Curve.TypeId == "Part::GeomCircle"]
    corners = sorted(sorted(arcs, key=lambda e: e.Curve.Center.x)[:2], key=lambda e: -e.Curve.Center.y)
    assert all(abs(e.Curve.Radius - CORNER) < 1e-3 for e in corners), "CORNER has to be the board's corner radius plus OVERHANG"
    circles = []
    for corner in corners:
        start, middle, end = (corner.valueAt(corner.FirstParameter + share * corner.Length / corner.Curve.Radius) for share in (0, 0.5, 1))
        circles.append(face([[start, middle], [end, corner.Curve.Center * 2 - middle]]))
    # trimmed last, because trimming redraws the arcs, and the feet join best with circles from the original ones
    return trim_at_hinge(outline, half.main, MAIN_KEEPS_OFF), circles


def thumb_foot_height(c, depth):
    """Where the side of a leaning thumb foot is at some depth under its tray, as a distance down the foot from its dome's centre.

    c and s, here and below, are the cosine and sine of the angle round the foot, starting from the side it leans towards.
    """
    at_centre, slope = PEG + TAPER * (DOME_CENTRE + CUP_DEPTH), c * math.sin(LEAN)
    return (depth - CENTRE_DROP + at_centre * slope) / (math.cos(LEAN) + TAPER * slope)


def thumb_foot_side(c, s, height):
    """A point on the side of a thumb foot, as x and w from the foot's place."""
    radius = PEG + TAPER * (DOME_CENTRE + CUP_DEPTH - height)
    return height * math.sin(LEAN) + radius * c * math.cos(LEAN), radius * s


def thumb_foot_below(depth, margin=0.0):
    """Points round the part of a thumb foot that's deeper than that under its tray, grown by margin."""
    end, points = DOME_CENTRE + CUP_DEPTH, []
    for c, s in circle(1, 72):
        start = thumb_foot_height(c, depth)
        for height in np.linspace(start, end, 5) if start <= end else ():
            x, w = thumb_foot_side(c, s, height)
            points.append((x + margin * c, w + margin * s))
    return np.array(points)


def trim_at_hinge(outline, tray, keep_off, level_with_barrel=False):
    """Cuts an outline back from the fold, the other tray's barrel and the knob's side, then rounds the corners that leaves.

    level_with_barrel cuts that whole side of the tray level with the end of the barrel, and not just the part beside the knob.
    """
    def box(x, w0, w1):
        return face([tray.board_xy(*p) for p in ((-40, w0), (x, w0), (x, w1), (-40, w1))])

    beside = tray.axis_x + BARREL + CLEARANCE
    outline = outline.cut(box(tray.axis_x + 0.8, -70, 70)).cut(box(beside, *keep_off))
    outline = largest(outline.cut(box(100 if level_with_barrel else beside, START - 30, START)).Faces)
    # the main tray's corner by the end of its barrel gets a wide curve, which keeps it out of the M4 nut's way
    outline = round_corners(outline, 18, where=tray.corners(lambda x, w: x < tray.axis_x + 1 and w > END - 5))
    return round_corners(outline, 2.4, where=tray.corners(lambda x, w: x < NEAR_HINGE))


def thumb_outline(half):
    """The thumb tray's outline: the board's, trimmed beside the hinge, with a round bump over each foot."""
    thumb = half.thumb
    board = face(board_outline(half.geo["thumb_edges"], thumb, lambda x, w: x < NEAR_HINGE or w < -20))
    board = round_corners(trim_at_hinge(board, thumb, THUMB_KEEPS_OFF, level_with_barrel=True), THUMB_CORNER)
    top = np.array([thumb_foot_side(c, s, thumb_foot_height(c, 0)) for c, s in circle(1, 72)])
    middle = (top[:, 0].min() + top[:, 0].max()) / 2
    reach = np.linalg.norm(top - (middle, 0), axis=1).max() + THUMB_FOOT_LEDGE
    bumps = [disc(*thumb.board_xy(x + middle, w), reach) for x, w in half.thumb_feet]
    outline = joined(board, *bumps)
    # a wide blend between the corner foot's bump and the tray's own corner, so there's no dip between them
    outline = round_corners(outline, 60, inside=True, where=thumb.corners(lambda x, w: x > 38 and w < -20))
    return round_corners(outline, 4, inside=True, where=thumb.corners(lambda x, w: x > NEAR_HINGE))


# ---- hinge
def add_barrel(tray, outline, ends):
    """A tray with its half of the barrel, joined to the underside by one smooth fillet."""
    plate = tray.place(prism(outline, TRAY_BOTTOM, TRAY_TOP))
    r, x0 = BARREL_FILLET, tray.axis_x
    x = x0 + math.sqrt((BARREL + r) ** 2 - (AXIS_Z + r) ** 2)       # the fillet's centre is at x, -r
    touch = math.atan2(AXIS_Z + r, x0 - x) % (2 * math.pi)          # where it meets the barrel
    start, middle, end = ((x + r * math.cos(a), -r + r * math.sin(a)) for a in np.linspace(math.pi / 2, touch, 3))
    web = tray.across_hinge([(x0, PLATE), (x, PLATE), (start, middle), end, (x0, AXIS_Z)], *ends)
    return plate.fuse(web).fuse(tray.hinge_rod(*ends, BARREL))


def tooth_angles(half, fold):
    """Angles around the hinge, from the main tray's out direction towards its top, for the teeth and the notches.

    The two teeth are opposite each other. Flat and stowed are half a turn apart, so they share a pair of notches, and the
    typing fold has its own pair. So a new typing fold needs only a new thumb tray and leg.
    """
    way = half.sign * (1 if np.cross(half.main.along, half.main.out) @ half.main.up > 0 else -1)
    first = 54.0 - 20 * way             # puts every notch on plain barrel, clear of the tray's top and the fillet
    teeth = [first, first + 180]
    return teeth, sorted({round((a - way * (f - 40)) % 360, 2) for a in teeth for f in (0, fold)})


def tooth(half, angle, height, inside):
    """One tooth, or the shape of a notch. Its sides are planes through the hinge line, so they touch along their whole length."""
    tray, reach, depth = half.main, 8.0, 0.4
    spread = math.radians(TOOTH_WIDTH / 2)
    full = reach * math.tan(spread) / math.tan(math.radians(TOOTH_SLOPE))       # where the two sides would meet
    flat = height / (BARREL * math.tan(spread) / math.tan(math.radians(TOOTH_SLOPE)))

    def at(a, w):
        return tray.from_fold(tray.axis_x + reach * math.cos(a), AXIS_Z + reach * math.sin(a), -FACE_GAP / 2) - tray.along * w

    angle = math.radians(angle)
    centre = tray.from_fold(tray.axis_x, AXIS_Z, -FACE_GAP / 2)
    left, crest, right = at(angle - spread, 0), at(angle, full), at(angle + spread, 0)
    top_left, top_right = left + (crest - left) * flat, right + (crest - right) * flat
    # the slopes carry on past the middle of the gap, down into the barrel
    low_centre, low_left, low_right = (p + (p - crest) * depth / full for p in (centre, left, right))
    sides = [(centre, top_left, top_right), (low_centre, low_left, low_right), (low_left, low_right, top_right, top_left),
             (low_centre, low_left, top_left, centre), (low_centre, low_right, top_right, centre)]
    solid = Part.makeSolid(Part.makeShell([face(s) for s in sides]))
    solid = solid if solid.Volume > 0 else solid.reversed()
    assert solid.isValid(), "a tooth is broken"
    return solid.common(tray.hinge_rod(-3, 1, BARREL).cut(tray.hinge_rod(-4, 2, inside)))


def star_outline():
    """Six square-ended arms, like the * in JetBrains Mono. Its size is in the wordmark's units, as the tilde's is."""
    half_width, length, corners = 0.2432, 1.124, []
    for a in np.radians(np.arange(30, 390, 60)):
        along, across = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        notch = a + math.pi / 6
        corners += [along * length - across * half_width, along * length + across * half_width,
                    2 * half_width * np.array([math.cos(notch), math.sin(notch)])]
    return corners


def tilde_outline():
    """Two half-rings cut flat at the ends, like the ~ in JetBrains Mono, as face() takes it."""
    radius, half_width, join = 0.6925, 0.311, math.pi / 6
    middle = radius * np.array([math.cos(join), math.sin(join)])

    def on_ring(r, a):
        return r * np.array([math.cos(a), math.sin(a)]) - middle

    outer, inner = radius + half_width, radius - half_width
    # over the left ring and under the right one. The way back is the same, turned half round
    top = (math.pi + join) / 2
    there = [[on_ring(outer, math.pi), on_ring(outer, top)], [-on_ring(inner, join), -on_ring(inner, top)], -on_ring(inner, math.pi)]
    return there + moved(there, lambda p: -p)


def draw_knob(half):
    """The knob, with the raised stars and tildes listed in start/marks.json and a pocket for the hinge bolt's head."""
    tray, start, body = half.main, START - KNOB_LENGTH, KNOB_RADIUS - MARK_HEIGHT
    cone = Part.makeCone(body - 0.6, body + KNOB_LENGTH - 0.6, KNOB_LENGTH,
                         vec(tray.from_fold(tray.axis_x, AXIS_Z, start)), vec(tray.along))
    # the right half is drawn mirrored, so its marks are flipped to read correctly in the end
    flip = -1 if half.mirrored else 1
    way = flip * (-1 if np.cross(tray.out, tray.up) @ tray.along > 0 else 1)

    def outwards(degrees):
        return tray.out * math.cos(math.radians(degrees * way)) + tray.up * math.sin(math.radians(degrees * way))

    seam = outwards(KNOB_SEAM)
    knob = tray.hinge_rod(start, START - 0.1, body, seam).common(cone)
    skin = tray.hinge_rod(start, START - 0.1, KNOB_RADIUS, seam).cut(tray.hinge_rod(start - 1, START + 1, body - 0.3))
    with open(f"{HERE}/start/marks.json") as file:
        marks = json.load(file)
    shapes, raised = {"star": star_outline(), "tilde": tilde_outline()}, []
    for name, distance, around, turn in marks["layout"]:
        turn, out = math.radians(turn), outwards(around)
        sideways = np.cross(out, tray.along) * flip
        middle = tray.from_fold(tray.axis_x, AXIS_Z, start + distance) + out * (body - 2)
        right = (tray.along * math.cos(turn) + sideways * math.sin(turn)) * marks["scale"][name]
        up = (sideways * math.cos(turn) - tray.along * math.sin(turn)) * marks["scale"][name]
        axes = np.array([right, up])
        mark = face(moved(shapes[name], lambda p: middle + p @ axes)).extrude(vec(out * 6)).common(skin)
        assert len(mark.Solids) == 1, "a mark broke up"
        raised.append(mark)
    knob = knob.fuse(raised).cut(tray.hinge_rod(start - 1, START + 1, HINGE_BORE / 2))
    knob = knob.cut(tray.hinge_hexagon(M4_HEAD, start - 1, START - 1.8))
    assert len(knob.Solids) == 1, "the knob came out in pieces"
    return knob.Solids[0]


# ---- feet and legs
def dome(base, up):
    """A rubber dome. base is the middle of its flat side and up points away from the desk."""
    return Part.makeSphere(DOME_RADIUS, vec(base + up * DOME_CENTRE)).common(rod(base, -up, DOME_RADIUS + 3, DOME_RADIUS + 1))


def cup(base, down):
    """The room for a dome at the end of a peg."""
    return rod(base, down, CUP_DEPTH + 1, PEG - CUP_WALL)


def merge(tray, foot):
    """A tray with a foot added, or None if FreeCAD can't join them cleanly."""
    volume = tray.Volume + foot.Volume - tray.common(foot).Volume
    for tolerance in (0, 1e-3):
        joined = tray.fuse([foot], tolerance) if tolerance else tray.fuse(foot)
        joined = tidy(joined) if joined.isValid() and len(joined.Solids) == 1 else None
        if joined and abs(joined.Volume - volume) < 0.2:
            return joined
    return None


def join_outer_foot(tray, outline, at, up, under):
    """Adds a foot under a corner of the main tray, and returns the tray and its dome.

    outline is the foot's circle on the tray's underside. The rounding between them stays inside under, the space below the tray.
    """
    base, length = at - up * FOOT_DROP, FOOT_DROP + CUP_DEPTH
    # a hair more or less rounding helps when the exact size won't merge cleanly
    for change in (0, -0.1, 0.1, -0.2, 0.2, -0.35, 0.35):
        corner = outline.extrude(vec(-up * (length + 10))).fuse(rod(at, up, 0.8, 16)).removeSplitter()
        skirt = round_inside_corner(corner, at, up, FOOT_ROUNDING + change).common(under).common(rod(at - up * length, up, 60, 60))
        foot = outline.extrude(vec(-up * length)).fuse(skirt).cut(cup(base, -up))
        joined = merge(tray, foot) if foot.isValid() and len(foot.Solids) == 1 else None
        if joined:
            if change:
                print(f"a foot only joined its tray with {FOOT_ROUNDING + change:.2f} mm of rounding, not {FOOT_ROUNDING}")
            return joined, dome(base - up * 0.001, up)
    raise SystemExit("an outer foot will not join its tray")


def join_thumb_foot(tray, at, up, out, space):
    """Adds a tapered foot that leans towards out, and returns the tray and its dome. The foot stays inside space.

    The foot tips around its dome's centre, so the dome stays at the same height in every position.
    """
    down = out * math.sin(LEAN) - up * math.cos(LEAN)
    base = at - up * CENTRE_DROP + down * DOME_CENTRE
    cone = Part.makeCone(PEG, PEG + TAPER * 15, 15, vec(base + down * CUP_DEPTH), vec(-down))
    foot = cone.common(space).cut(cup(base, down))
    joined = merge(tray, foot)
    if not joined:
        raise SystemExit("a thumb foot will not join its tray")
    return joined, dome(base + down * 0.001, -down)


class LegPlace:
    """The spot under the main tray where the leg or the flat foot screws on. Heights are from the tray's underside."""
    nut_top = LEG_NUT_FLOOR + LEG_NUT_HEIGHT
    bolt_top = nut_top + 0.2
    bolt_seat = bolt_top - LEG_BOLT

    def __init__(self, tray):
        self.tray, self.up = tray, tray.up
        self.at = tray.on_board(*LEG_AT, TRAY_BOTTOM)

    def hole(self, radius, z0, z1):
        return rod(self.at + self.up * z0, self.up, z1 - z0, radius)

    def hexagon(self, across_flats, z0, z1):
        corners = [self.at + self.up * z0 + self.tray.out * x + self.tray.along * y for x, y in hexagon(across_flats)]
        return face(corners).extrude(vec(self.up * (z1 - z0)))

    def tapered(self, radius, length):
        """A leg that screws on: radius at the top, down to a cup for the dome at length, with the bolt's hole through it."""
        body = Part.makeCone(radius, PEG, length + CUP_DEPTH, vec(self.at), vec(-self.up))
        return body.cut(cup(self.at - self.up * length, -self.up)).cut(self.hole(1.7, -length - 1, 1))

    def leg(self, length):
        """The tall leg: its M3 bolt goes up from under the dome, and a nut in its top locks it."""
        return (self.tapered(LEG_RADIUS, length).cut(self.hole(3.1, -length - 1, self.bolt_seat))
                .cut(self.hexagon(M3_NUT, -2.6, 1)))

    def flat_foot(self):
        """The short foot for the flat position, with the head of an M3 x 8 bolt in a pocket under the dome."""
        foot = self.tapered(PEG + FOOT_TAPER, FOOT_DROP)
        return foot.cut(self.hexagon(M3_NUT, -FOOT_DROP - 1, -FOOT_DROP + 2.1)).removeSplitter()


# ---- trays
def stowed_opening(foot):
    """The opening in the main tray that a thumb foot drops into when stowed, with room for it to slide.

    A box with each corner as round as possible, as x0, x1, w0, w1 and the radii, from the fold.
    """
    rubber = [(x + side, w) for x, w in circle(6.1, 72) for side in (-0.3, 0.3)]
    spots = np.vstack([rubber, thumb_foot_below(STOWED_GAP - 0.6, 0.65)]) + foot
    spots = np.vstack([spots, spots - (0, SLIDE)])
    low, high = spots.min(0), spots.max(0)
    radii = []
    for corner, inwards in zip(((high[0], low[1]), high, (low[0], high[1]), low), ((-1, 1), (-1, -1), (1, -1), (1, 1))):
        from_corner = (spots - corner) * inwards        # how far inside both sides each spot is
        for radius in np.arange(round(min(high - low) / 2 - 0.5, 1), 1, -0.1):       # leaves some straight side between corners
            if np.linalg.norm(np.maximum(radius - from_corner, 0), axis=1).max() <= radius:
                break
        radii.append(radius)
    return low[0], high[0], low[1], high[1], radii


def opening_face(half, opening, grow=0.0):
    """An opening drawn on the board."""
    x0, x1, w0, w1, radii = opening
    outline = rounded_box(x0 - grow, x1 + grow, w0 - grow, w1 + grow, [r + grow for r in radii])
    return face(moved(outline, lambda p: half.main.board_xy(*p)))


def draw_main_tray(half, outline, teeth):
    main, leg = half.main, LegPlace(half.main)
    tray = add_barrel(main, outline, MAIN_BARREL)
    for angle in teeth:
        tray = tray.fuse(tooth(half, angle, TOOTH_HEIGHT, TOOTH_INSIDE))
    tray = tray.cut(main.hinge_rod(START - 15, END + 15, HINGE_BORE / 2)).cut(main.hinge_hexagon(M4_NUT, END - 3.6, END + 9))

    # holes for the middle of the puck and for its posts, which are 3 mm square
    tray = tray.cut(main.post(*half.puck, -20, 1, 3.5))
    for x, y in half.puck_posts:
        tray = tray.cut(main.place(Part.makeBox(3.8, 3.8, 21, vec(x - 1.9, y - 1.9, -20))))

    domes = []
    under = main.place(prism(outline, TRAY_BOTTOM - 15, TRAY_BOTTOM + 0.8))
    for (x, y), circle_ in zip(half.outer_feet, half.outer_foot_faces):
        circle_ = main.place(circle_.translated(vec(0, 0, TRAY_BOTTOM)))
        tray, rubber = join_outer_foot(tray, circle_, main.on_board(x, y, TRAY_BOTTOM), main.up, under)
        domes.append(rubber)

    openings = [stowed_opening(foot) for foot in half.thumb_feet]
    for opening in openings:
        tray = tray.cut(main.place(prism(opening_face(half, opening), TRAY_BOTTOM - 1, TRAY_TOP + 1)))
    # the puck's shallow recess runs on around the openings, so that no thin lip is left between them
    recess = joined(disc(*half.puck, PUCK_RADIUS + 1.6), *(opening_face(half, opening, 1.3) for opening in openings))
    tray = tray.cut(main.place(prism(round_corners(recess, 5.0, inside=True), TRAY_BOTTOM - 3, TRAY_TOP - PUCK_WEB)))

    # the leg's nut drops in from above, before the board goes on
    if leg.nut_top > PLATE:
        tray = tray.fuse(leg.hole(M3_NUT / math.sqrt(3) + 1.55, PLATE - 0.5, leg.nut_top))
    tray = tray.cut(leg.hole(1.75, -1, LEG_NUT_FLOOR + 0.1)).cut(leg.hexagon(M3_NUT, LEG_NUT_FLOOR, leg.nut_top + 2))
    check_openings(half, openings)
    return tidy(tray) or tray, domes


def add_thumb_posts(half, tray, outline):
    """The thumb board's four posts. Each nut slides in from the side, above the tray, so nothing is reached from below."""
    thumb, board = half.thumb, half.geo["thumb"]
    floor, nuts = TRAY_TOP, []          # the nuts lie on the tray
    for x, y in half.thumb_screws:
        mouth = unit(nearest_on_outline([x, y], board) - [x, y])        # the slot opens towards the nearest edge
        side = np.array([-mouth[1], mouth[0]])
        turn = math.atan2(mouth[1], mouth[0])

        def box(start, end, width, z0, z1):
            corners = ((start, -width / 2), (end, -width / 2), (end, width / 2), (start, width / 2))
            return prism([[x, y] + mouth * a + side * b for a, b in corners], z0, z1)

        def hexagonal(across_flats, z0, z1):
            return thumb.place(prism(hexagon(across_flats, x, y, turn), z0, z1))

        # the whole post is squared off at the slot's mouth, so the slot's sides don't taper to nothing. Every wall is at least 1.2 mm
        post = Part.makeCylinder(M2_NUT / math.sqrt(3) + 1.7, 3.5, vec(x, y, TRAY_TOP - 0.5))
        post = post.common(prism(outline, TRAY_BOTTOM, 1))
        post = post.fuse(Part.makeCylinder(2.5, 0.5 - TRAY_TOP, vec(x, y, TRAY_TOP - 0.5))).cut(box(2.4, 12, 12, floor, floor + 6))
        tray = tray.fuse(thumb.place(post))
        tray = tray.cut(thumb.post(x, y, TRAY_TOP - 1, 1, 1.2)).cut(hexagonal(M2_NUT, floor, floor + 1.8))
        tray = tray.cut(thumb.place(box(0, 9, M2_NUT, floor, floor + 1.8)))
        nuts.append(hexagonal(4.0, floor + 0.15, floor + 1.75).cut(thumb.post(x, y, -20, 1, 1.0)))
    return tray, nuts


def draw_thumb_tray(half, outline, notches):
    thumb = half.thumb
    tray = add_barrel(thumb, outline, THUMB_BARREL)
    for angle in notches:
        tray = tray.cut(tooth(half, angle, NOTCH_DEPTH, NOTCH_INSIDE))
    tray = tray.cut(thumb.hinge_rod(START - 15, END + 15, HINGE_BORE / 2))
    tray, nuts = add_thumb_posts(half, tray, outline)

    domes = []
    space = thumb.place(prism(outline, TRAY_BOTTOM - 15, TRAY_BOTTOM + 1))     # the feet reach 1 mm into the tray
    for x, w in half.thumb_feet:
        tray, rubber = join_thumb_foot(tray, thumb.from_fold(x, 0, w), thumb.up, thumb.out, space)
        domes.append(rubber)
    return tidy(tray) or tray, domes, nuts


# ---- stand-ins for the things that aren't printed
def draw_boards(half):
    main, thumb = (prism(face(half.geo[name]), 0, BOARD) for name in ("main_edges", "thumb_edges"))
    for hole in half.geo["thumb_holes"]:
        thumb = thumb.cut(prism(hole, -1, 3))
    return half.main.place(main), half.thumb.place(thumb)


def draw_puck(half):
    main, top = half.main, TRAY_TOP
    puck = main.post(*half.puck, top - PUCK_HEIGHT, top - 2.4, PUCK_RADIUS).cut(main.post(*half.puck, -30, 0, 3.1))
    face_ = main.post(*half.puck, top - 3, top, PUCK_RADIUS - 0.02)
    for x, y in half.puck_posts:
        puck = puck.fuse(main.place(Part.makeBox(3, 3, 2.599, vec(x - 1.5, y - 1.5, top - 2.6))).common(face_))
    return puck


def screw_heads(tray, holes, z):
    """M2 socket-head screws at full size: 3.8 mm wide, 2 mm tall, for a 1.5 mm key."""
    heads = [Part.makeCylinder(1.9, 2, vec(x, y, z)).cut(prism(hexagon(1.5, x, y), z + 1, z + 3)) for x, y in holes]
    return Part.makeCompound([tray.place(h) for h in heads])


def puck_hardware(half):
    """The spacers above the main tray, and the washers and nuts below it."""
    main, top, under = half.main, TRAY_TOP, TRAY_TOP - PUCK_WEB
    spacers, nuts = [], []
    for x, y in half.puck_posts:
        spacer = main.post(x, y, top + 0.3, -0.001, 2).fuse(main.post(x, y, top, top + 0.3, 2.5))
        spacers.append(spacer.cut(main.post(x, y, top - 1, 1, 1.1)))
        nut = main.place(prism(hexagon(4, x, y), under - 1.9, under - 0.3)).cut(main.post(x, y, -20, 0, 1.0))
        nuts.append(nut.fuse(main.post(x, y, under - 0.3, under, 2.5).cut(main.post(x, y, -20, 0, 1.1))))
    return Part.makeCompound(spacers), Part.makeCompound(nuts)


def hinge_hardware(half):
    """The M4 x 50 hex-head bolt and its nut. Stock M4 thumbscrews have 16 mm heads, which would hit the desk when flat."""
    main, seat = half.main, START - 1.8
    bolt = main.hinge_hexagon(6.98, seat - 2.8, seat - 0.02).fuse(main.hinge_rod(seat - 0.1, seat + 50, 1.95))
    return bolt, main.hinge_hexagon(6.95, END - 3.5, END - 0.3).cut(main.hinge_rod(0, 40, 2.05))


def leg_hardware(leg):
    """The nut in the tray, the leg's bolt with its lock nut, and the flat foot's bolt."""
    seat = leg.bolt_seat
    nut = leg.hexagon(5.45, LEG_NUT_FLOOR + 0.02, leg.nut_top).cut(leg.hole(1.5, 0, 9))
    bolt = leg.hole(2.75, seat - 3.0, seat - 0.02).fuse(leg.hole(1.45, seat - 0.1, leg.bolt_top)).fuse(leg.hexagon(5.45, -2.55, -0.15))
    flat_bolt = leg.hexagon(5.45, -FOOT_DROP + 0.05, -FOOT_DROP + 2.08).fuse(leg.hole(1.45, -FOOT_DROP + 2, -FOOT_DROP + 10.08))
    return nut, bolt, flat_bolt


# ---- checks
def check_openings(half, openings):
    """Stops if a stowed thumb foot, or the opening for it, is too close to the puck or its screws."""
    puck, *posts = (half.main.fold_xw(*p) for p in (half.puck, *half.puck_posts))
    for foot, opening in zip(half.thumb_feet, openings):
        def nearest(spot, depth):
            """From a spot on the main tray to the part of the stowed foot that's that deep, wherever it is in its slide."""
            points = thumb_foot_below(depth) + foot
            return np.linalg.norm(np.vstack([points, points - (0, SLIDE)]) - spot, axis=1).min()

        to_nut = min(nearest(p, STOWED_GAP) for p in posts) - 2.31
        to_puck = nearest(puck, STOWED_GAP + PLATE - PUCK_HEIGHT) - PUCK_RADIUS
        to_washer = min(opening_face(half, opening).distToShape(Part.Vertex(vec(*p, 0)))[0] for p in half.puck_posts) - 2.5
        print(f"stowed foot: {to_nut:.1f} mm to the nearest nut, {to_puck:.1f} to the puck; its opening: {to_washer:.2f} to a washer")
        assert to_nut > 0.5 and to_puck > 0.5 and to_washer > 0.3, "a thumb foot doesn't fit beside the puck when stowed"


def check_desk(half, name, stance, main_edge, thumb_edge):
    """Prints how far the lowest parts stay above the desk, and stops if one would touch it or a foot wouldn't."""
    main, thumb, up = half.main, half.thumb, np.array(stance["n"])
    points = dict(
        knob=[main.from_fold(main.axis_x, AXIS_Z, START - KNOB_LENGTH) - up * KNOB_RADIUS],
        barrel=[main.from_fold(main.axis_x, AXIS_Z, END) - up * BARREL],
        puck=[main.on_board(half.puck[0] + x, half.puck[1] + y, TRAY_TOP - PUCK_HEIGHT) for x, y in circle(PUCK_RADIUS, 40)],
        main_tray=[main.on_board(p.x, p.y, TRAY_BOTTOM) for p in main_edge.OuterWire.discretize(300)],
        thumb_tray=[half.swing(thumb.on_board(p.x, p.y, TRAY_BOTTOM), stance["turn"]) for p in thumb_edge.OuterWire.discretize(300)])
    heights = {k: half.above_desk(stance, v) for k, v in points.items()}
    print(f"{name}: fold {stance['fold']:g}, tent {stance['tent']:.1f} degrees, leg {stance['leg']:.1f} mm, above the desk:",
          ", ".join(f"{k} {v:.2f}" for k, v in heights.items()))
    assert min(heights.values()) > 0.3, "something touches the desk"
    assert abs(stance["miss"]) < 0.1, "the keyboard would rock, because the far thumb foot doesn't reach the desk"


def save(parts, folder):
    """Saves every part as an exact shape and as a mesh, and returns the names of any that are broken."""
    broken = []
    for name, shape in parts.items():
        shape.exportBrep(f"{folder}/{name}.brep")
        mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.08, AngularDeflection=0.3)
        mesh.write(f"{folder}/{name}.stl")
        volume = sum(s.Volume for s in shape.Solids)
        if (not shape.isValid() or not mesh.isSolid() or mesh.countNonUniformOrientedFacets()
                or abs(mesh.Volume - volume) > 0.03 * abs(volume) + 0.05):
            broken.append(name)
    return broken


def main(folder, typing_fold):
    assert 34 <= typing_fold <= 57, "below 34 degrees the notches run together, and above 57 the thumb tray gets too close to the desk"
    half = Half(folder)
    main_edge, outer_feet = main_outline(half)
    half.place_feet(outer_feet)
    thumb_edge = thumb_outline(half)
    stances = {"flat": half.stance(0), "normal": half.stance(typing_fold)}

    teeth, notches = tooth_angles(half, typing_fold)
    main_tray, main_domes = draw_main_tray(half, main_edge, teeth)
    thumb_tray, thumb_domes, thumb_nuts = draw_thumb_tray(half, thumb_edge, notches)
    place, length = LegPlace(half.main), stances["normal"]["leg"]
    main_board, thumb_board = draw_boards(half)
    hinge_bolt, hinge_nut = hinge_hardware(half)
    leg_nut, leg_bolt, flat_bolt = leg_hardware(place)
    spacers, nuts = puck_hardware(half)

    def leg_dome(drop):
        return dome(place.at - half.main.up * (drop + 0.001), half.main.up)

    parts = dict(
        main_tray=main_tray, thumb_tray=thumb_tray, leg=place.leg(length), leg_flat=place.flat_foot(), knob=draw_knob(half),
        outer_domes=Part.makeCompound(main_domes), thumb_domes=Part.makeCompound(thumb_domes), leg_dome=leg_dome(length),
        dome_flat=leg_dome(FOOT_DROP),
        main_pcb=main_board, thumb_pcb=thumb_board, puck=draw_puck(half), screw=hinge_bolt, m3nut=hinge_nut,
        leg_nut=leg_nut, leg_bolt=leg_bolt, bolt_flat=flat_bolt, nuts_t=Part.makeCompound(thumb_nuts), spacers=spacers, nuts=nuts,
        heads_main=screw_heads(half.main, half.puck_posts, BOARD + 0.01),
        heads_thumb=screw_heads(half.thumb, half.thumb_screws, BOARD + 2.21))
    for name in ("main_tray", "thumb_tray"):
        if len(parts[name].Solids) != 1:
            raise SystemExit(f"{name} came out in {len(parts[name].Solids)} pieces")
        parts[name] = parts[name].Solids[0]
    broken = save(parts, f"{folder}/m")

    for name, stance in stances.items():
        check_desk(half, name, stance, main_edge, thumb_edge)
    main_, thumb = half.main, half.thumb
    joint = dict(line=main_.line, along=main_.along, axis=half.axis, main_out=main_.out, main_up=main_.up, thumb_out=thumb.out,
                 thumb_up=thumb.up, fold=half.fold, desk=half.outer_domes[0][2] - DOME_RADIUS, stances=stances,
                 teeth=teeth, outer_feet=half.outer_feet, thumb_feet=half.thumb_feet)
    with open(f"{folder}/m/joint.json", "w") as file:
        json.dump(joint, file, default=lambda array: array.tolist())
    if broken:
        raise SystemExit("broken parts: " + ", ".join(broken))
    print("every part is a sound, closed solid")


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]))
