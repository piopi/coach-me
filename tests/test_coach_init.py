import json
import tempfile
import unittest
from pathlib import Path

from helpers import run


class CoachInitTest(unittest.TestCase):
    def test_chat_surfaces(self):
        """A chat app's code sandbox records its surface; terminal surfaces stay valid; unknown ones are refused."""
        with tempfile.TemporaryDirectory() as tmp:
            for surface in ("claude-ai", "chatgpt", "gemini-web", "claude-code", "codex", "gemini-cli", "cursor",
                            "other-terminal"):
                ws = Path(tmp) / surface
                r = run("coach_init.py", ws, "--surface", surface)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(json.loads((ws / "coach.json").read_text())["surface"], surface)
            r = run("coach_init.py", Path(tmp) / "x", "--surface", "myspace")
            self.assertEqual(r.returncode, 2)

    def test_creates_then_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            r = run("coach_init.py", ws, "--name", "Kai", "--tz", "Europe/Lisbon", "--connector", "garmin",
                    "--modules", "road,strength", "--last-step", "3")
            self.assertEqual(r.returncode, 0, r.stderr)
            cfg = json.loads((ws / "coach.json").read_text())
            self.assertEqual(cfg["athlete"], {"name": "Kai", "units": "metric", "timezone": "Europe/Lisbon"})
            self.assertEqual(cfg["onboarding"]["status"], "in_progress")
            self.assertEqual(cfg["onboarding"]["last_step"], 3)
            self.assertTrue(cfg["connector"]["watch_push"])
            for rel in ("AGENTS.md", "data/athlete/profile.md", "data/athlete/goals.md", "data/athlete/portrait.md",
                        "data/athlete/status.md", "data/plans/season.md", "data/plans/block-current.md",
                        "data/plans/zones.md", "data/plans/weeks", "data/plans/blocks", "data/training-log",
                        "data/readiness-log.md", "data/decisions-log.md", "data/progress-board.md"):
                self.assertTrue((ws / rel).exists(), rel)
            self.assertNotIn("{{", "".join(p.read_text() for p in ws.rglob("*.md")))
            for rel in ("data/plans/weeks", "data/plans/blocks", "data/training-log"):
                self.assertTrue((ws / rel / "README.md").is_file(), rel)
            self.assertEqual(list(ws.rglob(".gitkeep")), [])
            self.assertIn("coach-me", (ws / "AGENTS.md").read_text())
            before = (ws / "coach.json").read_text()
            r = run("coach_init.py", ws, "--name", "Other")
            self.assertEqual(r.returncode, 1)
            self.assertIn("refused", r.stderr)
            self.assertEqual((ws / "coach.json").read_text(), before)

    def test_partial_state_and_bad_args(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run("coach_init.py", Path(tmp) / "a")
            self.assertEqual(r.returncode, 0, r.stderr)
            cfg = json.loads((Path(tmp) / "a" / "coach.json").read_text())
            self.assertEqual(cfg["connector"]["primary"], "none")
            r = run("coach_init.py", Path(tmp) / "b", "--tz", "Mars/Base")
            self.assertEqual(r.returncode, 2)
            self.assertIn("unknown timezone", r.stderr)
            r = run("coach_init.py", Path(tmp) / "c", "--modules", "road,curling")
            self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
