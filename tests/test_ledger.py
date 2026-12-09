import csv
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from helpers import AS_OF, SKILL, make_workspace, run

import ledger

ENVELOPE = {"rev", "parent_rev", "updated_by", "updated_at"}


def strip(x):
    if isinstance(x, dict):
        return {k: strip(v) for k, v in x.items() if k not in ENVELOPE and k not in ("_updated_at",)}
    if isinstance(x, list):
        return [strip(v) for v in x]
    return x


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.a = make_workspace(self.root / "a")

    def tearDown(self):
        self.tmp.cleanup()

    def export(self, ws, name):
        out = self.root / name
        r = run("ledger.py", "export", "--as-of", AS_OF, "--out", out, cwd=ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(out.read_text()), out

    def test_export_contents(self):
        L, path = self.export(self.a, "a.json")
        self.assertEqual(L["rev"], 1)
        self.assertEqual(L["parent_rev"], 0)
        self.assertEqual(json.loads((self.a / "coach.json").read_text())["ledger"]["rev"], 1)
        self.assertLess(ledger.size(L), ledger.TARGET_BYTES)
        self.assertEqual(L["goals"][0]["target"], {"time_s": 6600, "text": "1:50:00"})
        self.assertEqual(L["goals"][0]["odds_label"], "on the edge")
        self.assertEqual(L["schedule"]["fixed_sessions"][0], {"day": "Tue", "time": "18:30", "what": "club run"})
        self.assertEqual(L["zones"]["pace"][1], {"zone": "Z2 Easy", "low_s_per_km": 360, "high_s_per_km": 400})
        self.assertEqual(L["week_current"]["id"], "wk_2027-W03")
        self.assertEqual(L["week_current"]["status"], "confirmed")
        self.assertTrue(all(a["date"] > "2026-12-23" for a in L["activities"]["recent"]))
        self.assertEqual(len(L["readiness"]["recent"]), 28)
        self.assertLessEqual(len(L["load"]["weekly"]), 16)
        self.assertEqual([d["id"] for d in L["decisions"]["open"]], ["dec_20261228_1"])
        self.assertEqual(L["onboarding"]["status"], "complete")
        r = run("ledger.py", "validate", path)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        # default file name
        r = run("ledger.py", "export", "--as-of", AS_OF, cwd=self.a)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.a / f"athlete-ledger-{AS_OF}-r2.json").exists())

    def test_round_trip(self):
        L1, path = self.export(self.a, "a.json")
        b = self.root / "b"
        self.assertEqual(run("coach_init.py", b).returncode, 0)
        r = run("ledger.py", "import", path, "--as-of", AS_OF, cwd=b)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("straight update", r.stdout)
        self.assertEqual(run("log_lint.py", "--days", "400", cwd=b).returncode, 0)  # imported logs are well-formed
        L2, _ = self.export(b, "b.json")
        L2["decisions"]["closed_recent"] = [d for d in L2["decisions"]["closed_recent"]
                                            if not d["decision"].startswith("Imported Athlete Ledger")]
        self.assertEqual(L2["rev"], 2)  # import took rev 1 straight, export bumped it
        # coach.json is the home of the setup facts: b's card names b's folder, everything else is a's card
        self.assertIn(f"- **Storage:** local:{b.resolve().as_posix()}/", L2["card"]["text"])
        L2["card"]["text"] = L2["card"]["text"].replace(f"local:{b.resolve().as_posix()}/", f"local:{self.a.resolve().as_posix()}/")
        for key in set(L1) - ENVELOPE:
            self.assertEqual(strip(L2[key]), strip(L1[key]), key)
        self.assertIn("Imported Athlete Ledger rev 1", (b / "data/decisions-log.md").read_text())

    def test_fork_merge_reports_conflicts(self):
        L, path = self.export(self.a, "a.json")
        # the chat copy moves on: a new goal, illness, and a different method
        L["goals"].append({"id": "autumn-10k", "type": "race", "priority": "B", "name": "Autumn 10k", "date": "2027-10-10",
                           "sport": "run", "distance_m": 10000, "dream": {"time_s": None, "text": None},
                           "target": {"time_s": 2880, "text": "48:00"}, "floor": {"time_s": None, "text": None},
                           "odds_label": "on track", "checkpoints": [], "updated_at": "2099-01-01T00:00:00+00:00"})
        L["health"]["illness_now"] = {"value": True, "date": "2027-01-19"}
        L["method"] = {**L["method"], "name": "80-20", "_updated_at": "2099-01-01T00:00:00+00:00"}
        L["parent_rev"], L["rev"] = 0, 1  # forked from rev 0 while the workspace also moved on
        cfg = json.loads((self.a / "coach.json").read_text())
        cfg["ledger"]["rev"] = 2
        (self.a / "coach.json").write_text(json.dumps(cfg))
        path.write_text(json.dumps(L))
        r = run("ledger.py", "import", path, "--as-of", AS_OF, cwd=self.a)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("fork merge", r.stdout)
        self.assertIn("conflict: method", r.stdout)
        self.assertIn("Autumn 10k", (self.a / "data/athlete/goals.md").read_text())
        self.assertIn("- **Illness now:** yes (2027-01-19)", (self.a / "data/athlete/status.md").read_text())
        cfg = json.loads((self.a / "coach.json").read_text())
        self.assertEqual(cfg["method"]["name"], "80-20")
        self.assertEqual(cfg["ledger"]["rev"], 3)

    def test_validate_and_refusals(self):
        L, path = self.export(self.a, "a.json")
        bad = json.loads(path.read_text())
        bad["goals"][0]["odds_label"] = "maybe"
        bad["connectors"]["store"]["location_hint"] = "access_token=abc123"
        bad["readiness"]["recent"].append(dict(bad["readiness"]["recent"][0]))
        p = self.root / "bad.json"
        p.write_text(json.dumps(bad))
        r = run("ledger.py", "validate", p)
        self.assertEqual(r.returncode, 1)
        self.assertIn("$.goals[0].odds_label: 'maybe' is not one of", r.stdout)
        bad["goals"][0]["odds_label"] = "on track"
        p.write_text(json.dumps(bad))
        r = run("ledger.py", "validate", p)
        self.assertIn("looks like a credential", r.stdout)
        self.assertIn("duplicate date", r.stdout)
        other = dict(L, ledger_id="someone-else")
        p.write_text(json.dumps(other))
        r = run("ledger.py", "import", p, "--as-of", AS_OF, cwd=self.a)
        self.assertEqual(r.returncode, 1)
        self.assertIn("belongs to another athlete record", r.stderr)

    def test_compact_enforces_budget(self):
        L, path = self.export(self.a, "a.json")
        for i in range(60):  # old activities and long closed decisions push it over
            L["activities"]["recent"].append({"id": f"act_manual_{i}", "date": "2026-10-01", "sport": "run", "km": 5,
                                              "moving_s": 1800, "avg_hr": None, "classification": None, "score_1to10": None,
                                              "rpe": None, "key_note": None, "updated_at": None})
            L["decisions"]["closed_recent"].append({"id": f"dec_2026090{i % 9 + 1}_{i}", "date": "2026-09-01",
                                                    "decision": "x" * 1500, "data": None, "owner": "coach",
                                                    "would_change_if": None, "revisit_on": None, "status": "closed",
                                                    "updated_at": None})
        path.write_text(json.dumps(L))
        self.assertGreater(ledger.size(L), ledger.CAP_BYTES)
        r = run("ledger.py", "validate", path)
        self.assertEqual(r.returncode, 1)
        r = run("ledger.py", "compact", path, "--as-of", AS_OF)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        C = json.loads(path.read_text())
        self.assertLessEqual(ledger.size(C), ledger.TARGET_BYTES)
        self.assertEqual(len(C["decisions"]["closed_recent"]), 20)
        self.assertIn("closed decisions archived", C["decisions"]["archive_summary"])
        self.assertFalse(any(a["id"].startswith("act_manual") for a in C["activities"]["recent"]))
        self.assertEqual(C["goals"], L["goals"])  # never shortened

    def test_baseline_is_60_day_from_full_log(self):
        L, _ = self.export(self.a, "a.json")
        b = L["readiness"]["baselines"]
        self.assertEqual(len(L["readiness"]["recent"]), 28)  # rows kept: 28 days
        self.assertEqual(b["window_days"], 35)  # baseline: every night the log has, up to 60 days
        self.assertEqual(b["computed_on"], str(AS_OF))
        rl = self.a / "data/readiness-log.md"
        text = rl.read_text().rstrip("\n")
        for i in range(35, 90):  # older nights: the window stops at 60 days
            day = AS_OF - dt.timedelta(days=i)
            text += f"\n| {day} | 70 | 61 | 50 | 4 | none | none | GREEN | |"
        rl.write_text(text + "\n")
        L, _ = self.export(self.a, "b.json")
        self.assertEqual(L["readiness"]["baselines"]["window_days"], 60)

    def test_compaction_keeps_stored_baseline(self):
        L, path = self.export(self.a, "a.json")
        stored = dict(L["readiness"]["baselines"])
        later = AS_OF + dt.timedelta(days=10)  # ten more days: ten rows age out
        r = run("ledger.py", "compact", path, "--as-of", later)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        C = json.loads(path.read_text())
        self.assertLess(len(C["readiness"]["recent"]), 28)
        self.assertEqual(C["readiness"]["baselines"], stored)

    def test_year_over_year_round_trip(self):
        pb = self.a / "data/progress-board.md"
        pb.write_text(pb.read_text().replace("| Change |\n|---|---|---|---|\n", "| Change |\n|---|---|---|---|\n| 5 km time trial | 24:10 | 23:05 | -1:05 |\n", 1))
        L, path = self.export(self.a, "a.json")
        self.assertEqual(L["progress"]["year_over_year"],
                         [{"marker": "5 km time trial", "year_ago": "24:10", "now": "23:05", "change": "-1:05"}])
        b = self.root / "b"
        self.assertEqual(run("coach_init.py", b).returncode, 0)
        self.assertEqual(run("ledger.py", "import", path, "--as-of", AS_OF, cwd=b).returncode, 0)
        self.assertIn("| 5 km time trial | 24:10 | 23:05 | -1:05 |", (b / "data/progress-board.md").read_text())

    def test_readiness_cells_with_context_round_trip(self):
        """readiness.md cells like `58 (7d 61, band 60-66)` export their first number and keep the rest."""
        rl = self.a / "data/readiness-log.md"
        day = str(AS_OF)
        row = f"| {day} | 82 (7.4 h) | 58 (7d 61, band 60-66) | 51 (7d 52) | 4 | 3 (left calf) | 5 | AMBER | HRV below band |"
        text = "\n".join(ln for ln in rl.read_text().splitlines() if not ln.startswith(f"| {day} "))
        rl.write_text(text.rstrip("\n") + "\n" + row + "\n")
        L, path = self.export(self.a, "a.json")
        r0 = next(r for r in L["readiness"]["recent"] if r["date"] == day)
        self.assertEqual((r0["sleep_score"], r0["hrv"], r0["rhr"]), (82, 58, 51))
        self.assertEqual((r0["energy"], r0["soreness"], r0["stress_illness"]), (4, 3, 5))  # check-in items as ints
        self.assertEqual(r0["context"], {"sleep_score": "(7.4 h)", "hrv": "(7d 61, band 60-66)", "rhr": "(7d 52)",
                                         "soreness": "(left calf)"})
        b = self.root / "b"
        self.assertEqual(run("coach_init.py", b).returncode, 0)
        r = run("ledger.py", "import", path, "--as-of", AS_OF, cwd=b)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(row, (b / "data/readiness-log.md").read_text())  # terminal -> ledger -> terminal: same cells
        L2, _ = self.export(b, "b.json")
        self.assertEqual(L2["readiness"]["recent"], L["readiness"]["recent"])

    def test_checkin_items_int_or_string(self):
        L, path = self.export(self.a, "a.json")
        rows = L["readiness"]["recent"]
        rows[0].update(energy=4, soreness="3", stress_illness="2 (work deadline)")
        rows[1].update(energy="5", soreness=None, stress_illness="none")
        path.write_text(json.dumps(L))
        r = run("ledger.py", "validate", path)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        b = self.root / "b"
        self.assertEqual(run("coach_init.py", b).returncode, 0)
        r = run("ledger.py", "import", path, "--as-of", AS_OF, cwd=b)
        self.assertEqual(r.returncode, 0, r.stderr)
        L2, _ = self.export(b, "b.json")
        r0 = next(r for r in L2["readiness"]["recent"] if r["date"] == rows[0]["date"])
        self.assertEqual((r0["energy"], r0["soreness"], r0["stress_illness"]), (4, 3, 2))  # normalized to ints
        self.assertEqual(r0["context"], {"stress_illness": "(work deadline)"})
        r1 = next(r for r in L2["readiness"]["recent"] if r["date"] == rows[1]["date"])
        self.assertEqual((r1["energy"], r1["soreness"], r1["stress_illness"]), (5, None, "none"))
        rows[0]["energy"] = 7  # out of the 1-5 scale
        path.write_text(json.dumps(L))
        r = run("ledger.py", "validate", path)
        self.assertEqual(r.returncode, 1)
        self.assertIn("$.readiness.recent[0].energy", r.stdout)

    def test_legacy_exit_result_normalized_on_import(self):
        from coachlib.ledger_map import normalize_exit_result as norm
        self.assertEqual(norm("hit: both met"), ("hit: both met", None))
        self.assertEqual(norm("Met"), ("hit", None))
        self.assertEqual(norm("not met: long run short"), ("missed: long run short", None))
        self.assertEqual(norm("partly met, 2 of 3"), ("partial: 2 of 3", None))
        self.assertEqual(norm("injured - calf"), ("cut: calf", None))
        self.assertEqual(norm("metabolic test pending")[0], "partial: metabolic test pending")
        self.assertIsNotNone(norm("so-so")[1])
        L, path = self.export(self.a, "a.json")
        L["season"]["blocks"][0]["exit_result"] = "met"
        L["season"]["blocks"][-1]["exit_result"] = "so-so"
        path.write_text(json.dumps(L))
        b = self.root / "b"
        self.assertEqual(run("coach_init.py", b).returncode, 0)
        r = run("ledger.py", "import", path, "--as-of", AS_OF, cwd=b)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("'so-so' is not hit/partial/missed/cut", r.stderr)
        season = json.loads((b / "data/plans/season.json").read_text())
        self.assertEqual(season["blocks"][0]["exit_result"], "hit")
        self.assertEqual(season["blocks"][-1]["exit_result"], "partial: so-so")
        self.assertEqual(run("season_page.py", "season", b / "data/plans/season.json", "--check", "--today", AS_OF).returncode, 0)

    def test_export_no_sync_and_help(self):
        r = run("ledger.py", "export", "--help")
        self.assertEqual(r.returncode, 0)
        self.assertIn("--no-sync", r.stdout)
        self.assertIn("season.json", r.stdout)
        sj = self.a / "data/plans/season.json"
        season = json.loads(sj.read_text())
        season["races"][0]["target"] = "stale copy"
        sj.write_text(json.dumps(season))
        out = self.root / "n.json"
        r = run("ledger.py", "export", "--as-of", AS_OF, "--out", out, "--no-sync", cwd=self.a)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("synced:", r.stderr)
        self.assertEqual(json.loads(sj.read_text())["races"][0]["target"], "stale copy")
        r = run("ledger.py", "export", "--as-of", AS_OF, "--out", out, cwd=self.a)
        self.assertIn("synced: race tiers", r.stderr)
        self.assertEqual(json.loads(sj.read_text())["races"][0]["target"], "1:50:00")


class ExportLog(unittest.TestCase):
    """ledger.py export-log: the workspace's full history as the Sheet log's two CSVs (chat-stores.md, Sheet log)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.a = make_workspace(self.root / "a")
        blk = self.a / "data/plans/block-current.md"
        blk.write_text(blk.read_text().replace(
            "| Lineage | Date | Summary | Score | Decision |\n|---|---|---|---|---|\n",
            "| Lineage | Date | Summary | Score | Decision |\n|---|---|---|---|---|\n"
            "| thr | 2027-01-12 | 3x8 @ 4:58, last-rep HR 168 | 8 | push |\n", 1))

    def tearDown(self):
        self.tmp.cleanup()

    def export_log(self):
        out = self.root / "log"
        r = run("ledger.py", "export-log", "--out", out, "--as-of", AS_OF, cwd=self.a)
        self.assertEqual(r.returncode, 0, r.stderr)
        read = lambda name: list(csv.reader((out / name).read_text(encoding="utf-8").splitlines()))
        return r, read("activities.csv"), read("readiness.csv")

    def test_headers_match_the_doc(self):
        doc = (SKILL / "references/storage/chat-stores.md").read_text().splitlines()
        self.assertIn(",".join(ledger.ACTIVITY_LOG_HEADERS), doc)
        self.assertIn(",".join(ledger.READINESS_LOG_HEADERS), doc)

    def test_full_history_with_exact_headers(self):
        r, acts, rdy = self.export_log()
        self.assertEqual(acts[0], ledger.ACTIVITY_LOG_HEADERS)
        self.assertEqual(rdy[0], ledger.READINESS_LOG_HEADERS)
        logs = list((self.a / "data/training-log").rglob("*.md"))
        n_workouts = sum(p.read_text().count("## Workout:") for p in logs if p.name[0].isdigit())
        self.assertEqual(len(acts) - 1, n_workouts)  # every logged activity, not only the Ledger's 28 days
        self.assertGreater(n_workouts, 40)
        self.assertEqual(len(rdy) - 1, 35)  # every readiness row
        self.assertIn("activities.csv (", r.stdout)
        rows = [dict(zip(acts[0], x)) for x in acts[1:]]
        self.assertEqual([x["date"] for x in rows], sorted(x["date"] for x in rows))
        self.assertEqual({x["source"] for x in rows}, {"strava"})
        self.assertTrue(all(x["activity_id"].startswith("strava_") for x in rows))
        self.assertEqual({x["sport"] for x in rows}, {"run", "strength"})
        tue = next(x for x in rows if x["date"] == "2027-01-12")
        self.assertEqual((tue["km"], tue["moving_time"], tue["avg_hr"], tue["quality_score"], tue["lineage_id"]),
                         ("8", "0:49:20", "145", "8", "thr"))  # lineage from the block's history row of that day
        self.assertEqual(sum(1 for x in rows if x["lineage_id"]), 1)
        days = [dict(zip(rdy[0], x)) for x in rdy[1:]]
        self.assertEqual(days[-1]["date"], AS_OF.isoformat())
        self.assertIn(days[-1]["call"], ("G", "A"))

    def test_lineage_bullet_and_no_side_effects(self):
        log = self.a / "data/training-log/2027/01/2027-01-19.md"
        log.write_text(log.read_text().replace("- **Avg HR:** 145 bpm\n", "- **Avg HR:** 145 bpm\n- **Lineage:** thr\n", 1))
        before = {p: p.read_bytes() for p in self.a.rglob("*") if p.is_file()}
        _r, acts, _rdy = self.export_log()
        rows = {x[0]: dict(zip(acts[0], x)) for x in acts[1:]}
        self.assertEqual(rows["2027-01-19"]["lineage_id"], "thr")
        self.assertEqual({p: p.read_bytes() for p in self.a.rglob("*") if p.is_file()}, before)

    def test_needs_out(self):
        r = run("ledger.py", "export-log", cwd=self.a)
        self.assertEqual(r.returncode, 2)
        self.assertIn("--out", r.stderr)


class LineageHistory(unittest.TestCase):
    def test_compaction_keeps_last_six(self):
        L = {"block_current": {"anchor_lineages": [{"id": "thr", "name": "Threshold", "history": [
            {"date": f"2027-01-{d:02d}", "summary": f"rep set {d}", "score": 7, "decision": "push"} for d in range(9, 0, -1)]}]},
             "activities": {"recent": [], "weekly_rollups": [], "monthly_rollups": []}, "load": {"weekly": []},
             "readiness": {"recent": []}, "decisions": {"open": [], "closed_recent": []},
             "zones": {"reanchor_history": []}, "progress": {"wins": []}, "conflicts": [], "season": {"blocks": []}}
        done = ledger.compact(L, AS_OF)
        hist = L["block_current"]["anchor_lineages"][0]["history"]
        self.assertEqual([h["date"][-2:] for h in hist], ["04", "05", "06", "07", "08", "09"])
        self.assertTrue(any("last 6 instances" in d for d in done), done)


if __name__ == "__main__":
    unittest.main()
