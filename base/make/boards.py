# SPDX-License-Identifier: CC-BY-SA-4.0
# Loads starship.kicad_pcb with each board moved back to where the base was drawn around it, so the boards can be
# placed anywhere in the file. The file itself isn't changed. One mounting hole per board shows where the board is now.
import pcbnew

# hole: x, y and angle where the base expects it, in KiCad's mm and degrees
HOME = {
    "H206": (98.213287, 87.435, -90.0),
    "H303": (171.257196, 177.556778, -130.0),
    "H406": (321.417, 87.079, -90.0),
    "H501": (249.724164, 176.956373, 130.0),
}


def load(source):
    board = pcbnew.LoadBoard(source)
    outlines = pcbnew.SHAPE_POLY_SET()
    board.GetBoardPolygonOutlines(outlines, False)
    holes = {f.GetReference(): f for f in board.GetFootprints()}
    items = [*board.GetFootprints(), *board.GetTracks(), *board.Zones(), *board.GetDrawings()]
    places = [spot(item) for item in items]
    for name, (x, y, angle) in HOME.items():
        hole = holes[name]
        here = hole.GetPosition()
        for i in range(outlines.OutlineCount()):
            area = pcbnew.SHAPE_POLY_SET()
            area.AddOutline(outlines.Outline(i))
            area.Inflate(pcbnew.FromMM(0.3), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, pcbnew.FromMM(0.01))
            if area.Contains(here):
                break
        else:
            raise SystemExit(f"{name} isn't on any board")
        turn = pcbnew.EDA_ANGLE(angle - hole.GetOrientationDegrees(), pcbnew.DEGREES_T)
        shift = pcbnew.VECTOR2I(pcbnew.FromMM(x) - here.x, pcbnew.FromMM(y) - here.y)
        for item, place in zip(items, places):
            if area.Contains(place):
                item.Rotate(here, turn)
                item.Move(shift)
    return board


def spot(item):
    """A point that is on the same board as the item, even when two boards are close together."""
    if isinstance(item, pcbnew.ZONE):
        return item.Outline().BBox().GetCenter()
    if isinstance(item, pcbnew.FOOTPRINT):
        return item.GetPosition()
    if isinstance(item, (pcbnew.PCB_SHAPE, pcbnew.PCB_TRACK)):
        return item.GetStart()
    return item.GetBoundingBox().GetCenter()
