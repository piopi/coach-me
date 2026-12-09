"""The coach card (coach-card.md): created at init, Setup mirrored from coach.json, carried by the Ledger,
reported by the session brief; and day rows a chat session writes are folded into the logs."""
import datetime as dt
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from helpers import make_workspace, run
from test_roundtrip import AS_OF, make_rich_workspace

CARD_BIO = """## Bio

- Who they are: Alex, nurse on rotating shifts
- Sports: road running, gym strength
- Short history: city half 2024 off three runs a week

## Preferences

- Coaching style: direct, show the why
- Workouts they enjoy (and when allowed): hill reps, any time in a build block
- Training days: Mon, Tue, Thu, Sat, Sun; long run Sunday
- Dislikes: track sessions (2027-01-12)
"""


def fill_card(ws):
    p = Path(ws) / "coach-card.md"
    t = p.read_text()
    start, end = t.index("## Bio"), t.index("## Setup")
    p.write_text(t[:start] + CARD_BIO + "\n" + t[end:] + "\n- Never schedule a session before 6:00 (2026-11-02)\n")
    return p


class CardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_init_writes_card_with_setup(self):
        ws = self.root / "ws"
        r = run("coach_init.py", ws, "--name", "Kai", "--connector", "coros", "--tz", "Europe/Lisbon",
                "--storage-location", "google-drive:coach-me/")
        self.assertEqual(r.returncode, 0, r.stderr)
        card = (ws / "coach-card.md").read_text()
        self.assertTrue(card.startswith("# Coach card: Kai"))
        for line in ("- **Watch connector:** coros", "- **Storage:** google-drive:coach-me/", "- **Sheet log:** none",
                     "- **Units:** metric", "- **Timezone:** Europe/Lisbon"):
            self.assertIn(line, card)
        for section in ("## Bio", "## Preferences", "## Setup", "## Personal rules"):
            self.assertIn(section, card)
        self.assertLessEqual(len(card.splitlines()), 60)
        self.assertEqual(json.loads((ws / "coach.json").read_text())["storage"]["location"], "google-drive:coach-me/")
        r = run("coach_init.py", self.root / "bad", "--storage-location", "my drive")
        self.assertEqual(r.returncode, 2)

    def test_set_mirrors_into_card_and_card_sync_creates_it(self):
        ws = make_workspace(self.root / "ws")
        r = run("workspace_tool.py", "set", "storage.location=onedrive:coach-me/", "storage.sheet=google-sheets:Coach Me log",
                "connector.primary=garmin", cwd=ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        card = (ws / "coach-card.md").read_text()
        self.assertIn("- **Storage:** onedrive:coach-me/", card)
        self.assertIn("- **Sheet log:** google-sheets:Coach Me log", card)
        self.assertIn("- **Watch connector:** garmin", card)
        self.assertIn("coach-card.md: Setup Storage -> onedrive:coach-me/", r.stdout)
        self.assertEqual(run("workspace_tool.py", "set", "storage.location=nowhere", cwd=ws).returncode, 2)
        (ws / "coach-card.md").unlink()
        r = run("workspace_tool.py", "card-sync", cwd=ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        card = (ws / "coach-card.md").read_text()
        self.assertIn("- **Storage:** onedrive:coach-me/", card)
        self.assertNotIn("{{", card)
        self.assertIn("card Setup already matches", run("workspace_tool.py", "card-sync", cwd=ws).stdout)

    def test_brief_memory_line(self):
        ws = make_workspace(self.root / "ws")
        out = run("session_brief.py", "--today", "2027-01-23", cwd=ws).stdout
        self.assertIn("MEMORY: card Bio and Preferences blank", out)
        self.assertIn("Memory check: confirm this agent reaches watch connector", out)
        fill_card(ws)
        out = run("session_brief.py", "--today", "2027-01-23", cwd=ws).stdout
        self.assertIn("MEMORY: card ok", out)
        cfg = json.loads((ws / "coach.json").read_text())
        cfg["storage"]["sheet"] = "google-sheets:Coach Me log"
        (ws / "coach.json").write_text(json.dumps(cfg))
        out = run("session_brief.py", "--today", "2027-01-23", cwd=ws).stdout
        self.assertIn("Setup differs from coach.json: Sheet log", out)
        self.assertIn("-> workspace_tool.py card-sync", out)
        self.assertIn("Sheet log google-sheets:Coach Me log", out)
        (ws / "coach-card.md").unlink()
        self.assertIn("MEMORY: no coach-card.md", run("session_brief.py", "--today", "2027-01-23", cwd=ws).stdout)

    def test_ledger_carries_the_card(self):
        a = make_rich_workspace(self.root / "a")
        card = fill_card(a).read_text()
        b = self.root / "b"
        shutil.copytree(a, b)
        (b / "coach-card.md").unlink()
        out = self.root / "ledger.json"
        r = run("ledger.py", "export", "--as-of", AS_OF, "--out", out, cwd=a)
        self.assertEqual(r.returncode, 0, r.stderr)
        L = json.loads(out.read_text())
        self.assertEqual(L["schema_version"], "1.2.0")
        self.assertEqual(L["card"]["text"], card)
        r = run("ledger.py", "import", out, "--as-of", AS_OF, cwd=b)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((b / "coach-card.md").read_text(), card)
        # a 1.1 Ledger has no card: it still validates and leaves the workspace card alone
        del L["card"]
        L["schema_version"] = "1.1.0"
        out.write_text(json.dumps(L))
        self.assertEqual(run("ledger.py", "validate", out).returncode, 0)


class FoldTest(unittest.TestCase):
    def test_fold_moves_day_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = make_workspace(Path(tmp) / "ws")
            day = ws / "data/training-log/2027/01/2027-01-22.md"
            day.parent.mkdir(parents=True, exist_ok=True)
            day.write_text(
                "# Training Log: 2027-01-22\n\n## Readiness\n\n"
                "| Date | Sleep (h, score) | HRV | RHR | Energy | Soreness | Stress/illness | Call | Note |\n"
                "|---|---|---|---|---|---|---|---|---|\n"
                "| 2027-01-22 | 7.5 h, 84 | 63 | 51 | 4 | 4 | 4 | GREEN | chat on phone |\n\n## Decisions\n\n"
                "| ID | Date | Decision | Data | Owner | Would change if | Revisit | Status |\n"
                "|---|---|---|---|---|---|---|---|\n"
                "| dec_20270122_1 | 2027-01-22 | No track sessions this block | athlete dislikes them | together | | 2027-02-21 | active |\n")
            out = run("session_brief.py", "--today", "2027-01-23", cwd=ws).stdout
            self.assertIn("FOLD: 1 day file(s)", out)
            r = run("workspace_tool.py", "fold", cwd=ws)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("folded 2 row(s)", r.stdout)
            self.assertEqual(day.read_text(), "# Training Log: 2027-01-22\n")
            self.assertIn("| 2027-01-22 | 7.5 h, 84 | 63 |", (ws / "data/readiness-log.md").read_text())
            self.assertIn("| dec_20270122_1 | 2027-01-22 | No track sessions", (ws / "data/decisions-log.md").read_text())
            self.assertIn("nothing to fold", run("workspace_tool.py", "fold", cwd=ws).stdout)
            self.assertNotIn("FOLD:", run("session_brief.py", "--today", "2027-01-23", cwd=ws).stdout)


if __name__ == "__main__":
    unittest.main()
