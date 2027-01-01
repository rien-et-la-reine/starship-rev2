# SPDX-License-Identifier: CC-BY-SA-4.0
# Exports the switches, sockets and keycaps from the board's 3D view, for the checks to measure against.
# Only needed for the checks, and again when board parts or keycaps move. KiCad's python, from the repo folder:
# export_models.py <output folder>
import os, shutil, subprocess, sys

import boards
import pcbnew

out = sys.argv[1]
cli = (shutil.which("kicad-cli", path=os.path.dirname(sys.executable)) or shutil.which("kicad-cli")
       or "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
repo = os.getcwd().replace("\\", "/")
source = "starship.kicad_pcb"

board = boards.load(source)
outlines = pcbnew.SHAPE_POLY_SET()
board.GetBoardPolygonOutlines(outlines, False)
areas = {}
for i in range(outlines.OutlineCount()):
    box = outlines.Outline(i).BBox()
    name = "main" if box.GetWidth() > pcbnew.FromMM(100) else "thumb"
    half = "L" if box.GetLeft() < pcbnew.FromMM(210) else "R"
    box.Inflate(pcbnew.FromMM(3))
    areas[half, name] = box

running = []
for (half, name), area in areas.items():
    folder = f"{out}/{half}/models"
    os.makedirs(folder, exist_ok=True)
    for kind in ("parts", "plinth"):
        b = boards.load(source)
        for items in (list(b.GetFootprints()), list(b.GetTracks()), list(b.GetDrawings()), list(b.Zones())):
            for item in items:
                if not area.Contains(item.GetBoundingBox().GetCenter()):
                    b.Delete(item)
        for f in b.GetFootprints():
            keep = []
            for m in f.Models():
                if ("/keycaps/" in m.m_Filename) == (kind != "parts"):
                    # copies, because clearing the list below frees the originals
                    keep.append((m.m_Filename, *(pcbnew.VECTOR3D(v.x, v.y, v.z) for v in (m.m_Offset, m.m_Rotation, m.m_Scale))))
            f.Models().clear()
            for file, offset, rotation, scale in keep:
                n = pcbnew.FP_3DMODEL()
                n.m_Filename, n.m_Offset, n.m_Rotation, n.m_Scale, n.m_Show = file, offset, rotation, scale, True
                f.Models().push_back(n)
        if kind != "parts":
            for item in list(b.GetTracks()) + list(b.Zones()):
                b.Delete(item)
        # each export gets a folder of its own, because KiCad uses the same temporary file name every time
        work = f"{folder}/{name}_{kind}"
        os.makedirs(work, exist_ok=True)
        temp = f"{work}/board.kicad_pcb"
        b.Save(temp)
        final = f"{folder}/{name}_{kind}.glb"
        if os.path.exists(final):
            os.remove(final)
        command = [cli, "pcb", "export", "glb", "-f", "-o", f"{work}/board.glb", "-D", f"KIPRJMOD={repo}",
                   "--subst-models", "--no-board-body", "--user-origin", "0x0mm", temp]
        running.append((work, final, subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)))

for work, final, process in running:
    text = process.communicate()[0]
    if process.returncode or not os.path.exists(f"{work}/board.glb") or "Error" in text or "cannot be" in text:
        raise SystemExit(f"export failed for {final}\n{text}")
    os.replace(f"{work}/board.glb", final)
    shutil.rmtree(work)
    print("saved", final)
