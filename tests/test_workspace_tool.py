import json
import tempfile
import unittest
from pathlib import Path

from helpers import make_workspace, run


class WorkspaceToolTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = make_workspace(Path(self.tmp.name) / "ws")

    def tearDown(self):
        self.tmp.cleanup()

    def cfg(self):
        return json.loads((self.ws / "coach.json").read_text())

    def test_set_known_keys(self):
        r = run("workspace_tool.py", "set", "onboarding.status=in_progress", "onboarding.last_step=4",
                "storage.mode=workspace+ledger", "storage.ledger_path=~/Drive/coach", "method.why=no method named",
                "method.adopted_on=2026-10-01", "history.synced_through=2026-09-30", cwd=self.ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        c = self.cfg()
        self.assertEqual(c["onboarding"]["status"], "in_progress")
        self.assertEqual(c["onboarding"]["last_step"], 4)
        self.assertTrue(c["onboarding"]["updated_at"])
        self.assertEqual({k: c["storage"][k] for k in ("mode", "ledger_path", "sheet")},
                         {"mode": "workspace+ledger", "ledger_path": "~/Drive/coach", "sheet": "none"})
        self.assertTrue(c["storage"]["location"].startswith("local:"))
        self.assertEqual(c["method"]["why"], "no method named")
        self.assertEqual(c["method"]["adopted_on"], "2026-10-01")
        self.assertEqual(c["history"]["synced_through"], "2026-09-30")
        self.assertIn("onboarding.status: complete -> in_progress", r.stdout)
        r = run("workspace_tool.py", "set", "onboarding.status=complete", "storage.ledger_path=null", cwd=self.ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.cfg()["onboarding"]["status"], "complete")
        self.assertIsNone(self.cfg()["storage"]["ledger_path"])

    def test_method_variant(self):
        """method.variant (e.g. strict-polarized) lives in coach.json and shows on the card's Method line;
        the brief sees no mismatch; a bad slug is refused; empty clears it."""
        r = run("workspace_tool.py", "set", "method.name=80-20", "method.variant=strict-polarized", cwd=self.ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.cfg()["method"]["variant"], "strict-polarized")
        self.assertIn("- **Method:** 80-20 (strict-polarized)\n", (self.ws / "coach-card.md").read_text())
        r = run("session_brief.py", "--today", "2027-01-20", cwd=self.ws)
        self.assertNotIn("Setup differs", r.stdout)
        r = run("workspace_tool.py", "set", "method.variant=Strict Polarized", cwd=self.ws)
        self.assertEqual(r.returncode, 2)
        self.assertIn("strict-polarized", r.stderr)
        r = run("workspace_tool.py", "set", "method.variant=", cwd=self.ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIsNone(self.cfg()["method"]["variant"])
        self.assertIn("- **Method:** 80-20\n", (self.ws / "coach-card.md").read_text())

    def test_set_rejects_unknown_key_and_bad_value(self):
        before = (self.ws / "coach.json").read_text()
        for arg, msg in (("onboarding.stat=complete", "unknown key"), ("onboarding.status=done", "in_progress, complete"),
                         ("storage.mode=cloud", "workspace+ledger"), ("method.adopted_on=soon", "YYYY-MM-DD"),
                         ("onboarding.last_step=12", "0-9"), ("nokeyvalue", "KEY=VALUE")):
            r = run("workspace_tool.py", "set", "method.why=x", arg, cwd=self.ws)
            self.assertEqual(r.returncode, 2, arg)
            self.assertIn(msg, r.stderr, arg)
        self.assertEqual((self.ws / "coach.json").read_text(), before)  # all or nothing

    def test_status(self):
        r = run("workspace_tool.py", "status", "--today", "2027-01-20", cwd=self.ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Onboarding: complete", r.stdout)
        self.assertIn("Storage: workspace", r.stdout)
        self.assertIn("Schema version: 1.2.0", r.stdout)
        self.assertIn("Block: b2 Build (active, 2026-12-28 to 2027-02-21)", r.stdout)

    def test_close_block_cut(self):
        r = run("workspace_tool.py", "close-block", "--result", "cut", "--note", "calf strain", "--today", "2027-01-20",
                cwd=self.ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        archived = self.ws / "data/plans/blocks/b2.md"
        self.assertTrue(archived.is_file())
        self.assertIn("Threshold and long run", archived.read_text())
        fresh = (self.ws / "data/plans/block-current.md").read_text()
        self.assertIn("- **ID:**\n", fresh)  # an empty block file for the next block
        season = json.loads((self.ws / "data/plans/season.json").read_text())
        b2 = next(b for b in season["blocks"] if b["id"] == "b2")
        self.assertEqual((b2["status"], b2["end"], b2["exit_result"]), ("cut", "2027-01-20", "cut: calf strain"))
        self.assertIn("| b2 | Build | 2026-12-28 | 2027-01-20 |", (self.ws / "data/plans/season.md").read_text())
        self.assertIn("cut", r.stdout)
        r = run("session_brief.py", "--today", "2027-01-21", cwd=self.ws)
        self.assertIn("no active block", r.stdout)
        r = run("workspace_tool.py", "close-block", "--result", "hit", cwd=self.ws)
        self.assertEqual(r.returncode, 1)  # nothing to close: the block file is empty
        self.assertIn("no block ID", r.stderr)

    def test_close_block_hit_keeps_end_and_refuses_overwrite(self):
        r = run("workspace_tool.py", "close-block", "--result", "hit", "--today", "2027-03-01", cwd=self.ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        b2 = next(b for b in json.loads((self.ws / "data/plans/season.json").read_text())["blocks"] if b["id"] == "b2")
        self.assertEqual((b2["status"], b2["end"], b2["exit_result"]), ("done", "2027-02-21", "hit"))  # never backdated
        (self.ws / "data/plans/block-current.md").write_text("# Block\n\n- **ID:** b2\n- **End:** 2027-02-21\n")
        r = run("workspace_tool.py", "close-block", "--result", "hit", cwd=self.ws)
        self.assertEqual(r.returncode, 1)
        self.assertIn("already exists", r.stderr)

    def test_help(self):
        r = run("workspace_tool.py", "--help")
        self.assertEqual(r.returncode, 0)
        for word in ("set", "close-block", "status", "onboarding.status", "storage.mode"):
            self.assertIn(word, r.stdout)
        r = run("workspace_tool.py", "close-block", "--help")
        for flag in ("--result", "--end", "--note"):
            self.assertIn(flag, r.stdout)


class CoachInitCompleteTest(unittest.TestCase):
    def test_complete_has_no_next_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run("coach_init.py", Path(tmp) / "ws", "--complete")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("onboarding complete", r.stdout)
            self.assertNotIn("Next:", r.stdout)
            cfg = json.loads((Path(tmp) / "ws" / "coach.json").read_text())
            import ledger
            self.assertEqual(cfg["schema_version"], ledger.SCHEMA_VERSION)
            self.assertEqual(ledger.SCHEMA_VERSION, "1.2.0")
            r = run("coach_init.py", Path(tmp) / "ws2")
            self.assertIn("Next:", r.stdout)
            r = run("coach_init.py", Path(tmp) / "ws", "--complete")
            self.assertEqual(r.returncode, 1)
            self.assertIn("workspace_tool.py set onboarding.status=complete", r.stderr)


if __name__ == "__main__":
    unittest.main()
