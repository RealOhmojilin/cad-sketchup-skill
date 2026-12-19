"""Read-only discovery. Explicit paths take precedence. No external executable is run."""
import argparse
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import shutil
import sys


def locate(variable, names, patterns):
    if variable in os.environ:
        path = Path(os.environ[variable]).expanduser()
        return str(path.resolve()) if path.is_file() else "Invalid " + variable
    for name in names:
        match = shutil.which(name)
        if match:
            return match
    roots = [Path(os.environ.get("ProgramFiles", "C:/Program Files"))] if os.name == "nt" else [Path("/Applications")]
    for root in roots:
        for pattern in patterns:
            for path in sorted(root.glob(pattern), reverse=True):
                if path.is_file():
                    return str(path)
    return None


def report():
    try:
        version = metadata.version("ezdxf")
    except metadata.PackageNotFoundError:
        version = None
    return {
        "platform": platform.system(), "python": platform.python_version(),
        "interpreter": sys.executable, "ezdxf": version,
        "SketchUp": locate("SKETCHUP_EXE", ["SketchUp.exe"],
                            ["SketchUp/SketchUp */SketchUp.exe", "SketchUp */SketchUp.app/Contents/MacOS/SketchUp"]),
        "AutoCAD": locate("AUTOCAD_EXE", ["acad.exe"],
                          ["Autodesk/AutoCAD */acad.exe", "Autodesk/AutoCAD */AutoCAD *.app/Contents/MacOS/AutoCAD"]),
        "codex_cli": shutil.which("codex"), "claude_cli": shutil.which("claude"),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    info = report()
    if args.json:
        print(json.dumps(info, ensure_ascii=False))
    else:
        for name, value in info.items():
            print(f"{name:14} {value or 'Not detected'}")
        print("Paths only. Open and verify the selected application separately.")
