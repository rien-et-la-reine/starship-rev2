# SPDX-License-Identifier: CC-BY-SA-4.0
# Lets a script import FreeCAD, and finds the programs that come with it. Import this before FreeCAD.
import os, shutil, sys

BIN = os.path.dirname(os.path.abspath(sys.executable))
# next to FreeCAD's own Python on Windows and macOS, then where Linux packages put it
for folder in (BIN, os.path.join(os.path.dirname(BIN), "lib"), "/usr/lib/freecad/lib", "/usr/lib/freecad-python3/lib",
               "/usr/lib64/freecad/lib"):
    if os.path.isdir(folder) and folder not in sys.path:
        sys.path.append(folder)


def program(name):
    """The full path of a program such as gmsh or ccx: FreeCAD's own copy if it has one, or the system's."""
    found = shutil.which(name, path=BIN) or shutil.which(name)
    if not found:
        raise SystemExit(f"can't find {name}")
    return found
