"""Training fingerprint (history_baseline.py) and the what-works loop (trends.py compliance / response, card section)."""
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from helpers import SKILL, make_workspace, run, write_log, log_entry  # noqa: F401  (sets sys.path)

import history_baseline as hb  # noqa: E402
from coachlib import workspace as wsl  # noqa: E402

END = dt.date(2026, 12, 6)  # a Sunday
MAX_HR, REST_HR = 188, 50   # template LT1 = 145 bpm, LT2 = 169 bpm


def days(n=364, end=END):
    for i in range(n):
        yield end - dt.timedelta(days=n - 1 - i)


def act(d, sport, minutes, km=None, hr=None, name="", laps=None, race=False):
    a = {"date": d.isoformat(), "sport": sport, "duration_s": minutes * 60, "name": name}
    if km:
        a["distance_m"] = km * 1000
    if hr:
        a["avg_hr"] = hr
    if laps:
        a["laps"] = laps
    if race:
        a["race"] = True
    return a


def rep_laps(n, rep_s, rep_m, rep_hr, rec_s=120, rec_m=300):
    laps = [{"duration_s": 900, "distance_m": 2500, "avg_hr": 135}]
    for _ in range(n):
        laps += [{"duration_s": rep_s, "distance_m": rep_m, "avg_hr": rep_hr},
                 {"duration_s": rec_s, "distance_m": rec_m, "avg_hr": 140}]
    return laps + [{"duration_s": 600, "distance_m": 1600, "avg_hr": 138}]


def polarized():
    out = []
    for d in days():
        wd = d.weekday()
        if wd in (1, 3):  # intervals, typed from laps (no keyword in the name)
            out.append(act(d, "run", 60, 11, 150, "Morning Run", rep_laps(6, 180, 850, 176)))
        elif wd == 6:
            out.append(act(d, "run", 110, 19, 135, "Sunday Run"))
        elif wd in (2, 4, 5):
            out.append(act(d, "run", 45, 7.5, 132, "Morning Run"))
    return out


def threshold_heavy():
    out = []
    for d in days():
        wd = d.weekday()
        if wd in (1, 5):
            out.append(act(d, "run", 50, 10, 160, "Tempo"))
        elif wd == 3:
            out.append(act(d, "run", 50, 10, 162, "Threshold run"))
        elif wd == 6:
            out.append(act(d, "run", 90, 16, 150, "Long run"))
        elif wd == 2:
            out.append(act(d, "run", 45, 8, 150, "Run"))
    return out


def beginner():
    out = []
    for i, d in enumerate(days()):
        week = i // 7
        if week % 3 == 0 and d.weekday() in (2, 5):
            out.append(act(d, "run", 25, 3.5, None, "Run"))
    return out


def triathlete():
    out = []
    for d in days():
        wd = d.weekday()
        if wd == 0:
            out.append(act(d, "swim", 45, 2.5, None, "Swim CSS 10x100"))
        elif wd == 1:
            out.append(act(d, "bike", 60, 30, 150, "Bike intervals 5x4min"))
        elif wd == 2:
            out.append(act(d, "run", 45, 8, 135, "Easy run"))
        elif wd == 3:
            out.append(act(d, "swim", 50, 2.8, None, "Aerobic swim"))
        elif wd == 4:
            out.append(act(d, "run", 40, 7, 135, "Run"))
        elif wd == 5:
            out.append(act(d, "bike", 180, 85, 130, "Long ride"))
        else:
            out.append(act(d, "run", 90, 15, 138, "Long run"))
    return out


def fp_of(rows, **kw):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "h.jsonl"
        p.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
        acts, errors = hb.load(p)
    assert not errors, errors
    return hb.fingerprint(acts, END, **kw)


class FingerprintTest(unittest.TestCase):
    def test_polarized_runner(self):
        fp = fp_of(polarized(), max_hr=MAX_HR, rest_hr=REST_HR)
        self.assertEqual(fp["method"]["closest"], "80-20")
        self.assertEqual(fp["method"]["confidence"], "solid")
        self.assertEqual(fp["long_session"]["run"]["day"], "Sun")
        self.assertEqual(fp["types_per_week"]["vo2"], 2.0)  # typed from the lap structure
        self.assertEqual(fp["typed_by"].get("laps"), 24)
        self.assertGreaterEqual(fp["intensity"]["below"], 0.75)
        self.assertGreater(fp["intensity"]["above"], fp["intensity"]["around"])
        self.assertEqual(fp["usual_days"], ["Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])

    def test_threshold_heavy_runner(self):
        fp = fp_of(threshold_heavy(), max_hr=MAX_HR, rest_hr=REST_HR)
        self.assertEqual(fp["method"]["closest"], "default-pyramidal")
        self.assertIn("threshold-heavy", fp["method"]["label"])
        self.assertEqual(fp["types_per_week"]["threshold"], 3.0)
        self.assertGreaterEqual(fp["intensity"]["around"], 0.25)

    def test_beginner_irregular(self):
        fp = fp_of(beginner(), max_hr=MAX_HR, rest_hr=REST_HR)
        self.assertEqual(fp["method"]["closest"], "default-pyramidal")
        self.assertIn("first-timer", fp["method"]["label"])
        self.assertNotEqual(fp["method"]["confidence"], "solid")
        self.assertEqual(fp["intensity"]["basis"], "type")  # no HR at all: by session type
        self.assertLess(fp["consistency"]["weeks_with_session"], fp["consistency"]["weeks_counted"])

    def test_triathlete(self):
        fp = fp_of(triathlete(), max_hr=MAX_HR, rest_hr=REST_HR)
        self.assertEqual(fp["main_sports"], ["run", "bike", "swim"])
        self.assertIn("multi-sport", fp["method"]["label"])
        self.assertEqual(fp["long_session"]["bike"]["day"], "Sat")
        self.assertEqual(fp["long_session"]["run"]["day"], "Sun")
        self.assertEqual(fp["per_sport_per_week"], {"bike": 2.0, "run": 3.0, "swim": 2.0})
        self.assertEqual(fp["types_per_week"]["threshold"], 1.0)  # CSS swim
        self.assertEqual(fp["types_per_week"]["vo2"], 1.0)        # 5x4min bike

    def test_rules_live_in_one_table(self):
        cats = {c for c, _s, _p in hb.FINGERPRINT_RULES["sessions"]} - {"intervals"}
        self.assertLessEqual(cats, set(hb.CATEGORIES))
        self.assertEqual(hb.FINGERPRINT_RULES["sessions"][-1][1], "default")
        self.assertTrue(hb.FINGERPRINT_RULES["methods"][-1][2]({}))  # the last method rule always matches

    def test_interval_laps(self):
        self.assertIsNotNone(hb.interval_work_laps(rep_laps(4, 180, 850, 176)))
        steady = [{"duration_s": 300, "distance_m": 1000, "avg_hr": 140} for _ in range(8)]
        self.assertIsNone(hb.interval_work_laps(steady))

    def test_cli_and_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "h.jsonl"
            p.write_text("\n".join(json.dumps(r) for r in polarized()) + "\n")
            r = run("history_baseline.py", p, "--max-hr", MAX_HR, "--rest-hr", REST_HR, "--fingerprint")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("Here's how you train now", r.stdout)
            self.assertIn("80/20-like", r.stdout)
            r = run("history_baseline.py", p, "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("fingerprint", json.loads(r.stdout))
            bad = Path(tmp) / "bad.jsonl"
            bad.write_text(json.dumps({"date": "2026-12-01", "sport": "run", "duration_s": 60, "laps": "x"}) + "\n")
            self.assertEqual(run("history_baseline.py", bad).returncode, 1)


def week_json(start, sessions_by_offset):
    days_ = []
    for i in range(7):
        d = start + dt.timedelta(days=i)
        days_.append({"date": d.isoformat(), "sessions": sessions_by_offset.get(i, [])})
    y, w, _ = start.isocalendar()
    return f"{y}-W{w:02d}", {"schema_version": "1.0", "week": f"{y}-W{w:02d}", "start_date": start.isoformat(),
                             "objective": "Test week", "units": "metric", "status": "confirmed", "days": days_}


def sess(sid, sport, title, intensity, key=False, minutes=50):
    return {"id": sid, "sport": sport, "title": title, "purpose": "x", "intensity": intensity, "key": key,
            "duration_min": minutes}


class WhatWorksTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.as_of = dt.date(2027, 3, 28)  # a Sunday

    def tearDown(self):
        self.tmp.cleanup()

    def bare_ws(self):
        from coach_init import init
        init(self.root, name="Sam", units="metric", timezone="Europe/Lisbon", connector="strava",
             method="default-pyramidal", modules=("road",), today=dt.date(2027, 1, 1), last_step=9, complete=True)

    def test_skipped_wednesday_intervals(self):
        self.bare_ws()
        weeks = self.root / "data/plans/weeks"
        for k in range(6):
            start = self.as_of - dt.timedelta(days=6 + 7 * (5 - k))
            wid, data = week_json(start, {
                1: [sess("tue-run-easy", "run", "Easy run", "easy")],
                2: [sess("wed-run-vo2-intervals", "run", "VO2 intervals", "vo2", key=True)],
                5: [sess("sat-run-cruise-intervals", "run", "Cruise intervals", "threshold", key=True)],
                6: [sess("sun-run-long-easy", "run", "Long run", "easy", minutes=100)]})
            (weeks / f"{wid}.json").write_text(json.dumps(data))
            for off, head, mins in ((1, "Easy Run", 45), (5, "Cruise intervals Run", 55), (6, "Long Run", 100)):
                d = start + dt.timedelta(days=off)
                write_log(self.root, d.isoformat(), log_entry(head, 10, mins * 60, 140, f"strava_{k}{off}"))
            if k == 0:  # one Wednesday done as written, the rest swapped for easy runs or skipped
                d = start + dt.timedelta(days=2)
                write_log(self.root, d.isoformat(), log_entry("VO2 intervals Run", 9, 3000, 160, f"strava_{k}2"))
            elif k % 2:
                d = start + dt.timedelta(days=2)
                write_log(self.root, d.isoformat(), log_entry("Easy Run", 7, 2400, 135, f"strava_{k}2"))
        r = run("trends.py", "compliance", "--workspace", self.root, "--as-of", self.as_of, "--weeks", 6)
        self.assertEqual(r.returncode, 0, r.stderr)
        verdict = r.stdout.strip().splitlines()[-1]
        self.assertTrue(verdict.startswith("Verdict: Wed: 1 of 6 done on the day"), verdict)
        self.assertIn("key sessions on Tue, Sat, Sun", verdict)
        self.assertIn("| Wed | 6 | 1 of 6 |", r.stdout)
        self.assertIn("downgraded, done as easy", r.stdout)  # never silent: the easy-run swap is counted

    def test_compliance_thin_and_no_workspace(self):
        self.bare_ws()
        r = run("trends.py", "compliance", "--workspace", self.root, "--as-of", self.as_of)
        self.assertIn("Verdict: not enough history (0 planned sessions", r.stdout)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "a.jsonl"
            p.write_text(json.dumps({"date": "2027-01-01", "sport": "run", "duration_s": 1800}) + "\n")
            r = run("trends.py", "compliance", "--activities", p)
            self.assertEqual(r.returncode, 2)
            self.assertIn("needs a workspace", r.stderr)

    def test_response(self):
        make_workspace(self.root)
        blk = self.root / "data/plans/block-current.md"
        blk.write_text(blk.read_text().replace(
            "| Lineage | Date | Summary | Score | Decision |\n|---|---|---|---|---|\n",
            "| Lineage | Date | Summary | Score | Decision |\n|---|---|---|---|---|\n"
            "| run-cruise-intervals | 2027-01-05 | 3 x 8 min | 7 | push |\n| run-cruise-intervals | 2027-01-19 | 3 x 10 min | 8 | hold |\n"))
        r = run("trends.py", "response", "--workspace", self.root, "--as-of", "2027-01-24")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("| b1 Base | base |", r.stdout)
        self.assertIn("b2 Build (so far)", r.stdout)
        self.assertIn("run-cruise-intervals | lineage | 2 done | 3 x 8 min -> 3 x 10 min", r.stdout)
        self.assertIn("Verdict: fitness rose most in", r.stdout)

    def test_response_thin(self):
        self.bare_ws()
        r = run("trends.py", "response", "--workspace", self.root, "--as-of", self.as_of)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("not enough history: no block started yet", r.stdout)


class CardSectionTest(unittest.TestCase):
    def test_template_has_section_and_card_sync_adds_it(self):
        tpl = (SKILL / "templates/workspace/coach-card.md").read_text()
        self.assertIsNotNone(wsl.card_section(tpl, "What works for me"))
        old = "# Coach card: Sam\n\n## Bio\n\n- Who they are: Sam\n\n## Setup\n\n- **Units:** metric\n"
        new, added = wsl.add_missing_card_sections(old, tpl)
        self.assertIn("What works for me", added)
        self.assertTrue(new.startswith(old.rstrip("\n")))
        again, added2 = wsl.add_missing_card_sections(new, tpl)
        self.assertEqual((again, added2), (new, []))  # idempotent


if __name__ == "__main__":
    unittest.main()
