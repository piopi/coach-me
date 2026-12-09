#!/usr/bin/env python3
"""Exercise photos for the week page, from the public free-exercise-db.

    python3 -I scripts/exercise_images.py search "split squat"       # find database ids
    python3 -I scripts/exercise_images.py add Dumbbell_Step_Ups --name "Step-up"
    python3 -I scripts/exercise_images.py check data/plans/weeks/2027-W03.json --fill
    python3 -I scripts/exercise_images.py library                    # rebuild the library file

Source: free-exercise-db by yuhonas (https://github.com/yuhonas/free-exercise-db), released
under the Unlicense (public domain), itself restructured from wrkout/exercises.json. Checked
2026-12-08. Each exercise has an id (e.g. Dumbbell_Step_Ups) and two photos, 0.jpg (start)
and 1.jpg (end).

Photos go into the athlete WORKSPACE, never the skill folder (the skill must stay small and
image-free): data/strength/images/<id>/0.jpg, 1.jpg and meta.json (name, equipment, muscles,
the database's instructions, the plan name). data/strength/exercise-library.md is generated
from those folders by `library` (and after every `add`). In week.json an exercise's `ref` is
its database id; `check --fill` writes the matching `images` paths, relative to the week file.

No network (Gemini web, the Claude API sandbox, a plane): search and add say so and exit 3.
search still works from the cached database copy if one was fetched before. Fallback: keep
the exercise on the page as a text card, its `cue` field holding one or two form cues, with
no `images`; add the photos the next time a session has network.

Exit codes: 0 ok, 1 something is missing (check) or not found, 2 bad usage or no workspace,
3 no network.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True  # keep the skill folder free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
from coachlib import workspace as wsl  # noqa: E402

SKILL_DIR = Path(__file__).resolve().parent.parent
DB_JSON = "https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/dist/exercises.json"
DB_IMG = "https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/exercises/"
SOURCE = "free-exercise-db (https://github.com/yuhonas/free-exercise-db), Unlicense / public domain"
ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,80}$")
PHOTOS = ("0.jpg", "1.jpg")
CACHE_NAME = "free-exercise-db.json"
PHOTO_SPORTS = {"strength", "mobility", "other"}
TIMEOUT = 30

OFFLINE_HELP = ("Fallback: keep the exercise on the week page as a text card: give it a `cue` (one or two "
                "form cues) and no `images`. Add the photos with `add` in the next session that has network.")


class Offline(Exception):
    pass


def fetch(url, timeout=TIMEOUT):
    """GET a URL and return its bytes. Raises Offline when the network is unreachable. Tests patch this."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "endurance-coach/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        raise LookupError(f"{url}: HTTP {e.code}") from e
    except (urllib.error.URLError, OSError) as e:
        raise Offline(f"cannot reach {url.split('/')[2]}: {getattr(e, 'reason', e)}") from e


# ---------- workspace paths ----------

def strength_dir(root):
    cfg = json.loads((root / wsl.CONFIG).read_text())
    rel = cfg.get("paths", {}).get("strength", "data/strength")
    d = (root / rel).resolve()
    if d == SKILL_DIR or SKILL_DIR in d.parents:
        raise wsl.WorkspaceError(f"{d} is inside the skill folder; photos belong in the athlete workspace")
    return d


def images_dir(root):
    return strength_dir(root) / "images"


def has_photos(img_dir, ex_id):
    return all((img_dir / ex_id / n).is_file() for n in PHOTOS)


# ---------- database ----------

def load_db(root, refresh=False):
    """The exercise list: from the network (cached in the workspace), else from the cache."""
    cache = strength_dir(root) / CACHE_NAME
    if cache.is_file() and not refresh:
        return json.loads(cache.read_text())
    try:
        raw = fetch(DB_JSON)
    except Offline:
        if cache.is_file():
            return json.loads(cache.read_text())
        raise
    data = json.loads(raw)
    if not isinstance(data, list):
        raise LookupError("free-exercise-db returned something other than a list of exercises")
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(data))
    return data


def search(db, query, limit=20):
    words = query.lower().split()
    hits = [e for e in db if all(w in (e.get("name", "") + " " + e.get("id", "")).lower() for w in words)]
    return sorted(hits, key=lambda e: (len(e.get("name", "")), e.get("name", "")))[:limit]


def describe(e):
    return f'{e["id"]} | {e.get("name", "")} | {e.get("equipment") or "-"} | {", ".join(e.get("primaryMuscles") or []) or "-"}'


def add(root, ex_id, plan_name="", force=False):
    if not ID_RE.match(ex_id):
        raise ValueError(f"{ex_id!r} is not a database id (letters, digits, _ and - only); use search")
    db = load_db(root)
    entry = next((e for e in db if e.get("id") == ex_id), None)
    if entry is None:
        raise LookupError(f"{ex_id} is not in free-exercise-db; try: search <words>")
    out = images_dir(root) / ex_id
    written = []
    if force or not has_photos(images_dir(root), ex_id):
        rels = [r for r in entry.get("images", []) if Path(r).name in PHOTOS]
        if len(rels) < 2:
            raise LookupError(f"{ex_id} has no start/end photo pair in the database")
        blobs = {}
        for rel in rels[:2]:
            data = fetch(DB_IMG + rel)
            if not data.startswith(b"\xff\xd8"):
                raise LookupError(f"{rel} is not a JPEG; nothing saved")
            blobs[Path(rel).name] = data
        out.mkdir(parents=True, exist_ok=True)
        for name, data in blobs.items():
            (out / name).write_bytes(data)
            written.append(out / name)
    meta_path = out / "meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.is_file() else {}
    meta.update({
        "id": ex_id, "name": entry.get("name", ex_id), "plan_name": plan_name or meta.get("plan_name") or entry.get("name", ex_id),
        "equipment": entry.get("equipment"), "primary_muscles": entry.get("primaryMuscles") or [],
        "instructions": entry.get("instructions") or [], "source": SOURCE,
    })
    out.mkdir(parents=True, exist_ok=True)
    meta_path.write_text(json.dumps(meta, indent=2) + "\n")
    write_library(root)
    return written, meta


# ---------- library ----------

LIBRARY_HEAD = """# Exercise library

Generated by `exercise_images.py library` from `data/strength/images/*/meta.json`; edit the plan
name with `add <id> --name "..."`, not here. In week.json an exercise's `ref` is its id.

Photos: {source}. 0.jpg is the start position, 1.jpg the end.

| Plan name | id | Equipment | Primary muscles | Photos |
|---|---|---|---|---|
"""


def library_rows(root):
    img = images_dir(root)
    rows = []
    if img.is_dir():
        for d in sorted(p for p in img.iterdir() if p.is_dir()):
            meta = {}
            if (d / "meta.json").is_file():
                try:
                    meta = json.loads((d / "meta.json").read_text())
                except ValueError:
                    meta = {}
            photos = "yes" if has_photos(img, d.name) else "missing"
            cell = lambda s: str(s or "-").replace("|", "/")  # noqa: E731
            rows.append(f"| {cell(meta.get('plan_name') or d.name)} | {d.name} | {cell(meta.get('equipment'))} | "
                        f"{cell(', '.join(meta.get('primary_muscles') or []))} | {photos} |")
    return rows


def write_library(root):
    path = strength_dir(root) / "exercise-library.md"
    rows = library_rows(root)
    body = LIBRARY_HEAD.format(source=SOURCE) + ("\n".join(rows) + "\n" if rows else "")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body)
    return path, len(rows)


# ---------- check ----------

def check_week_json(root, week_path, fill=False):
    """Problems for each photo-capable exercise in a week.json; with fill, write the images paths."""
    week = json.loads(week_path.read_text())
    img = images_dir(root)
    problems, filled = [], 0
    for day in week.get("days", []):
        for s in day.get("sessions", []):
            for i, e in enumerate(s.get("exercises", []), 1):
                where = f"{day.get('date', '?')} {s.get('title', s.get('id', '?'))} #{i} {e.get('name', '?')}"
                ref = e.get("ref")
                if not ref:
                    if s.get("sport") in PHOTO_SPORTS and not e.get("images") and not e.get("cue"):
                        problems.append(("NO-REF", where, "give it a `ref` (database id from search), or a `cue` to show it as a text card"))
                    continue
                if not has_photos(img, ref):
                    problems.append(("MISSING", where, f"no photos for {ref}; run: add {ref}"))
                    continue
                if fill:
                    rel = [os.path.relpath(img / ref / n, week_path.resolve().parent).replace(os.sep, "/") for n in PHOTOS]
                    if e.get("images") != rel:
                        e["images"] = rel
                        filled += 1
    if fill and filled:
        week_path.write_text(json.dumps(week, indent=2, ensure_ascii=False) + "\n")
    return problems, filled


def check_html(root, page):
    ids = sorted(set(re.findall(r'data-exercise="([^"]+)"', page.read_text())))
    img = images_dir(root)
    return [("MISSING", i, f"no photos for {i}; run: add {i}") for i in ids if not has_photos(img, i)]


# ---------- CLI ----------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace", help="athlete workspace (default: $COACH_WORKSPACE or the nearest parent with coach.json)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("search", help="find exercise ids by words in the name")
    p.add_argument("query", nargs="+")
    p.add_argument("--limit", type=int, default=20, help="most results to print (default 20)")
    p.add_argument("--refresh", action="store_true", help="re-download the database instead of using the cached copy")
    p = sub.add_parser("add", help="download an exercise's two photos into the workspace and update the library")
    p.add_argument("id", help="database id from search, e.g. Dumbbell_Step_Ups")
    p.add_argument("--name", default="", help="the name the plan uses, e.g. 'Step-up'")
    p.add_argument("--force", action="store_true", help="download again even if the photos exist")
    p = sub.add_parser("check", help="list exercises on a week.json or week page that have no photos")
    p.add_argument("file", help="a week.json, or a rendered week page (.html)")
    p.add_argument("--fill", action="store_true", help="week.json only: write each exercise's images paths from its ref")
    sub.add_parser("library", help="regenerate data/strength/exercise-library.md from the downloaded photos")
    a = ap.parse_args(argv)

    try:
        root = wsl.find(explicit=a.workspace)
        strength_dir(root)
    except (wsl.WorkspaceError, ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    try:
        if a.cmd == "search":
            db = load_db(root, refresh=a.refresh)
            hits = search(db, " ".join(a.query), a.limit)
            if not hits:
                print(f"no exercise matches {' '.join(a.query)!r}; try fewer or other words (e.g. 'lunge', 'calf')")
                return 1
            print("id | name | equipment | primary muscles")
            for e in hits:
                print(describe(e))
            return 0
        if a.cmd == "add":
            written, meta = add(root, a.id, a.name, a.force)
            state = f"downloaded {len(written)} photo(s)" if written else "photos already present"
            print(f"{meta['plan_name']} -> {a.id}: {state} in {images_dir(root) / a.id}")
            return 0
        if a.cmd == "library":
            path, n = write_library(root)
            print(f"{path} ({n} exercises)")
            return 0
        # check
        f = Path(a.file)
        if not f.is_file():
            print(f"error: {f} not found", file=sys.stderr)
            return 2
        if f.suffix.lower() in (".html", ".htm"):
            if a.fill:
                print("error: --fill works on week.json only", file=sys.stderr)
                return 2
            problems, filled = check_html(root, f), 0
        else:
            try:
                problems, filled = check_week_json(root, f, a.fill)
            except ValueError as e:
                print(f"error: {f} is not valid JSON: {e}", file=sys.stderr)
                return 2
        for kind, where, fix in problems:
            print(f"{kind}: {where}: {fix}")
        if filled:
            print(f"filled images for {filled} exercise(s) in {f}")
        if problems:
            print(f"{len(problems)} exercise(s) without photos. No network? {OFFLINE_HELP}")
            return 1
        print(f"OK: every exercise in {f} has photos")
        return 0
    except Offline as e:
        print(f"offline: {e}. Photos cannot be fetched here. {OFFLINE_HELP}", file=sys.stderr)
        return 3
    except (LookupError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
