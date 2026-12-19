import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import ezdxf

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/cad-sketchup/scripts"


class Release(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name) / "图纸 project"
        self.cwd.mkdir()

    def cli(self, *args, ok=True):
        p = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=self.cwd,
                           capture_output=True, encoding="utf-8")
        self.assertEqual(p.returncode == 0, ok, p.stderr)
        return p.stdout

    def test_install(self):
        for name, folder in [("codex",".agents"), ("claude",".claude"), ("minimax",".minimax")]:
            target = self.cwd / folder / "skills/cad-sketchup"
            args = (ROOT/"install.py", name)
            self.cli(*args, "--dry-run")
            self.assertFalse(target.exists())
            self.cli(*args)
            self.assertTrue((target/"SKILL.md").is_file())
            self.assertTrue((target/"references/demo.md").is_file())
            script = target/"scripts/doctor.py"
            self.assertIn("ezdxf", json.loads(self.cli(script, "--json")))
            script.write_text("local edit")
            self.cli(*args, ok=False)
            self.assertEqual(script.read_text(), "local edit")

    def test_small(self):
        self.cli(SCRIPTS/"plan.py")
        self.assertEqual(ezdxf.readfile(self.cwd/"room.dxf").units, 4)
        self.cli(SCRIPTS/"plan.py", ok=False)

    def test_room(self):
        for width, depth, door in [(9000,6500,1500),(8000,6000,900),(14000,10000,2000),(10001,7011,1333),(8500,9500,1200)]:
            out = self.cwd/str(width)
            self.cli(SCRIPTS/"library.py",out,"--width",str(width),"--depth",str(depth),"--door",str(door))
            doc = ezdxf.readfile(out/"library.dxf")
            self.assertEqual(doc.units,4)
            ms = doc.modelspace()
            self.assertEqual(sorted(e.get_measurement() for e in ms.query("DIMENSION")), sorted([door,depth,width]))
            walls = sorted((min(e.vertices())[0],max(e.vertices())[0]) for e in ms.query('LWPOLYLINE[layer=="A-WALL"]') if max(e.vertices())[1]==200)
            self.assertEqual(walls, [(200,(width-door)/2),((width+door)/2,width-200)])
            items = json.loads((out/"library.json").read_text())["items"]
            self.assertEqual(len(items),31)
            self.assertEqual(sum(row[0]=="Chair" for row in items),12)
            self.assertEqual(next(r for r in items if r[0]=="Lintel")[4],door)
            self.assertTrue((out/"library.rb").exists())
            self.cli(SCRIPTS/"library.py",out,ok=False)

    def test_validation(self):
        self.cli(SCRIPTS/"library.py","bad","--door","0",ok=False)
        self.assertFalse((self.cwd/"bad").exists())
        self.cli(SCRIPTS/"library.py","su","--su-only")
        self.assertFalse((self.cwd/"su/library.dxf").exists())
        self.assertTrue((self.cwd/"su/library.json").exists())
