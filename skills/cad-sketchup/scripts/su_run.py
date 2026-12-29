"""Run a Ruby script, inspect a model or export its scenes in a hidden SketchUp on Windows.

The input model is copied first and never changed. The run stops if SketchUp is already open,
and on timeout ends only the SketchUp it started itself. Existing files are not overwritten.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import doctor

BELOW_NORMAL = 0x4000


def running():
    listing = subprocess.run(["tasklist", "/FI", "IMAGENAME eq SketchUp.exe", "/NH", "/FO", "CSV"],
                             capture_output=True).stdout
    return b"sketchup.exe" in listing.lower()


def run(model, job, timeout, exe=None):
    exe = exe or doctor.locate("SketchUp")
    if not exe:
        raise FileNotFoundError("SketchUp not found. Set SKETCHUP_EXE to SketchUp.exe.")
    if running():
        raise RuntimeError("SketchUp is already open. Finish and close it yourself first; this script never closes it.")
    beside = next(Path(job[k]).parent for k in ("save", "report", "images") if job.get(k))
    folder = Path(tempfile.mkdtemp(prefix="_su_run_", dir=beside))
    seed = folder / "model.skp"
    backup = Path(job["save"]).with_suffix(".skb") if job.get("save") else None
    old_backup = backup and backup.exists()
    shutil.copyfile(model, seed)
    shutil.copyfile(Path(__file__).with_name("su_job.rb"), folder / "su_job.rb")
    (folder / "job.json").write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
    hidden = subprocess.STARTUPINFO(dwFlags=subprocess.STARTF_USESHOWWINDOW, wShowWindow=0)
    process = subprocess.Popen([exe, str(seed), "-RubyStartup", str(folder / "su_job.rb")],
                               startupinfo=hidden, creationflags=BELOW_NORMAL)
    try:
        process.wait(timeout)
        problem = f"SketchUp ended with code {process.returncode} and no result."
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        problem = f"Stopped after {timeout} s. " + (
            "The script had started: split the work or raise --timeout." if (folder / "started").exists() else
            "The script never started: SketchUp probably waits at a hidden dialog. Use a seed saved by this same version.")
    if backup and not old_backup and backup.exists() and not backup.stat().st_size:
        backup.unlink()  # empty file SketchUp leaves beside a first save
    result = folder / "result.json"
    if not result.is_file():
        raise RuntimeError(f"{problem} Kept for inspection: {folder}")
    data = json.loads(result.read_text(encoding="utf-8"))
    if data["ok"]:
        shutil.rmtree(folder, ignore_errors=True)
    else:
        data["work_folder"] = str(folder)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("model", type=Path, help="Existing .skp: the model to use, or a seed for a new one")
    parser.add_argument("--script", type=Path, help="Ruby file to run inside the copy")
    parser.add_argument("--empty", action="store_true", help="Clear the copy first (new model from a seed)")
    parser.add_argument("--save", type=Path, help="Save the result as this new .skp")
    parser.add_argument("--report", type=Path, help="Write counts, tags, scenes and sizes in mm to this new .json")
    parser.add_argument("--images", type=Path, help="New folder for one PNG per scene")
    parser.add_argument("--scenes", nargs="+", help="Only these scenes")
    parser.add_argument("--width", type=int, default=1200)
    parser.add_argument("--height", type=int, default=750)
    parser.add_argument("--timeout", type=int, default=600, help="Seconds (default 600; large models need more)")
    args = parser.parse_args()
    if os.name != "nt":
        parser.exit(1, "Hidden runs are only implemented for Windows. Use the Ruby console.\n")
    if not (args.save or args.report or args.images):
        parser.error("choose at least one of --save, --report, --images")
    try:
        model = args.model.resolve(strict=True)
        job = {"empty": args.empty, "width": args.width, "height": args.height, "scenes": args.scenes,
               "script": args.script and args.script.resolve(strict=True).as_posix()}
        for key in ("save", "report", "images"):
            path = getattr(args, key)
            if path:
                path = path.resolve()
                if path.exists():
                    raise FileExistsError(f"Already exists, choose a new name: {path}")
                if not path.parent.is_dir():
                    raise FileNotFoundError(f"No such folder: {path.parent}")
                job[key] = path.as_posix()
        if args.save and args.save.suffix.lower() != ".skp":
            raise ValueError("--save must end in .skp")
        if args.images:
            args.images.mkdir()
        data = run(model, job, args.timeout)
    except (OSError, RuntimeError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    report = data.pop("report", None)
    if report:
        if args.report:
            args.report.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        data["summary"] = {k: v for k, v in report.items() if k not in ("items", "materials")}
    for key, value in {**data.pop("summary", {}), **data}.items():
        print(f"{key}: {json.dumps(value, ensure_ascii=False)}")
    sys.exit(0 if data["ok"] else 2)
