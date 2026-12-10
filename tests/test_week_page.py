import copy
import datetime as dt
import json
import re
import tempfile
import unittest
from pathlib import Path

from helpers import EXAMPLE_WEEK, SKILL, run

import week_page
from coachlib import week_model as wm


class WeekPageTest(unittest.TestCase):
    def setUp(self):
        self.week = json.loads(EXAMPLE_WEEK.read_text())

    def test_example_is_valid(self):
        errors, _warnings = wm.check(self.week)
        self.assertEqual(errors, [])

    def test_renders_self_contained_html(self):
        page, warnings = week_page.render_html(self.week, EXAMPLE_WEEK.parent)
        self.assertEqual(warnings, [])
        self.assertIn('<meta name="week" content="2027-W03">', page)
        self.assertIn(self.week["objective"].replace("'", "&#x27;"), page)
        self.assertNotRegex(page, r'(src|href)="https?://')  # no network dependencies
        self.assertEqual(page.count('class="col"'), 7)  # 7-day strip
        self.assertEqual(page.count("<details"), 7)
        self.assertIn("prefers-color-scheme:dark", page)
        self.assertIn("Send all", page)  # draft week ends with the confirm footer
        self.assertIn("Goblet squat", page)  # strength table
        self.assertIn('class="fallback"', page)
        self.assertIn('class="steps"', page)

    def test_confirmed_week_has_no_confirm_footer(self):
        self.week["status"] = "confirmed"
        page, _ = week_page.render_html(self.week)
        self.assertNotIn("Happy with it?", page)

    def test_images_are_embedded(self):
        with tempfile.TemporaryDirectory() as tmp:
            png = Path(tmp) / "squat.png"
            png.write_bytes(b"\x89PNG\r\n\x1a\nfake")
            week = copy.deepcopy(self.week)
            week["days"][3]["sessions"][0]["exercises"][1]["images"] = ["squat.png", "missing.png"]
            page, warnings = week_page.render_html(week, Path(tmp))
            self.assertIn("data:image/png;base64,", page)
            self.assertTrue(any("missing.png" in w for w in warnings))

    def test_markdown_fallback(self):
        md = week_page.render_markdown(self.week)
        self.assertIn("| Day | Session | Time | Effort |", md)
        self.assertEqual(len(set(re.findall(r"^\| ((?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) \d+) ", md, re.M))), 7)
        self.assertIn("send all", md)
        self.assertIn("not now", md)
        self.assertIn("Rest after the weekend's long run", md)  # day notes are kept
        self.assertIn("🟧 Threshold", md)
        self.assertIn("### Tue 19: Threshold 3 x 8 min", md)
        self.assertRegex(md, r"- \*\*Shape:\*\* `[▁▃▅▆█]+`")
        self.assertIn("   - B, if legs heavy", md)
        self.assertIn("free-exercise-db/main/exercises/Goblet_Squat/0.jpg", md)  # strength rows link their photo

    def test_rest_day_note_is_not_doubled(self):
        md = week_page.render_markdown(self.week)
        self.assertNotIn("Rest: Rest", md)
        self.assertNotIn("Rest; Rest", md)
        self.assertIn("| Mon 18 | Rest after the weekend's long run | | ⬜ Rest |", md)
        page, _ = week_page.render_html(self.week)
        mon = page[page.index('id="d-mon"'):page.index('id="d-tue"')]
        self.assertIn('<span class="dt">Rest after the weekend&#x27;s long run</span>', mon)
        self.assertNotIn('class="note"', mon)  # the note became the title, said once
        self.assertNotIn("Rest day", mon)
        wk = copy.deepcopy(self.week)
        wk["days"][0]["note"] = "Travel day"
        md = week_page.render_markdown(wk)
        self.assertIn("| Mon 18 | Rest; Travel day |", md)

    def test_markdown_matches_the_rituals_template(self):
        """rituals.md (Week page) holds the chat template; --markdown must use its legend, table head,
        field labels and confirm lines."""
        rituals = (SKILL / "references" / "rituals.md").read_text()
        tpl = rituals[rituals.index("<!-- week-template -->"):rituals.index("<!-- /week-template -->")]
        for piece in (week_page.MD_LEGEND, week_page.MD_TABLE_HEAD, *week_page.MD_FIELDS, week_page.MD_PUSH,
                      week_page.MD_NO_PUSH, week_page.MD_NO_CODE, week_page.MD_IF_THEN, week_page.MD_NOTES):
            self.assertIn(piece, tpl)
        md = week_page.render_markdown(self.week)
        for piece in (week_page.MD_LEGEND, week_page.MD_TABLE_HEAD, *week_page.MD_FIELDS, week_page.MD_IF_THEN):
            self.assertIn(piece, md)
        # the if-then slot sits where the template puts it: after the session blocks, before the confirm line
        self.assertLess(tpl.index(week_page.MD_IF_THEN), tpl.index(week_page.MD_PUSH))
        self.assertGreater(tpl.index(week_page.MD_IF_THEN), tpl.index(week_page.MD_FIELDS[5]))
        self.assertLess(md.index(week_page.MD_IF_THEN), md.index(week_page.MD_PUSH))
        for emoji, word in re.findall(r"(\S) (easy|steady|threshold|hard|strength|rest)", week_page.MD_LEGEND):
            self.assertIn(emoji, week_page.EMOJI.values(), word)

    def test_if_then_and_notes_on_every_surface(self):
        w = copy.deepcopy(self.week)
        w["notes"] = "Club run moved to 7 pm."
        md = week_page.render_markdown(w)
        self.assertIn("- If work runs late on Thursday, strength is the 25-minute version at home.", md)
        self.assertIn("**Notes:** Club run moved to 7 pm.", md)
        for artifact in (False, True):
            page, _ = week_page.render_html(w, artifact=artifact)
            self.assertIn("If-then plans", page)
            self.assertIn("If Sunday morning is taken, the long run moves to Saturday", page)
            self.assertIn("Club run moved to 7 pm.", page)
        w.pop("if_then")
        w.pop("notes")
        self.assertNotIn("If-then plans", week_page.render_html(w)[0])
        self.assertNotIn(week_page.MD_IF_THEN, week_page.render_markdown(w))

    def test_html_fallback_tiers_are_lettered_like_markdown(self):
        page, _ = week_page.render_html(self.week)
        md = week_page.render_markdown(self.week)
        tue = next(s for _n, _d, s in wm.all_sessions(self.week) if s["id"] == "tue-threshold")
        for f in tue["fallbacks"]:
            letter = wm.tier_letter(f["tier"])
            self.assertIn(f'<b class="tier">{letter}</b>, if {wm.lower_first(f["when"])}', page)
            self.assertIn(f"   - {letter}, if {wm.lower_first(f['when'])}", md)

    def test_browser_opens_only_on_a_terminal(self):
        import types
        from unittest import mock
        args = lambda **k: types.SimpleNamespace(**{"open": False, "no_open": False, **k})  # noqa: E731
        with mock.patch("sys.stdout.isatty", return_value=False):
            self.assertFalse(week_page.should_open(args()))
            self.assertTrue(week_page.should_open(args(open=True)))
        with mock.patch("sys.stdout.isatty", return_value=True):
            self.assertTrue(week_page.should_open(args()))
            self.assertFalse(week_page.should_open(args(no_open=True)))

    def test_artifact_is_small_and_self_contained(self):
        with tempfile.TemporaryDirectory() as tmp:  # photos on disk must not be embedded in artifact mode
            png = Path(tmp) / "squat.png"
            png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"x" * 200_000)
            week = copy.deepcopy(self.week)
            week["days"][3]["sessions"][0]["exercises"][1]["images"] = ["squat.png"]
            page, warnings = week_page.render_html(week, Path(tmp), artifact=True, push=False)
        self.assertEqual(warnings, [])
        self.assertLess(len(page.encode()), 80_000)
        self.assertNotIn("data:image", page)
        self.assertNotIn("<img", page)
        self.assertNotRegex(page, r'src="https?://|<link |@import|url\(')
        links = re.findall(r'href="(https?://[^"]+)"', page)
        self.assertTrue(links)
        self.assertTrue(all(u.startswith("https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/exercises/")
                            for u in links), links)
        self.assertIn('class="tcard"', page)
        self.assertIn("Chest up, knees track over the toes.", page)  # the cue on the text card
        r = run("week_page.py", EXAMPLE_WEEK, "--artifact")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.startswith("<!doctype html>"))
        self.assertLess(len(r.stdout.encode()), 80_000)
        self.assertIn("week_page.py --artifact", r.stdout)

    def test_large_photos_are_linked_not_embedded(self):
        with tempfile.TemporaryDirectory() as tmp:
            img = Path(tmp) / "images"
            img.mkdir()
            week = copy.deepcopy(self.week)
            for i, e in enumerate(week["days"][3]["sessions"][0]["exercises"]):
                (img / f"{i}.jpg").write_bytes(b"\xff\xd8" + b"x" * 120_000)
                e["images"] = [f"images/{i}.jpg"]
            page, warnings = week_page.render_html(week, Path(tmp))
            self.assertNotIn("data:image", page)
            self.assertIn('src="images/0.jpg"', page)
            self.assertTrue(any("linked instead of embedded" in w for w in warnings), warnings)
            week["days"][3]["sessions"][0]["exercises"][0]["images"] = ["images/0.jpg"]
            for e in week["days"][3]["sessions"][0]["exercises"][1:]:
                e.pop("images")
            page, warnings = week_page.render_html(week, Path(tmp))  # 120 KB: under the limit, embedded
            self.assertIn("data:image/jpeg;base64,", page)
            self.assertEqual(warnings, [])

    def test_footer_follows_watch_push(self):
        md = week_page.render_markdown(self.week, push=False)
        self.assertIn("**looks good** (I'll make calendar/watch files) or **change something**", md)
        self.assertNotIn("send all", md)
        page, _ = week_page.render_html(self.week, push=False)
        self.assertIn('data-say="Looks good"', page)
        self.assertNotIn("Send all", page)
        self.assertNotIn("watch until you say so", page)
        with tempfile.TemporaryDirectory() as tmp:  # from coach.json of the workspace holding the week
            wk = Path(tmp) / "data" / "plans" / "weeks" / "2027-W03.json"
            wk.parent.mkdir(parents=True)
            wk.write_text(EXAMPLE_WEEK.read_text())
            for push, want in ((True, "send all"), (False, "looks good")):
                (Path(tmp) / "coach.json").write_text(json.dumps({"connector": {"primary": "x", "watch_push": push}}))
                r = run("week_page.py", wk, "--markdown")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn(want, r.stdout)
            r = run("week_page.py", wk, "--markdown", "--watch-push", "yes")
            self.assertIn("send all", r.stdout)

    def test_step_lengths_are_exact(self):
        self.assertEqual(wm.fmt_seconds(90), "90 s")
        self.assertEqual(wm.fmt_seconds(120), "2 min")
        self.assertEqual(wm.fmt_seconds(150), "2:30 min")
        step = {"type": "recovery", "duration": {"type": "time", "value": 90}, "target": {"type": "open"}}
        self.assertEqual(wm.fmt_step(step, "metric"), "Recovery 90 s")

    def test_cli_writes_page_and_rejects_bad_week(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "w.html"
            r = run("week_page.py", EXAMPLE_WEEK, "--out", out, "--no-open")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue(out.read_text().startswith("<!doctype html>"))
            bad = copy.deepcopy(self.week)
            bad["days"][1]["sessions"][0].pop("fallbacks")
            bad["days"][2]["date"] = "2027-01-25"
            bad["days"][3]["sessions"][0]["steps"] = [{"type": "repeat", "count": 3}]
            bad_path = Path(tmp) / "bad.json"
            bad_path.write_text(json.dumps(bad))
            r = run("week_page.py", bad_path, "--check")
            self.assertEqual(r.returncode, 1)
            self.assertIn("key session 'Threshold 3 x 8 min' needs fallbacks", r.stderr)
            self.assertIn("$.days[2].date: is 2027-01-25, expected 2027-01-20 (Wed)", r.stderr)
            self.assertIn("a repeat step needs 'count' (2-99) and 'steps'", r.stderr)

    def test_allow_incomplete_downgrades_completeness(self):
        with tempfile.TemporaryDirectory() as tmp:
            wk = copy.deepcopy(self.week)
            wk["status"] = "confirmed"
            wk["days"][6]["sessions"][0].pop("fallbacks")  # an unrelated key session not finished yet
            wk["days"][3]["sessions"][0].pop("exercises")
            path = Path(tmp) / "w.json"
            path.write_text(json.dumps(wk))
            r = run("week_page.py", path, "--check")
            self.assertEqual(r.returncode, 1)
            r = run("week_page.py", path, "--check", "--allow-incomplete")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("warning: incomplete: $.days[6].sessions[0]: key session", r.stderr)
            self.assertIn("needs an ordered exercises table", r.stderr)
            wk["days"][2]["date"] = "2027-01-25"  # structural errors still fail
            path.write_text(json.dumps(wk))
            r = run("week_page.py", path, "--check", "--allow-incomplete")
            self.assertEqual(r.returncode, 1)

    def test_race_session_needs_no_fallbacks(self):
        wk = copy.deepcopy(self.week)
        s = wk["days"][6]["sessions"][0]
        s.update(intensity="race", title="Spring half marathon")
        s.pop("fallbacks")
        errors, _ = wm.check(wk)
        self.assertEqual(errors, [])
        page, _ = week_page.render_html(wk)
        self.assertIn("race page", page)
        self.assertIn("race page", week_page.render_markdown(wk))

    def test_moved_after_push_warns(self):
        wk = copy.deepcopy(self.week)
        s = wk["days"][1]["sessions"][0]
        s["watch"] = {"status": "sent", "platform": "coros", "external_id": "4711", "date": "2027-01-19"}
        errors, warnings = wm.check(wk)
        self.assertEqual((errors, warnings), ([], []))
        wk["days"][2]["sessions"].append(wk["days"][1]["sessions"].pop(0))  # moved to Wednesday
        wk["days"][1]["sessions"] = [{"id": "tue-rest", "sport": "rest", "title": "Rest", "purpose": "Recover",
                                      "intensity": "rest"}]
        errors, warnings = wm.check(wk)
        self.assertEqual(errors, [])
        self.assertTrue(any("tue-threshold" in w and "moved after push" in w and "2027-01-19" in w
                            and "update or delete on the watch" in w for w in warnings), warnings)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "w.json"
            path.write_text(json.dumps(wk))
            r = run("week_page.py", path, "--check")
            self.assertEqual(r.returncode, 0, r.stderr)  # a warning, not a failure
            self.assertIn("moved after push", r.stderr)

    def test_today_marks_the_day(self):
        page, _ = week_page.render_html(self.week, today=dt.date(2027, 1, 20))
        self.assertIn('id="d-wed" class="day today"', page)
        page, _ = week_page.render_html(self.week, today=dt.date(2027, 2, 20))
        self.assertNotIn("day today", page)
        r = run("week_page.py", "--help")
        self.assertIn("--today", r.stdout)
        self.assertIn("--allow-incomplete", r.stdout)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "w.html"
            r = run("week_page.py", EXAMPLE_WEEK, "--out", out, "--no-open", "--today", "2027-01-20")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("day today", out.read_text())
            r = run("week_page.py", EXAMPLE_WEEK, "--check", "--today", "someday")
            self.assertEqual(r.returncode, 2)

    def test_schema_errors_name_the_path(self):
        bad = copy.deepcopy(self.week)
        bad["days"][0]["sessions"] = [{"id": "x", "sport": "run", "title": "t", "purpose": "p", "intensity": "fast"}]
        errors, _ = wm.check(bad)
        self.assertTrue(any(e.startswith("$.days[0].sessions[0].intensity: 'fast' is not one of") for e in errors), errors)

    def test_pace_target_order_enforced(self):
        bad = copy.deepcopy(self.week)
        bad["days"][1]["sessions"][0]["steps"][0]["target"] = {"type": "pace", "low": 400, "high": 360, "unit": "s/km"}
        errors, _ = wm.check(bad)
        self.assertTrue(any("low 400 is above high 360" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
