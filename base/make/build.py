# SPDX-License-Identifier: CC-BY-SA-4.0
"""Rebuilds the rev.2 base from starship.kicad_pcb and saves the print files in the base folder.

    python base/make/build.py              the normal files
    python base/make/build.py --fold 41    another typing angle, 34 to 57 degrees

Anything but 57 only adds a thumb tray pair and a leg with the fold in their names, and leaves the normal files alone.

Any Python 3.9 or newer can run this. It uses the Pythons that come with KiCad and FreeCAD for the work, and looks for them
in their usual places. If yours are somewhere else, use --kicad-python and --freecad-python, or set KICAD_PYTHON and
FREECAD_PYTHON.
"""
import argparse
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MAKE = Path(__file__).resolve().parent
BASE = MAKE.parent
REPO = BASE.parent

NORMAL_FOLD = 57

USUAL_PLACES = {
    "win32": {
        "KiCad": r"C:\Program Files\KiCad\10.0\bin\python.exe",
        "FreeCAD": r"C:\Program Files\FreeCAD 1.0\bin\python.exe",
    },
    "darwin": {
        "KiCad": "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3",
        "FreeCAD": "/Applications/FreeCAD.app/Contents/Resources/bin/python",
    },
}


def find_python(program, given):
    """The Python to use for KiCad or FreeCAD: the option, then the environment variable, then the usual place."""
    variable = f"{program.upper()}_PYTHON"
    chosen = given or os.environ.get(variable)
    if chosen:
        found = shutil.which(chosen)
        if not found:
            sys.exit(f"There's no Python at {chosen}")
        return found
    usual = USUAL_PLACES.get(sys.platform)
    if usual:
        if Path(usual[program]).exists():
            return usual[program]
        sys.exit(f"Can't find {program}'s Python at {usual[program]}. "
                 f"Give its path with --{program.lower()}-python or {variable}.")
    return shutil.which("python3") or sys.executable  # on Linux, packaged versions should work from the system's Python (not tried)


def run(python, script, *arguments):
    """Run one step from the repo folder. Returns what it printed, or stops the build if it failed."""
    done = subprocess.run([python, str(MAKE / script), *map(str, arguments)], cwd=REPO, text=True, encoding="utf-8",
                          errors="replace", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if done.returncode:
        raise RuntimeError(f"{done.stdout}\n{script} failed")
    return done.stdout


def main():
    parser = argparse.ArgumentParser(description="Rebuilds the rev.2 base's print files.")
    parser.add_argument("--fold", type=float, default=NORMAL_FOLD, help="typing fold in degrees, 34 to 57 (default: 57)")
    parser.add_argument("--kicad-python", metavar="PATH", help="the Python that comes with KiCad")
    parser.add_argument("--freecad-python", metavar="PATH", help="the Python that comes with FreeCAD")
    options = parser.parse_args()
    if not 34 <= options.fold <= 57:
        parser.error("--fold must be 34 to 57")

    kicad = find_python("KiCad", options.kicad_python)
    freecad = find_python("FreeCAD", options.freecad_python)
    fold = f"{options.fold:g}"
    normal = options.fold == NORMAL_FOLD
    out = BASE / "out" if normal else BASE / "out" / f"fold{fold}"

    print(run(kicad, "outlines.py", out.as_posix()), end="")
    halves = [out / half for half in ("L", "R")]
    for half in halves:
        for old in (half / "m").iterdir():
            if old.suffix in (".stl", ".brep"):
                old.unlink()
        print(run(kicad, "position.py", half.as_posix()), end="")

    # the slow part, so both halves are drawn at once
    with ThreadPoolExecutor() as pool:
        for text in pool.map(lambda half: run(freecad, "parts.py", half.as_posix(), fold), halves):
            print(text, end="", flush=True)

    ending = [] if normal else [f"_fold{fold}"]
    print(run(freecad, "print_files.py", out.as_posix(), BASE.as_posix(), *ending), end="")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        sys.exit(str(error))
