import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from helpers import run

import gap
import history_baseline as hb
from coachlib import fit


def synthetic_run_fit():
    """2 km at 5:00/km: the first km flat, the second climbing at 5%."""
    w = fit.FitWriter()
    w.define(0, fit.FILE_ID, [(0, 1, fit.ENUM)])
    w.write(fit.FILE_ID, {0: 4})
    w.define(1, fit.RECORD, [(253, 4, fit.UINT32), (5, 4, fit.UINT32), (2, 2, fit.UINT16)])
    t0 = 1_000_000_000
    for s in range(0, 601):
        dist = s * 1000 / 300  # metres
        alt = 100 + max(0, dist - 1000) * 0.05
        w.write(fit.RECORD, {253: t0 + s, 5: round(dist * 100), 2: round((alt + 500) * 5)})
    return w.to_bytes()


class GapTest(unittest.TestCase):
    def test_flat_and_climb(self):
        per_km, total = gap.compute(gap.read_records(synthetic_run_fit()))
        flat, climb = per_km[1], per_km[2]
        self.assertAlmostEqual(flat["t"] / flat["d"] * 1000, 300, delta=2)
        self.assertAlmostEqual(flat["t"] / flat["s"] * 1000, 300, delta=4)  # GAP = pace on the flat
        climb_gap = climb["t"] / climb["s"] * 1000
        self.assertLess(climb_gap, 300 / (1 + 2.896 * 0.05 + 15.14 * 0.0025) + 6)  # uphill GAP is faster
        self.assertLess(climb_gap, 290)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "run.fit"
            p.write_bytes(synthetic_run_fit())
            r = run("gap.py", p)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("| km | Moving pace | Strava-style GAP | Minetti GAP |", r.stdout)
            p.write_bytes(b"not a fit file at all")
            r = run("gap.py", p)
            self.assertEqual(r.returncode, 2)


class BaselineTest(unittest.TestCase):
    def rows(self):
        out = []
        start = dt.date(2026, 1, 5)
        for i in range(330):
            d = start + dt.timedelta(days=i)
            if dt.date(2026, 7, 1) <= d <= dt.date(2026, 7, 20):
                continue
            if d.weekday() in (1, 3, 6):
                km = 14 if d.weekday() == 6 else 8
                out.append({"date": d.isoformat(), "sport": "Run", "duration_s": km * 360, "distance_m": km * 1000,
                            "avg_hr": 160 if d.weekday() == 1 else 140, "max_hr": 172, "source": "strava", "id": i})
            if d.weekday() == 4:
                out.append({"date": d.isoformat(), "sport": "VirtualRide", "duration_s": 3600, "distance_m": 30000})
        out.append({"date": "2026-10-11", "sport": "run", "duration_s": 3000, "distance_m": 10000, "race": True, "name": "10k"})
        return out

    def test_facts(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "a.jsonl"
            p.write_text("\n".join(json.dumps(r) for r in self.rows()))
            acts, errors = hb.load(p)
            self.assertEqual(errors, [])
            r = hb.baseline(acts, dt.date(2026, 11, 29), 190, 50)
            self.assertEqual(r["volume"]["12w"]["per_week"]["bike"]["km"], 30)
            self.assertEqual(r["longest"]["30d"]["run"]["km"], 14)
            self.assertEqual(r["consistency"]["gaps_14d_plus"], [{"from": "2026-07-01", "to": "2026-07-20", "days": 20}])
            self.assertEqual(r["races"][0]["pace"], "5:00/km")
            self.assertEqual(r["intensity_mix"]["boundary_bpm"], 147)  # 50 + 0.69 * 140, template
            self.assertEqual(r["max_hr_seen"], 172)
            self.assertTrue(any("days of history" in g for g in r["data_gaps"]))
            out = run("history_baseline.py", p, "--max-hr", "190", "--rest-hr", "50")
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn("gap: 2026-07-01 to 2026-07-20 (20 days)", out.stdout)

    def test_twelve_months_is_a_calendar_year(self):
        """A full 12-month pull (first activity a year to the day before as-of + 1) is not short history."""
        as_of = dt.date(2026, 12, 8)
        rows = []
        d = dt.date(2025, 12, 9)  # 365 days inclusive
        while d <= as_of:
            rows.append({"date": d.isoformat(), "sport": "run", "duration_s": 1800, "distance_m": 5000, "avg_hr": 140})
            d += dt.timedelta(days=3)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "a.jsonl"
            p.write_text("\n".join(json.dumps(r) for r in rows))
            acts, errors = hb.load(p)
            r = hb.baseline(acts, as_of)
            self.assertEqual(r["span_days"], 365)
            self.assertFalse(any("days of history" in g for g in r["data_gaps"]), r["data_gaps"])
            self.assertEqual(r["consistency"]["gaps_14d_plus"], [])
            r = hb.baseline(acts[1:], as_of)  # first run 3 days into the window: still a full year
            self.assertFalse(any("days of history" in g for g in r["data_gaps"]), r["data_gaps"])
            r = hb.baseline([a for a in acts if a["date"] >= dt.date(2026, 1, 1)], as_of)
            self.assertTrue(any("days of history" in g for g in r["data_gaps"]))
            leap = hb.baseline(acts, dt.date(2028, 3, 1))  # windows follow the calendar (366 days in a leap year)
            self.assertIn("12mo", leap["longest"])

    def test_bad_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "a.csv"
            p.write_text("date,sport,duration_s\n2026-01-01,Run,1800\n2026-13-01,Run,10\n2026-01-02,Curling,600\n2026-01-03,Run,\n")
            r = run("history_baseline.py", p)
            self.assertEqual(r.returncode, 1)
            self.assertIn("row 2: date", r.stderr)
            self.assertIn("row 3: sport: 'Curling' unknown", r.stderr)
            self.assertIn("row 4: duration_s: required", r.stderr)


if __name__ == "__main__":
    unittest.main()
