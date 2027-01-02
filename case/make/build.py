# SPDX-License-Identifier: CC-BY-SA-4.0
"""Makes the travel case's files and saves them in the case folder, then checks that the keyboard fits.

    python case/make/build.py              the normal files
    python case/make/build.py --measure    measure the keyboard again first, if the base has changed

The fit check and --measure need the base's own files in base/out, so build the base first. The case's files are saved either way.

Any Python 3.9 or newer can run this. It uses FreeCAD's Python for the work, and KiCad's for --measure, and looks for them in the
same places as base/make/build.py. If yours are somewhere else, use --kicad-python and --freecad-python, or set KICAD_PYTHON and
FREECAD_PYTHON.
"""
import argparse
import importlib.util
import subprocess
import sys
from pathlib import Path

MAKE = Path(__file__).resolve().parent
CASE = MAKE.parent
REPO = CASE.parent


def find_python(program, given):
    """The Python to use for KiCad or FreeCAD, found the way the base's build.py does."""
    # by its path, because this file is called build.py too
    spec = importlib.util.spec_from_file_location("base_build", REPO / "base" / "make" / "build.py")
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    return base.find_python(program, given)


def run(python, script, *arguments):
    """Run one step from the repo folder and show what it prints. Stops the build if it fails."""
    done = subprocess.run([python, str(MAKE / script), *map(str, arguments)], cwd=REPO, text=True, encoding="utf-8",
                          errors="replace", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(done.stdout, end="", flush=True)
    if done.returncode:
        raise RuntimeError(f"{script} failed")


def main():
    parser = argparse.ArgumentParser(description="Makes the travel case's files and checks that the keyboard fits.")
    parser.add_argument("--measure", action="store_true", help="measure the keyboard in base/out again first")
    parser.add_argument("--kicad-python", metavar="PATH", help="the Python that comes with KiCad, only for --measure")
    parser.add_argument("--freecad-python", metavar="PATH", help="the Python that comes with FreeCAD")
    options = parser.parse_args()

    freecad = find_python("FreeCAD", options.freecad_python)
    if options.measure:
        run(find_python("KiCad", options.kicad_python), "layout.py")
    run(freecad, "export.py", CASE.as_posix())
    run(freecad, "fold.py", CASE.as_posix())
    print("All 8 files are saved. Checking the fit, which takes about a minute.", flush=True)
    run(freecad, "check_fit.py")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        sys.exit(str(error))
