import json
import tempfile
import unittest
from pathlib import Path

from helpers import EXAMPLE_WEEK, run

import export_workouts as ex
from coachlib import fit
from coachlib import week_model as wm


class FitRoundTripTest(unittest.TestCase):
    def setUp(self):
        self.week = json.loads(EXAMPLE_WEEK.read_text())
        self.sessions = {s["id"]: s for _n, _d, s in wm.all_sessions(self.week)}

    def decode(self, data):
        msgs = fit.decode(data)
        steps = [v for g, v in msgs if g == fit.WORKOUT_STEP]
        workout = next(v for g, v in msgs if g == fit.WORKOUT)
        file_id = next(v for g, v in msgs if g == fit.FILE_ID)
        return file_id, workout, steps

    def test_threshold_session_round_trips(self):
        s = self.sessions["tue-threshold"]
        file_id, workout, steps = self.decode(ex.to_fit(s, None, 1800000000))
        self.assertEqual(file_id[0], 5)  # file type workout
        self.assertEqual(workout[8], "Threshold 3 x 8 min")
        self.assertEqual(workout[4], fit.SPORT["running"])
        self.assertEqual(workout[6], len(steps))
        self.assertEqual([st[254] for st in steps], list(range(5)))
        warm, rep, rec, loop, cool = steps
        self.assertEqual(warm[1], fit.DURATION["time"])
        self.assertEqual(warm[2], 720 * 1000)
        self.assertEqual(warm[7], fit.INTENSITY["warmup"])
        # 4:55-5:05/km -> speed target in mm/s, low from the slower pace
        self.assertEqual(rep[3], fit.TARGET["speed"])
        self.assertEqual(rep[5], round(1000 / 305 * 1000))
        self.assertEqual(rep[6], round(1000 / 295 * 1000))
        self.assertEqual(rep[7], fit.INTENSITY["interval"])
        self.assertEqual(rec[3], fit.TARGET["open"])
        self.assertEqual(loop[1], fit.DURATION["repeat_until_steps_cmplt"])
        self.assertEqual(loop[2], 1)  # back to the first rep step
        self.assertEqual(loop[4], 3)  # three times
        self.assertEqual(cool[7], fit.INTENSITY["cooldown"])

    def test_distance_hr_power_targets(self):
        _f, _w, steps = self.decode(ex.to_fit(self.sessions["sun-long"], None, 1800000000))
        self.assertEqual(steps[0][1], fit.DURATION["distance"])
        self.assertEqual(steps[0][2], 13000 * 100)
        self.assertEqual(steps[2][1], fit.DURATION["open"])
        _f, _w, steps = self.decode(ex.to_fit(self.sessions["wed-easy"], None, 1800000000))
        self.assertEqual((steps[0][3], steps[0][5], steps[0][6]), (fit.TARGET["heart_rate"], 225, 250))  # bpm + 100
        _f, w, steps = self.decode(ex.to_fit(self.sessions["fri-bike"], None, 1800000000))
        self.assertEqual(w[11], fit.SUB_SPORT["indoor_cycling"])
        self.assertEqual((steps[1][3], steps[1][5], steps[1][6]), (fit.TARGET["power"], 55, 70))  # %FTP

    def test_strength_exports_exercises(self):
        _f, w, steps = self.decode(ex.to_fit(self.sessions["thu-strength"], None, 1800000000))
        self.assertEqual(w[11], fit.SUB_SPORT["strength_training"])
        self.assertEqual(steps[1][0], "Goblet squat")
        self.assertIn("8 reps", steps[1][8])

    def test_corruption_is_detected(self):
        data = bytearray(ex.to_fit(self.sessions["tue-threshold"], None, 1800000000))
        data[20] ^= 0xFF
        with self.assertRaises(ValueError):
            fit.decode(bytes(data))

    def test_crc_known_value(self):
        self.assertEqual(fit.crc16(b"123456789"), 0xBB3D)  # CRC-16/ARC check value

    def test_zwo_and_ics(self):
        z = ex.to_zwo(self.sessions["fri-bike"], None, None)
        self.assertIn('<SteadyState Duration="1800" Power="0.625">', z)
        self.assertIn('<Warmup Duration="600" PowerLow="0.450" PowerHigh="0.600">', z)
        run_zwo = ex.to_zwo(self.sessions["tue-threshold"], None, 300)
        self.assertIn('Power="1.000"', run_zwo)  # 4:55-5:05 midpoint = threshold 5:00
        no_anchor = ex.to_zwo(self.sessions["tue-threshold"], None, None)
        self.assertIn("<FreeRide", no_anchor)  # no threshold pace given -> no invented numbers
        dates = [(d, s) for _n, d, s in wm.all_sessions(self.week)]
        ics = ex.to_ics(self.week, dates)
        self.assertTrue(ics.startswith("BEGIN:VCALENDAR\r\n"))
        self.assertEqual(ics.count("BEGIN:VEVENT"), 6)
        self.assertIn("DTSTART:20270119T183000", ics)
        self.assertTrue(all(len(line.encode()) <= 75 for line in ics.split("\r\n")))

    def test_cli_key_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            r = run("export_workouts.py", EXAMPLE_WEEK, "--out", out, "--only", "key", "--formats", "fit,ics",
                    "--no-write-back")
            self.assertEqual(r.returncode, 0, r.stderr)
            files = sorted(p.name for p in out.iterdir())
            self.assertEqual(files, ["2027-W03.ics", "2027-w03-sun-long.fit", "2027-w03-tue-threshold.fit"])
            r = run("export_workouts.py", EXAMPLE_WEEK, "--out", out, "--sessions", "nope")
            self.assertEqual(r.returncode, 1)
            self.assertIn("unknown session id(s): nope", r.stderr)

    def test_export_marks_sessions_exported(self):
        """Exported sessions get watch.status exported with date and file names; the page says so; a second
        export skips them; a moved one goes out again; --no-write-back leaves the file alone."""
        import week_page
        with tempfile.TemporaryDirectory() as tmp:
            wk = Path(tmp) / "2027-W03.json"
            wk.write_text(EXAMPLE_WEEK.read_text())
            before = wk.read_text()
            r = run("export_workouts.py", wk, "--out", Path(tmp) / "a", "--only", "key", "--no-write-back")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(wk.read_text(), before)
            r = run("export_workouts.py", wk, "--out", Path(tmp) / "b", "--only", "key")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("marked 2 session(s) exported", r.stderr)
            week, warnings = wm.load(wk)
            s = {x["id"]: x for _n, _d, x in wm.all_sessions(week)}
            w = s["tue-threshold"]["watch"]
            self.assertEqual((w["status"], w["platform"], w["date"]), ("exported", "file", "2027-01-19"))
            self.assertEqual(w["file"], "2027-w03-tue-threshold.fit, 2027-W03.ics")
            self.assertEqual(s["wed-easy"]["watch"]["status"], "not_sent")
            page, _ = week_page.render_html(week, wk.parent)
            self.assertIn("Calendar/file exported", page)
            self.assertNotIn("On your watch", page)
            r = run("export_workouts.py", wk, "--out", Path(tmp) / "c", "--only", "key")
            self.assertEqual(r.returncode, 1)
            self.assertIn("nothing to export", r.stderr)
            raw = json.loads(wk.read_text())
            tue = next(d for d in raw["days"] if any(x["id"] == "tue-threshold" for x in d["sessions"]))
            sess = tue["sessions"].pop(next(i for i, x in enumerate(tue["sessions"]) if x["id"] == "tue-threshold"))
            raw["days"][3]["sessions"].append(sess)  # moved to Thursday
            wk.write_text(json.dumps(raw))
            self.assertTrue(any("moved after export" in x for x in wm.load(wk)[1]))
            r = run("export_workouts.py", wk, "--out", Path(tmp) / "d", "--only", "key")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("marked 1 session(s) exported", r.stderr)


if __name__ == "__main__":
    unittest.main()
