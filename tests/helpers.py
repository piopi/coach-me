"""Shared test helpers: paths, running scripts, and a populated sample workspace (fictional athlete)."""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ inside the skill folder

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "endurance-coach"
SCRIPTS = SKILL / "scripts"
EXAMPLE_WEEK = SKILL / "templates" / "examples" / "week.example.json"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

AS_OF = dt.date(2027, 1, 20)  # Wednesday of the example week (2027-W03)

# season.json of the sample workspace: the single home of blocks and races (b3 is planned, in the future)
SEASON_JSON = {
    "schema_version": "1.0", "id": "season-2027", "year": 2027,
    "races": [{"id": "spring-half", "name": "Spring half marathon", "date": "2027-03-21", "sport": "run",
               "distance_km": 21.0975, "priority": "A", "status": "planned", "dream": "1:45:00", "target": "1:50:00",
               "floor": "1:55:00"}],
    "blocks": [
        {"id": "b1", "name": "Base", "phase": "base", "start": "2026-11-02", "end": "2026-12-27", "purpose": "Aerobic base",
         "exit_criteria": ["30 km weeks", "long run 14 km"], "status": "done", "exit_result": "hit: 30 km weeks reached"},
        {"id": "b2", "name": "Build", "phase": "build", "start": "2026-12-28", "end": "2027-02-21",
         "purpose": "Threshold and long run", "exit_criteria": ["3 x 10 min at threshold"], "status": "active"},
        {"id": "b3", "name": "Peak", "phase": "peak", "start": "2027-02-22", "end": "2027-03-14",
         "purpose": "Race-specific work", "exit_criteria": ["2 x 5 km at race pace"], "status": "planned"},
    ],
}


def run(script, *args, cwd=None, env=None):
    """Run a script the way agents do: python3 -I <script> args. Returns CompletedProcess."""
    return subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / script), *map(str, args)],
                          capture_output=True, text=True, cwd=cwd, env=env)


def log_entry(sport_heading, km, secs, hr, activity_id, analysis="Easy aerobic run, on target.", extra=""):
    h, rem = divmod(secs, 3600)
    lines = [f"## Workout: {sport_heading}"]
    if km is not None:
        lines.append(f"- **Distance:** {km} km")
    lines.append(f"- **Moving Time:** {h}:{rem // 60:02d}:{rem % 60:02d}")
    lines.append(f"- **Avg HR:** {hr} bpm" if hr else "- **Avg HR:** n/a")
    if extra:
        lines.append(extra)
    lines += ["", "### Coach Analysis", analysis, "", f"*Activity ID: {activity_id}*", ""]
    return "\n".join(lines)


def write_log(ws_root, date, *entries):
    p = Path(ws_root) / "data" / "training-log" / date[:4] / date[5:7] / f"{date}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"# Training Log: {date}\n\n" + "\n".join(entries))
    return p


def make_workspace(root):
    """Create and fill a workspace for a fictional athlete. Returns its Path."""
    from coach_init import init
    root = Path(root)
    init(root, name="Robin", units="metric", timezone="Europe/Lisbon", connector="strava",
         method="default-pyramidal", modules=("road", "strength"), today=dt.date(2026, 10, 1), last_step=9, complete=True)
    d = root / "data"
    prof = (d / "athlete/profile.md").read_text()
    for k, v in (("Birth year", "1990"), ("Sports", "run; strength"), ("Max HR", "188"), ("Resting HR baseline", "52"),
                 ("Experience (years)", "4"), ("Experience level", "regular"), ("Available days", "Tue; Wed; Thu; Sat; Sun"),
                 ("Long day", "Sun"), ("Hours per week", "5.5"), ("Max weekday (min)", "60"),
                 ("Fixed sessions", "Tue 18:30 club run; Sat parkrun"), ("Life load (1-5)", "3 (2027-01-17)")):
        prof = prof.replace(f"- **{k}:**\n", f"- **{k}:** {v}\n")
    (d / "athlete/profile.md").write_text(prof)
    goals = (d / "athlete/goals.md").read_text().rstrip("\n") + (
        "\n| spring-half | Spring half marathon | race | A | 2027-03-21 | run | 21.0975 | 1:45:00 | 1:50:00 | 1:55:00 | on the edge"
        " | 2027-02-14 10k test = 50:00 (pending) |\n")
    (d / "athlete/goals.md").write_text(goals)
    zones = (d / "plans/zones.md").read_text().replace(
        "|---|---|---|---|---|---|\n",
        "|---|---|---|---|---|---|\n| Z1 Recovery | very easy | 100-130 | 6:40-7:20 | | |\n"
        "| Z2 Easy | easy, chatty | 131-150 | 6:00-6:40 | | |\n| Z4b Threshold | hard, sustainable | 165-172 | 4:55-5:05 | | |\n", 1)
    zones = zones.replace("- **Anchor type:**", "- **Anchor type:** threshold pace").replace(
        "- **Tested on:**", "- **Tested on:** 2026-12-12")
    (d / "plans/zones.md").write_text(zones)
    (d / "plans/season.md").write_text((d / "plans/season.md").read_text().rstrip("\n") +
                                       "\n| b1 | Base | 2026-11-02 | 2026-12-27 | Aerobic base | 30 km weeks; long run 14 km | done | met |"
                                       "\n| b2 | Build | 2026-12-28 | 2027-02-21 | Threshold and long run | 3 x 10 min at threshold | active | |\n")
    (d / "plans/season.json").write_text(json.dumps(SEASON_JSON, indent=2) + "\n")
    blk = (d / "plans/block-current.md").read_text()
    for k, v in (("ID", "b2"), ("Block", "Build"), ("Start", "2026-12-28"), ("End", "2027-02-21"), ("Purpose", "Threshold and long run")):
        blk = blk.replace(f"- **{k}:**\n", f"- **{k}:** {v}\n")
    blk = blk.replace("| Day | Session |\n|---|---|\n", "| Day | Session |\n|---|---|\n| Tue | threshold |\n| Sun | long run |\n")
    (d / "plans/block-current.md").write_text(blk)
    rl = (d / "readiness-log.md").read_text().rstrip("\n")
    for i in range(35):
        day = AS_OF - dt.timedelta(days=34 - i)
        rl += f"\n| {day} | {70 + i % 10} | {60 + i % 7} | {50 + i % 4} | 4 | none | none | {'GREEN' if i % 5 else 'AMBER'} | |"
    (d / "readiness-log.md").write_text(rl + "\n")
    dl = (d / "decisions-log.md").read_text().replace(
        "|---|---|---|---|---|---|---|---|\n",
        "|---|---|---|---|---|---|---|---|\n"
        "| dec_20261228_1 | 2026-12-28 | Start the build block | base exit criteria met | coach | missed long runs | 2027-01-25 | active |\n"
        "| dec_20261101_1 | 2026-11-01 | Default pyramidal method | no method named | coach | athlete names one | | closed |\n", 1)
    (d / "decisions-log.md").write_text(dl)
    pb = (d / "progress-board.md").read_text().replace("- **Next test:**", "- **Next test:** 2027-02-14").replace(
        "|---|---|---|---|---|---|---|---|---|\n",
        "|---|---|---|---|---|---|---|---|---|\n| easy-hr | HR at 6:20/km | flat 30 min | 3 bpm | 150 | 146 | 145 | down | 2027-02-14 |\n", 1)
    (d / "progress-board.md").write_text(pb.rstrip("\n") + "\n- 2027-01-10: first 16 km long run\n")
    (d / "athlete/portrait.md").write_text((d / "athlete/portrait.md").read_text().replace(
        "## Story\n", "## Story\n\nStarted running four years ago to clear their head after work.\n").replace(
        "## Loves\n", "## Loves\n\n- trail mornings\n- the club run\n"))
    # ~11 weeks of logs
    n = 0
    for i in range(80):
        day = AS_OF - dt.timedelta(days=79 - i)
        if day.weekday() in (1, 3, 6):
            n += 1
            km = 14 if day.weekday() == 6 else 8
            write_log(root, day.isoformat(),
                      log_entry("Easy Run" if day.weekday() != 1 else "Threshold Run", km, km * 370, 145, f"strava_{1000 + n}",
                                extra="- **Quality score:** 8" if day.weekday() == 1 else ""))
        elif day.weekday() == 4:
            write_log(root, day.isoformat(), log_entry("Strength", None, 2400, None, f"strava_{5000 + i}",
                                                      analysis="Full-body strength, all sets at RIR 2."))
    week = json.loads(EXAMPLE_WEEK.read_text())
    (d / "plans/weeks/2027-W03.json").write_text(json.dumps(week, indent=2) + "\n")
    (d / "plans/weeks/2027-W03.md").write_text("# Week 2027-W03\n\n- **Status:** confirmed\n")
    return root
