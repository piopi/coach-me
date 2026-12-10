import copy
import datetime as dt
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from helpers import AS_OF, SKILL, make_workspace, run

import ledger
import season_page
from coachlib import season_model as sm

EXAMPLES = SKILL / "templates" / "examples"
SEASON = EXAMPLES / "season.example.json"
RACE = EXAMPLES / "race.example.json"
TODAY = dt.date(2027, 1, 20)


class SeasonModelTest(unittest.TestCase):
    def setUp(self):
        self.season = json.loads(SEASON.read_text())
        self.race = json.loads(RACE.read_text())

    def test_examples_are_valid(self):
        self.assertEqual(sm.check_season(self.season, TODAY), ([], []))
        self.assertEqual(sm.check_race(self.race), ([], []))

    def test_exit_criteria_string_or_array(self):
        s = copy.deepcopy(self.season)
        s["blocks"][0]["exit_criteria"] = "30 km weeks; long run 14 km"
        s["blocks"][1]["exit_criteria"] = "3 x 10 min at threshold"
        self.assertEqual(sm.check_season(s, TODAY)[0], [])
        self.assertEqual(s["blocks"][0]["exit_criteria"], ["30 km weeks", "long run 14 km"])
        self.assertEqual(s["blocks"][1]["exit_criteria"], ["3 x 10 min at threshold"])
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "season.json"
            s["blocks"][0]["exit_criteria"] = "30 km weeks; long run 14 km"
            f.write_text(json.dumps(s))
            r = run("season_page.py", "season", f, "--today", TODAY, "--markdown")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("30 km weeks; long run 14 km", r.stdout)

    def test_season_rules(self):
        s = copy.deepcopy(self.season)
        s["blocks"][2]["start"] = "2027-02-10"  # overlaps Build
        s["blocks"][3]["end"] = "2027-03-01"  # before its start
        s["races"][2]["checkpoints"][0]["date"] = "2027-04-01"  # after the race
        s["races"][2].pop("target")
        s["races"][1]["status"] = "done"  # no result
        s["races"][3]["id"] = "b1"  # clashes with a block id
        s["blocks"][0]["phase"] = "speed"
        errors, _ = sm.check_season(s, TODAY)
        self.assertEqual(errors, ["$.blocks[0].phase: 'speed' is not one of "
                                  "['base', 'build', 'peak', 'taper', 'recovery', 'bridge', 'transition']"])
        s["blocks"][0]["phase"] = "base"
        errors, _ = sm.check_season(s, TODAY)
        joined = "\n".join(errors)
        self.assertIn("$.blocks[3].end: 2027-03-01 is before start 2027-03-08", joined)
        self.assertIn("$.blocks[2].start: 2027-02-10 overlaps block $.blocks[1] (ends 2027-02-21)", joined)
        self.assertIn("$.races[2].checkpoints[0].date: 2027-04-01 is after the race (2027-03-21)", joined)
        self.assertIn("$.races[2]: A race 'Spring half marathon' needs a target", joined)
        self.assertIn("$.races[1]: race 'Riverside 10k' is done; record its result", joined)
        self.assertIn("$.races[3].id: 'b1' already used at $.blocks[0]", joined)

    def test_race_rules(self):
        r = copy.deepcopy(self.race)
        r["sections"][2]["from_km"] = 9  # overlaps
        r["fuelling"][2]["time"] = "0:10"  # out of order
        r["fuelling"].append({"what": "Cola"})  # no placement
        r["fuelling"].append({"km": 30, "what": "Gel"})  # past the finish
        errors, _ = sm.check_race(r)
        joined = "\n".join(errors)
        self.assertIn("$.sections[2].from_km: 9 overlaps the previous section (ends at km 10)", joined)
        self.assertIn("$.fuelling[2]: out of order", joined)
        self.assertIn("$.fuelling[4]: 'Cola' needs a time (h:mm on the race clock) or a km", joined)
        self.assertIn("$.fuelling[5].km: 30 is past the finish (21.1 km)", joined)
        r = copy.deepcopy(self.race)
        r["bail_rules"] = []
        r["prediction"]["target"]["confidence"] = "likely"
        errors, _ = sm.check_race(r)
        self.assertIn("$.prediction.target.confidence: 'likely' is not one of", "\n".join(errors))
        self.assertIn("$.bail_rules: needs at least 1 items, has 0", errors)

    def test_block_close_rules(self):
        s = copy.deepcopy(self.season)
        s["blocks"][1]["status"] = "cut"  # Build, ends 2027-02-21, after TODAY
        errors, warnings = sm.check_season(s, TODAY)
        self.assertIn("$.blocks[1].end: block 'Build' is cut but ends 2027-02-21, after today; set end to the last day trained", errors)
        self.assertTrue(any("is cut; write its exit_result" in w for w in warnings))
        s["blocks"][1]["end"] = "2027-01-19"
        s["blocks"][1]["exit_result"] = "missed: knee niggle"
        errors, _ = sm.check_season(s, TODAY)
        self.assertIn("starts with 'cut', not 'missed'", "\n".join(errors))
        s["blocks"][1]["exit_result"] = "cut: knee niggle, two weeks off"
        self.assertEqual(sm.check_season(s, TODAY)[0], [])
        s["blocks"][0]["exit_result"] = "cut"
        self.assertIn("set status to 'cut'", "\n".join(sm.check_season(s, TODAY)[0]))
        s["blocks"][0]["exit_result"] = "nailed it"
        self.assertIn("$.blocks[0].exit_result", "\n".join(sm.check_season(s, TODAY)[0]))
        self.assertEqual(sm.exit_word({"exit_result": "partial: 2 of 3"}), "partial")

    def test_bridge_phase(self):
        s = copy.deepcopy(self.season)
        s["blocks"][5]["phase"] = "bridge"
        self.assertEqual(sm.check_season(s, TODAY), ([], []))
        self.assertIn("bridge", sm.PHASES)
        r = copy.deepcopy(self.race)
        r["prediction"]["target"].pop("odds")
        self.assertEqual(sm.check_race(r), ([], []))
        self.assertEqual(set(sm.CONFIDENCE), {"solid", "rough", "guess"})

    def test_fuel_totals(self):
        self.assertEqual(sm.fuel_totals(self.race), {"carbs_g": 87, "fluid_ml": 450, "carbs_per_hour": 47, "target_s": 6600})


class SeasonPageTest(unittest.TestCase):
    def setUp(self):
        self.season = json.loads(SEASON.read_text())
        self.race = json.loads(RACE.read_text())

    def test_season_html(self):
        page = season_page.render_season(self.season, TODAY, EXAMPLES)
        self.assertIn('<meta name="season" content="season-2027">', page)
        self.assertIn("Spring half marathon in 8 weeks and 4 days", page)  # next A race countdown
        self.assertIn("You are in Build, week 4 of 8.", page)
        self.assertIn("You are here", page)
        self.assertEqual(page.count('class="flag'), 5)
        self.assertEqual(page.count('class="cp '), 4)
        self.assertEqual(page.count('<details id="b-'), 10)
        self.assertIn('<details id="b-b2" class="block now"', page)  # current block open
        self.assertIn("Race-day plan", page)
        self.assertIn("prefers-color-scheme:dark", page)
        self.assertNotRegex(page, r'(src|href)="https?://')

    def test_artifact(self):
        page = season_page.render_season(self.season, TODAY, EXAMPLES, artifact=True)
        self.assertNotIn("Race-day plan", page)  # no links to local files inside an artifact
        self.assertNotRegex(page, r'(src|href)="(?!#)|<link |@import|url\(')
        self.assertLess(len(page.encode()), 80_000)
        for kind, f in (("season", SEASON), ("race", RACE)):
            r = run("season_page.py", kind, f, "--today", TODAY, "--artifact")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue(r.stdout.startswith("<!doctype html>"))
            self.assertNotRegex(r.stdout, r'(src|href)="(?!#)')
            self.assertLess(len(r.stdout.encode()), 80_000)

    def test_season_outside_span_has_no_marker(self):
        page = season_page.render_season(self.season, dt.date(2030, 1, 1), EXAMPLES)
        self.assertNotIn("You are here", page)

    def test_race_html(self):
        page = season_page.render_race(self.race, TODAY)
        self.assertIn('<meta name="race" content="spring-half">', page)
        self.assertEqual(page.count('<article class="tier'), 3)
        self.assertIn('class="tier t"', page)
        self.assertIn('class="bail"', page)
        self.assertIn("HR under 160", page)
        self.assertEqual(page.count('data-k="k'), len(self.race["kit"]))
        self.assertIn("about 47 g per hour at the Target time", page)
        self.assertIn("Go if: No fever", page)
        self.assertNotRegex(page, r'(src|href)="https?://')

    def test_markdown(self):
        md = season_page.season_markdown(self.season, TODAY)
        self.assertIn("| 2027-03-21 | Spring half marathon (21.1 km) | A | 1:45:00 / 1:50:00 / 1:55:00 | planned |", md)
        self.assertIn("| Build (now) | Build |", md)
        md = season_page.race_markdown(self.race, TODAY)
        self.assertIn("| 1:45:00 (rough", md)
        self.assertIn("| 1:55:00 (solid", md)
        self.assertIn("- [ ] Bib and four safety pins", md)
        self.assertIn("- If dizzy, chest pain", md)

    def test_markdown_matches_the_season_template(self):
        """season.md section 7 holds the chat season template; --markdown must use its 'you are here' line and
        table heads, in the same order (title, here line, races, blocks)."""
        doc = (SKILL / "references" / "season.md").read_text()
        tpl = doc[doc.index("<!-- season-template -->"):doc.index("<!-- /season-template -->")]
        md = season_page.season_markdown(self.season, TODAY)
        for text in (tpl, md):
            order = [text.index(p) for p in ("## Season 2027", season_page.MD_HERE, season_page.MD_RACES_HEAD,
                                             season_page.MD_BLOCKS_HEAD, "Checkpoints for ")]
            self.assertEqual(order, sorted(order))
        self.assertIn("**You are here:** 20 Jan 2027, Build block (week 4 of 8). Next race: Riverside 10k (C)", md)
        self.assertIn("**You are here:** 20 Jan 2027, Build block (week 4 of 8). Next race:", tpl)
        early = season_page.season_markdown(self.season, dt.date(2026, 10, 1))
        self.assertIn("**You are here:** 1 Oct 2026, before the first block.", early)

    def test_write_md_refreshes_the_season_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = make_workspace(Path(tmp) / "ws")
            sj = ws / "data/plans/season.json"
            season = json.loads(sj.read_text())
            season["blocks"][2]["status"] = "active"
            season["blocks"][1].update({"status": "done", "exit_result": "hit: 3 x 10 min held"})
            sj.write_text(json.dumps(season, indent=2))
            md = ws / "data/plans/season.md"
            intro = md.read_text().split("| ID |")[0]
            r = run("season_page.py", "season", sj, "--today", TODAY, "--write-md", "--no-open")
            self.assertEqual(r.returncode, 0, r.stderr)
            text = md.read_text()
            self.assertTrue(text.startswith(intro))  # the file's own text stays
            self.assertIn("| b2 | Build | 2026-12-28 | 2027-02-21 | Threshold and long run | 3 x 10 min at threshold | done | "
                          "hit: 3 x 10 min held |", text)
            self.assertIn("| b3 | Peak | 2027-02-22 | 2027-03-14 | Race-specific work | 2 x 5 km at race pace | active | |", text)
            md.unlink()  # missing: written from the template
            r = run("season_page.py", "season", sj, "--today", TODAY, "--write-md", "--markdown")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("| b1 | Base |", md.read_text())
            r = run("season_page.py", "race", ws / "data/plans/season.json", "--write-md")
            self.assertNotEqual(r.returncode, 0)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for f in (SEASON, RACE):
                shutil.copy(f, tmp / f.name)
            r = run("season_page.py", "season", tmp / SEASON.name, "--today", TODAY, "--no-open")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((tmp / "season-2027.html").read_text().startswith("<!doctype html>"))
            r = run("season_page.py", "race", tmp / RACE.name, "--today", TODAY, "--no-open")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((tmp / "race-spring-half.html").is_file())
            r = run("season_page.py", "race", RACE, "--check")
            self.assertEqual((r.returncode, r.stdout.strip()), (0, f"OK: {RACE} is a valid race file (Spring half marathon)"))
            bad = json.loads(SEASON.read_text())
            bad["blocks"][1]["end"] = "2026-12-01"
            (tmp / "bad.json").write_text(json.dumps(bad))
            r = run("season_page.py", "season", tmp / "bad.json", "--check")
            self.assertEqual(r.returncode, 1)
            self.assertIn(f"{tmp / 'bad.json'}: $.blocks[1].end: 2026-12-01 is before start 2026-12-28", r.stderr)
            self.assertIn("see schemas/season.schema.json", r.stderr)
            r = run("season_page.py", "season", tmp / "missing.json", "--check")
            self.assertEqual(r.returncode, 1)
            self.assertIn("file not found", r.stderr)
            r = run("season_page.py", "season", SEASON, "--today", "soon")
            self.assertEqual(r.returncode, 2)
            r = run("season_page.py", "race", RACE, "--markdown")
            self.assertIn("**Bail rules**", r.stdout)
            r = run("season_page.py", "--help")
            self.assertEqual(r.returncode, 0)
            self.assertIn("--today", r.stdout)


class SeasonLedgerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.a = make_workspace(self.root / "a")
        season = json.loads(SEASON.read_text())
        season["races"] = [r for r in season["races"] if r["id"] in ("new-year-5k", "spring-half")]
        for r in season["races"]:
            r.pop("plan_file", None)
        season["races"][1]["target"] = "stale copy"  # Goals is the home; export rewrites it
        (self.a / "data/plans/season.json").write_text(json.dumps(season, indent=2))
        races = self.a / "data/races"
        shutil.copy(RACE, races / "spring-half.json")
        shutil.copy(RACE, races / "new-year-5k.json")  # a finished race's plan stays home

    def tearDown(self):
        self.tmp.cleanup()

    def export(self, ws, name):
        out = self.root / name
        r = run("ledger.py", "export", "--as-of", AS_OF, "--out", out, cwd=ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(out.read_text()), r

    def test_export_sections(self):
        L, r = self.export(self.a, "a.json")
        self.assertIn("synced: race tiers", r.stderr)
        self.assertEqual(json.loads((self.a / "data/plans/season.json").read_text())["races"][1]["target"], "1:50:00")
        self.assertIn("season race 'new-year-5k' has no goal", r.stderr)
        self.assertEqual(L["schema_version"], ledger.SCHEMA_VERSION)
        self.assertEqual((L["season"]["id"], L["season"]["year"]), ("season-2027", 2027))
        self.assertEqual(L["season"]["calendar"], ["new-year-5k", "spring-half"])
        blocks = {b["id"]: b for b in L["season"]["blocks"]}
        self.assertEqual(blocks["b2"]["phase"], "build")  # season.json enriches the season.md table
        self.assertEqual(blocks["b10"]["phase"], "transition")
        races = {x["id"]: x for x in L["races"]}
        self.assertEqual(races["spring-half"]["plan"]["race"]["id"], "spring-half")  # upcoming: kept whole
        self.assertIsNone(races["new-year-5k"]["plan"])  # completed: result + autopsy
        self.assertEqual(races["new-year-5k"]["result"]["time"], "24:10")
        self.assertTrue(races["new-year-5k"]["autopsy"])
        self.assertIn("new-year-5k", [g["id"] for g in L["goals"]])  # promoted into goals

    def test_round_trip(self):
        L1, _ = self.export(self.a, "a.json")
        b = self.root / "b"
        self.assertEqual(run("coach_init.py", b).returncode, 0)
        r = run("ledger.py", "import", self.root / "a.json", "--as-of", AS_OF, cwd=b)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((b / "data/races/spring-half.json").is_file())
        self.assertFalse((b / "data/races/new-year-5k.json").exists())
        self.assertIn("## Autopsy", (b / "data/races/new-year-5k.md").read_text())
        self.assertIn("Spring half marathon", (b / "data/athlete/goals.md").read_text())
        r = run("season_page.py", "season", b / "data/plans/season.json", "--check", "--today", TODAY)
        self.assertEqual(r.returncode, 0, r.stderr)  # the rebuilt season file renders
        L2, _ = self.export(b, "b.json")
        for key in ("season", "races", "goals"):
            self.assertEqual(strip(L2[key]), strip(L1[key]), key)

    def test_validate_and_fork_merge(self):
        L, _ = self.export(self.a, "a.json")
        bad = copy.deepcopy(L)
        bad["races"][1]["plan"]["sections"][0]["to_km"] = 0
        bad["season"]["calendar"].append("nowhere")
        p = self.root / "bad.json"
        p.write_text(json.dumps(bad))
        r = run("ledger.py", "validate", p)
        self.assertEqual(r.returncode, 1)
        self.assertIn("$.races[1].plan.sections[0].to_km: must be greater than 0", r.stdout)
        self.assertIn("$.season.calendar[2]: 'nowhere' is not a goal id", r.stdout)
        # chat copy records the result of the spring half; the workspace merges it in
        L["races"][1].update({"status": "done", "result": {"time": "1:49:12", "tier_reached": "target"},
                              "autopsy": "Even splits.", "updated_at": "2099-01-01T00:00:00+00:00"})
        L["parent_rev"], L["rev"] = 0, 1
        cfg = json.loads((self.a / "coach.json").read_text())
        cfg["ledger"]["rev"] = 2
        (self.a / "coach.json").write_text(json.dumps(cfg))
        p.write_text(json.dumps(L))
        r = run("ledger.py", "import", p, "--as-of", AS_OF, cwd=self.a)
        self.assertEqual(r.returncode, 0, r.stderr)
        race = {x["id"]: x for x in json.loads((self.a / "data/plans/season.json").read_text())["races"]}["spring-half"]
        self.assertEqual((race["status"], race["result"]["time"]), ("done", "1:49:12"))
        self.assertTrue((self.a / "data/races/spring-half.json").is_file())

    def test_older_ledger_without_races_still_validates(self):
        L, _ = self.export(self.a, "a.json")
        L.pop("races")
        for k in ("id", "year", "objective", "calendar"):
            L["season"].pop(k)
        p = self.root / "old.json"
        p.write_text(json.dumps(L))
        r = run("ledger.py", "validate", p)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class CoachInitSeasonTest(unittest.TestCase):
    def test_workspace_has_season_and_races(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            self.assertEqual(run("coach_init.py", ws, "--last-step", "1").returncode, 0)
            season = json.loads((ws / "data/plans/season.json").read_text())
            self.assertEqual(sm.check_season(season)[0], [])
            self.assertEqual(season["id"], f"season-{season['year']}")
            self.assertTrue((ws / "data/races/README.md").is_file())
            tpl = json.loads((ws / "data/races/_race-plan.template.json").read_text())
            self.assertEqual(sm.check_race(tpl)[0], [])
            board = (ws / "data/progress-board.md").read_text()
            self.assertIn("## Wins", board)
            self.assertIn("## Year over year", board)
            cfg = json.loads((ws / "coach.json").read_text())
            self.assertEqual(cfg["paths"]["season_json"], "data/plans/season.json")


def strip(x):
    if isinstance(x, dict):
        return {k: strip(v) for k, v in x.items() if k not in ("_updated_at", "updated_at")}
    if isinstance(x, list):
        return [strip(v) for v in x]
    return x


if __name__ == "__main__":
    unittest.main()
