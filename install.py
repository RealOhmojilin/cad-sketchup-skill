"""Install the local skill. No network, API key or package manager required."""
import argparse
from pathlib import Path
import shutil

SOURCE = Path(__file__).resolve().parent / "skills" / "cad-sketchup"
TARGETS = {"codex": ".agents", "claude": ".claude", "minimax": ".minimax"}


def install(agent, root, dry_run=False):
    if not (SOURCE/"SKILL.md").is_file():
        raise FileNotFoundError("Extract the full repository first")
    root = root.expanduser().resolve(strict=True)
    target = root / TARGETS[agent] / "skills" / SOURCE.name
    if not target.resolve().is_relative_to(root) or target.is_symlink():
        raise ValueError("Destination escapes the selected root or is a symbolic link")
    if target.exists():
        raise FileExistsError(f"Already present: {target}. Back up and rename it before upgrading.")
    if not dry_run:
        shutil.copytree(SOURCE, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
    print("Would install:" if dry_run else "Installed:", target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agent", choices=TARGETS)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--project", type=Path, default=Path.cwd(), help="Existing project directory (default: cwd)")
    group.add_argument("--user", action="store_true", help="Install for current user")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.user and args.agent == 'minimax':
        parser.error('MiniMax supports project installation here. Use --project.')
    try:
        install(args.agent, Path.home() if args.user else args.project, args.dry_run)
    except (ValueError, OSError) as exc:
        parser.exit(1, str(exc)+"\n")
