import datetime as dt
import json
import math
import tempfile
import unittest
from pathlib import Path

from helpers import SCRIPTS, log_entry, make_workspace, run, write_log  # noqa: F401  (SCRIPTS sets sys.path)

import trends  # noqa: E402

AS_OF = dt.date(2027, 3, 31)


def write_acts(path, acts):
    path.write_text("\n".join(json.dumps(a) for a in acts) + "\n")
    return path


def steady_runs(days=84, end=AS_OF, km=10, hr=140):
    """A run every other day for `days` days, 6:00/km, same HR."""
    out = []
    for i in range(days):
        d = end - dt.timedelta(days=days - 1 - i)
        if i % 2 == 0:
            out.append({"date": d.isoformat(), "sport": "run", "duration_s": km * 360, "distance_m": km * 1000,
                        "avg_hr": hr, "source": "test", "id": str(i)})
    return out


def readiness_md(path, end, days, hrv, rhr, wellbeing=4, call="GREEN"):
    """hrv/rhr/wellbeing/call: constants or functions of the day index (0 = oldest)."""
    f = (lambda v: v if callable(v) else (lambda i: v))
    hrv, rhr, wellbeing, call = f(hrv), f(rhr), f(wellbeing), f(call)
    lines = ["| Date | Sleep | HRV | RHR | Energy | Soreness | Stress/illness | Call | Note |",
             "|---|---|---|---|---|---|---|---|---|"]
    for i in range(days):
        d = end - dt.timedelta(days=days - 1 - i)
        w = wellbeing(i)
        lines.append(f"| {d} | 80 | {hrv(i)} | {rhr(i)} | {w} | {w} | {w} | {call(i)} | |")
    path.write_text("\n".join(lines) + "\n")
    return path


class FormulaTest(unittest.TestCase):
    def test_trimp_matches_banister(self):
        # 60 min at HRR fraction 0.75: 60 * 0.75 * 0.64 * e^(1.92 * 0.75)
        self.assertAlmostEqual(trends.trimp([(3600, 155)], 50, 190, "m"), 60 * 0.75 * 0.64 * math.exp(1.44), places=6)
        self.assertAlmostEqual(trends.trimp([(3600, 155)], 50, 190, "f"), 60 * 0.75 * 0.86 * math.exp(1.67 * 0.75), places=6)

    def test_pmc_first_day_and_steady_state(self):
        ctx = type("C", (), {})()
        ctx.acts = [{"date": dt.date(2027, 1, 1), "load": 42.0}]
        ctx.as_of = dt.date(2027, 1, 1)
        s = trends.pmc(ctx)
        self.assertAlmostEqual(s[ctx.as_of][1], 1.0)  # 42 / 42
        self.assertAlmostEqual(s[ctx.as_of][2], 6.0)  # 42 / 7
        # constant daily load: CTL and ATL converge on it
        ctx.acts = [{"date": dt.date(2026, 1, 1) + dt.timedelta(days=i), "load": 50.0} for i in range(400)]
        ctx.as_of = ctx.acts[-1]["date"]
        _, ctl, atl = trends.pmc(ctx)[ctx.as_of]
        self.assertAlmostEqual(ctl, 50.0, delta=0.5)
        self.assertAlmostEqual(atl, 50.0, delta=0.01)

    def test_form_bands(self):
        self.assertEqual(trends.form_band(25), "transition")
        self.assertEqual(trends.form_band(10), "fresh")
        self.assertEqual(trends.form_band(0), "grey zone")
        self.assertEqual(trends.form_band(-20), "optimal training")
        self.assertEqual(trends.form_band(-35), "high risk")

    def test_parse_splits(self):
        km = "| km | Pace | HR |\n|---|---|---|\n| 1 | 5:40 | 140 |\n| 2 | 5:30/km | 150 |\n"
        self.assertEqual(trends.parse_splits(km), [(340, 140), (330, 150)])
        laps = "| Lap | Distance | Time | Pace | Avg HR |\n|---|---|---|---|---|\n| 1 | 1000 m | 4:10 | 4:10 | 172 |\n"
        self.assertEqual(trends.parse_splits(laps), [(250, 172)])
        self.assertEqual(trends.parse_splits("| km | Pace |\n|---|---|\n| 1 | 5:00 |\n"), [])

    def test_read_zones_and_gap(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "zones.md"
            p.write_text("| Zone | Plain words | HR (bpm) |\n|---|---|---|\n| Z1 Recovery | x | 100-130 |\n"
                         "| Z2 Easy | x | 131-150 |\n| Z4b Threshold | x | 165-172 |\n")
            z = trends.read_zones(p)
            self.assertEqual([n for n, _, _ in z], ["Z1", "Z2", "Z4b"])
            self.assertEqual(trends.zone_of(95, z), "Z1")
            self.assertEqual(trends.zone_of(150, z), "Z2")
            self.assertEqual(trends.zone_of(158, z), "gap")
            self.assertEqual(trends.zone_of(190, z), "Z4b")


class CliTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def cli(self, *args):
        return run("trends.py", *args, cwd=self.tmp)

    def test_help_lists_subcommands(self):
        r = self.cli("--help")
        self.assertEqual(r.returncode, 0)
        for sub in ("weekly", "distribution", "load", "overreach", "baseline"):
            self.assertIn(sub, r.stdout)

    def test_no_source_is_usage_error(self):
        r = self.cli("weekly")
        self.assertEqual(r.returncode, 2)
        self.assertIn("--activities", r.stderr)

    def test_weekly_from_activities_file(self):
        f = write_acts(self.tmp / "a.jsonl", steady_runs())
        r = self.cli("weekly", "--activities", f, "--max-hr", 190, "--rest-hr", 50, "--lt1-hr", 150)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("| Week | Sessions | Days | Hours | run |", r.stdout)
        self.assertIn("Verdict: last 4 full weeks", r.stdout)
        self.assertIn("8 of 8 full weeks with a session", r.stdout)
        self.assertIn("moderate-or-harder 0% of time", r.stdout)

    def test_bad_activities_file(self):
        f = self.tmp / "bad.jsonl"
        f.write_text('{"date": "2027-01-01", "sport": "run"}\n')
        r = self.cli("weekly", "--activities", f)
        self.assertEqual(r.returncode, 1)
        self.assertIn("duration_s", r.stderr)

    def test_load_trimp_and_spike(self):
        acts = steady_runs()
        acts.append({"date": AS_OF.isoformat(), "sport": "run", "duration_s": 5400, "distance_m": 15000, "avg_hr": 145})
        acts.append({"date": AS_OF.isoformat(), "sport": "strength", "duration_s": 2400})
        f = write_acts(self.tmp / "a.jsonl", acts)
        r = self.cli("load", "--activities", f, "--max-hr", 190, "--rest-hr", 50)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = r.stdout
        self.assertIn("Banister TRIMP (sex unknown: male coefficients)", out)
        self.assertIn("| Week ending | Load | CTL | ATL | Form | Form % | Ramp (CTL/wk) |", out)
        self.assertIn("unloaded: strength 1 session(s)", out)
        self.assertIn("Spike guard: 2027-03-31 run 15.0 km > 110% of the 30-day longest (10.0 km)", out)
        self.assertIn("run spike(s)", out.splitlines()[-1])
        self.assertTrue(out.splitlines()[-1].startswith("Verdict: CTL "))

    def test_load_metric_needs_input(self):
        f = write_acts(self.tmp / "a.jsonl", steady_runs(days=10))
        r = self.cli("load", "--activities", f, "--metric", "hrtss")
        self.assertEqual(r.returncode, 2)
        self.assertIn("--lthr", r.stderr)
        r = self.cli("load", "--activities", f)  # auto with no HR anchors and no RPE
        self.assertEqual(r.returncode, 0)
        self.assertIn("Verdict: no data", r.stdout)
        r = self.cli("load", "--activities", f, "--lthr", 170)
        self.assertIn("HR-based TSS estimate", r.stdout)

    def test_hrtss_value(self):
        f = write_acts(self.tmp / "a.jsonl", [{"date": "2027-01-01", "sport": "bike", "duration_s": 3600, "avg_hr": 170}])
        r = self.cli("load", "--activities", f, "--lthr", 170, "--weeks", 1)
        self.assertIn("| 2027-01-01 | 100 |", r.stdout)  # 1 h at LTHR = 100
        self.assertNotIn("CTL", r.stdout.split("Verdict:")[0].splitlines()[2])  # one day: no CTL / ATL / form columns
        self.assertIn("Verdict: not enough history (1 day) for load/trend", r.stdout)
        acts = [{"date": (dt.date(2027, 1, 1) - dt.timedelta(days=i)).isoformat(), "sport": "bike", "duration_s": 3600,
                 "avg_hr": 170 if i == 0 else 100} for i in range(0, 40, 4)]
        f = write_acts(self.tmp / "b.jsonl", acts)
        r = self.cli("load", "--activities", f, "--lthr", 170, "--weeks", 1)
        self.assertIn("| Week ending | Load | CTL | ATL | Form | Form % | Ramp (CTL/wk) |", r.stdout)
        self.assertTrue(r.stdout.splitlines()[-1].startswith("Verdict: CTL "))

    def test_thin_history_has_no_trend_numbers(self):
        f = write_acts(self.tmp / "a.jsonl", steady_runs(days=10))
        r = self.cli("load", "--activities", f, "--max-hr", 190, "--rest-hr", 50)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Verdict: not enough history (9 days) for load/trend", r.stdout)
        self.assertNotRegex(r.stdout, r"form [+-]\d|CTL \d")
        r = self.cli("weekly", "--activities", f)
        self.assertIn("Verdict: not enough history (9 days) for load/trend", r.stdout)
        self.assertNotIn("h/wk", r.stdout.splitlines()[-1])

    def test_distribution_periods(self):
        f = write_acts(self.tmp / "a.jsonl", steady_runs(hr=140) + [
            {"date": "2027-03-30", "sport": "run", "duration_s": 3600, "distance_m": 12000, "avg_hr": 168}])
        r = self.cli("distribution", "--activities", f, "--lt1-hr", 150, "--period", "early:2027-01-07:2027-02-28",
                     "--period", "late:2027-03-01:2027-03-31", "--target", 10)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("| early |", r.stdout)
        self.assertIn("| <= LT1 % | > LT1 % |", r.stdout)
        self.assertIn("Verdict: late: moderate-or-harder", r.stdout)
        self.assertIn("(previous early: 0%)", r.stdout)
        r = self.cli("distribution", "--activities", f, "--period", "x:2027-13-01:2027-01-01", "--lt1-hr", 150)
        self.assertEqual(r.returncode, 2)

    def test_baseline_json_and_short_window(self):
        rd = readiness_md(self.tmp / "r.md", AS_OF, 30, 60, 50)
        f = write_acts(self.tmp / "a.jsonl", steady_runs(days=4))
        r = self.cli("baseline", "--activities", f, "--readiness", rd, "--as-of", AS_OF)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("| HRV | 30 | 30 (short) | 60.0 |", r.stdout)
        self.assertIn("AMBER at most", r.stdout)
        r = self.cli("baseline", "--activities", f, "--readiness", rd, "--as-of", AS_OF, "--json")
        b = json.loads(r.stdout)
        self.assertEqual(set(b), {"hrv_mean", "hrv_sd", "rhr_mean", "window_days", "computed_on"})
        self.assertEqual((b["hrv_mean"], b["window_days"]), (60.0, 30))
        rd = readiness_md(self.tmp / "r2.md", AS_OF, 10, 60, 50)
        r = self.cli("baseline", "--activities", f, "--readiness", rd, "--as-of", AS_OF)
        self.assertIn("no data (under 14 nights)", r.stdout)

    def test_baseline_caps_at_60_days(self):
        rd = readiness_md(self.tmp / "r.md", AS_OF, 90, lambda i: 40 if i < 30 else 60, 50)
        f = write_acts(self.tmp / "a.jsonl", steady_runs(days=4))
        b = json.loads(self.cli("baseline", "--activities", f, "--readiness", rd, "--as-of", AS_OF, "--json").stdout)
        self.assertEqual((b["hrv_mean"], b["window_days"]), (60.0, 60))

    def test_overreach_ok_watch_flag(self):
        f = write_acts(self.tmp / "a.jsonl", steady_runs())
        common = ("--activities", f, "--as-of", AS_OF, "--max-hr", 190, "--rest-hr", 50)
        varied = lambda i: 60 + i % 5  # noqa: E731  (some spread so SD > 0)
        ok = readiness_md(self.tmp / "ok.md", AS_OF, 74, varied, 50)
        r = self.cli("overreach", *common, "--readiness", ok)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Verdict: OK", r.stdout)
        # HRV suppressed for the last 14 days only -> one signal
        watch = readiness_md(self.tmp / "w.md", AS_OF, 74, lambda i: varied(i) if i < 60 else 50, 50)
        r = self.cli("overreach", *common, "--readiness", watch)
        self.assertIn("| HRV | YES |", r.stdout)
        self.assertIn("Verdict: WATCH (HRV)", r.stdout)
        # plus RHR up 6 and mood down -> flag
        flag = readiness_md(self.tmp / "f.md", AS_OF, 74, lambda i: varied(i) if i < 60 else 50,
                            lambda i: 50 + i % 2 if i < 60 else 57, lambda i: 4 + i % 2 if i < 60 else 2,
                            lambda i: "GREEN" if i < 60 else "AMBER")
        r = self.cli("overreach", *common, "--readiness", flag)
        self.assertIn("| RHR | YES |", r.stdout)
        self.assertIn("| mood | YES |", r.stdout)
        self.assertIn("Verdict: OVERREACH FLAG (HRV, RHR, mood)", r.stdout)

    def test_overreach_stall(self):
        acts = steady_runs(hr=140)
        for a in acts:  # same pace, HR 10 bpm higher over the last 21 days
            if a["date"] > (AS_OF - dt.timedelta(days=21)).isoformat():
                a["avg_hr"] = 150
        f = write_acts(self.tmp / "a.jsonl", acts)
        r = self.cli("overreach", "--activities", f, "--max-hr", 190, "--rest-hr", 50, "--lt1-hr", 155)
        self.assertIn("| stall | YES |", r.stdout)
        self.assertIn("| HRV | no data |", r.stdout)
        self.assertIn("Verdict: WATCH (stall)", r.stdout)


class WorkspaceTest(unittest.TestCase):
    def test_workspace_splits_and_brief(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = make_workspace(Path(tmp) / "ws")
            splits = "\n| km | Pace | HR |\n|---|---|---|\n| 1 | 6:00 | 140 |\n| 2 | 5:00 | 158 |\n| 3 | 4:50 | 168 |\n"
            write_log(ws, "2027-01-19", log_entry("Tempo Run", 3, 950, 155, "strava_9999", extra=splits))
            r = run("trends.py", "distribution", "--by", "week", "--last", 2, "--as-of", "2027-01-20", cwd=ws)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("| Z1 % | Z2 % | Z4b % | gap % |", r.stdout)
            self.assertIn("splits", r.stdout)
            self.assertIn("skips a band", r.stdout)
            r = run("trends.py", "weekly", "--as-of", "2027-01-20", cwd=ws)
            self.assertIn("2027-W03 (so far) | 1 of 6 |", r.stdout)  # the tempo run replaced that day's log; planned from the week JSON
            self.assertIn("strength", r.stdout)
            r = run("trends.py", "distribution", "--by", "block", "--as-of", "2027-01-20", cwd=ws)
            self.assertIn("| b1 Base |", r.stdout)
            self.assertIn("| b2 Build |", r.stdout)
            r = run("session_brief.py", "--today", "2027-01-20", cwd=ws)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("Trend: last 4 full weeks", r.stdout)
            self.assertIn("form ", r.stdout)
            self.assertIn("Overreach: OK", r.stdout)

    def test_blocks_come_from_season_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = make_workspace(Path(tmp) / "ws")
            sm = ws / "data/plans/season.md"
            sm.write_text(sm.read_text().replace("| b2 | Build |", "| b2 | Build (md copy) |"))
            r = run("trends.py", "distribution", "--by", "block", "--as-of", "2027-03-01", cwd=ws)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("| b2 Build |", r.stdout)  # season.json is the home; season.md is the human view
            self.assertNotIn("md copy", r.stdout)
            self.assertNotIn("b3", r.stdout)  # planned: not started, whatever its dates say
            self.assertEqual(r.stderr, "")
            (ws / "data/plans/season.json").unlink()
            r = run("trends.py", "distribution", "--by", "block", "--as-of", "2027-01-20", cwd=ws)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("| b2 Build (md copy) |", r.stdout)
            self.assertIn("warning: no season.json", r.stderr)

    def test_brief_on_thin_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            from coachlib import workspace as wsl
            from coach_init import init
            ws = Path(tmp) / "ws"
            init(ws, name="Ari", timezone="UTC")
            for i in range(0, 12, 2):
                day = (dt.date(2027, 1, 20) - dt.timedelta(days=i)).isoformat()
                write_log(ws, day, log_entry("Easy Run", 6, 2200, 140, f"strava_{i}"))
            lines = trends.brief_lines(wsl.Workspace(ws), dt.date(2027, 1, 20))
            self.assertEqual(lines[0], "Trend: not enough history (11 days) for load/trend")

    def test_brief_lines_never_raise(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = make_workspace(Path(tmp) / "ws")
            (ws / "data" / "readiness-log.md").write_text("garbage | not a table\n")
            from coachlib import workspace as wsl
            lines = trends.brief_lines(wsl.Workspace(ws), dt.date(2027, 1, 20))
            self.assertTrue(lines[0].startswith("Trend:"))


if __name__ == "__main__":
    unittest.main()
