"""Needs real SketchUp / AutoCAD on Windows. Runs only with CAD_SKILL_DESKTOP=1 and no SketchUp open."""
import json
import os
import sys
import unittest

from test_release import SCRIPTS, Case

sys.path.insert(0, str(SCRIPTS))
import doctor  # noqa: E402

INFO = doctor.report() if os.environ.get("CAD_SKILL_DESKTOP") == "1" and os.name == "nt" else {}


@unittest.skipUnless(INFO.get("SketchUp") and INFO.get("seed_templates"), "SketchUp test not requested or not installed")
class SketchUp(Case):
    def test_build_reopen(self):
        seed = INFO["seed_templates"][0]
        self.cli(SCRIPTS/"library.py", "room", "--su-only", "--door", 1800)
        self.cli(SCRIPTS/"su_run.py", seed, "--empty", "--script", "room/library.rb", "--save", "room.skp",
                 "--images", "views", "--width", 600, "--height", 400, "--timeout", 100)
        self.assertEqual(len(list((self.cwd/"views").glob("*.png"))), 2)
        self.cli(SCRIPTS/"su_run.py", "room.skp", "--report", "room.json", "--timeout", 100)
        data = json.loads((self.cwd/"room.json").read_text(encoding="utf-8"))
        self.assertEqual((data["top_level"], data["components"]["Library-Chair"]), (31, 12))
        self.assertEqual(data["bounds_mm"]["size"], [9000, 6500, 3450])
        door = next(i for i in data["items"] if i["name"].startswith("Lintel") and i["min"][1] == 0)
        self.assertEqual((door["size"][0], door["min"][2]), (1800, 2200))
        self.cli(SCRIPTS/"su_run.py", "room.skp", "--save", "room.skp", code=1)

    def test_script_error(self):
        (self.cwd/"bad.rb").write_text("raise 'expected failure'")
        text = self.cli(SCRIPTS/"su_run.py", INFO["seed_templates"][0], "--script", "bad.rb", "--save", "x.skp",
                        "--timeout", 100, code=2)
        self.assertIn("expected failure", text)
        self.assertFalse((self.cwd/"x.skp").exists())


@unittest.skipUnless(INFO.get("accoreconsole"), "AutoCAD test not requested or not installed")
class AutoCAD(Case):
    def test_round_trip(self):
        self.cli(SCRIPTS/"library.py", "room")
        self.assertIn("output: 0 errors", self.cli(SCRIPTS/"acad_convert.py", "room/library.dxf", "room.dwg"))
        self.cli(SCRIPTS/"acad_convert.py", "room.dwg", "back.dxf")
        self.cli(SCRIPTS/"cad_check.py", "diff", "room/library.dxf", "back.dxf", "--strict")


if __name__ == "__main__":
    unittest.main()
