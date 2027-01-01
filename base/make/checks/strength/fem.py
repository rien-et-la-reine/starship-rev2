# SPDX-License-Identifier: CC-BY-SA-4.0
"""Turns a FreeCAD solid into a mesh with Gmsh and works out how it bends with CalculiX. In mm, N and MPa."""
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path += [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..")]     # for the scripts that use this one too
from find_freecad import program

NYLON, FR4 = (1800.0, 0.39), (22000.0, 0.15)       # stiffness and Poisson's ratio
# the keys that are pressed, by their place on the board
KEYS = {"S216": (145.8, -66.2), "S201": (50.8, -107.2), "S211": (145.8, -104.2), "S208": (107.8, -78.2), "S323": (179.5, -157.0)}


class Mesh:
    """Points, and tetrahedra as rows of 10 point numbers: 4 corners, then the middle of each edge."""

    def __init__(self, shape, size, smallest, curvature=0):
        with tempfile.TemporaryDirectory() as folder:
            shape.exportStep(f"{folder}/part.step")
            done = subprocess.run([program("gmsh"), "part.step", "-3", "-order", "2", "-format", "inp", "-o", "mesh.inp", "-v", "2",
                                   "-clmax", str(size), "-clmin", str(smallest), "-setnumber", "Mesh.MeshSizeFromCurvature", str(curvature),
                                   "-setnumber", "Mesh.SaveAll", "1", "-setnumber", "Mesh.SecondOrderLinear", "1"],
                                  cwd=folder, capture_output=True, text=True)
            places, numbers, section = {}, [], ""
            with open(f"{folder}/mesh.inp") as file:
                for line in file:
                    if line.startswith("*"):
                        section = line.upper()
                    elif section.startswith("*NODE"):
                        number, *place = line.split(",")
                        places[int(number)] = [float(x) for x in place]
                    elif "C3D10" in section:
                        numbers += [int(x) for x in line.split(",") if x.strip()]
        if not numbers:
            raise SystemExit("no mesh: " + done.stdout[-500:] + done.stderr[-500:])
        used, rows = np.unique(np.array(numbers).reshape(-1, 11)[:, 1:], return_inverse=True)
        self.points, self.cells = np.array([places[n] for n in used]), rows.reshape(-1, 10)

    def skin(self):
        """The outer faces: rows of 6 point numbers, and each one's area, middle and outward direction."""
        sides = ((0, 1, 2, 4, 5, 6), (0, 1, 3, 4, 8, 7), (1, 2, 3, 5, 9, 8), (0, 2, 3, 6, 9, 7))
        faces = np.concatenate([self.cells[:, s] for s in sides])
        opposite = np.concatenate([self.cells[:, k] for k in (3, 2, 0, 1)])
        _, which, count = np.unique(np.sort(faces[:, :3], 1), axis=0, return_inverse=True, return_counts=True)
        outer = count[which.ravel()] == 1
        faces, opposite = faces[outer], opposite[outer]
        a, b, c = (self.points[faces[:, k]] for k in range(3))
        normals = np.cross(b - a, c - a)
        normals *= -np.sign(((self.points[opposite] - a) * normals).sum(1))[:, None]
        area = np.linalg.norm(normals, axis=1) / 2
        return faces, area, (a + b + c) / 3, normals / (2 * area[:, None])


def solve(mesh, materials, fixed, loads):
    """Returns how far each point moves and its von Mises stress, for every load.

    materials: (which cells, stiffness and Poisson's ratio). fixed: (which points, the directions they can't move in, such as xyz).
    loads: a force on every point, one array per load.
    """
    def listing(rows):
        return "\n".join(",".join(f"{x:.8g}" for x in row) for row in rows) + "\n"

    count = len(mesh.points)
    model = "*NODE,NSET=NA\n" + listing(np.c_[np.arange(1, count + 1), mesh.points])
    for k, (cells, (stiffness, poisson)) in enumerate(materials):
        model += f"*ELEMENT,TYPE=C3D10,ELSET=E{k}\n" + listing(np.c_[np.where(cells)[0] + 1, mesh.cells[cells] + 1])
        model += f"*MATERIAL,NAME=M{k}\n*ELASTIC\n{stiffness},{poisson}\n*SOLID SECTION,ELSET=E{k},MATERIAL=M{k}\n"
    held = [(p + 1, "xyz".index(axis) + 1) for points, axes in fixed for p in np.where(points)[0] for axis in axes]
    model += "*BOUNDARY\n" + listing(held)
    for force in loads:
        points, axes = np.where(force)
        model += "*STEP\n*STATIC\n*CLOAD,OP=NEW\n" + listing(zip(points + 1, axes + 1, force[points, axes]))
        model += "*NODE FILE\nU\n*EL FILE\nS\n*END STEP\n"

    results = []
    with tempfile.TemporaryDirectory() as folder:
        with open(f"{folder}/model.inp", "w") as file:
            file.write(model)
        done = subprocess.run([program("ccx"), "model"], cwd=folder, capture_output=True, text=True,
                              env=dict(os.environ, OMP_NUM_THREADS="4"))
        if os.path.exists(f"{folder}/model.frd"):
            with open(f"{folder}/model.frd") as file:
                table = None
                for line in file:
                    if line.startswith(" -4"):
                        kind = line.split()[1]
                        if kind == "DISP":
                            results.append((np.zeros((count, 3)), np.zeros((count, 6))))
                        table = results[-1]["DISP STRESS".split().index(kind)] if kind in ("DISP", "STRESS") else None
                    elif line.startswith(" -1") and table is not None:
                        table[int(line[3:13]) - 1] = [float(line[13 + 12 * k:25 + 12 * k]) for k in range(table.shape[1])]
                    elif line.startswith(" -3"):
                        table = None
    if len(results) != len(loads) or not all(moved.any() for moved, _ in results):
        raise SystemExit("CalculiX did not solve it: " + done.stdout[-800:])

    def von_mises(s):
        x, y, z = s[:, 0], s[:, 1], s[:, 2]
        return np.sqrt(((x - y) ** 2 + (y - z) ** 2 + (z - x) ** 2) / 2 + 3 * (s[:, 3:] ** 2).sum(1))

    return [(moved, von_mises(stress)) for moved, stress in results]
