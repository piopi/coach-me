"""Workspace -> Athlete Ledger -> workspace must be lossless.

A richly filled workspace (every template file written the way a coach writes it) is exported, then
imported into a copy taken before the export: every file must come back byte-identical, with these
documented normalizations (references/storage/workspace.md, Round trip):
- coach.json: the `ledger` bookkeeping (rev, parent_rev, last_export / last_import, conflicts) differs by design;
  every other key must be equal.
- decisions-log.md: the import logs itself as one closed decision row; every other line is unchanged.
- *.json files compare as parsed JSON (key order and indentation are not data).

The second case is a chat model appending one readiness row with the documented Ledger fields.
"""
import datetime as dt
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from helpers import EXAMPLE_WEEK, log_entry, run, write_log

AS_OF = dt.date(2027, 1, 20)  # Wednesday of 2027-W03 (the example week)

PROFILE = {
    "Birth year": "1988", "Sex": "female", "Height (cm)": "168", "Languages": "English; Portuguese",
    "Experience (years)": "6", "Experience level": "regular", "Sports": "run; strength; swim", "Max HR": "188",
    "Resting HR baseline": "52", "Available days": "Mon; Tue; Thu; Sat; Sun", "Blocked days": "Wed",
    "Long day": "Sun", "Quality days": "Tue; Thu", "Hours per week": "7.0", "Max session (min)": "150",
    "Max weekday (min)": "75", "Time of day": "early morning", "Strength preference": "gym, two short sessions",
    "Fixed sessions": "none", "Life load (1-5)": "3 (2027-01-17)",
}

STATUS = """# Current status

Health and context right now. Rewrite at the end of every session. Medication that affects training only if the athlete chose to share it. Lists are separated by `;`.

- **Updated:** 2027-01-19
- **Illness now:** no
- **Injury flags:** left calf tight after hills
- **Weight (kg):** 61.5 (2027-01-15)
- **Fatigue:** moderate, heavy legs after Sunday

## Conditions

| ID | Status | Since | Note |
|---|---|---|---|
| calf-strain | history | 2025-06-01 | Grade 1 left calf, fully healed |
| iron-low | active | 2026-11-10 | Ferritin 22; supplement, retest in March |

## Medication affecting training

| Medication or class | Effect | Since |
|---|---|---|
| beta blocker (low dose) | caps max HR by about 5 bpm | 2026-09-01 |

## Season so far

Base block done on schedule; the 10k in November came in a minute under target. Build started on 28 Dec.

## Last session

Tuesday threshold 3 x 8 min: reps at 4:58/km, HR 166-170. Strong.
"""

GOALS_ROWS = (
    "| autumn-10k | Autumn 10k | race | B | 2026-11-15 | run | 10 | 47:00 | 48:30 | 50:00 | on track | 2026-10-25 5k test = 23:30 (met) |\n"
    "| spring-half | Spring half marathon | race | A | 2027-03-21 | run | 21.0975 | 1:45:00 | 1:50:00 | 1:55:00 | on the edge"
    " | 2027-02-14 10k test = 49:00 (pending); 2027-03-07 16 km at goal pace = 5:13/km (pending) |\n"
    "| pullups | Five strict pull-ups | non_race | C | 2027-06-30 | strength | | 5 | 3 | 1 | on track | |\n"
)

PORTRAIT = """# Portrait

Who they are, in short lines. Update it when you learn something and tell them in one line ("noted: ...").

- Nurse on rotating shifts; trains before night shifts
- Hates being told to slow down, loves being shown why
- Ran the city half in 2024 off 3 runs a week

## Story

Started running at 32 after a long injury layoff from volleyball. Wants to see how fast a half can go with real structure.

## Loves

- long Sunday runs by the river
- seeing the numbers move

## Hates

- treadmill intervals

## Dislikes

- early-morning swims
- gels with caffeine

## What works on them

- a clear why for every session
- a fallback tier before a hard day

## Voice notes

- calls threshold "the spicy one"

## Overrides pattern

Adds a fast finish to easy runs when they feel good; it held up twice and cost them once (Thursday legs dead).
"""

# zones.md exactly as `paces.py zones --max-hr 188 --rest-hr 52 --lt1 150` prints it, plus pace cells
ZONE_ROWS = (
    "| Z1 Recovery | very easy, could chat forever | <= 131 | 6:50-7:30 | | |\n"
    "| Z2 Easy | easy, chatty | 132-150 | 6:00-6:50 | | |\n"
    "| Z3 Steady / marathon | comfortably steady, short sentences | 151-159 | 5:20-5:40 | | |\n"
    "| Z4a Sub-threshold | controlled hard, 1-2 reps left | 160-168 | 5:05-5:15 | | |\n"
    "| Z4b Threshold (LT2) | hard, sustainable ~1 h racing | 169-172 | 4:55-5:05 | | |\n"
    "| Z5 VO2 / speed | very hard, few words | >= 173 | | | |\n"
)

SEASON_JSON = {
    "schema_version": "1.0", "id": "season-2027", "year": 2027,
    "objective": "A half marathon under 1:50 in March, then a summer of trails.",
    "races": [
        {"id": "harbour-10k", "goal_id": "autumn-10k", "name": "Harbour Autumn 10K", "date": "2026-11-15", "sport": "run",
         "distance_km": 10, "priority": "B", "role": "tune-up", "status": "done", "dream": "47:00", "target": "48:30",
         "floor": "50:00", "odds": "on track",
         "checkpoints": [{"date": "2026-10-25", "marker": "5k test", "value": "23:30", "status": "met"}],
         "result": {"time": "47:41", "placing": "212 of 1,840", "tier_reached": "target", "note": "Negative split"},
         "autopsy": "Held back to km 6, then raced. Fueling fine. Next time start 5 s/km faster."},
        {"id": "spring-half", "name": "Riverside Half Marathon", "date": "2027-03-21", "sport": "run", "distance_km": 21.0975,
         "priority": "A", "role": "season goal", "status": "planned", "dream": "1:45:00", "target": "1:50:00", "floor": "1:55:00",
         "odds": "on the edge",
         "checkpoints": [{"date": "2027-02-14", "marker": "10k test", "value": "49:00", "status": "pending"},
                         {"date": "2027-03-07", "marker": "16 km at goal pace", "value": "5:13/km", "status": "pending"}]},
    ],
    "blocks": [
        {"id": "b1", "name": "Base", "phase": "base", "purpose": "Aerobic base", "start": "2026-10-05", "end": "2026-12-27",
         "emphasis": "run", "exit_criteria": ["35 km weeks", "long run 16 km"], "status": "done", "exit_result": "hit: both met"},
        {"id": "b2", "name": "Build", "phase": "build", "purpose": "Threshold and long run", "start": "2026-12-28", "end": "2027-02-21",
         "emphasis": "run", "exit_criteria": ["3 x 10 min at threshold", "18 km long run"], "status": "active"},
        {"id": "b3", "name": "Peak", "phase": "peak", "purpose": "Race-specific work", "start": "2027-02-22", "end": "2027-03-14",
         "exit_criteria": ["2 x 5 km at race pace"], "status": "planned"},
    ],
}

SEASON_ROWS = (
    "| b1 | Base | 2026-10-05 | 2026-12-27 | Aerobic base | 35 km weeks; long run 16 km | done | hit: both met |\n"
    "| b2 | Build | 2026-12-28 | 2027-02-21 | Threshold and long run | 3 x 10 min at threshold; 18 km long run | active | |\n"
    "| b3 | Peak | 2027-02-22 | 2027-03-14 | Race-specific work | 2 x 5 km at race pace | planned | |\n"
)

DECISION_ROWS = (
    "| dec_20261005_1 | 2026-10-05 | Default pyramidal method | no method named; 6 years running | coach | they name one | | closed |\n"
    "| dec_20261228_1 | 2026-12-28 | Long run 16 km, +1 km a week | base exit criteria met | coach | calf flares | 2027-01-25 | superseded by dec_20270111_1 |\n"
    "| dec_20270111_1 | 2027-01-11 | Long run holds at 16 km for two weeks | calf tight after hills; ferritin low | coach | calf quiet 10 days | 2027-01-25 | active |\n"
    "| dec_20270112_1 | 2027-01-12 | Tuesday and Thursday stay the quality days | night shifts on Wed | athlete | shift pattern changes | | active |\n"
)


def fill_bullets(text, values):
    for k, v in values.items():
        assert f"- **{k}:**\n" in text, k
        text = text.replace(f"- **{k}:**\n", f"- **{k}:** {v}\n")
    return text


def add_rows(text, header_sep, rows):
    assert header_sep in text, header_sep
    return text.replace(header_sep, header_sep + rows, 1)


def readiness_rows():
    rows = []
    for i in range(24):
        day = AS_OF - dt.timedelta(days=23 - i)
        sleep = ["7.0 h, 83", "6.5 h", "80", "7.25 h, 78"][i % 4]
        hrv = f"{58 + i % 6} (7d {60 + i % 3}, band 59-65)" if i != 5 else "n/a (strap off)"
        rhr = f"{49 + i % 3} (7d 50)"
        stress = "none" if i % 7 == 0 else str(3 + i % 2)
        call = "AMBER" if i % 6 == 0 else "GREEN"
        rows.append(f"| {day} | {sleep} | {hrv} | {rhr} | {3 + i % 3} | {2 + i % 3} (calves) | {stress} | {call} | as planned |")
    return "\n".join(rows) + "\n"


def shift_week(text, days, week):
    for i in range(7):
        d = dt.date(2027, 1, 18) + dt.timedelta(days=i)
        text = text.replace(d.isoformat(), f"@{i}@")
    for i in range(7):
        text = text.replace(f"@{i}@", (dt.date(2027, 1, 18) + dt.timedelta(days=days + i)).isoformat())
    return text.replace("2027-W03", week)


def make_rich_workspace(root):
    """A workspace filled the way a coach writes it in practice (fictional athlete)."""
    from coach_init import init
    root = Path(root)
    init(root, name="Alex", units="metric", timezone="Europe/Lisbon", connector="coros", method="default-pyramidal",
         modules=("road", "strength"), storage="workspace+ledger", today=dt.date(2026, 10, 1), last_step=9, complete=True)
    cfg = json.loads((root / "coach.json").read_text())
    cfg["method"].update({"why": "no method named; mixed history", "adopted_on": "2026-10-05", "variant": "strict-polarized"})
    cfg["connector"]["last_sync_at"] = "2027-01-20T07:10:00+00:00"
    (root / "coach.json").write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    card = root / "coach-card.md"  # the card's Method line mirrors name + variant, as workspace_tool.py set writes it
    card.write_text(card.read_text().replace("- **Method:** default-pyramidal\n",
                                             "- **Method:** default-pyramidal (strict-polarized)\n"))
    d = root / "data"
    (d / "athlete/profile.md").write_text(fill_bullets((d / "athlete/profile.md").read_text(), PROFILE))
    (d / "athlete/status.md").write_text(STATUS)
    (d / "athlete/goals.md").write_text(add_rows((d / "athlete/goals.md").read_text(), "|" + "---|" * 12 + "\n", GOALS_ROWS))
    (d / "athlete/portrait.md").write_text(PORTRAIT)
    zones = fill_bullets((d / "plans/zones.md").read_text(), {
        "Anchor type": "HRR from HRmax and RHR, LT1 from decoupling", "Anchor value": "HRmax 188, RHR 52, LT1 150",
        "Anchor source": "paces.py zones --max-hr 188 --rest-hr 52 --lt1 150", "Tested on": "2026-12-12"})
    zones = add_rows(zones, "| Zone | Plain words | HR (bpm) | Pace (/km) | Power (W) | Swim (/100m) |\n|---|---|---|---|---|---|\n", ZONE_ROWS)
    zones = add_rows(zones, "| Date | Old | New | Reason |\n|---|---|---|---|\n",
                     "| 2026-12-12 | Z2 ceiling 146 | Z2 ceiling 150 | LT1 from 6 steady runs |\n")
    (d / "plans/zones.md").write_text(zones)
    (d / "plans/season.json").write_text(json.dumps(SEASON_JSON, indent=2, ensure_ascii=False) + "\n")
    (d / "plans/season.md").write_text(add_rows((d / "plans/season.md").read_text(), "|---|---|---|---|---|---|---|---|\n", SEASON_ROWS))
    blk = fill_bullets((d / "plans/block-current.md").read_text(), {
        "ID": "b2", "Block": "Build", "Start": "2026-12-28", "End": "2027-02-21", "Purpose": "Threshold and long run",
        "Deload pattern": "3:1, deload weeks at 70%"})
    blk = add_rows(blk, "| Day | Session |\n|---|---|\n", "| Tue | threshold |\n| Thu | steady or hills |\n| Sun | long run |\n")
    blk = add_rows(blk, "| ID | Name | Rule | Last | Best |\n|---|---|---|---|---|\n",
                   "| thr | Threshold reps | +2 min per rep while HR holds | 3 x 8 min @ 4:58 | 3 x 8 min @ 4:58 |\n"
                   "| long | Long run | +1 km a week, hold on calf flare | 16 km | 16 km |\n")
    blk = add_rows(blk, "| Lineage | Date | Summary | Score | Decision |\n|---|---|---|---|---|\n",
                   "| thr | 2026-12-29 | 3x6 @ 5:02, last-rep HR 166 | 7 | push |\n"
                   "| long | 2027-01-03 | 14 km easy, HR drift 3% | 8 | push |\n"
                   "| thr | 2027-01-05 | 3x7 @ 5:00, last-rep HR 167 | 8.5 | push |\n"
                   "| long | 2027-01-10 | 16 km, calf tight at 13 km | 6 | hold |\n"
                   "| thr | 2027-01-12 | 3x8 @ 4:58, last-rep HR 168 | 8 | hold |\n"
                   "| thr | 2027-01-19 | 3x8 @ 4:58, felt flat after night shift | 5 | |\n")
    (d / "plans/block-current.md").write_text(blk)
    rl = (d / "readiness-log.md").read_text()
    (d / "readiness-log.md").write_text(rl + readiness_rows())
    (d / "decisions-log.md").write_text(add_rows((d / "decisions-log.md").read_text(), "|---|---|---|---|---|---|---|---|\n",
                                                 DECISION_ROWS))
    pb = fill_bullets((d / "progress-board.md").read_text(), {"Next test": "2027-02-14"})
    pb = add_rows(pb, "|---|---|---|---|---|---|---|---|---|\n",
                  "| easy-hr | HR at 6:20/km | flat 30 min, after rest day | 3 bpm | 148 | 142 | 142 | down | 2027-02-14 |\n"
                  "| 5k | 5k time trial | track, solo | 15 s | 24:10 | 23:30 | 23:30 | up | 2027-03-01 |\n")
    pb = pb.replace("(a marker beyond its noise band, a race tier reached, a first, a habit kept). The greeting and the season review draw on it.\n",
                    "(a marker beyond its noise band, a race tier reached, a first, a habit kept). The greeting and the season review draw on it.\n\n"
                    "- 2026-11-15: Autumn 10k at Target, negative split\n- 2027-01-10: first 16 km long run\n")
    pb = add_rows(pb, "| Marker | A year ago | Now | Change |\n|---|---|---|---|\n",
                  "| 5k | 25:40 | 23:30 | -2:10 |\n| easy-hr | 155 | 142 | -13 bpm |\n")
    (d / "progress-board.md").write_text(pb)
    week = EXAMPLE_WEEK.read_text()
    w3 = json.loads(week)
    w3["status"] = "confirmed"
    for day in w3["days"]:
        for s in day["sessions"]:
            s["watch"] = {"status": "sent", "platform": "coros", "external_id": f"coros-{s['id']}-48211"}
    (d / "plans/weeks/2027-W03.json").write_text(json.dumps(w3, indent=2, ensure_ascii=False) + "\n")
    (d / "plans/weeks/2027-W03.md").write_text(
        "# Week 2027-W03\n\n- **Status:** confirmed\n\n## Watch\n\n- tue-threshold: coros-tue-threshold-48211\n\n## Planned vs done\n\nOn track.\n")
    w4 = json.loads(shift_week(week, 7, "2027-W04"))
    (d / "plans/weeks/2027-W04.json").write_text(json.dumps(w4, indent=2, ensure_ascii=False) + "\n")
    (d / "plans/weeks/2027-W04.md").write_text("# Week 2027-W04\n\n- **Status:** draft\n")
    plan = json.loads((Path(EXAMPLE_WEEK).parent / "race.example.json").read_text())
    (d / "races/spring-half.json").write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n")
    (d / "races/harbour-10k.md").write_text("# Harbour Autumn 10K\n\n## Debrief\n\nWindy at the river, legs good.\n")
    n = 0
    for i in range(70):
        day = AS_OF - dt.timedelta(days=69 - i)
        if day.weekday() in (1, 3, 6):
            n += 1
            km = 16 if day.weekday() == 6 else 9.5
            write_log(root, day.isoformat(), log_entry("Threshold Run" if day.weekday() == 1 else "Easy Run", km, int(km * 360),
                                                     150, f"coros_{40000 + n}",
                                                     extra="- **Quality score:** 8\n- **RPE:** 7\n- **Lineage:** thr" if day.weekday() == 1 else ""))
    return root


def files(root):
    return {p.relative_to(root).as_posix(): p for p in sorted(Path(root).rglob("*"))
            if p.is_file() and not p.name.startswith("athlete-ledger-")}


class RoundTrip(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.a = make_rich_workspace(self.root / "a")

    def tearDown(self):
        self.tmp.cleanup()

    def export(self, ws, out, as_of=AS_OF):
        r = run("ledger.py", "export", "--as-of", as_of, "--out", out, cwd=ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def import_(self, ws, path, as_of=AS_OF):
        r = run("ledger.py", "import", path, "--as-of", as_of, cwd=ws)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def test_export_import_is_byte_identical(self):
        b = self.root / "b"
        shutil.copytree(self.a, b)  # the copy is taken before the export, at rev 0
        before = {k: p.read_bytes() for k, p in files(self.a).items()}
        out = self.root / "ledger.json"
        r = self.export(self.a, out)
        self.assertNotIn("synced:", r.stderr)  # season.json already agrees with Goals: export rewrites nothing
        warnings = [ln for ln in r.stderr.splitlines() if ln.startswith("warning:")]
        self.assertEqual(len(warnings), 1, r.stderr)  # the portrait's bullets above the sections: kept, and said so
        self.assertIn("portrait.notes", warnings[0])
        after_export = {k: p.read_bytes() for k, p in files(self.a).items()}
        self.assertEqual(set(after_export), set(before))
        for k in before:
            if k != "coach.json":
                self.assertEqual(after_export[k].decode(), before[k].decode(), f"export changed {k}")
        L = json.loads(out.read_text())
        rows = {r["date"]: r for r in L["readiness"]["recent"]}
        self.assertEqual({k: rows["2026-12-28"][k] for k in ("sleep_hours", "sleep_score")}, {"sleep_hours": 7.0, "sleep_score": 83})
        self.assertNotIn("sleep_score", rows["2026-12-29"])  # "6.5 h": hours only
        self.assertEqual(rows["2026-12-29"]["sleep_hours"], 6.5)
        self.assertEqual(L["zones"]["hr"][0], {"zone": "Z1 Recovery", "words": "very easy, could chat forever", "low": None, "high": 131})
        self.assertEqual(L["zones"]["hr"][-1]["low"], 173)
        self.assertEqual(L["portrait"]["notes"].splitlines()[0], "- Nurse on rotating shifts; trains before night shifts")
        lin = {x["id"]: x for x in L["block_current"]["anchor_lineages"]}
        self.assertEqual([h["date"] for h in lin["thr"]["history"]], ["2026-12-29", "2027-01-05", "2027-01-12", "2027-01-19"])
        self.assertEqual(lin["thr"]["history"][1], {"date": "2027-01-05", "summary": "3x7 @ 5:00, last-rep HR 167", "score": 8.5,
                                                    "decision": "push"})
        self.assertEqual(lin["thr"]["history"][-1]["decision"], None)
        self.assertEqual(len(lin["long"]["history"]), 2)

        res = self.import_(b, out)
        self.assertIn("straight update", res.stdout)
        got = files(b)
        self.assertEqual(sorted(got), sorted(after_export), "import added or removed files")
        for k, p in after_export.items():
            new, old = got[k].read_text(), p.decode()
            if k == "coach.json":
                cn, co = json.loads(new), json.loads(old)
                self.assertEqual((cn["ledger"]["rev"], cn["ledger"]["parent_rev"]), (1, 0))
                self.assertEqual(cn["ledger"]["ledger_id"], co["ledger"]["ledger_id"])
                cn.pop("ledger"), co.pop("ledger")
                self.assertEqual(cn, co)
            elif k.endswith("decisions-log.md"):
                added = [ln for ln in new.splitlines() if ln not in old.splitlines()]
                self.assertEqual(len(added), 1, added)
                self.assertIn("Imported Athlete Ledger rev 1", added[0])
                self.assertEqual([ln for ln in new.splitlines() if ln not in added], old.splitlines())
            elif k.endswith(".json"):
                self.assertEqual(json.loads(new), json.loads(old), k)
            else:
                self.assertEqual(new, old, k)

    def test_pace_only_zones_round_trip(self):
        """A pace-only zone table (HR n/a, RPE column) exports and imports byte for byte."""
        zp = self.a / "data/plans/zones.md"
        table = run("paces.py", "zones", "--pace-only", "--race", "10k", "50:00").stdout
        rows = "\n".join(ln for ln in table.splitlines() if ln.startswith("|")) + "\n"
        text = zp.read_text()
        start = text.index("| Zone |")
        end = text.index("\n\n", start)
        zp.write_text(text[:start] + rows.rstrip("\n") + text[end:])
        b = self.root / "b"
        shutil.copytree(self.a, b)
        before = zp.read_text()
        out = self.root / "ledger.json"
        r = self.export(self.a, out)
        self.assertNotIn("zones.md", r.stderr)  # n/a and RPE cells are data, not warnings
        L = json.loads(out.read_text())
        z2 = [z for z in L["zones"]["hr"] if z["zone"] == "Z2 Easy"][0]
        self.assertEqual(z2, {"zone": "Z2 Easy", "words": "easy, chatty", "low": None, "high": None, "hr_na": True, "rpe": "3-4"})
        self.import_(b, out)
        self.assertEqual((b / "data/plans/zones.md").read_text(), before)

    def test_chat_appends_readiness_row(self):
        out = self.root / "ledger.json"
        self.export(self.a, out)
        old_text = (self.a / "data/readiness-log.md").read_text()
        L = json.loads(out.read_text())
        # what a chat model writes, using only the fields ledger.md documents
        L["readiness"]["recent"].append({"date": "2027-01-21", "sleep_score": 80, "hrv": 61, "rhr": 50, "energy": 4, "soreness": 3,
                                         "stress_illness": 4, "call": "G", "note": "felt fresh"})
        L["readiness"]["recent"].append({"date": "2027-01-22", "sleep_hours": 7.2, "sleep_score": 80, "hrv": 57, "rhr": 51,
                                         "energy": "4", "soreness": "2 (hamstrings)", "stress_illness": "none", "call": "A",
                                         "note": "short sleep"})
        L["readiness"]["_updated_at"] = "2027-01-22T07:00:00+00:00"
        L["parent_rev"], L["rev"] = L["rev"], L["rev"] + 1
        L["updated_by"] = "claude.ai/test"
        chat = self.root / "chat.json"
        chat.write_text(json.dumps(L, indent=1))
        self.assertEqual(run("ledger.py", "validate", chat).returncode, 0)
        self.import_(self.a, chat, as_of=dt.date(2027, 1, 22))
        new_text = (self.a / "data/readiness-log.md").read_text()
        added = [ln for ln in new_text.splitlines() if ln not in old_text.splitlines()]
        self.assertEqual(added, ["| 2027-01-21 | 80 | 61 | 50 | 4 | 3 | 4 | GREEN | felt fresh |",
                                 "| 2027-01-22 | 7.2 h, 80 | 57 | 51 | 4 | 2 (hamstrings) | none | AMBER | short sleep |"])
        self.assertEqual([ln for ln in new_text.splitlines() if ln not in added], old_text.splitlines())
        cfg = json.loads((self.a / "coach.json").read_text())["ledger"]
        self.assertEqual((cfg["rev"], cfg["parent_rev"]), (2, 1))

    def test_fresh_workspace_keeps_every_value(self):
        """Into a new workspace the structured records render the same cells (prose outside them stays behind)."""
        out = self.root / "ledger.json"
        self.export(self.a, out)
        c = self.root / "c"
        self.assertEqual(run("coach_init.py", c).returncode, 0)
        self.import_(c, out)
        for rel in ("data/athlete/profile.md", "data/plans/zones.md", "data/athlete/portrait.md", "data/progress-board.md",
                    "data/plans/season.md", "data/plans/block-current.md"):
            self.assertEqual(self.table_and_bullets(c / rel), self.table_and_bullets(self.a / rel), rel)
        ra = [ln for ln in (self.a / "data/readiness-log.md").read_text().splitlines() if ln.startswith("| 2027-")]
        rc = [ln for ln in (c / "data/readiness-log.md").read_text().splitlines() if ln.startswith("| 2027-")]
        self.assertEqual(rc, ra)
        portrait = (c / "data/athlete/portrait.md").read_text()
        self.assertIn("- Nurse on rotating shifts; trains before night shifts\n", portrait)
        sj = json.loads((c / "data/plans/season.json").read_text())
        self.assertEqual([r["status"] for r in sj["races"]], ["done", "planned"])

    def test_export_sync_keeps_race_name(self):
        """Goals is the home of tiers and checkpoints only: export syncs those, never the race's own name or date."""
        g = self.a / "data/athlete/goals.md"
        g.write_text(g.read_text().replace("| 1:45:00 | 1:50:00 | 1:55:00 | on the edge", "| 1:44:00 | 1:49:00 | 1:55:00 | stretch bet"))
        r = self.export(self.a, self.root / "ledger.json")
        self.assertIn("synced:", r.stderr)
        race = json.loads((self.a / "data/plans/season.json").read_text())["races"][1]
        self.assertEqual((race["name"], race["date"], race["target"], race["odds"]),
                         ("Riverside Half Marathon", "2027-03-21", "1:49:00", "stretch bet"))

    @staticmethod
    def table_and_bullets(path):
        return [ln for ln in path.read_text().splitlines() if ln.startswith(("|", "- "))]


class Baselines(unittest.TestCase):
    def test_short_log_omits_baselines(self):
        import trends
        rows = trends.norm_readiness(trends.readiness_rows_from_text(
            "| Date | HRV | RHR |\n|---|---|---|\n" + "".join(f"| 2027-01-{d:02d} | 60 | 50 |\n" for d in range(1, 8))))
        self.assertEqual(trends.ledger_baselines(rows, dt.date(2027, 1, 8)), {})


if __name__ == "__main__":
    unittest.main()
