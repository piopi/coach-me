import tempfile
import unittest
from pathlib import Path

from helpers import log_entry, make_workspace, run, write_log


class LogToolsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.ws = make_workspace(Path(cls.tmp.name) / "ws")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_sample_logs_pass(self):
        r = run("log_lint.py", "--days", "400", cwd=self.ws)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertRegex(r.stdout, r"OK: \d+ logs")

    def test_lint_names_each_problem(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "2027-01-05.md"
            p.write_text("# Training Log: 2027-01-06\n\n## Workout: Easy Run\n- **Distance:** 10 miles\n"
                         "- **Moving Time:** 58 min\n\n### Coach Analysis\n\n*COROS Activity ID: 123*\n\n"
                         "## Workout: Strength\n- **Moving Time:** 0:40:00\n\n### Coach Analysis\nGood.\n\n"
                         "*Activity ID: garmin_9*\n")
            r = run("log_lint.py", p)
            self.assertEqual(r.returncode, 1)
            out = r.stdout
            self.assertIn("header date 2027-01-06 doesn't match the file name", out)
            self.assertIn('missing or unparseable "- **Distance:** <n> km" (unit must be km, mi or m)', out)
            self.assertIn('"- **Moving Time:** H:MM:SS"', out)
            self.assertIn('missing "- **Avg HR:** <n> bpm"', out)
            self.assertIn('"### Coach Analysis" is empty', out)
            self.assertIn('footer must be "*Activity ID: <source>_<id>*"', out)
            self.assertNotIn("workout 2", out)  # the strength entry is fine with only Moving Time

    def test_day_file_with_only_day_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "2027-01-22.md"
            f.write_text("# Training Log: 2027-01-22\n\n## Readiness\n\n"
                         "| Date | Sleep (h, score) | HRV | RHR | Energy | Soreness | Stress/illness | Call | Note |\n"
                         "|---|---|---|---|---|---|---|---|---|\n"
                         "| 2027-01-22 | 7.5 h, 84 | 63 | 51 | 4 | 4 | 4 | GREEN | |\n")
            r = run("log_lint.py", f)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("OK: 1 logs, 0 workouts", r.stdout)
            f.write_text("# Training Log: 2027-01-22\n\nRest day.\n")
            r = run("log_lint.py", f)
            self.assertEqual(r.returncode, 1)
            self.assertIn('no "## Workout:" section', r.stdout)

    def test_avg_hr_na_with_note(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "2027-01-05.md"
            p.write_text("# Training Log: 2027-01-05\n\n## Workout: Easy Run\n- **Distance:** 5 km\n"
                         "- **Moving Time:** 0:30:00\n- **Avg HR:** n/a (phone only, no HR source)\n\n"
                         "### Coach Analysis\nEasy by feel, RPE 3.\n\n*Activity ID: strava_5*\n\n"
                         "## Workout: Run\n- **Distance:** 5 km\n- **Moving Time:** 0:30:00\n- **Avg HR:** none\n\n"
                         "### Coach Analysis\nx\n\n*Activity ID: strava_6*\n")
            r = run("log_lint.py", p)
            self.assertNotIn("workout 1", r.stdout)
            self.assertIn("workout 2", r.stdout)  # only n/a (with or without a note) stands for "no HR"

    def test_log_check(self):
        day = "2027-01-02"
        write_log(self.ws, day, log_entry("Easy Run", 10.2, 3600, 140, "strava_777"))
        r = run("log_check.py", day, "strava_777", "10.2", cwd=self.ws)
        self.assertEqual(r.returncode, 1)
        self.assertIn("same activity ID strava_777", r.stdout)
        r = run("log_check.py", day, "garmin_42", "10.25", cwd=self.ws)  # same run synced via another platform
        self.assertEqual(r.returncode, 1)
        self.assertIn("same day, 10.2 km from strava", r.stdout)
        r = run("log_check.py", day, "strava_778", "10.2", cwd=self.ws)  # a second run that day
        self.assertEqual(r.returncode, 0)
        self.assertTrue(r.stdout.strip().endswith(f"{day}.md"))
        r = run("log_check.py", day, "12345", "5", cwd=self.ws)
        self.assertEqual(r.returncode, 2)
        self.assertIn("must be <source>_<id>", r.stderr)
        r = run("log_check.py", "--scan", cwd=self.ws)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_no_workspace(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run("log_check.py", "2027-01-01", "strava_1", "5", cwd=tmp)
            self.assertEqual(r.returncode, 2)
            self.assertIn("no coach.json found", r.stderr)


if __name__ == "__main__":
    unittest.main()
