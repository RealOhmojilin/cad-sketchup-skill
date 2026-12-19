# CAD SketchUp Skill

[简体中文](README.md) · [Workflow](skills/cad-sketchup/SKILL.md) · [Sample DXF](docs/reading-room.dxf)

An agent skill for drafting floor plans, building editable SketchUp models and checking revisions against source drawings. The workflow and references are written in Chinese. Ask a multilingual agent to respond in English.

![Reading room reopened in SketchUp 2024](docs/reading-room.png)

## Install for an existing project

Extract the entire repository. From its root, use Python 3.10+ and choose one command. Replace the example path with an existing project.

~~~shell
python install.py codex --project "/path/to/project"
python install.py claude --project "/path/to/project"
python install.py minimax --project "/path/to/project"
~~~

Use --dry-run to preview. The installer only copies the skill folder and refuses to overwrite an existing installation. Codex and Claude also accept --user. For manual setup, copy skills/cad-sketchup into .agents/skills, .claude/skills or .minimax/skills under your project. Reopen the project in a new session.

> $cad-sketchup Use library.py to generate a 10 × 7 m reading room with 12 seats and a centered 1.8 m opening. Make a DXF and a SketchUp script. Reopen the outputs and report the measured dimensions and any unverified steps.

Use /cad-sketchup in Claude Code. Other agents can read SKILL.md directly. For MiniMax or DeepSeek API models, install for the host that runs local tools. No provider key is needed for the examples.

## Try the example without an agent

Use a fresh virtual environment, preferably Python 3.12. On Unix systems use python3 where appropriate.

~~~shell
python -m pip install -r requirements.txt
python skills/cad-sketchup/scripts/doctor.py
python skills/cad-sketchup/scripts/library.py demo --width 9000 --depth 6500 --door 1500
~~~

Open demo/library.dxf. Review demo/library.rb and run the printed load command in the Ruby console of an empty SketchUp desktop model. Keep library.json beside the script. Save As a new SKP and reopen. Check for 31 top-level instances, 12 chairs sharing one definition and a 1500 × 2200 mm south opening. Use a new output folder each time. Width 8000–14000, depth 6000–10000 and door 900–2000 are integer millimeters. Use --su-only to skip DXF and the ezdxf dependency.

## Tested scope

Windows, Python 3.12, ezdxf 1.4.5 and SketchUp 2024 desktop. Local Codex skill discovery passed. Claude Code and MiniMax project directory installation was tested separately from host recognition. Remote provider sessions, other OSes and native DWG conversion remain unverified. The doctor checks PATH, common installation folders, SKETCHUP_EXE and AUTOCAD_EXE. A detected path does not prove the program works.

The two examples cover a room and a reading room. Larger projects need custom scripts, source drawings and review. This package includes no commercial software or customer files. Use copies of drawings, check generated scripts before execution, and obtain professional review before construction.

[MIT license](LICENSE) · [Test instructions](CONTRIBUTING.md)
