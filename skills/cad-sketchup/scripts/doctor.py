"""Read-only discovery of the local tools this skill can use. Runs no external program."""
import argparse
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import shutil
import sys

WINDOWS = os.name == "nt"
# env variable, PATH names, sub-paths below an install folder, macOS patterns below /Applications
TOOLS = {
    "SketchUp": ("SKETCHUP_EXE", ["SketchUp.exe"], ["SketchUp.exe", "SketchUp/SketchUp.exe"],
                 ["SketchUp */SketchUp.app/Contents/MacOS/SketchUp"]),
    "AutoCAD": ("AUTOCAD_EXE", ["acad.exe"], ["acad.exe"],
                ["Autodesk/AutoCAD */AutoCAD *.app/Contents/MacOS/AutoCAD"]),
    "accoreconsole": ("ACCORECONSOLE_EXE", ["accoreconsole.exe"], ["accoreconsole.exe"], []),
}


def install_folders():
    """Folders of installed SketchUp / AutoCAD versions, newest name first, on any drive."""
    found = {}
    base = Path(os.environ.get("ProgramFiles", "C:/Program Files"))
    for pattern in ("SketchUp/SketchUp *", "Autodesk/AutoCAD *"):
        for path in base.glob(pattern):
            found[str(path)] = path.name
    import winreg
    key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as root:
            for index in range(winreg.QueryInfoKey(root)[0]):
                try:
                    with winreg.OpenKey(root, winreg.EnumKey(root, index)) as item:
                        name = winreg.QueryValueEx(item, "DisplayName")[0]
                        folder = winreg.QueryValueEx(item, "InstallLocation")[0]
                except OSError:
                    continue
                if folder and ("SketchUp 20" in name or "AutoCAD 20" in name):
                    found.setdefault(str(Path(folder)), name)
    except OSError:
        pass
    return [Path(p) for p, _ in sorted(found.items(), key=lambda kv: kv[1], reverse=True)]


def locate(tool):
    """Path of the executable, or None. A wrong environment variable raises ValueError."""
    variable, names, below, mac = TOOLS[tool]
    if os.environ.get(variable):
        path = Path(os.environ[variable]).expanduser()
        if not path.is_file():
            raise ValueError(f"{variable} does not point to a file: {path}")
        return str(path.resolve())
    for name in names:
        if shutil.which(name):
            return shutil.which(name)
    if WINDOWS:
        candidates = (folder / sub for folder in install_folders() for sub in below)
    else:
        candidates = (p for pattern in mac for p in sorted(Path("/Applications").glob(pattern), reverse=True))
    return next((str(p) for p in candidates if p.is_file()), None)


def templates(sketchup):
    """Template models shipped with SketchUp: safe seeds, saved by the same version."""
    return [str(p) for p in sorted(Path(sketchup).parent.glob("resources/*/Templates/*.skp"))]


def package(name):
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def report():
    info = {"platform": platform.system(), "python": platform.python_version(), "interpreter": sys.executable,
            "ezdxf": package("ezdxf"), "matplotlib": package("matplotlib")}
    for tool in TOOLS:
        try:
            info[tool] = locate(tool)
        except ValueError as exc:
            info[tool] = f"INVALID: {exc}"
    path = info["SketchUp"]
    info["seed_templates"] = templates(path) if path and not path.startswith("INVALID") else []
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    info = report()
    if args.json:
        print(json.dumps(info, ensure_ascii=False))
    else:
        seeds = info.pop("seed_templates")
        for name, value in info.items():
            print(f"{name:14} {value or 'not found'}")
        print(f"{'seed template':14} {seeds[0] if seeds else 'not found'}" + (f"  (+{len(seeds)-1} more)" if len(seeds) > 1 else ""))
        print("Found means the file exists. It does not prove the program starts or is licensed.")
