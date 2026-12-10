#!/usr/bin/env python3
"""Format check for daily training logs, so weekly reviews and the Ledger don't silently miscount.

    python3 -I scripts/log_lint.py [log files...]
    python3 -I scripts/log_lint.py --days 28

With no files, checks every log dated in the last 14 days (or --days N). Each "## Workout:"
section must have:
  - a type naming the sport: Run, Trail Run, Swim, Ride, Bike, Hike, Walk, Strength, Mobility or Other
  - "- **Distance:** <n> km" (or mi / m) for Run, Trail Run, Swim, Ride/Bike, Hike, Walk
  - "- **Moving Time:** H:MM:SS" (every type; Strength needs only this)
  - "- **Avg HR:** <n> bpm" for Run, Trail Run, Ride/Bike, Hike, Walk; with no HR source (phone-only,
    no strap, feel-only athlete) write "n/a" with an optional note: "- **Avg HR:** n/a (phone only)"
  - a non-empty "### Coach Analysis"
  - the footer "*Activity ID: <source>_<id>*"
A "# Training Log: YYYY-MM-DD" header is optional; when present it must match the file name.
A day file with no workout is fine when it carries "## Readiness" or "## Decisions" table rows (a
chat on a cloud folder writes them there; references/storage/workspace.md, Day rows).
Prints "<path>: <workout>: <problem>" per problem and exits 1, else "OK: N logs, M workouts" and 0.
Exit 2: bad usage or no workspace (only needed when no files are given).
"""
import argparse
import datetime as dt
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # keep the skill folder free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
from coachlib import workspace as wsl  # noqa: E402


def lint_file(path):
    problems = []
    try:
        header, entries = wsl.parse_day(path)
        day_rows = wsl.day_row_sections(Path(path).read_text())
    except (OSError, UnicodeDecodeError) as e:
        return [f"{path}: cannot read ({e})"], 0
    fdate = wsl.file_date(path)
    if fdate is None:
        problems.append(f"{path}: file name must start with YYYY-MM-DD")
    if header and fdate and header != fdate:
        problems.append(f"{path}: header date {header} doesn't match the file name")
    if not entries and not day_rows:
        problems.append(f'{path}: no "## Workout:" section (nor Readiness / Decisions rows)')
    for n, e in enumerate(entries, 1):
        where = f"{path}: workout {n} ({e['type'] or 'untitled'})"
        text = e["text"]
        sport = e["sport"]
        if sport is None:
            problems.append(f'{where}: type "{e["type"]}" names no sport (use Run, Trail Run, Swim, Ride, Bike, Hike, Walk, Strength, Mobility or Other)')
        if sport in wsl.NEEDS_DISTANCE and e["distance_km"] is None:
            hint = " (unit must be km, mi or m)" if wsl.DIST_LINE_RE.search(text) else ""
            problems.append(f'{where}: missing or unparseable "- **Distance:** <n> km"{hint}')
        if e["moving_s"] is None or e["moving_s"] <= 0:
            problems.append(f'{where}: missing or unparseable "- **Moving Time:** H:MM:SS"')
        if sport in wsl.NEEDS_HR and e["avg_hr"] is None and not e["hr_na"]:
            problems.append(f'{where}: missing "- **Avg HR:** <n> bpm" (write "n/a (why)" if there is no HR source)')
        if e["analysis"] is None:
            problems.append(f'{where}: no "### Coach Analysis" section')
        elif not e["analysis"]:
            problems.append(f'{where}: "### Coach Analysis" is empty')
        if e["activity_id"] is None:
            if wsl.ANY_ID_LINE_RE.search(text):
                problems.append(f'{where}: footer must be "*Activity ID: <source>_<id>*", e.g. *Activity ID: strava_123*')
            else:
                problems.append(f'{where}: no "*Activity ID: <source>_<id>*" footer')
    return problems, len(entries)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 2)[2],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--workspace")
    a = ap.parse_args(argv)
    if a.files:
        paths = [Path(f) for f in a.files]
        missing = [p for p in paths if not p.is_file()]
        if missing:
            print("error: no such file: " + ", ".join(map(str, missing)), file=sys.stderr)
            return 2
    else:
        try:
            ws = wsl.Workspace(wsl.find(explicit=a.workspace))
        except wsl.WorkspaceError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        cutoff = (ws.today() - dt.timedelta(days=a.days)).isoformat()
        paths = [p for p in ws.logs() if (wsl.file_date(p) or "") >= cutoff]
    bad, workouts = [], 0
    for p in paths:
        probs, n = lint_file(p)
        bad += probs
        workouts += n
    for line in bad:
        print(line)
    if bad:
        print(f"FIX: {len(bad)} problem(s); summaries and the Ledger skip or miscount these entries", file=sys.stderr)
        return 1
    print(f"OK: {len(paths)} logs, {workouts} workouts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
