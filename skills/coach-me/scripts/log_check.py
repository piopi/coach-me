#!/usr/bin/env python3
"""Duplicate guard for daily training logs. Run it before writing any activity.

    python3 -I scripts/log_check.py <YYYY-MM-DD> <activity_id> <distance_km>
    python3 -I scripts/log_check.py --scan

<activity_id> is "<source>_<id>" (strava_123, garmin_987, coros_555, manual_2027-01-19a), the same
key that ends each log entry as "*Activity ID: <source>_<id>*".

Prints "DUPLICATE <path> (...)" and exits 1 when:
  - any log already holds that activity ID, or
  - the same day already has an entry from a different source with a distance within
    3% / 0.1 km (the same session synced through two platforms).
Two activities from the same source with different IDs are never duplicates.
Otherwise prints the day file to write to (data/training-log/YYYY/MM/YYYY-MM-DD.md; append a new
"## Workout:" section if it exists) and exits 0.

--scan lists activity IDs that appear more than once (exit 1 if any).
Finds the workspace from --workspace, $COACH_WORKSPACE or the nearest coach.json above cwd.
Exit codes: 0 ok, 1 duplicate found, 2 bad usage or no workspace.
"""
import argparse
import datetime as dt
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.dont_write_bytecode = True  # keep the skill folder free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
from coachlib import workspace as wsl  # noqa: E402

ID_ARG_RE = re.compile(r"^[a-z][a-z0-9]*_[A-Za-z0-9_.:-]+$")


def scan(ws):
    seen = defaultdict(list)
    for e in wsl.all_entries(ws):
        if e["activity_id"]:
            seen[e["activity_id"]].append(e["path"])
    dupes = {k: v for k, v in seen.items() if len(v) > 1}
    for aid, paths in sorted(dupes.items()):
        print(f"DUPLICATE {aid}: " + ", ".join(paths))
    if not dupes:
        print("No duplicate activity IDs.")
    return 1 if dupes else 0


def check(ws, date, activity_id, distance_km):
    source = activity_id.split("_", 1)[0]
    for e in wsl.all_entries(ws):
        if e["activity_id"] == activity_id:
            print(f"DUPLICATE {e['path']} (same activity ID {activity_id})")
            return 1
    day_file = ws.log_dir_for(date) / f"{date}.md"
    if day_file.exists() and distance_km > 0:
        for e in wsl.parse_day(day_file)[1]:
            if e["source"] == source or e["distance_km"] is None:
                continue
            if abs(e["distance_km"] - distance_km) <= max(0.1, 0.03 * distance_km):
                print(f"DUPLICATE {day_file} (same day, {e['distance_km']:g} km from {e['source'] or 'unknown source'})")
                return 1
    print(day_file)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 2)[2],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("date", nargs="?")
    ap.add_argument("activity_id", nargs="?")
    ap.add_argument("distance_km", nargs="?", type=float)
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--workspace")
    a = ap.parse_args(argv)
    try:
        ws = wsl.Workspace(wsl.find(explicit=a.workspace))
    except wsl.WorkspaceError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.scan:
        return scan(ws)
    if a.distance_km is None:
        ap.print_usage(sys.stderr)
        print("error: give <YYYY-MM-DD> <source>_<id> <distance_km> (0 for strength), or --scan", file=sys.stderr)
        return 2
    try:
        dt.date.fromisoformat(a.date)
    except ValueError:
        print(f"error: {a.date!r} is not a date like 2027-01-19", file=sys.stderr)
        return 2
    if not ID_ARG_RE.match(a.activity_id):
        print(f"error: activity id {a.activity_id!r} must be <source>_<id>, e.g. strava_12345678", file=sys.stderr)
        return 2
    return check(ws, a.date, a.activity_id, a.distance_km)


if __name__ == "__main__":
    sys.exit(main())
