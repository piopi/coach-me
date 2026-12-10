#!/usr/bin/env python3
"""Create an athlete workspace from templates/workspace/. Run it at onboarding's FIRST save, with
whatever is known so far; every detail is optional and can be filled in the files later.

    python3 -I scripts/coach_init.py DIR
    python3 -I scripts/coach_init.py DIR --name Alex --units metric --tz Europe/Paris \\
        --connector strava --method default-pyramidal --modules road,strength --last-step 2

Writes coach.json (with an onboarding block {status, last_step, updated_at}), coach-card.md (the
athlete's portable card: Bio, Preferences, Setup, Personal rules, What works for me; Setup mirrors coach.json), AGENTS.md
and the data/ tree (athlete/, plans/ with season.md and season.json, races/, training-log/, readiness, decisions
and progress logs). Refuses to
touch a folder that already has coach.json or data/: an existing workspace is never overwritten.
Later steps change coach.json with workspace_tool.py set (e.g. onboarding.last_step=5, and
onboarding.status=complete at the end); --complete here only suits a workspace created in one go.
Use the athlete's first name only.

Exit codes: 0 created, 1 refused (workspace exists), 2 bad arguments.
"""
import argparse
import datetime as dt
import json
import re
import shutil
import sys
import uuid
from pathlib import Path

sys.dont_write_bytecode = True  # keep the skill folder free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
from coachlib import TEMPLATES  # noqa: E402

# Where the coach runs: terminal agents, and the chat apps whose code sandbox can run this script
# (claude.ai, ChatGPT, Gemini on the web), so a zip built there records its surface too.
SURFACES = ["claude-code", "codex", "gemini-cli", "cursor", "other-terminal", "claude-ai", "chatgpt", "gemini-web"]
CONNECTORS = ["strava", "garmin", "coros", "polar", "suunto", "wahoo", "apple-health", "intervals-icu", "files", "manual", "none"]
PUSH_CAPABLE = {"garmin", "coros", "intervals-icu"}
MODULES = ["road", "trail", "triathlon", "bike", "swim", "strength"]
STORAGE = ["workspace", "workspace+ledger"]
# Where the coaching folder lives: <place>:<path>. local = this computer; the chat surfaces' file stores
# (references/storage/chat-stores.md) use google-drive, onedrive, dropbox, box, notion, github or other.
LOCATION_RE = re.compile(r"[a-z][a-z0-9-]*:[^\"\\\n]*")


def csv_list(allowed):
    def parse(text):
        items = [x.strip() for x in text.split(",") if x.strip()]
        bad = [x for x in items if x not in allowed]
        if bad:
            raise argparse.ArgumentTypeError(f"unknown {', '.join(bad)} (choose from {', '.join(allowed)})")
        return items
    return parse


def render(text, values):
    out = text
    for k, v in values.items():
        out = out.replace("{{" + k + "}}", v)
    left = re.findall(r"\{\{(\w+)\}\}", out)
    if left:
        raise RuntimeError(f"template placeholders without a value: {sorted(set(left))}")
    return out


def init(target, name="", units="metric", timezone="UTC", surface="claude-code", connector="none",
         method="", method_chosen_by="coach", modules=("road",), storage="workspace", today=None,
         last_step=0, complete=False, storage_location=None):
    target = Path(target)
    if (target / "coach.json").exists() or (target / "data").exists():
        raise FileExistsError(f"{target} already holds a workspace (coach.json or data/ exists); "
                              "nothing was changed. Pick another folder or work in this one.")
    src = TEMPLATES / "workspace"
    location = storage_location or f"local:{target.resolve().as_posix()}/"
    if not LOCATION_RE.fullmatch(location):
        raise ValueError(f"storage location {location!r} must look like local:<path> or google-drive:coach-me/")
    values = {
        "athlete_name": name, "units": units, "timezone": timezone, "surface": surface,
        "connector": connector, "watch_push": "true" if connector in PUSH_CAPABLE else "false",
        "method": method, "method_chosen_by": method_chosen_by, "modules_json": json.dumps(list(modules)),
        "storage": storage, "storage_location": location, "created": (today or dt.date.today()).isoformat(),
        "season_year": str((today or dt.date.today()).year), "ledger_id": str(uuid.uuid4()),
        "onboarding_status": "complete" if complete else "in_progress", "last_step": str(int(last_step)),
        "now": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
    }
    target.mkdir(parents=True, exist_ok=True)
    written = []
    for path in sorted(src.rglob("*")):
        rel = path.relative_to(src)
        dest = target / rel
        if path.is_dir():
            dest.mkdir(parents=True, exist_ok=True)
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix in (".md", ".json"):
            dest.write_text(render(path.read_text(), values))
        else:
            shutil.copyfile(path, dest)
        written.append(dest)
    json.loads((target / "coach.json").read_text())  # the rendered config must parse
    return written


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 2)[2],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir", help="workspace folder to create (may exist if empty of coach.json and data/)")
    ap.add_argument("--name", default="", help="athlete's first name")
    ap.add_argument("--units", choices=["metric", "imperial"], default="metric")
    ap.add_argument("--tz", "--timezone", dest="timezone", default="UTC", help="IANA timezone, e.g. Europe/Lisbon")
    ap.add_argument("--surface", choices=SURFACES, default="claude-code",
                    help="where the coach runs: a terminal agent, or a chat app's code sandbox (claude-ai, chatgpt, gemini-web)")
    ap.add_argument("--connector", choices=CONNECTORS, default="none", help="none = feel-only or not chosen yet")
    ap.add_argument("--method", default="", help="method file name in references/methods/ (empty until step 6)")
    ap.add_argument("--method-chosen-by", choices=["athlete", "coach"], default="coach")
    ap.add_argument("--modules", type=csv_list(MODULES), default=["road"], help=f"comma list of {', '.join(MODULES)}")
    ap.add_argument("--storage", choices=STORAGE, default="workspace")
    ap.add_argument("--storage-location", help="where the folder lives, <place>:<path> (default local:<DIR>/); "
                    "e.g. google-drive:coach-me/ when it is a synced cloud folder")
    ap.add_argument("--last-step", type=int, default=0, choices=range(0, 10), help="last completed onboarding step (0-9)")
    ap.add_argument("--complete", action="store_true", help="mark onboarding complete")
    a = ap.parse_args(argv)
    if a.name and not re.fullmatch(r"[^\s/\\{}\"]{1,40}", a.name):
        print("error: --name takes a first name only (no spaces, slashes or braces)", file=sys.stderr)
        return 2
    try:
        from zoneinfo import ZoneInfo
        ZoneInfo(a.timezone)
    except Exception:
        print(f"error: unknown timezone {a.timezone!r}; use an IANA name like Europe/London", file=sys.stderr)
        return 2
    try:
        written = init(a.dir, a.name, a.units, a.timezone, a.surface, a.connector, a.method,
                       a.method_chosen_by, a.modules, a.storage,
                       last_step=a.last_step or (9 if a.complete else 0), complete=a.complete,
                       storage_location=a.storage_location)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except FileExistsError as e:
        print(f"refused: {e}", file=sys.stderr)
        if a.complete or a.last_step:
            print("To record onboarding progress in an existing workspace: python3 -I scripts/workspace_tool.py set "
                  "onboarding.status=complete (or onboarding.last_step=N)", file=sys.stderr)
        return 1
    root = Path(a.dir).resolve()
    who = f" for {a.name}" if a.name else ""
    print(f"Created workspace{who} at {root} ({len(written)} files), onboarding "
          f"{'complete' if a.complete else f'in progress after step {a.last_step}'}")
    if not a.complete:
        print("Next: write what onboarding learned into data/ (record map: references/storage/index.md) and "
              "record each finished step: workspace_tool.py set onboarding.last_step=N.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
