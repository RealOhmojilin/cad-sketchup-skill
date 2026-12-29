import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import ezdxf

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/cad-sketchup/scripts"


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name) / "图纸 project"
        self.cwd.mkdir()

    def cli(self, *args, code=0):
        p = subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=self.cwd,
                           capture_output=True, encoding="utf-8")
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        return p.stdout + p.stderr


class Install(Case):
    def test_install_and_replace(self):
        for name, folder in [("codex", ".agents"), ("claude", ".claude"), ("minimax", ".minimax")]:
            target = self.cwd / folder / "skills/cad-sketchup"
            args = (ROOT/"install.py", name)
            self.cli(*args, "--dry-run")
            self.assertFalse(target.exists())
            self.cli(*args)
            self.assertIn("ezdxf", json.loads(self.cli(target/"scripts/doctor.py", "--json")))
            (target/"SKILL.md").write_text("local edit")
            (target/"old.txt").write_text("from an older version")
            self.cli(*args, code=1)
            self.cli(*args, "--replace", "--dry-run")
            self.assertEqual((target/"SKILL.md").read_text(), "local edit")
            self.cli(*args, "--replace")
            self.assertFalse((target/"old.txt").exists())
            kept = list((self.cwd/folder/"skill-backups").iterdir())
            self.assertEqual([(k/"SKILL.md").read_text() for k in kept], ["local edit"])

    def test_skill_links(self):
        skill = SCRIPTS.parent
        for page in [skill/"SKILL.md", *skill.glob("references/*.md"), ROOT/"README.md", ROOT/"README.en.md",
                     ROOT/"CONTRIBUTING.md", ROOT/"docs/setup.md", ROOT/"CHANGELOG.md"]:
            for link in __import__("re").findall(r"\]\(([^)#]+)\)", page.read_text(encoding="utf-8")):
                if "://" not in link:
                    self.assertTrue((page.parent/link).exists(), f"{page.name}: {link}")


class Room(Case):
    def room(self, name, *args, **kw):
        return self.cli(SCRIPTS/"library.py", name, *args, **kw)

    def test_sizes(self):
        for width, depth, door in [(9000, 6500, 1500), (8000, 6000, 900), (14000, 10000, 2000), (10001, 7011, 1333)]:
            self.room(width, "--width", width, "--depth", depth, "--door", door)
            out = self.cwd/str(width)
            ms = ezdxf.readfile(out/"library.dxf").modelspace()
            dims = list(ms.query("DIMENSION"))
            self.assertEqual(sorted(e.get_measurement() for e in dims), sorted([door, depth, width]))
            for dim in dims:  # 3 mm on paper at 1:50, not the unreadable 12.5 of version 1.0.0
                self.assertEqual([t.dxf.char_height for t in dim.virtual_entities() if t.dxftype() == "MTEXT"], [150])
            walls = ms.query('LWPOLYLINE[layer=="A-WALL"]')
            self.assertEqual(len(walls), 3)  # west, pier, east: no seams at the corners
            ends = {p[0] for e in walls for p in e.get_points() if p[1] == 0}
            self.assertEqual(ends, {0, (width-door)/2, (width+door)/2, width})
            self.assertEqual(len(ms.query('INSERT[name=="CHAIR"]')), 12)
            self.assertEqual(len(json.loads((out/"library.json").read_text())["items"]), 31)
            self.assertIn("No findings", self.cli(SCRIPTS/"cad_check.py", "lint", out/"library.dxf", "--strict"))

    def test_refusals(self):
        self.room("bad", "--door", 0, code=1)
        self.assertFalse((self.cwd/"bad").exists())
        self.room("su", "--su-only")
        self.assertEqual(sorted(p.name for p in (self.cwd/"su").iterdir()), ["library.json", "library.rb"])
        self.room("su", "--su-only", code=1)


class Check(Case):
    def check(self, *args, **kw):
        return self.cli(SCRIPTS/"cad_check.py", *args, **kw)

    def test_faults_are_found(self):
        doc = ezdxf.new("R2010", setup=True, units=4)
        ms = doc.modelspace()
        for name in ("WALL", "NOTE", "LEADER"):
            doc.layers.add(name)
        note, wall, lead = ({"layer": n} for n in ("NOTE", "WALL", "LEADER"))
        ms.add_text("ABCDEF", height=200, dxfattribs=note).set_placement((0, 0))
        ms.add_text("XYZ", height=200, dxfattribs=note).set_placement((100, 50))
        ms.add_text("CLEAR", height=200, dxfattribs=note).set_placement((0, 900))
        ms.add_text("TURNED", height=200, rotation=45, dxfattribs=note).set_placement((5000, 0))
        ms.add_line((-100, 100), (1500, 100), dxfattribs=wall)
        ms.add_line((5000, 700), (5900, 0), dxfattribs=wall)
        for _ in range(2):
            ms.add_line((0, 2000), (20000, 2000), dxfattribs=wall)
        ms.add_line((0, 3000), (1000, 4000), dxfattribs=lead)
        ms.add_line((0, 4000), (1000, 3000), dxfattribs=lead)
        ms.add_line((0, 5000), (1, 5000))
        ms.add_linear_dim(base=(0, 6500), p1=(0, 6000), p2=(1000, 6000), text="900", dimstyle="EZDXF",
                          override={"dimlfac": 1}, dxfattribs=note).render()
        doc.saveas(self.cwd/"bad.dxf")
        text = self.check("lint", "bad.dxf", "--strict", code=1)
        for line in ("lines through text: 3", "text over text: 1", "leaders cross: 1", "exact duplicates: 1",
                     "objects on layer 0: 1", '"900" but measures 1000.0'):
            self.assertIn(line, text)
        self.assertNotIn("CLEAR", text)

    def test_measure(self):
        doc = ezdxf.new("R2010", units=4)
        ms = doc.modelspace()
        doc.blocks.new("TREE").add_circle((0, 0), 1500)
        for x in (0, 3000, 5200):
            ms.add_blockref("TREE", (x, 0), dxfattribs={"layer": "PLANT"})
        ms.add_lwpolyline([(-9000, -4000), (9000, -4000)], dxfattribs={"layer": "ROAD"})
        ms.add_lwpolyline([(0, 0, 1), (2000, 0, 1)], format="xyb", close=True, dxfattribs={"layer": "LAWN"})
        doc.saveas(self.cwd/"site.dxf")
        text = self.check("measure", "site.dxf", "--layer", "PLANT", "--to", "ROAD")
        for line in ("count TREE: 3", "centre to centre: 2200", "distance to ROAD: 4000"):
            self.assertIn(line, text)
        self.assertIn("sum 3.14 m2", self.check("measure", "site.dxf", "--layer", "LAWN"))
        self.check("measure", "site.dxf", "--layer", "NONE", code=2)

    def test_info_diff_preview(self):
        for name, door in (("a", 1500), ("b", 1800)):
            self.cli(SCRIPTS/"library.py", name, "--door", door)
        a, b = "a/library.dxf", "b/library.dxf"
        self.assertEqual(json.loads(self.check("info", a, "--json"))["blocks"], {"CHAIR": 12, "SHELF": 2, "TABLE": 2})
        self.assertIn("only in new: 0", self.check("diff", a, a, "--strict"))
        self.assertIn("only in new: 3", self.check("diff", a, b, "--strict", code=1))
        try:
            import matplotlib  # noqa: F401
        except ImportError:
            self.skipTest("matplotlib not installed")
        self.check("preview", a, "a.png", "--width", 600)
        self.assertEqual((self.cwd/"a.png").read_bytes()[:4], b"\x89PNG")
        self.check("preview", a, "a.png", code=2)
        self.check("preview", a, "a.pdf", "--paper", "A3", "--scale", 50)
        self.check("preview", a, "b.pdf", "--paper", "A4", "--scale", 20, code=2)


if __name__ == "__main__":
    unittest.main()
