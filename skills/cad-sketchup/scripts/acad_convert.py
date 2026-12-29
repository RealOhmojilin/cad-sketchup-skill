"""Convert DWG <-> DXF with AutoCAD's own command line (accoreconsole), then reopen and AUDIT the result.

Windows with AutoCAD 2013 or newer. No window opens. The input is copied, never changed.
"""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import doctor


def console(exe, drawing, commands, folder, timeout):
    script = folder / "job.scr"
    # accoreconsole reads scripts in the system code page
    script.write_bytes("\r\n".join(commands + ["_.QUIT", "_Y", ""]).encode("mbcs"))
    run = subprocess.run([exe, "/i", str(drawing), "/s", str(script), "/l", "en-US"], cwd=tempfile.gettempdir(),
                         capture_output=True, timeout=timeout, creationflags=subprocess.CREATE_NO_WINDOW)
    raw = run.stdout
    text = raw.decode("utf-16-le", "replace") if raw[1:2] == b"\0" else raw.decode("mbcs", "replace")
    return text.replace("\b", "").replace("\r", "")


def audit_result(log):
    """(errors found, errors fixed) from the AUDIT line, any UI language. None if AUDIT did not run."""
    for line in reversed(log.splitlines()):
        numbers = re.findall(r"\d+", line)
        if len(numbers) == 2 and re.search(r"error|错误", line, re.I):
            return int(numbers[0]), int(numbers[1])
    return None


def convert(source, target, version, timeout, exe=None):
    source, target = source.resolve(strict=True), target.resolve()
    kinds = source.suffix.lower(), target.suffix.lower()
    if not set(kinds) <= {".dwg", ".dxf"}:
        raise ValueError("Input and output must be .dwg or .dxf")
    if target.exists():
        raise FileExistsError(f"Already exists, choose a new name: {target}")
    if not target.parent.is_dir():
        raise FileNotFoundError(f"No such folder: {target.parent}")
    exe = exe or doctor.locate("accoreconsole")
    if not exe:
        raise FileNotFoundError("accoreconsole.exe not found. Install AutoCAD or set ACCORECONSOLE_EXE.")
    with tempfile.TemporaryDirectory(prefix="acad_", ignore_cleanup_errors=True) as name:
        folder = Path(name)
        work, result = folder / ("in" + kinds[0]), folder / ("out" + kinds[1])
        shutil.copyfile(source, work)
        save = ["_.SAVEAS"] + (["DXF", "V", version, "16"] if kinds[1] == ".dxf" else [version]) + [f'"{result}"']
        first = console(exe, work, ["FILEDIA", "0", "_.AUDIT", "_Y"] + save, folder, timeout)
        if not result.is_file() or not result.stat().st_size:
            raise RuntimeError("AutoCAD wrote no file. Log:\n" + first[-1500:])
        shutil.copyfile(result, target)
        second = console(exe, result, ["FILEDIA", "0", "_.AUDIT", "_N"], folder, timeout)
    return audit_result(first), audit_result(second)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path, help="New .dwg or .dxf file")
    parser.add_argument("--version", default="2018", choices=["2010", "2013", "2018"], help="File version (default 2018)")
    parser.add_argument("--timeout", type=int, default=180, help="Seconds per AutoCAD run")
    args = parser.parse_args()
    if os.name != "nt":
        parser.exit(1, "accoreconsole only exists on Windows\n")
    try:
        source, saved = convert(args.input, args.output, args.version, args.timeout)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f"{exc}\n")
    say = lambda r: "AUDIT result not found in log" if r is None else f"{r[0]} errors, {r[1]} fixed"
    print(f"input : {say(source)}")
    print(f"output: {say(saved)} (reopened from {args.output.name})")
    print(args.output.resolve())
    sys.exit(0 if saved == (0, 0) else 2)
