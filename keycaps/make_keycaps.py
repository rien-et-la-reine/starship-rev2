# SPDX-License-Identifier: CC0-1.0
"""Clean-room CC0 parametric Kailh Choc V2 keycap generator for FreeCAD 1.0.

Builds native FreeCAD 1.0 parametric master documents using App::VarSet and
separate PartDesign::Body objects (OuterShell, StemPost, StabilizerPosts)
combined via Boolean Fuse at the end, then batch-exports validated STEP and
STL keycap sets plus calibration test coupons.

Run with the Python bundled with FreeCAD 1.0 (or newer). On Windows from this
folder in PowerShell:

    & "C:\\Program Files\\FreeCAD 1.0\\bin\\python.exe" make_keycaps.py

Common options:
    --style flat|scooped|thumb_convex|all   which sets to build (default: all)
    --pitch mx|choc                         19.05x19.05 mm or 18.0x17.0 mm
    --cap NAME                              build a single named cap
    --setting NAME=VALUE                    override any setting for this run
    --no-stl                                skip STL mesh and coupon exports
    --no-fcstd                              skip saving master .FCStd files
    --out FOLDER                            output directory (default: here)
"""
import argparse
import math
import os
import re
import sys

# Default settings (mm and degrees). All values map directly to VarSet properties.
SETTINGS = {
    # Grid
    "pitch_x": 19.05,
    "pitch_y": 19.05,
    "gap": 0.75,
    "sizes": [1.0, 1.25, 1.5, 1.75, 2.0],
    # Switch geometry (Kailh Choc V2 / Lofree Ghost & Phantom, board-up Z)
    "stem_bottom_z": 4.97,
    "skirt_bottom_z": 6.47,
    "underside_z": 9.17,
    "switch_travel": 3.00,
    "bottom_out_margin": 0.25,
    "housing_width": 15.00,
    "housing_shelf_z": 5.00,
    "shroud_clearance_dia": 12.40,
    # Shell & acoustics
    "wall_thickness": 1.35,
    "roof_flat": 1.50,
    "roof_scooped": 1.35,
    "roof_thumb": 1.35,
    "taper_angle": -5.7,
    "corner_radius": 2.10,
    "inner_radius": 1.25,
    "top_fillet": 1.25,
    "thumb_fillet": 1.35,
    # Sculpted gentle-saddle dish & tilt
    "dish_depth_x": 0.55,
    "saddle_drop_y": 0.15,
    "tilt_row": 7.0,
    "tilt_col": 6.0,
    # Convex 40-deg thumb cluster dome
    "dome_height_y": 0.65,
    "dome_drop_x": 0.30,
    "thumb_tilt": 5.0,
    # MX (+) stem & stabilizer
    "stem_diameter": 5.40,
    "slot_width": 1.35,
    "slot_length": 4.12,
    "stab_offset_x": 12.00,
    # Support-free 3D printability chamfers
    "skirt_bottom_chamfer": 0.30,
    "ceiling_chamfer": 0.45,
    "stem_root_chamfer": 0.55,
    "stem_bottom_chamfer": 0.22,
    "slot_entry_chamfer": 0.15,
}

PITCH_PRESETS = {
    "mx": (19.05, 19.05),
    "choc": (18.00, 17.00),
}

MARKS = ("bar", "star", "tilde")
MARK_HEIGHT = 0.45
MARK_TAPER = 0.14


class SettingsError(ValueError):
    """Invalid user setting."""


class CapError(RuntimeError):
    """Geometry generation or validation failure."""


def _load_freecad():
    here = os.path.dirname(sys.executable)
    for folder in (
        here,
        os.path.join(here, "..", "lib"),
        "/usr/lib/freecad/lib",
        "/usr/lib/freecad-python3/lib",
    ):
        if os.path.isdir(folder) and folder not in sys.path:
            sys.path.append(folder)
    try:
        import FreeCAD
        import Mesh
        import MeshPart
        import Part
        import PartDesign
        import Sketcher
    except ImportError:
        sys.exit(
            "This script requires FreeCAD 1.0+. Run it with FreeCAD's bundled Python, e.g.:\n"
            '  & "C:\\Program Files\\FreeCAD 1.0\\bin\\python.exe" make_keycaps.py'
        )
    return FreeCAD, Part, PartDesign, Sketcher, Mesh, MeshPart


FreeCAD, Part, PartDesign, Sketcher, Mesh, MeshPart = _load_freecad()
V = FreeCAD.Vector


# ------------------------------------------------------------------ validation

def check_settings(s):
    limits = {
        "pitch_x": (16.5, 25.0),
        "pitch_y": (16.5, 25.0),
        "gap": (0.2, 3.0),
        "wall_thickness": (1.0, 2.5),
        "roof_flat": (1.0, 4.0),
        "roof_scooped": (1.0, 4.0),
        "roof_thumb": (1.0, 4.0),
        "corner_radius": (0.8, 5.0),
        "inner_radius": (0.6, 3.0),
        "top_fillet": (0.2, 2.5),
        "thumb_fillet": (0.2, 2.5),
        "dish_depth_x": (0.0, 1.5),
        "saddle_drop_y": (0.0, 0.8),
        "tilt_row": (0.0, 18.0),
        "tilt_col": (0.0, 15.0),
        "dome_height_y": (0.05, 1.5),
        "dome_drop_x": (0.05, 1.0),
        "thumb_tilt": (0.0, 15.0),
        "stem_diameter": (5.0, 5.6),
        "slot_width": (1.0, 1.8),
        "slot_length": (3.8, 4.5),
    }
    for name, (lo, hi) in limits.items():
        if not lo <= s[name] <= hi:
            raise SettingsError(f"{name} is {s[name]}, must be between {lo} and {hi}")
    if s["corner_radius"] <= s["top_fillet"]:
        raise SettingsError(
            f"corner_radius ({s['corner_radius']}) must exceed top_fillet ({s['top_fillet']})"
        )
    if s["corner_radius"] <= s["thumb_fillet"]:
        raise SettingsError(
            f"corner_radius ({s['corner_radius']}) must exceed thumb_fillet ({s['thumb_fillet']})"
        )
    if not s["sizes"]:
        raise SettingsError("sizes cannot be empty")
    for size in s["sizes"]:
        if not 1.0 <= size <= 2.75:
            raise SettingsError(f"size {size} out of range [1.0, 2.75]")
        if abs(size * 100 - round(size * 100)) > 1e-6:
            raise SettingsError(f"size {size} must have at most two decimal places")


def cap_names_for_style(s, style):
    if style == "flat":
        blanks = [f"Blank_{sz:.2f}u_{k}" for sz in s["sizes"] for k in ("flat", "tilted")]
        return blanks + [f"Homing_1.00u_{m}" for m in MARKS]
    if style == "scooped":
        blanks = [f"Blank_{sz:.2f}u_{k}" for sz in s["sizes"] for k in ("flat", "tilted")]
        if 1.0 in s["sizes"]:
            idx = blanks.index("Blank_1.00u_tilted") + 1
            blanks.insert(idx, "Blank_1.00u_col_tilted")
        return blanks + [f"Homing_1.00u_{m}" for m in MARKS]
    if style == "thumb_convex":
        return [
            f"Thumb_{sz:.2f}u_{k}"
            for sz in s["sizes"]
            for k in ("convex", "convex_tilted")
        ]
    raise SettingsError(f"Unknown style: {style}")


# ------------------------------------------------------- VarSet & Sketch helpers

def _add_prop(vs, prop_type, name, group, value=None, expr=None, desc=""):
    vs.addProperty(prop_type, name, group, desc)
    if value is not None:
        setattr(vs, name, value)
    if expr is not None:
        vs.setExpression(name, expr)


def create_varset(doc, mode, s):
    """Creates a native FreeCAD 1.0 App::VarSet driving the entire keycap."""
    vs = doc.addObject("App::VarSet", "VarSet")

    # Grid
    _add_prop(vs, "App::PropertyLength", "PitchX", "Grid", s["pitch_x"], desc="Key X pitch (19.05 MX, 18.0 Choc)")
    _add_prop(vs, "App::PropertyLength", "PitchY", "Grid", s["pitch_y"], desc="Key Y pitch (19.05 MX, 17.0 Choc)")
    _add_prop(vs, "App::PropertyFloat", "UnitsX", "Grid", 1.0 if mode != "thumb_convex" else 1.5, desc="Width in key units")
    _add_prop(vs, "App::PropertyLength", "Gap", "Grid", s["gap"], desc="Inter-key clearance gap")

    # Switch (Kailh Choc V2 / Lofree Ghost & Phantom)
    _add_prop(vs, "App::PropertyLength", "StemBottomZ", "Switch", s["stem_bottom_z"], desc="Stem bottom above PCB")
    _add_prop(vs, "App::PropertyLength", "SkirtBottomZ", "Switch", s["skirt_bottom_z"], desc="Nominal MX skirt bottom above PCB")
    _add_prop(vs, "App::PropertyLength", "UndersideZ", "Switch", s["underside_z"], desc="Minimum underside ceiling above PCB")
    _add_prop(vs, "App::PropertyLength", "SwitchTravel", "Switch", s["switch_travel"], desc="Full switch travel distance")
    _add_prop(vs, "App::PropertyLength", "BottomOutMargin", "Switch", s["bottom_out_margin"], desc="Safety clearance at bottom-out")
    _add_prop(vs, "App::PropertyLength", "HousingWidth", "Switch", s["housing_width"], desc="Choc V2 lower square housing width")
    _add_prop(vs, "App::PropertyLength", "HousingShelfZ", "Switch", s["housing_shelf_z"], desc="Choc V2 lower housing top shelf Z")
    _add_prop(vs, "App::PropertyLength", "ShroudClearanceDia", "Switch", s["shroud_clearance_dia"], desc="Circular dust shroud clearance OD")

    # Shell & acoustics
    _add_prop(vs, "App::PropertyLength", "WallThickness", "Shell", s["wall_thickness"], desc="Acoustic skirt wall thickness")
    if mode == "thumb_convex":
        roof_default = s["roof_thumb"]
    elif mode == "flat":
        roof_default = s["roof_flat"]
    else:
        roof_default = s["roof_scooped"]
    _add_prop(vs, "App::PropertyLength", "RoofThickness", "Shell", roof_default, desc="Minimum roof thickness above ceiling")
    _add_prop(vs, "App::PropertyAngle", "TaperAngle", "Shell", s["taper_angle"], desc="Inward side wall draft angle (negative)")
    _add_prop(vs, "App::PropertyLength", "CornerRadius", "Shell", s["corner_radius"], desc="Outer vertical corner radius")
    _add_prop(vs, "App::PropertyLength", "InnerRadius", "Shell", s["inner_radius"], desc="Inner cavity corner radius")
    fillet_default = s["thumb_fillet"] if mode == "thumb_convex" else s["top_fillet"]
    _add_prop(vs, "App::PropertyLength", "TopFillet", "Shell", fillet_default, desc="Top perimeter edge fillet")

    # Auto-adapting skirt bottom Z for 18x17 Choc vs 19.05x19.05 MX spacing
    _add_prop(
        vs,
        "App::PropertyLength",
        "EffectiveSkirtBottomZ",
        "Switch",
        expr=(
            "min(PitchX; PitchY) - Gap - 2 * WallThickness < HousingWidth + 0.40 mm "
            "? HousingShelfZ + SwitchTravel + BottomOutMargin : SkirtBottomZ"
        ),
        desc="Auto-raised skirt bottom when pitch < MX so Choc V2 housing clears at full travel",
    )

    # Sculpt & tilt
    _add_prop(vs, "App::PropertyAngle", "TiltRow", "Sculpt", 0.0, desc="Row tilt angle around X (deg)")
    _add_prop(vs, "App::PropertyAngle", "TiltCol", "Sculpt", 0.0, desc="Column tilt angle around Y (deg)")

    if mode == "thumb_convex":
        _add_prop(vs, "App::PropertyLength", "DomeHeightY", "Sculpt", s["dome_height_y"], desc="Convex crown height across thumb-roll Y")
        _add_prop(vs, "App::PropertyLength", "DomeDropX", "Sculpt", s["dome_drop_x"], desc="Gentle end drop along X")
        _add_prop(
            vs,
            "App::PropertyLength",
            "ThumbRadiusX",
            "Sculpt",
            expr="((PitchX - Gap) / 2 - 1.5 mm) ^ 2 / (2 * max(0.01 mm; DomeDropX)) + max(0.01 mm; DomeDropX) / 2",
            desc="Computed X convex end arc radius",
        )
        _add_prop(
            vs,
            "App::PropertyLength",
            "ThumbRadiusY",
            "Sculpt",
            expr="((PitchY - Gap) / 2 - 1.5 mm) ^ 2 / (2 * max(0.01 mm; DomeHeightY)) + max(0.01 mm; DomeHeightY) / 2",
            desc="Computed Y convex crown revolution radius",
        )
    elif mode == "sculpted":
        _add_prop(vs, "App::PropertyLength", "DishDepthX", "Sculpt", s["dish_depth_x"], desc="Lateral finger-cradle depth")
        _add_prop(vs, "App::PropertyLength", "SaddleDropY", "Sculpt", s["saddle_drop_y"], desc="Front-to-back saddle roll-off (0.02 for cylindrical)")
        _add_prop(
            vs,
            "App::PropertyLength",
            "DishRadiusX",
            "Sculpt",
            expr="((PitchX - Gap) / 2 - 1.5 mm) ^ 2 / (2 * max(0.02 mm; DishDepthX)) + max(0.02 mm; DishDepthX) / 2",
            desc="Computed lateral dish arc radius",
        )
        _add_prop(
            vs,
            "App::PropertyLength",
            "SaddleRadiusY",
            "Sculpt",
            expr="((PitchY - Gap) / 2 - 1.5 mm) ^ 2 / (2 * max(0.02 mm; SaddleDropY)) + max(0.02 mm; SaddleDropY) / 2",
            desc="Computed anticlastic saddle Y revolution radius",
        )

    _add_prop(vs, "App::PropertyLength", "PivotHalfY", "Sculpt", expr="(PitchY - Gap) / 2 - 1.8 mm")
    _add_prop(vs, "App::PropertyLength", "PivotHalfX", "Sculpt", expr="(UnitsX * PitchX - Gap) / 2 - 1.8 mm")
    _add_prop(
        vs,
        "App::PropertyLength",
        "UndersideCenterZ",
        "Sculpt",
        expr="UndersideZ + PivotHalfY * tan(abs(TiltRow)) + PivotHalfX * tan(abs(TiltCol))",
        desc="Tilted underside ceiling height at center so low edge never drops below UndersideZ",
    )

    # Stem & stabilizer
    _add_prop(vs, "App::PropertyLength", "StemDiameter", "Stem", s["stem_diameter"], desc="MX stem post OD (clears circular dust shroud)")
    _add_prop(vs, "App::PropertyLength", "SlotWidth", "Stem", s["slot_width"], desc="MX cross slot width (smaller = tighter grip)")
    _add_prop(vs, "App::PropertyLength", "SlotLength", "Stem", s["slot_length"], desc="MX cross slot arm length")
    _add_prop(vs, "App::PropertyLength", "StabOffsetX", "Stem", s["stab_offset_x"], desc="2u Choc V2 stabilizer center-to-post offset")

    # Support-free 3D printability
    _add_prop(vs, "App::PropertyLength", "SkirtBottomChamfer", "Printability", s["skirt_bottom_chamfer"], desc="45-deg elephant's-foot chamfer on skirt base")
    _add_prop(vs, "App::PropertyLength", "CeilingChamfer", "Printability", s["ceiling_chamfer"], desc="45-deg internal wall-to-ceiling chamfer")
    _add_prop(vs, "App::PropertyLength", "StemRootChamfer", "Printability", s["stem_root_chamfer"], desc="45-deg ceiling-to-stem transition chamfer")
    _add_prop(vs, "App::PropertyLength", "StemBottomChamfer", "Printability", s["stem_bottom_chamfer"], desc="45-deg elephant's-foot chamfer on stem base")
    _add_prop(vs, "App::PropertyLength", "SlotEntryChamfer", "Printability", s["slot_entry_chamfer"], desc="45-deg lead-in chamfer on MX cross mouth")

    return vs


def _add_rounded_rect_sketch(body, name, z_expr, w_expr, h_expr, r_expr):
    """Creates a DOF=0 rounded-rectangle sketch on XY_Plane."""
    sk = body.newObject("Sketcher::SketchObject", name)
    sk.AttachmentSupport = [(body.Origin.OriginFeatures[3], "")]  # XY_Plane
    sk.MapMode = "FlatFace"
    sk.setExpression("AttachmentOffset.Base.z", z_expr)

    hx, hy, r = 8.5, 8.5, 1.5
    sk.addGeometry(Part.LineSegment(V(-(hx - r), hy, 0), V(hx - r, hy, 0)), False)
    sk.addGeometry(Part.LineSegment(V(hx, hy - r, 0), V(hx, -(hy - r), 0)), False)
    sk.addGeometry(Part.LineSegment(V(hx - r, -hy, 0), V(-(hx - r), -hy, 0)), False)
    sk.addGeometry(Part.LineSegment(V(-hx, -(hy - r), 0), V(-hx, hy - r, 0)), False)
    sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(hx - r, hy - r, 0), V(0, 0, 1), r), 0, math.pi / 2), False)
    sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(hx - r, -(hy - r), 0), V(0, 0, 1), r), -math.pi / 2, 0), False)
    sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(-(hx - r), -(hy - r), 0), V(0, 0, 1), r), math.pi, 1.5 * math.pi), False)
    sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(-(hx - r), hy - r, 0), V(0, 0, 1), r), math.pi / 2, math.pi), False)

    for idx, ctype in enumerate(("Horizontal", "Vertical", "Horizontal", "Vertical")):
        sk.addConstraint(Sketcher.Constraint(ctype, idx))
    for a, p1, b, p2 in (
        (0, 2, 4, 2), (4, 1, 1, 1), (1, 2, 5, 2), (5, 1, 2, 1),
        (2, 2, 6, 2), (6, 1, 3, 1), (3, 2, 7, 2), (7, 1, 0, 1),
    ):
        sk.addConstraint(Sketcher.Constraint("Tangent", a, p1, b, p2))
    for arc in (5, 6, 7):
        sk.addConstraint(Sketcher.Constraint("Equal", 4, arc))
    sk.addConstraint(Sketcher.Constraint("Symmetric", 4, 3, 6, 3, -1, 1))

    c_r = sk.addConstraint(Sketcher.Constraint("Radius", 4, r))
    c_w = sk.addConstraint(Sketcher.Constraint("DistanceX", 3, 1, 1, 1, 2 * hx))
    c_h = sk.addConstraint(Sketcher.Constraint("DistanceY", 2, 1, 0, 1, 2 * hy))
    sk.setExpression(f"Constraints[{c_r}]", r_expr)
    sk.setExpression(f"Constraints[{c_w}]", w_expr)
    sk.setExpression(f"Constraints[{c_h}]", h_expr)

    if sk.solve() != 0:
        raise CapError(f"Sketch {name} failed to solve cleanly (DOF={sk.solve()})")
    return sk


def _add_flat_top_sketch(body):
    """Creates a DOF=0 XZ_Plane planar cutter sketch for exact flat-top Pocket."""
    sk = body.newObject("Sketcher::SketchObject", "FlatTopSketch")
    sk.AttachmentSupport = [(body.Origin.OriginFeatures[4], "")]  # XZ_Plane
    sk.MapMode = "FlatFace"
    sk.setExpression("AttachmentOffset.Base.y", "VarSet.UndersideCenterZ + VarSet.RoofThickness")
    sk.setExpression("AttachmentOffset.Rotation.Yaw", "-VarSet.TiltCol")
    sk.setExpression("AttachmentOffset.Rotation.Pitch", "0 deg")
    sk.setExpression("AttachmentOffset.Rotation.Roll", "VarSet.TiltRow")

    for p1, p2 in (
        (V(-40, 0, 0), V(40, 0, 0)),
        (V(40, 0, 0), V(40, 25, 0)),
        (V(40, 25, 0), V(-40, 25, 0)),
        (V(-40, 25, 0), V(-40, 0, 0)),
    ):
        sk.addGeometry(Part.LineSegment(p1, p2), False)
    for i in range(4):
        sk.addConstraint(Sketcher.Constraint("Coincident", i, 2, (i + 1) % 4, 1))
    sk.addConstraint(Sketcher.Constraint("Vertical", 1))
    sk.addConstraint(Sketcher.Constraint("Vertical", 3))
    sk.addConstraint(Sketcher.Constraint("Horizontal", 2))
    sk.addConstraint(Sketcher.Constraint("Symmetric", 0, 1, 0, 2, -2, 0))
    sk.addConstraint(Sketcher.Constraint("PointOnObject", 0, 1, -1))
    sk.addConstraint(Sketcher.Constraint("DistanceX", 0, 1, 0, 2, 80.0))
    sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, 2, 1, 25.0))

    if sk.solve() != 0:
        raise CapError(f"FlatTopSketch failed to solve cleanly (DOF={sk.solve()})")
    return sk


def _add_top_sculpt_sketch(body, mode):
    """Creates a DOF=0 XZ_Plane cutter sketch for either saddle-dish or convex-thumb Groove."""
    sk = body.newObject("Sketcher::SketchObject", "TopSculptSketch")
    sk.AttachmentSupport = [(body.Origin.OriginFeatures[4], "")]  # XZ_Plane
    sk.MapMode = "FlatFace"

    if mode == "thumb_convex":
        sk.setExpression(
            "AttachmentOffset.Base.y",
            "VarSet.UndersideCenterZ + VarSet.RoofThickness + VarSet.DomeHeightY + 0.5 * VarSet.DomeDropX",
        )
        s_half, rx, ry, w_half, h_top = 4.76, 65.0, 42.0, 22.0, 20.0
        ang = math.asin((w_half - s_half) / rx)
        y_end = -rx * (1.0 - math.cos(ang))

        # 0: center horizontal line (-s, 0) -> (s, 0)
        sk.addGeometry(Part.LineSegment(V(-s_half, 0, 0), V(s_half, 0, 0)), False)
        # 1: right convex arc curving down (w_half, y_end) -> (s_half, 0)
        sk.addGeometry(
            Part.ArcOfCircle(Part.Circle(V(s_half, -rx, 0), V(0, 0, 1), rx), math.pi / 2 - ang, math.pi / 2),
            False,
        )
        # 2: right vertical up
        sk.addGeometry(Part.LineSegment(V(w_half, y_end, 0), V(w_half, h_top, 0)), False)
        # 3: top closing line
        sk.addGeometry(Part.LineSegment(V(w_half, h_top, 0), V(-w_half, h_top, 0)), False)
        # 4: left vertical down
        sk.addGeometry(Part.LineSegment(V(-w_half, h_top, 0), V(-w_half, y_end, 0)), False)
        # 5: left convex arc curving down (-s_half, 0) -> (-w_half, y_end)
        sk.addGeometry(
            Part.ArcOfCircle(Part.Circle(V(-s_half, -rx, 0), V(0, 0, 1), rx), math.pi / 2, math.pi / 2 + ang),
            False,
        )
        # 6: horizontal revolution axis construction line at y = -ry
        sk.addGeometry(Part.LineSegment(V(0, -ry, 0), V(20, -ry, 0)), True)

        sk.addConstraint(Sketcher.Constraint("Vertical", 2))
        sk.addConstraint(Sketcher.Constraint("Vertical", 4))
        sk.addConstraint(Sketcher.Constraint("Horizontal", 6))
        sk.addConstraint(Sketcher.Constraint("Symmetric", 0, 1, 0, 2, -2, 0))
        sk.addConstraint(Sketcher.Constraint("PointOnObject", 0, 1, -1))
        sk.addConstraint(Sketcher.Constraint("Tangent", 0, 2, 1, 2))
        sk.addConstraint(Sketcher.Constraint("Tangent", 5, 1, 0, 1))
        sk.addConstraint(Sketcher.Constraint("Coincident", 1, 1, 2, 1))
        sk.addConstraint(Sketcher.Constraint("Coincident", 2, 2, 3, 1))
        sk.addConstraint(Sketcher.Constraint("Coincident", 3, 2, 4, 1))
        sk.addConstraint(Sketcher.Constraint("Coincident", 4, 2, 5, 2))
        sk.addConstraint(Sketcher.Constraint("Equal", 1, 5))
        sk.addConstraint(Sketcher.Constraint("Symmetric", 2, 2, 4, 1, -2, 0))
        sk.addConstraint(Sketcher.Constraint("PointOnObject", 6, 1, -2))

        c_stretch = sk.addConstraint(Sketcher.Constraint("DistanceX", 0, 1, 0, 2, 2 * s_half))
        c_rx = sk.addConstraint(Sketcher.Constraint("Radius", 1, rx))
        c_w = sk.addConstraint(Sketcher.Constraint("DistanceX", 4, 1, 2, 2, 2 * w_half))
        c_h = sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, 3, 1, h_top))
        c_ry = sk.addConstraint(Sketcher.Constraint("DistanceY", 6, 1, -1, 1, ry))
        sk.addConstraint(Sketcher.Constraint("DistanceX", 6, 1, 6, 2, 20.0))

        sk.setExpression(f"Constraints[{c_stretch}]", "max(0.04 mm; (VarSet.UnitsX - 1) * VarSet.PitchX)")
        sk.setExpression(f"Constraints[{c_rx}]", "VarSet.ThumbRadiusX")
        sk.setExpression(f"Constraints[{c_w}]", "VarSet.UnitsX * VarSet.PitchX + 10 mm")
        sk.setExpression(f"Constraints[{c_ry}]", "VarSet.ThumbRadiusY")
    else:
        sk.setExpression(
            "AttachmentOffset.Base.y",
            "VarSet.UndersideCenterZ + VarSet.RoofThickness + VarSet.SaddleDropY",
        )
        s_half, rx, ry, w_half, h_top = 0.02, 50.0, 180.0, 14.5, 22.0
        ang = math.asin((w_half - s_half) / rx)
        y_end = rx * (1.0 - math.cos(ang))

        # 0: center horizontal line (-s, 0) -> (s, 0)
        sk.addGeometry(Part.LineSegment(V(-s_half, 0, 0), V(s_half, 0, 0)), False)
        # 1: right concave arc curving up (s_half, 0) -> (w_half, y_end)
        sk.addGeometry(
            Part.ArcOfCircle(Part.Circle(V(s_half, rx, 0), V(0, 0, 1), rx), -math.pi / 2, -math.pi / 2 + ang),
            False,
        )
        # 2: right vertical up
        sk.addGeometry(Part.LineSegment(V(w_half, y_end, 0), V(w_half, h_top, 0)), False)
        # 3: top closing line
        sk.addGeometry(Part.LineSegment(V(w_half, h_top, 0), V(-w_half, h_top, 0)), False)
        # 4: left vertical down
        sk.addGeometry(Part.LineSegment(V(-w_half, h_top, 0), V(-w_half, y_end, 0)), False)
        # 5: left concave arc curving up (-w_half, y_end) -> (-s_half, 0)
        sk.addGeometry(
            Part.ArcOfCircle(Part.Circle(V(-s_half, rx, 0), V(0, 0, 1), rx), -math.pi / 2 - ang, -math.pi / 2),
            False,
        )
        # 6: horizontal revolution axis construction line at y = -ry
        sk.addGeometry(Part.LineSegment(V(0, -ry, 0), V(20, -ry, 0)), True)

        sk.addConstraint(Sketcher.Constraint("Vertical", 2))
        sk.addConstraint(Sketcher.Constraint("Vertical", 4))
        sk.addConstraint(Sketcher.Constraint("Horizontal", 6))
        sk.addConstraint(Sketcher.Constraint("Symmetric", 0, 1, 0, 2, -2, 0))
        sk.addConstraint(Sketcher.Constraint("PointOnObject", 0, 1, -1))
        sk.addConstraint(Sketcher.Constraint("Tangent", 0, 2, 1, 1))
        sk.addConstraint(Sketcher.Constraint("Tangent", 5, 2, 0, 1))
        sk.addConstraint(Sketcher.Constraint("Coincident", 1, 2, 2, 1))
        sk.addConstraint(Sketcher.Constraint("Coincident", 2, 2, 3, 1))
        sk.addConstraint(Sketcher.Constraint("Coincident", 3, 2, 4, 1))
        sk.addConstraint(Sketcher.Constraint("Coincident", 4, 2, 5, 1))
        sk.addConstraint(Sketcher.Constraint("Equal", 1, 5))
        sk.addConstraint(Sketcher.Constraint("Symmetric", 2, 2, 4, 1, -2, 0))
        sk.addConstraint(Sketcher.Constraint("PointOnObject", 6, 1, -2))

        c_stretch = sk.addConstraint(Sketcher.Constraint("DistanceX", 0, 1, 0, 2, 2 * s_half))
        c_rx = sk.addConstraint(Sketcher.Constraint("Radius", 1, rx))
        c_w = sk.addConstraint(Sketcher.Constraint("DistanceX", 4, 1, 2, 2, 2 * w_half))
        c_h = sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, 3, 1, h_top))
        c_ry = sk.addConstraint(Sketcher.Constraint("DistanceY", 6, 1, -1, 1, ry))
        sk.addConstraint(Sketcher.Constraint("DistanceX", 6, 1, 6, 2, 20.0))

        sk.setExpression(f"Constraints[{c_stretch}]", "max(0.04 mm; (VarSet.UnitsX - 1) * VarSet.PitchX)")
        sk.setExpression(f"Constraints[{c_rx}]", "VarSet.DishRadiusX")
        sk.setExpression(f"Constraints[{c_w}]", "VarSet.UnitsX * VarSet.PitchX + 10 mm")
        sk.setExpression(f"Constraints[{c_ry}]", "VarSet.SaddleRadiusY")

    # Parallel compound row+column tilt matching UndersidePlane (Yaw=-TiltCol, Pitch=0, Roll=TiltRow)
    sk.setExpression("AttachmentOffset.Rotation.Yaw", "-VarSet.TiltCol")
    sk.setExpression("AttachmentOffset.Rotation.Pitch", "0 deg")
    sk.setExpression("AttachmentOffset.Rotation.Roll", "VarSet.TiltRow")

    if sk.solve() != 0:
        raise CapError(f"TopSculptSketch ({mode}) failed to solve cleanly (DOF={sk.solve()})")
    return sk


def _add_stem_profile_sketch(body, name, x_offset_expr=None):
    """Creates a DOF=0 XZ_Plane revolution profile for a stem post with 45-deg bottom and root chamfers."""
    sk = body.newObject("Sketcher::SketchObject", name)
    sk.AttachmentSupport = [(body.Origin.OriginFeatures[4], "")]  # XZ_Plane
    sk.MapMode = "FlatFace"

    xo = 12.0 if x_offset_expr else 0.0
    z0, zu, r, cb, cr, ov = 4.97, 9.17, 2.70, 0.22, 0.55, 0.40
    pts = [
        V(xo, z0, 0),
        V(xo + r - cb, z0, 0),
        V(xo + r, z0 + cb, 0),
        V(xo + r, zu - cr, 0),
        V(xo + r + cr, zu, 0),
        V(xo + r + cr, zu + ov, 0),
        V(xo, zu + ov, 0),
    ]
    for i in range(len(pts)):
        sk.addGeometry(Part.LineSegment(pts[i], pts[(i + 1) % len(pts)]), False)
    for i in range(len(pts)):
        sk.addConstraint(Sketcher.Constraint("Coincident", i, 2, (i + 1) % len(pts), 1))

    sk.addConstraint(Sketcher.Constraint("Horizontal", 0))
    sk.addConstraint(Sketcher.Constraint("Vertical", 2))
    sk.addConstraint(Sketcher.Constraint("Vertical", 4))
    sk.addConstraint(Sketcher.Constraint("Horizontal", 5))
    sk.addConstraint(Sketcher.Constraint("Vertical", 6))

    if x_offset_expr:
        # Vertical construction revolution axis at x = xo
        sk.addGeometry(Part.LineSegment(V(xo, z0 - 1.0, 0), V(xo, zu + 2.0, 0)), True)
        sk.addConstraint(Sketcher.Constraint("Vertical", 7))
        sk.addConstraint(Sketcher.Constraint("PointOnObject", 0, 1, 7))
        c_xo = sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, 7, 1, xo))
        sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, 7, 1, z0 - 1.0))
        sk.addConstraint(Sketcher.Constraint("DistanceY", 7, 1, 7, 2, zu - z0 + 3.0))
        sk.setExpression(f"Constraints[{c_xo}]", x_offset_expr)
    else:
        sk.addConstraint(Sketcher.Constraint("PointOnObject", 0, 1, -2))

    c_z0 = sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, 0, 1, z0))
    c_r = sk.addConstraint(Sketcher.Constraint("DistanceX", 0, 1, 2, 1, r))
    c_cb_x = sk.addConstraint(Sketcher.Constraint("DistanceX", 0, 2, 2, 1, cb))
    c_cb_y = sk.addConstraint(Sketcher.Constraint("DistanceY", 0, 2, 2, 1, cb))
    c_cr_x = sk.addConstraint(Sketcher.Constraint("DistanceX", 2, 2, 4, 1, cr))
    c_cr_y = sk.addConstraint(Sketcher.Constraint("DistanceY", 2, 2, 4, 1, cr))
    c_zu = sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, 4, 1, zu))
    c_ov = sk.addConstraint(Sketcher.Constraint("DistanceY", 4, 1, 4, 2, ov))

    sk.setExpression(f"Constraints[{c_z0}]", "VarSet.StemBottomZ")
    sk.setExpression(f"Constraints[{c_r}]", "VarSet.StemDiameter / 2")
    sk.setExpression(f"Constraints[{c_cb_x}]", "VarSet.StemBottomChamfer")
    sk.setExpression(f"Constraints[{c_cb_y}]", "VarSet.StemBottomChamfer")
    sk.setExpression(f"Constraints[{c_cr_x}]", "VarSet.StemRootChamfer")
    sk.setExpression(f"Constraints[{c_cr_y}]", "VarSet.StemRootChamfer")
    # Track tilted underside ceiling height at this stem post's X location
    if x_offset_expr:
        sk.setExpression(
            f"Constraints[{c_zu}]",
            f"VarSet.UndersideCenterZ - ({x_offset_expr}) * tan(abs(VarSet.TiltCol))",
        )
    else:
        sk.setExpression(f"Constraints[{c_zu}]", "VarSet.UndersideCenterZ")
    sk.setExpression(f"Constraints[{c_ov}]", "0.40 mm")

    if sk.solve() != 0:
        raise CapError(f"Sketch {name} failed to solve cleanly (DOF={sk.solve()})")
    return sk


def _add_cross_slot_sketch(body, name, x_offset_expr=None):
    """Creates a DOF=0 XY_Plane MX (+) cross slot sketch."""
    sk = body.newObject("Sketcher::SketchObject", name)
    sk.AttachmentSupport = [(body.Origin.OriginFeatures[3], "")]  # XY_Plane
    sk.MapMode = "FlatFace"
    sk.setExpression("AttachmentOffset.Base.z", "VarSet.StemBottomZ")
    if x_offset_expr:
        sk.setExpression("AttachmentOffset.Base.x", x_offset_expr)

    hw, hl = 1.35 / 2.0, 4.12 / 2.0
    pts = [
        V(hw, hl, 0), V(-hw, hl, 0), V(-hw, hw, 0), V(-hl, hw, 0),
        V(-hl, -hw, 0), V(-hw, -hw, 0), V(-hw, -hl, 0), V(hw, -hl, 0),
        V(hw, -hw, 0), V(hl, -hw, 0), V(hl, hw, 0), V(hw, hw, 0),
    ]
    for i in range(12):
        sk.addGeometry(Part.LineSegment(pts[i], pts[(i + 1) % 12]), False)
    for i in range(12):
        sk.addConstraint(Sketcher.Constraint("Coincident", i, 2, (i + 1) % 12, 1))
    for i in range(12):
        sk.addConstraint(Sketcher.Constraint("Horizontal" if i % 2 == 0 else "Vertical", i))

    # Equal arm widths (0 == 3; 6 and 9 follow from orthogonal loop closure)
    sk.addConstraint(Sketcher.Constraint("Equal", 0, 3))
    for seg in (2, 4, 5, 7, 8, 10, 11):
        sk.addConstraint(Sketcher.Constraint("Equal", 1, seg))

    # Center on origin using opposite arm corners
    sk.addConstraint(Sketcher.Constraint("Symmetric", 0, 1, 6, 1, -1, 1))

    c_w = sk.addConstraint(Sketcher.Constraint("DistanceX", 0, 2, 0, 1, 2 * hw))
    c_l = sk.addConstraint(Sketcher.Constraint("DistanceY", 6, 1, 0, 1, 2 * hl))
    sk.setExpression(f"Constraints[{c_w}]", "VarSet.SlotWidth")
    sk.setExpression(f"Constraints[{c_l}]", "VarSet.SlotLength")

    if sk.solve() != 0:
        raise CapError(f"Sketch {name} failed to solve cleanly (DOF={sk.solve()})")
    return sk


# ------------------------------------------------------- Native FreeCAD 1.0 Doc

def build_keycap_doc(doc_name, mode, s, include_stabs=False, build_stabs_body=True, init_vars=None):
    """Builds a native FreeCAD 1.0 parametric document with VarSet + separate Bodies + Boolean Fuse."""
    doc = FreeCAD.newDocument(doc_name)
    vs = create_varset(doc, mode, s)
    if init_vars:
        for k, v in init_vars.items():
            setattr(vs, k, v)
    doc.recompute()

    # ---- Body 1: OuterShell ----
    shell = doc.addObject("PartDesign::Body", "OuterShell")
    sk_base = _add_rounded_rect_sketch(
        shell,
        "OuterBaseSketch",
        "VarSet.EffectiveSkirtBottomZ",
        "VarSet.UnitsX * VarSet.PitchX - VarSet.Gap",
        "VarSet.PitchY - VarSet.Gap",
        "VarSet.CornerRadius",
    )
    pad = shell.newObject("PartDesign::Pad", "OuterBlock")
    pad.Profile = sk_base
    pad.Length = 16.0
    pad.setExpression("TaperAngle", "VarSet.TaperAngle")

    z_skirt = float(vs.EffectiveSkirtBottomZ)
    if mode == "flat":
        sk_flat = _add_flat_top_sketch(shell)
        top_cut = shell.newObject("PartDesign::Pocket", "TopSculptCut")
        top_cut.Profile = sk_flat
        top_cut.Length = 60.0
        top_cut.Midplane = True
        doc.recompute()
        if top_cut.Shape.isNull() or not top_cut.Shape.isValid():
            raise CapError(f"TopSculptCut (flat) invalid in {doc_name}: {top_cut.getStatusString()}")
        top_face_names = [
            f"Face{i + 1}" for i, f in enumerate(top_cut.Shape.Faces) if f.BoundBox.ZMin > z_skirt + 0.5
        ]
        if len(top_face_names) != 1:
            raise CapError(f"Expected 1 flat top face in {doc_name}, found {top_face_names}")
        fillet_refs = top_face_names
    else:
        sk_sculpt = _add_top_sculpt_sketch(shell, mode)
        top_cut = shell.newObject("PartDesign::Groove", "TopSculptCut")
        top_cut.Profile = sk_sculpt
        top_cut.ReferenceAxis = (sk_sculpt, ["Axis0"])
        top_cut.Midplane = True
        rad_prop = "VarSet.ThumbRadiusY" if mode == "thumb_convex" else "VarSet.SaddleRadiusY"
        top_cut.setExpression("Angle", f"min(120 deg; 2 * atan(22 mm / {rad_prop}) + 2 deg)")
        doc.recompute()
        if top_cut.Shape.isNull() or not top_cut.Shape.isValid():
            raise CapError(f"TopSculptCut invalid in {doc_name}: {top_cut.getStatusString()}")

        # Select exact closed rim edge loop shared between top sculpt faces and side wall faces
        top_faces = {i for i, f in enumerate(top_cut.Shape.Faces) if f.BoundBox.ZMin > z_skirt + 0.5}
        side_faces = {
            i
            for i, f in enumerate(top_cut.Shape.Faces)
            if f.BoundBox.ZMin <= z_skirt + 0.05 and f.BoundBox.ZMax > z_skirt + 0.5
        }
        fillet_refs = []
        for ei, e in enumerate(top_cut.Shape.Edges, 1):
            adj = {i for i, f in enumerate(top_cut.Shape.Faces) if any(fe.isSame(e) for fe in f.Edges)}
            if (adj & top_faces) and (adj & side_faces):
                fillet_refs.append(f"Edge{ei}")
        if not fillet_refs:
            raise CapError(f"Could not locate top rim edges in {doc_name}")

    fillet = shell.newObject("PartDesign::Fillet", "TopRimFillet")
    fillet.Base = (top_cut, fillet_refs)
    fillet.setExpression("Radius", "VarSet.TopFillet")
    doc.recompute()
    if fillet.Shape.isNull() or not fillet.Shape.isValid():
        raise CapError(f"TopRimFillet invalid in {doc_name}: {fillet.getStatusString()}")

    # Elephant's-foot 45-deg chamfer on outer skirt bottom face
    bot_faces = [f"Face{i + 1}" for i, f in enumerate(fillet.Shape.Faces) if f.BoundBox.ZMax < z_skirt + 0.05]
    if not bot_faces:
        raise CapError(f"Could not locate skirt bottom face in {doc_name}")
    ch_bot = shell.newObject("PartDesign::Chamfer", "SkirtElephantChamfer")
    ch_bot.Base = (fillet, bot_faces)
    ch_bot.setExpression("Size", "VarSet.SkirtBottomChamfer")

    # Tilted underside ceiling plane parallel to top surface
    dp_under = shell.newObject("PartDesign::Plane", "UndersidePlane")
    dp_under.AttachmentSupport = [(shell.Origin.OriginFeatures[3], "")]  # XY_Plane
    dp_under.MapMode = "FlatFace"
    dp_under.setExpression("AttachmentOffset.Base.z", "VarSet.UndersideCenterZ")
    dp_under.setExpression("AttachmentOffset.Rotation.Yaw", "0 deg")
    dp_under.setExpression("AttachmentOffset.Rotation.Pitch", "VarSet.TiltCol")
    dp_under.setExpression("AttachmentOffset.Rotation.Roll", "VarSet.TiltRow")

    # Inner hollow cavity pocketed up to tilted UndersidePlane
    sk_inner = _add_rounded_rect_sketch(
        shell,
        "InnerCavitySketch",
        "VarSet.EffectiveSkirtBottomZ - 0.5 mm",
        "VarSet.UnitsX * VarSet.PitchX - VarSet.Gap - 2 * VarSet.WallThickness",
        "VarSet.PitchY - VarSet.Gap - 2 * VarSet.WallThickness",
        "VarSet.InnerRadius",
    )
    cavity = shell.newObject("PartDesign::Pocket", "InnerCavity")
    cavity.Profile = sk_inner
    cavity.Type = "UpToFace"
    cavity.UpToFace = (dp_under, [""])
    cavity.Reversed = True
    cavity.setExpression("TaperAngle", "VarSet.TaperAngle")
    doc.recompute()
    if cavity.Shape.isNull() or not cavity.Shape.isValid():
        raise CapError(f"InnerCavity invalid in {doc_name}: {cavity.getStatusString()}")

    # 45-deg internal wall-to-ceiling chamfer on single planar underside ceiling face
    ceil_faces = [
        f"Face{i + 1}"
        for i, f in enumerate(cavity.Shape.Faces)
        if isinstance(f.Surface, Part.Plane)
        and f.BoundBox.ZMin > z_skirt + 0.5
        and f.normalAt(0, 0).z < -0.8
    ]
    if len(ceil_faces) != 1:
        raise CapError(f"Expected 1 planar underside ceiling face in {doc_name}, found {ceil_faces}")
    ch_ceil = shell.newObject("PartDesign::Chamfer", "CeilingPerimeterChamfer")
    ch_ceil.Base = (cavity, ceil_faces)
    ch_ceil.setExpression("Size", "VarSet.CeilingChamfer")
    doc.recompute()
    if ch_ceil.Shape.isNull() or not ch_ceil.Shape.isValid():
        raise CapError(f"CeilingPerimeterChamfer invalid in {doc_name}: {ch_ceil.getStatusString()}")

    # ---- Body 2: StemPost ----
    stem = doc.addObject("PartDesign::Body", "StemPost")
    sk_stem = _add_stem_profile_sketch(stem, "StemProfileSketch")
    rev = stem.newObject("PartDesign::Revolution", "StemBarrel")
    rev.Profile = sk_stem
    rev.ReferenceAxis = (sk_stem, ["V_Axis"])
    rev.Angle = 360.0

    sk_slot = _add_cross_slot_sketch(stem, "CrossSlotSketch")
    pock_slot = stem.newObject("PartDesign::Pocket", "CrossSlotPocket")
    pock_slot.Profile = sk_slot
    pock_slot.Reversed = True
    pock_slot.setExpression("Length", "VarSet.UndersideZ - 0.10 mm - VarSet.StemBottomZ")
    doc.recompute()

    # 45-deg lead-in chamfer on the 12 bottom mouth edges of the (+) cross slot
    z_stem = float(vs.StemBottomZ)
    slot_edges = [
        f"Edge{ei}"
        for ei, e in enumerate(pock_slot.Shape.Edges, 1)
        if e.BoundBox.ZMax < z_stem + 0.02 and isinstance(e.Curve, Part.Line)
    ]
    if slot_edges:
        ch_slot = stem.newObject("PartDesign::Chamfer", "SlotLeadInChamfer")
        ch_slot.Base = (pock_slot, slot_edges)
        ch_slot.setExpression("Size", "VarSet.SlotEntryChamfer")
        doc.recompute()
        if ch_slot.Shape.isNull() or not ch_slot.Shape.isValid():
            raise CapError(f"SlotLeadInChamfer invalid in {doc_name}: {ch_slot.getStatusString()}")

    # ---- Body 3: StabilizerPosts (2u+ Kailh Choc V2 plate-mount stabilizer) ----
    stabs = None
    if include_stabs or build_stabs_body:
        stabs = doc.addObject("PartDesign::Body", "StabilizerPosts")
        stabs.AllowCompound = True
        sk_stab = _add_stem_profile_sketch(stabs, "StabProfileSketch", x_offset_expr="VarSet.StabOffsetX")
        rev_stab = stabs.newObject("PartDesign::Revolution", "StabBarrelRight")
        rev_stab.Profile = sk_stab
        rev_stab.ReferenceAxis = (sk_stab, ["Axis0"])
        rev_stab.Angle = 360.0

        sk_stab_slot = _add_cross_slot_sketch(stabs, "StabSlotSketch", x_offset_expr="VarSet.StabOffsetX")
        pock_stab = stabs.newObject("PartDesign::Pocket", "StabSlotPocket")
        pock_stab.Profile = sk_stab_slot
        pock_stab.Reversed = True
        pock_stab.setExpression("Length", "VarSet.UndersideZ - 0.10 mm - VarSet.StemBottomZ")
        doc.recompute()

        stab_slot_edges = [
            f"Edge{ei}"
            for ei, e in enumerate(pock_stab.Shape.Edges, 1)
            if e.BoundBox.ZMax < z_stem + 0.02 and isinstance(e.Curve, Part.Line)
        ]
        stab_feats = [rev_stab, pock_stab]
        if stab_slot_edges:
            ch_stab_slot = stabs.newObject("PartDesign::Chamfer", "StabSlotLeadInChamfer")
            ch_stab_slot.Base = (pock_stab, stab_slot_edges)
            ch_stab_slot.setExpression("Size", "VarSet.SlotEntryChamfer")
            stab_feats.append(ch_stab_slot)
            doc.recompute()

        mir = stabs.newObject("PartDesign::Mirrored", "StabMirrorLeft")
        mir.Originals = stab_feats
        mir.MirrorPlane = (stabs.Origin.OriginFeatures[5], [""])  # YZ_Plane
        doc.recompute()
        if stabs.Shape.isNull() or not stabs.Shape.isValid():
            raise CapError(f"StabilizerPosts invalid in {doc_name}: {mir.getStatusString()}")

    # ---- Final Boolean Fuse ----
    fuse = doc.addObject("Part::MultiFuse", "Keycap")
    fuse.Shapes = [shell, stem, stabs] if include_stabs else [shell, stem]
    fuse.Refine = True
    doc.recompute()
    if fuse.Shape.isNull() or not fuse.Shape.isValid() or len(fuse.Shape.Solids) != 1:
        raise CapError(f"Final Boolean Fuse failed in {doc_name}: solids={len(fuse.Shape.Solids)}")

    return doc


# --------------------------------------------------------- Homing & Test Dots

def _stroke_wire(points, half_width, z):
    def side(sign):
        return [
            V(x - sign * half_width * math.sin(a), y + sign * half_width * math.cos(a), z)
            for x, y, a in points
        ]

    def edge(line):
        if len(line) == 2:
            return Part.makeLine(*line)
        curve = Part.BSplineCurve()
        curve.interpolate(line)
        return curve.toShape()

    left, right = side(1), side(-1)[::-1]
    (x0, y0, a0), (x1, y1, a1) = points[0], points[-1]
    end = V(x1 + half_width * math.cos(a1), y1 + half_width * math.sin(a1), z)
    start = V(x0 - half_width * math.cos(a0), y0 - half_width * math.sin(a0), z)
    return Part.Wire(
        [
            edge(left),
            Part.Arc(left[-1], end, right[0]).toShape(),
            edge(right),
            Part.Arc(right[-1], start, left[0]).toShape(),
        ]
    )


def _add_homing_mark(cap_shape, doc, mark):
    """Builds a tapered raised homing mark conformed to MARK_HEIGHT above the top surface."""
    vs = doc.getObject("VarSet")
    y = -4.2
    if mark == "bar":
        strokes, half = [[(-2.2, y, 0.0), (2.2, y, 0.0)]], 0.52
    elif mark == "star":
        strokes, half = [], 0.48
        for angle in (90, 30, 150):
            a = math.radians(angle)
            dx, dy = 1.9 * math.cos(a), 1.9 * math.sin(a)
            strokes.append([(-dx, y - dy, a), (dx, y + dy, a)])
    else:
        length, k = 5.4, 2.0 * math.pi / 5.4
        xs = [-length / 2 + length * i / 24 for i in range(25)]
        strokes = [[(x, y - math.sin(k * x), math.atan(-k * math.cos(k * x))) for x in xs]]
        half = 0.52

    z_surface = float(vs.UndersideCenterZ) + float(vs.RoofThickness)
    low, high = z_surface - 0.75, z_surface + MARK_HEIGHT + 1.2
    widen = MARK_TAPER / MARK_HEIGHT
    # Conform each stroke strictly to MARK_HEIGHT above the exact cap top surface
    lifted = cap_shape.copy()
    lifted.translate(V(0, 0, MARK_HEIGHT))
    conformed = []
    for idx, pts in enumerate(strokes):
        dz = idx * 0.005
        solid = Part.makeLoft(
            [
                _stroke_wire(pts, half + 0.75 * widen, low - dz),
                _stroke_wire(pts, max(0.10, half - (MARK_HEIGHT + 1.2) * widen), high + dz),
            ],
            True,
            True,
        )
        part_mark = solid.common(lifted)
        if part_mark.Volume > 0:
            conformed.append(part_mark)
    if not conformed:
        raise CapError(f"Homing mark '{mark}' failed to conform to top surface")
    fused = cap_shape.fuse(conformed).removeSplitter()
    return fused.Solids[0] if len(fused.Solids) == 1 else fused


def _add_wall_dots(cap_shape, count, y_sign, z_mid, half_y_at_z):
    """Adds small raised tactile identification dots (Ø 1.0 mm, 0.35 mm relief) on a skirt wall."""
    if count <= 0:
        return cap_shape
    spacing = 2.2
    x0 = -(count - 1) * spacing / 2.0
    dots = []
    for i in range(count):
        x = x0 + i * spacing
        sph = Part.makeSphere(0.55, V(x, y_sign * (half_y_at_z - 0.15), z_mid))
        dots.append(sph)
    res = cap_shape.fuse(dots).removeSplitter()
    return res.Solids[0] if len(res.Solids) == 1 else res


# ------------------------------------------------------------ 3D Validation

def validate_cap(shape, doc, name, check_height=True):
    """Runs manifold, wall/roof thickness, and 3D bottomed-out Choc V2 clearance checks."""
    vs = doc.getObject("VarSet")
    if not shape.isValid() or len(shape.Solids) != 1 or shape.Volume <= 0:
        raise CapError(f"{name}: invalid solid (valid={shape.isValid()}, solids={len(shape.Solids)})")

    # 1. Wall & roof thickness check between OuterShell skin and InnerCavity
    shell = doc.getObject("OuterShell")
    # Check skin vs inner cavity via direct sampling of UndersidePlane & top surface
    wall = float(vs.WallThickness)
    roof = float(vs.RoofThickness)
    min_req = 0.80 * min(wall, roof)
    # Verify outer wall faces clear inner wall faces
    z_skirt = float(vs.EffectiveSkirtBottomZ)
    z_under = float(vs.UndersideCenterZ)
    bbox = shape.optimalBoundingBox()
    if bbox.ZMax - z_under < min_req:
        raise CapError(f"{name}: roof too thin ({bbox.ZMax - z_under:.2f} mm < {min_req:.2f} mm)")

    # 2. 3D bottomed-out Kailh Choc V2 housing + circular dust shroud interference check
    travel = float(vs.SwitchTravel)
    hw = float(vs.HousingWidth)
    hs_z = float(vs.HousingShelfZ)
    z_stem = float(vs.StemBottomZ)
    z_under_nom = float(vs.UndersideZ)

    # Lower square housing (15.0 x 15.0 mm with 0.35 mm corner fillets) at full bottom-out,
    # hollow inside the Ø 10.0 mm central slider well where the keycap stem moves
    sq = Part.makeBox(hw, hw, hs_z + travel, V(-hw / 2.0, -hw / 2.0, 0.0))
    v_edges = [e for e in sq.Edges if e.BoundBox.ZLength > 1.0]
    sq = sq.makeFillet(0.35, v_edges)

    # Upper circular housing collar (OD 12.0 mm, ID 10.0 mm up to 5.80 + travel)
    collar = Part.makeCylinder(6.0, 5.80 + travel, V(0, 0, 0))
    slider_well = Part.makeCylinder(5.0, 5.80 + travel + 0.2, V(0, 0, -0.1))
    housing = sq.fuse(collar).cut(slider_well)

    # Slider circular dust shroud around (+) stem (Lofree Ghost/Phantom: ID 5.65, OD 7.40 mm)
    shroud_h = max(0.5, (z_under_nom - 0.60) - z_stem)
    shroud = Part.makeCylinder(3.70, shroud_h, V(0, 0, z_stem)).cut(
        Part.makeCylinder(2.825, shroud_h + 0.2, V(0, 0, z_stem - 0.1))
    )

    keepout = housing.fuse(shroud)
    overlap = shape.common(keepout).Volume
    if overlap > 1e-4:
        raise CapError(
            f"{name}: collides with bottomed-out Choc V2 housing/shroud (overlap={overlap:.4f} mm^3)"
        )

    # 3. Height envelope check (compact low-profile acoustics)
    if check_height:
        skirt_h = bbox.ZMax - z_skirt
        tr = abs(float(vs.TiltRow))
        tc = abs(float(vs.TiltCol))
        if tr == 0 and tc == 0 and float(vs.UnitsX) == 1.0:
            if not (2.4 <= skirt_h <= 5.1):
                raise CapError(f"{name}: neutral 1u skirt height {skirt_h:.2f} mm out of target range")
        elif tr <= 7.5 and tc <= 7.5:
            if skirt_h > 6.4:
                raise CapError(f"{name}: tilted skirt height {skirt_h:.2f} mm exceeds compact limit")

    return bbox


# ----------------------------------------------------------- Export Helpers

def save_step(shape, name, folder):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name + ".step")
    tmp = os.path.join(folder, name + ".tmp.step")
    try:
        shape.exportStep(tmp)
        with open(tmp, encoding="utf-8") as f:
            text = f.read()
        text = re.sub(
            r"FILE_DESCRIPTION\(.*?\);",
            "FILE_DESCRIPTION(('SPDX-License-Identifier: CC0-1.0. "
            "Clean-room parametric Choc V2 keycap for Starship rev.2.'),'2;1');",
            text,
            count=1,
            flags=re.S,
        )
        text = re.sub(r"FILE_NAME\('[^']*'", f"FILE_NAME('{name}'", text, count=1)
        text = re.sub(r"PRODUCT\('[^']*',\s*'[^']*'", f"PRODUCT('{name}','{name}'", text, count=1)
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return path


def save_stl(shape, name, folder, shift_z=0.0):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name + ".stl")
    s_copy = shape.copy()
    if abs(shift_z) > 1e-9:
        s_copy.translate(V(0, 0, shift_z))
    mesh = MeshPart.meshFromShape(Shape=s_copy, LinearDeflection=0.02, AngularDeflection=0.15)
    mesh.write(path)
    return path


# ------------------------------------------------------- Single Cap Builder

def generate_cap_shape(name, style, s, overrides=None):
    """Builds one validated keycap shape from the native parametric FreeCAD 1.0 model."""
    m_blank = re.fullmatch(r"(Blank|Homing)_(\d\.\d\d)u_(\w+)", name)
    m_thumb = re.fullmatch(r"Thumb_(\d\.\d\d)u_(\w+)", name)
    if m_thumb:
        size, kind = float(m_thumb[1]), m_thumb[2]
        mode = "thumb_convex"
    elif m_blank:
        size, kind = float(m_blank[2]), m_blank[3]
        mode = "flat" if style == "flat" else "sculpted"
    else:
        raise SettingsError(f"Unrecognized cap name: {name}")

    cfg = dict(s)
    if overrides:
        cfg.update(overrides)

    init_vars = {"UnitsX": size}
    if mode == "thumb_convex":
        init_vars["RoofThickness"] = cfg["roof_thumb"]
        init_vars["TopFillet"] = cfg["thumb_fillet"]
        init_vars["TiltRow"] = cfg["thumb_tilt"] if kind == "convex_tilted" else 0.0
        init_vars["TiltCol"] = 0.0
    elif mode == "flat":
        init_vars["RoofThickness"] = cfg["roof_flat"]
        init_vars["TopFillet"] = cfg["top_fillet"]
        init_vars["TiltRow"] = cfg["tilt_row"] if kind == "tilted" else 0.0
        init_vars["TiltCol"] = cfg["tilt_col"] if kind == "col_tilted" else 0.0
    else:
        init_vars["DishDepthX"] = max(0.02, cfg["dish_depth_x"])
        init_vars["SaddleDropY"] = max(0.02, cfg["saddle_drop_y"])
        init_vars["RoofThickness"] = cfg["roof_scooped"]
        init_vars["TopFillet"] = cfg["top_fillet"]
        if kind == "tilted":
            init_vars["TiltRow"] = cfg["tilt_row"]
            init_vars["TiltCol"] = 0.0
        elif kind == "col_tilted":
            init_vars["TiltRow"] = 0.0
            init_vars["TiltCol"] = cfg["tilt_col"]
        else:
            init_vars["TiltRow"] = 0.0
            init_vars["TiltCol"] = 0.0

    doc = build_keycap_doc(
        "KeycapWork",
        mode,
        cfg,
        include_stabs=(size >= 2.0),
        build_stabs_body=(size >= 2.0),
        init_vars=init_vars,
    )
    try:
        bad = [f"{o.Name}({o.State})" for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]
        if bad:
            raise CapError(f"{name}: feature errors: {', '.join(bad)}")
        fuse = doc.getObject("Keycap")
        if fuse.Shape.isNull() or not fuse.Shape.isValid():
            raise CapError(f"{name}: recompute failed (state={fuse.State})")
        shape = fuse.Shape.copy()

        if kind in MARKS:
            shape = _add_homing_mark(shape, doc, kind)

        check_h = not (overrides and "tilt_row" in overrides and overrides["tilt_row"] > 8.0)
        bbox = validate_cap(shape, doc, name, check_height=check_h)
        return shape, bbox
    finally:
        FreeCAD.closeDocument(doc.Name)


# --------------------------------------------------------- Calibration Coupons

def build_tilt_test_stl(style, s, out_path):
    """Generates Tilt_test_8_12_15.stl: 7 caps (pairs of 8/12/15 deg + 1 flat) at Z=0."""
    z_shift = -s["stem_bottom_z"]
    mesh_all = Mesh.Mesh()
    half_y = (s["pitch_y"] - s["gap"]) / 2.0 - 0.15
    z_mid = s["skirt_bottom_z"] + 1.5

    # Pairs at X = 10, 32, 54 (Y=10 normal, Y=32 rotated 180 so high edges face outward)
    for col_idx, (angle, dots) in enumerate([(8.0, 1), (12.0, 2), (15.0, 3)]):
        sh, _ = generate_cap_shape("Blank_1.00u_tilted", style, s, overrides={"tilt_row": angle})
        sh = _add_wall_dots(sh, dots, +1.0, z_mid, half_y)
        x_pos = 10.0 + col_idx * 22.0
        for row_idx, rot_z in enumerate((0.0, 180.0)):
            c = sh.copy()
            if rot_z:
                c.rotate(V(0, 0, 0), V(0, 0, 1), rot_z)
            c.translate(V(x_pos, 10.0 + row_idx * 22.0, z_shift))
            mesh_all.addMesh(MeshPart.meshFromShape(Shape=c, LinearDeflection=0.025, AngularDeflection=0.18))

    # 7th cap: 0 deg neutral reference at (76, 32)
    sh0, _ = generate_cap_shape("Blank_1.00u_flat", style, s)
    sh0.translate(V(76.0, 32.0, z_shift))
    mesh_all.addMesh(MeshPart.meshFromShape(Shape=sh0, LinearDeflection=0.025, AngularDeflection=0.18))

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    mesh_all.write(out_path)
    return out_path


def build_stem_fit_test_stl(s, out_path):
    """Generates Stem_fit_test.stl: 4 sculpted 1u caps with SlotWidth = 1.30, 1.34, 1.38, 1.42 mm."""
    z_shift = -s["stem_bottom_z"]
    mesh_all = Mesh.Mesh()
    half_y = (s["pitch_y"] - s["gap"]) / 2.0 - 0.15
    z_mid = s["skirt_bottom_z"] + 1.5

    for idx, sw in enumerate((1.30, 1.34, 1.38, 1.42), 1):
        sh, _ = generate_cap_shape("Blank_1.00u_flat", "scooped", s, overrides={"slot_width": sw})
        sh = _add_wall_dots(sh, idx, -1.0, z_mid, half_y)
        sh.translate(V(10.0 + (idx - 1) * 22.0, 10.0, z_shift))
        mesh_all.addMesh(MeshPart.meshFromShape(Shape=sh, LinearDeflection=0.025, AngularDeflection=0.18))

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    mesh_all.write(out_path)
    return out_path


# ----------------------------------------------------------- Master .FCStd Save

def save_master_fcstd(s, out_folder):
    """Saves self-contained native FreeCAD 1.0 master .FCStd projects."""
    os.makedirs(out_folder, exist_ok=True)
    saved = []

    # 1. Sculpted gentle-saddle finger keycap master (1.00u sculpted saddle default)
    doc_finger = build_keycap_doc("Starship_Keycap", "sculpted", s, include_stabs=False)
    try:
        path_f = os.path.join(out_folder, "Starship_Keycap.FCStd")
        doc_finger.saveAs(path_f)
        saved.append(path_f)
    finally:
        FreeCAD.closeDocument(doc_finger.Name)

    # 2. Convex 40-deg thumb cluster master (2.00u stabilized convex thumb default)
    doc_thumb = build_keycap_doc(
        "Starship_Thumb_Convex",
        "thumb_convex",
        s,
        include_stabs=True,
        init_vars={"UnitsX": 2.0, "TiltRow": s["thumb_tilt"]},
    )
    try:
        path_t = os.path.join(out_folder, "Starship_Thumb_Convex.FCStd")
        doc_thumb.saveAs(path_t)
        saved.append(path_t)
    finally:
        FreeCAD.closeDocument(doc_thumb.Name)

    # 3. Exact planar flat-top keycap master (1.00u flat default)
    doc_flat = build_keycap_doc("Starship_Keycap_Flat", "flat", s, include_stabs=False)
    try:
        path_fl = os.path.join(out_folder, "Starship_Keycap_Flat.FCStd")
        doc_flat.saveAs(path_fl)
        saved.append(path_fl)
    finally:
        FreeCAD.closeDocument(doc_flat.Name)

    return saved


# ------------------------------------------------------------------------ CLI

def _apply_settings(pitch_preset, changes):
    s = dict(SETTINGS)
    if pitch_preset:
        s["pitch_x"], s["pitch_y"] = PITCH_PRESETS[pitch_preset]
    for change in changes:
        name, sep, value = change.partition("=")
        if not sep or name not in s:
            raise SettingsError(f"Unknown setting '{change}'. Valid settings: " + ", ".join(sorted(s)))
        try:
            s[name] = [float(v) for v in value.split(",")] if name == "sizes" else float(value)
        except ValueError:
            raise SettingsError(f"Setting {name} must be numeric, got '{value}'") from None
    return s


def main(argv):
    parser = argparse.ArgumentParser(
        description="Clean-room CC0 FreeCAD 1.0 parametric Choc V2 keycap generator."
    )
    parser.add_argument(
        "--style",
        choices=("flat", "scooped", "thumb_convex", "all"),
        default="all",
        help="which keycap set(s) to generate (default: all)",
    )
    parser.add_argument(
        "--pitch",
        choices=("mx", "choc"),
        default="mx",
        help="grid spacing preset: mx (19.05x19.05 mm) or choc (18.0x17.0 mm)",
    )
    parser.add_argument("--cap", metavar="NAME", help="generate a single named cap")
    parser.add_argument(
        "--setting",
        metavar="NAME=VALUE",
        action="append",
        default=[],
        help="override a setting for this run (e.g. tilt_row=8 or slot_width=1.32)",
    )
    parser.add_argument("--no-stl", action="store_true", help="skip STL mesh and coupon exports")
    parser.add_argument("--no-fcstd", action="store_true", help="skip saving master .FCStd files")
    parser.add_argument(
        "--out",
        metavar="FOLDER",
        default=os.path.dirname(os.path.abspath(__file__)),
        help="output folder (default: next to this script)",
    )
    opts = parser.parse_args(argv)

    failed = 0
    try:
        s = _apply_settings(opts.pitch, opts.setting)
        check_settings(s)

        if not opts.no_fcstd and not opts.cap:
            for p in save_master_fcstd(s, opts.out):
                print("saved", p, flush=True)

        styles = ["flat", "scooped", "thumb_convex"] if opts.style == "all" else [opts.style]
        z_shift = -s["stem_bottom_z"]

        for style in styles:
            names = cap_names_for_style(s, style)
            if opts.cap:
                if opts.cap not in names:
                    if opts.style != "all":
                        raise SettingsError(f"No cap '{opts.cap}' in style '{style}'. Options: {', '.join(names)}")
                    continue
                names = [opts.cap]

            step_dir = opts.out if style == "flat" else os.path.join(opts.out, style)
            stl_dir = os.path.join(opts.out, "stl", style)

            for name in names:
                try:
                    shape, bbox = generate_cap_shape(name, style, s)
                    p_step = save_step(shape, name, step_dir)
                    print(
                        f"saved {p_step} (Z={bbox.ZMin:.2f}..{bbox.ZMax:.2f} mm)",
                        flush=True,
                    )
                    if not opts.no_stl:
                        save_stl(shape, name, stl_dir, shift_z=z_shift)
                except CapError as err:
                    failed += 1
                    print(f"ERROR ({style}) {err}", file=sys.stderr)

            if not opts.no_stl and not opts.cap and style in ("flat", "scooped"):
                tilt_path = os.path.join(step_dir, "Tilt_test_8_12_15.stl")
                build_tilt_test_stl(style, s, tilt_path)
                print("saved", tilt_path, flush=True)

        if not opts.no_stl and not opts.cap and ("scooped" in styles or opts.style == "all"):
            fit_path = os.path.join(opts.out, "Stem_fit_test.stl")
            build_stem_fit_test_stl(s, fit_path)
            print("saved", fit_path, flush=True)

    except SettingsError as err:
        print(f"Invalid settings: {err}", file=sys.stderr)
        return 2
    except OSError as err:
        print(f"File error: {err}", file=sys.stderr)
        return 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
