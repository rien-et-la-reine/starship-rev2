# SPDX-License-Identifier: CC-BY-SA-4.0
"""What the checks share: loading one half's parts and boards as triangles, and measuring between them. Needs only numpy.

Everything is in the pose the parts are drawn in, in mm. Triangles are arrays of shape (count, 3 corners, xyz).
"""
import json
import os
import struct
import sys

import numpy as np

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from geometry import fold_sign, mirror_to_left, nearest_rotation, spin


def read_stl(path):
    with open(path, "rb") as file:
        data = file.read()
    row = np.dtype([("normal", "<3f4"), ("corners", "<9f4"), ("extra", "<u2")])
    count = struct.unpack("<I", data[80:84])[0]
    return np.frombuffer(data, row, count, 84)["corners"].reshape(-1, 3, 3).astype(float)


def read_glb(path):
    """Every mesh in one of KiCad's .glb exports as (name of the part, points, triangles' point numbers, material)."""
    with open(path, "rb") as file:
        data = file.read()
    size = struct.unpack("<I", data[12:16])[0]
    scene, binary = json.loads(data[20:20 + size]), data[28 + size:]

    def numbers(index):
        a = scene["accessors"][index]
        view = scene["bufferViews"][a["bufferView"]]
        kind = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[a["componentType"]]
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(binary, kind, a["count"] * width, start).reshape(-1, width)

    def matrix(node):
        if "matrix" in node:
            return np.array(node["matrix"]).reshape(4, 4).T
        x, y, z, w = node.get("rotation", (0, 0, 0, 1))
        turn = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        whole = np.eye(4)
        whole[:3, :3] = turn * np.array(node.get("scale", (1, 1, 1)))
        whole[:3, 3] = node.get("translation", (0, 0, 0))
        return whole

    found = []

    def walk(index, above, part):
        node = scene["nodes"][index]
        whole = above @ matrix(node)
        name = node.get("name", "")
        if not part and name and not name.startswith("=>"):
            part = name.split("=>")[0].strip("/")
        for piece in scene["meshes"][node["mesh"]]["primitives"] if "mesh" in node else ():
            points = numbers(piece["attributes"]["POSITION"]) @ whole[:3, :3].T + whole[:3, 3]
            points = np.c_[points[:, 0], -points[:, 2], points[:, 1]] * 1000       # metres with y up, to the board's mm
            material = scene["materials"][piece["material"]] if "material" in piece else {}
            found.append((part, points, numbers(piece["indices"]).reshape(-1, 3).astype(int), material))
        for child in node.get("children", ()):
            walk(child, whole, part)

    for root in scene["scenes"][scene.get("scene", 0)]["nodes"]:
        walk(root, np.eye(4), "")
    return found


class Half:
    """One half's output folder, such as base/out/L."""

    def __init__(self, folder):
        self.folder = folder
        self.mirrored = os.path.basename(os.path.normpath(folder)) == "R"
        with open(f"{folder}/m/geo.json") as file:
            self.geo = json.load(file)
        with open(f"{folder}/m/joint.json") as file:
            self.joint = {k: np.array(v) if isinstance(v, list) else v for k, v in json.load(file).items()}
        self.boards = {"main": (nearest_rotation(self.geo["Rm"]), np.array(self.geo["tm"])),
                       "thumb": (nearest_rotation(self.geo["Rt"]), np.array(self.geo["tt"]))}
        self.sign = fold_sign(self.joint["along"], self.joint["thumb_out"], self.joint["thumb_up"])
        self.typing_fold = self.joint["stances"]["normal"]["fold"]

    def printed(self, name):
        """A part from parts.py, as triangles."""
        return read_stl(f"{self.folder}/m/{name}.stl")

    def on_board(self, board, kind):
        """The 3D models on one board, as (name, points, triangles' point numbers, material). kind is parts or plinth (the keycaps).

        These are where they are on the board, with the board's underside at z = 0.
        """
        for name, points, corners, material in read_glb(f"{self.folder}/models/{board}_{kind}.glb"):
            if self.mirrored:
                points, corners = mirror_to_left(points, board), corners[:, ::-1]
            yield name, points, corners, material

    def placed(self, points, board):
        """Points from a board's own frame, moved to where that board is drawn."""
        rotation, origin = self.boards[board]
        return points @ rotation.T + origin

    def to_board(self, points, board):
        """The reverse of placed."""
        rotation, origin = self.boards[board]
        return (points - origin) @ rotation

    def swing(self, points, degrees):
        """Points on the thumb after it's folded this much further than drawn."""
        return spin(points, self.joint["axis"], self.joint["along"], self.sign * degrees)


def sample(triangles, spacing):
    """Points all over some triangles, no further apart than spacing."""
    sides = np.linalg.norm(triangles - np.roll(triangles, 1, 1), axis=2).max(1)
    steps = np.clip(np.ceil(sides / spacing), 1, 200).astype(int)
    points = [np.zeros((0, 3))]
    for n in np.unique(steps):
        i, j = np.meshgrid(range(n + 1), range(n + 1))
        i, j = i[i + j <= n] / n, j[i + j <= n] / n
        a, b, c = np.moveaxis(triangles[steps == n][:, :, None], 1, 0)
        points.append((a * (1 - i - j)[:, None] + b * i[:, None] + c * j[:, None]).reshape(-1, 3))
    return np.vstack(points)


def cast(triangles, points, directions, reach):
    """Follows a ray from every point. Returns how many triangles each one crosses within reach, the distance to the first
    (infinite if there's none) and which triangle that is."""
    a, b, c = triangles[:, 0], triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
    low, high = triangles.min(1), triangles.max(1)
    crossings, which = np.zeros(len(points), int), np.zeros(len(points), int)
    nearest = np.full(len(points), np.inf)
    order = np.lexsort((points[:, 1], np.floor(points[:, 0] / 8)))      # neighbours together, so each batch needs few triangles
    for start in range(0, len(points), 150):
        rows = order[start:start + 150]
        p, d = points[rows], directions[rows]
        ends = np.vstack([p, p + d * reach])
        close = np.where(((low <= ends.max(0)) & (high >= ends.min(0))).all(1))[0]
        if not len(close):
            continue
        normal = np.cross(d[:, None], c[close])
        size = (b[close] * normal).sum(2)
        size[np.abs(size) < 1e-12] = np.inf                             # rays along a triangle never cross it
        offset = p[:, None] - a[close]
        u = (offset * normal).sum(2) / size
        turned = np.cross(offset, b[close])
        v = (turned * d[:, None]).sum(2) / size
        distance = (turned * c[close]).sum(2) / size
        hit = (u >= 0) & (v >= 0) & (u + v <= 1) & (distance > 1e-4) & (distance <= reach) & np.isfinite(size)
        distance[~hit] = np.inf
        first = distance.argmin(1)
        crossings[rows], which[rows] = hit.sum(1), close[first]
        nearest[rows] = distance[np.arange(len(rows)), first]
    return crossings, nearest, which


def inside(triangles, points):
    """Which points are inside a closed part."""
    low, high = triangles.min((0, 1)), triangles.max((0, 1))
    found = ((points > low) & (points < high)).all(1)
    if found.any():
        # slightly off straight up, so that rays don't run along walls or through corners
        up = np.tile([0.0123, 0.0077, 1.0], (found.sum(), 1))
        found[found] = cast(triangles, points[found], up, high[2] - low[2] + 1)[0] % 2 == 1
    return found
