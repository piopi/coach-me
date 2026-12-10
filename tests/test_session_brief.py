import json
import tempfile
import unittest
from pathlib import Path

from helpers import make_workspace, run

import session_brief


class SessionBriefTest(unittest.TestCase):
    def test_brief(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = make_workspace(Path(tmp) / "ws")
            r = run("session_brief.py", "--today", "2027-01-23", cwd=ws)
            self.assertEqual(r.returncode, 0, r.stderr)
            out = r.stdout
            self.assertIn("Today: 2027-01-23 (Saturday)", out)
            self.assertIn("Latest daily log: data/training-log/2027/01/", out)
            self.assertIn("Week page missing", out)  # confirmed week, page not rendered yet
            self.assertNotIn("This week (2027-W03): NO PLAN", out)
            self.assertIn("Next week (2027-W04): NO PLAN YET", out)
            self.assertIn("Current block b2 Build ends 2027-02-21", out)
            self.assertIn("Next test: 2027-02-14", out)
            self.assertIn("Readiness: not logged today", out)
            r = run("session_brief.py", "--today", "2027-02-26", cwd=ws)
            self.assertIn("Block b2 Build ended 2027-02-21 -> run the BLOCK REVIEW", r.stdout)
            self.assertIn("Test due (2027-02-14)", r.stdout)
            self.assertIn("Decisions due for revisit: dec_20261228_1", r.stdout)

    def test_next_week_flag_only_from_saturday(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = make_workspace(Path(tmp) / "ws")
            for day, flagged in (("2027-01-18", False), ("2027-01-21", False), ("2027-01-23", True), ("2027-01-24", True)):
                r = run("session_brief.py", "--today", day, cwd=ws)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual("NO PLAN YET" in r.stdout, flagged, (day, r.stdout))
            r = run("session_brief.py", "--today", "2027-01-18", cwd=ws)  # Monday of W03
            self.assertIn("Next week (2027-W04): not planned yet (due from Saturday)", r.stdout)

    def season(self, ws, **race):
        p = ws / "data/plans/season.json"
        s = json.loads(p.read_text())
        s["races"][0].update(race)
        p.write_text(json.dumps(s))

    def test_block_end_comes_from_season_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = make_workspace(Path(tmp) / "ws")
            self.season(ws)
            p = ws / "data/plans/season.json"
            s = json.loads(p.read_text())
            s["blocks"][1]["end"] = "2027-02-28"  # season.json wins over block-current.md
            p.write_text(json.dumps(s))
            r = run("session_brief.py", "--today", "2027-01-23", cwd=ws)
            self.assertIn("Current block b2 Build ends 2027-02-28", r.stdout)
            p.unlink()
            r = run("session_brief.py", "--today", "2027-01-23", cwd=ws)
            self.assertIn("Current block ends 2027-02-21", r.stdout)
            self.assertIn("no season.json", r.stdout)

    def test_race_week_window_and_finished(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = make_workspace(Path(tmp) / "ws")
            # A half marathon: 7-day window
            r = run("session_brief.py", "--today", "2027-03-13", cwd=ws)
            self.assertNotIn("RACE WEEK", r.stdout)
            r = run("session_brief.py", "--today", "2027-03-14", cwd=ws)
            self.assertIn("RACE WEEK: Spring half marathon in 7 days -> run Race week (racing.md)", r.stdout)
            # A marathon: 14-day window; B: 7; C: 3
            self.season(ws, distance_km=42.195, name="Spring marathon")
            r = run("session_brief.py", "--today", "2027-03-07", cwd=ws)
            self.assertIn("RACE WEEK: Spring marathon in 14 days", r.stdout)
            self.season(ws, priority="C", distance_km=10, name="Club 10k")
            r = run("session_brief.py", "--today", "2027-03-17", cwd=ws)
            self.assertNotIn("RACE WEEK", r.stdout)
            r = run("session_brief.py", "--today", "2027-03-18", cwd=ws)
            self.assertIn("RACE WEEK: Club 10k in 3 days", r.stdout)
            r = run("session_brief.py", "--today", "2027-03-21", cwd=ws)
            self.assertIn("RACE WEEK: Club 10k today", r.stdout)
            r = run("session_brief.py", "--today", "2027-03-22", cwd=ws)
            self.assertIn("RACE FINISHED: Club 10k on 2027-03-21 -> run After a race", r.stdout)
            self.season(ws, status="done", result={"time": "44:10"})
            r = run("session_brief.py", "--today", "2027-03-22", cwd=ws)
            self.assertNotIn("RACE FINISHED", r.stdout)

    def test_race_with_result_has_no_race_week(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = make_workspace(Path(tmp) / "ws")
            self.season(ws, result={"time": "1:49:30", "tier_reached": "target"})
            r = run("session_brief.py", "--today", "2027-03-20", cwd=ws)
            self.assertNotIn("RACE WEEK", r.stdout)

    def test_no_plan_on_sunday_when_next_week_planned_or_just_onboarded(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = make_workspace(Path(tmp) / "ws")
            weeks = ws / "data/plans/weeks"
            r = run("session_brief.py", "--today", "2027-01-31", cwd=ws)  # Sunday of 2027-W04, nothing planned
            self.assertIn("This week (2027-W04): NO PLAN", r.stdout)
            (weeks / "2027-W05.md").write_text("# Week 2027-W05\n\n- **Status:** confirmed\n")
            r = run("session_brief.py", "--today", "2027-01-31", cwd=ws)
            self.assertNotIn("NO PLAN", r.stdout)
            r = run("session_brief.py", "--today", "2027-01-29", cwd=ws)  # Friday: still a missing plan
            self.assertIn("This week (2027-W04): NO PLAN", r.stdout)
            cfg = json.loads((ws / "coach.json").read_text())
            cfg["onboarding"] = {"status": "complete", "last_step": 9, "updated_at": "2027-01-28T19:00:00+00:00"}
            (ws / "coach.json").write_text(json.dumps(cfg))
            r = run("session_brief.py", "--today", "2027-01-29", cwd=ws)
            self.assertNotIn("NO PLAN ->", r.stdout)
            self.assertIn("onboarding just finished", r.stdout)

    def test_history_counts_readiness_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = make_workspace(Path(tmp) / "ws")
            for p in (ws / "data/training-log").rglob("*.md"):
                if p.name[:10] < "2027-01-10" and p.name[:4].isdigit():
                    p.unlink()
            r = run("session_brief.py", "--today", "2027-01-20", cwd=ws)  # 11 days of logs, 35 of readiness
            self.assertNotIn("not enough history", r.stdout)

    def test_taper_table_in_help(self):
        r = run("session_brief.py", "--help")
        self.assertEqual(r.returncode, 0)
        self.assertIn("RACE WEEK", r.stdout)
        self.assertIn("A, marathon / ultra / 70.3 and longer: 14 days", r.stdout)
        self.assertEqual(session_brief.TAPER_WINDOW_DAYS, {"A-long": 14, "A": 7, "B": 7, "C": 3})

    def test_ledger_triggers(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = make_workspace(Path(tmp) / "ws")
            r = run("session_brief.py", "--today", "2027-01-23", cwd=ws)
            self.assertNotIn("LEDGER:", r.stdout)  # workspace-only mode
            share = Path(tmp) / "drive"
            share.mkdir()
            self.assertEqual(run("workspace_tool.py", "set", "storage.mode=workspace+ledger",
                                 f"storage.ledger_path={share}", cwd=ws).returncode, 0)
            r = run("session_brief.py", "--today", "2027-01-23", cwd=ws)
            self.assertIn("LEDGER: export due (never exported)", r.stdout)
            self.assertEqual(run("ledger.py", "export", "--as-of", "2027-01-20", "--out", share / "athlete-ledger-2027-01-20-r1.json",
                                 cwd=ws).returncode, 0)
            cfg = json.loads((ws / "coach.json").read_text())
            cfg["ledger"]["last_export"] = "2027-01-18T08:00:00+00:00"
            (ws / "coach.json").write_text(json.dumps(cfg))
            r = run("session_brief.py", "--today", "2027-01-20", cwd=ws)
            self.assertNotIn("LEDGER:", r.stdout)
            cfg["ledger"]["last_export"] = "2027-01-10T08:00:00+00:00"
            (ws / "coach.json").write_text(json.dumps(cfg))
            r = run("session_brief.py", "--today", "2027-01-20", cwd=ws)
            self.assertIn("LEDGER: export due (last export 10 days ago)", r.stdout)
            L = json.loads((share / "athlete-ledger-2027-01-20-r1.json").read_text())
            L["rev"], L["parent_rev"] = 2, 1  # the chat copy moved on
            (share / "athlete-ledger-2027-01-22-r2.json").write_text(json.dumps(L))
            r = run("session_brief.py", "--today", "2027-01-23", cwd=ws)
            self.assertIn(f"LEDGER: newer ledger at {share / 'athlete-ledger-2027-01-22-r2.json'} (rev 2) -> ledger.py import",
                          r.stdout)

    def test_bridge_week_counts_as_a_plan(self):
        """Onboarding Thursday or later: the rest of the week is a bridge written as its own week file, so the
        brief does not flag NO PLAN for it (onboarding.md, Which week to plan)."""
        with tempfile.TemporaryDirectory() as tmp:
            ws = make_workspace(Path(tmp) / "ws")
            r = run("session_brief.py", "--today", "2027-01-28", cwd=ws)
            self.assertIn("This week (2027-W04): NO PLAN", r.stdout)
            from helpers import EXAMPLE_WEEK
            wk = json.loads(EXAMPLE_WEEK.read_text())
            wk.update({"week": "2027-W04", "start_date": "2027-01-25", "status": "confirmed",
                       "objective": "Bridge: easy running until week 1 starts Monday."})
            for i, day in enumerate(wk["days"]):
                day["date"] = f"2027-01-{25 + i}"
            (ws / "data/plans/weeks/2027-W04.json").write_text(json.dumps(wk))
            r = run("session_brief.py", "--today", "2027-01-28", cwd=ws)
            self.assertNotIn("NO PLAN ->", r.stdout)

    def test_memory_compares_real_paths(self):
        """/tmp and /private/tmp (or any symlink) are one place: no false 'Setup differs' alarm."""
        import os
        from coachlib import workspace as wsl
        with tempfile.TemporaryDirectory() as tmp:
            ws = make_workspace(Path(tmp) / "ws")
            link = Path(tmp) / "link"
            link.symlink_to(ws)
            cfg = json.loads((ws / "coach.json").read_text())
            cfg["storage"]["location"] = f"local:{link}/"
            (ws / "coach.json").write_text(json.dumps(cfg, indent=2))
            card = ws / "coach-card.md"
            text = card.read_text()
            start = text.index("- **Storage:**")
            end = text.index("\n", start)
            card.write_text(text[:start] + f"- **Storage:** local:{os.path.realpath(ws)}" + text[end:])
            r = run("session_brief.py", "--today", "2027-01-23", cwd=ws)
            self.assertNotIn("Setup differs", r.stdout)
            self.assertTrue(wsl.same_location("local:/tmp/coach-me/", f"local:{os.path.realpath('/tmp')}/coach-me"))
            self.assertFalse(wsl.same_location("local:/tmp/a/", "local:/tmp/b/"))
            self.assertFalse(wsl.same_location("local:/tmp/a/", "google-drive:a/"))
            card.write_text(text[:start] + "- **Storage:** local:/somewhere/else/" + text[end:])
            r = run("session_brief.py", "--today", "2027-01-23", cwd=ws)
            self.assertIn("Setup differs", r.stdout)

    def test_no_workspace_points_to_onboarding(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run("session_brief.py", cwd=tmp)
            self.assertEqual(r.returncode, 0)
            self.assertIn("run onboarding", r.stdout)


if __name__ == "__main__":
    unittest.main()
