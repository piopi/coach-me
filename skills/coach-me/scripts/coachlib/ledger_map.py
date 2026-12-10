"""Mechanical mapping between an athlete workspace and Athlete Ledger sections.

read_workspace(ws, as_of) -> dict of sections (no envelope)
write_workspace(ws, sections) -> list of files changed

Each workspace record has a fixed, parseable shape (templates/workspace/): "- **Key:** value"
bullets, pipe tables with known first headers, and "## Section" blocks. Prose outside those
shapes stays in the workspace and is not exported (the Ledger is facts, not prose).
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

from . import season_model as sm
from . import week_model as wm
from . import workspace as wsl

RECENT_DAYS = 28
LOAD_WEEKS = 16
ROLLUPS_FILE = "rollups.json"  # in the training-log folder: history imported from a Ledger, weeks with no logs
NO_ANALYSIS = "Imported from the Athlete Ledger; no analysis carried over."
SPORT_HEADING = {"run": "Run", "trail_run": "Trail Run", "bike": "Ride", "swim": "Swim", "hike": "Hike",
                 "walk": "Walk", "strength": "Strength", "mobility": "Mobility", "other": "Other"}
CALL = {"GREEN": "G", "AMBER": "A", "RED": "R", "G": "G", "A": "A", "R": "R"}
CALL_WORD = {"G": "GREEN", "A": "AMBER", "R": "RED"}


# Legacy free-text exit results -> season.schema's `hit|partial|missed|cut` (+ optional ": note").
# Longest phrases first so "not met" wins over "met" and "partly met" over "met".
EXIT_WORDS = (("partially met", "partial"), ("partly met", "partial"), ("not met", "missed"), ("not achieved", "missed"),
              ("partially", "partial"), ("partly", "partial"), ("partial", "partial"), ("achieved", "hit"),
              ("passed", "hit"), ("met", "hit"), ("hit", "hit"), ("failed", "missed"), ("missed", "missed"),
              ("stopped", "cut"), ("injured", "cut"), ("cut", "cut"))
EXIT_RESULT_RE = re.compile(r"^(hit|partial|missed|cut)(: .+)?$")


def normalize_exit_result(value):
    """(value, warning): a valid exit_result unchanged, a common word mapped ('met' -> 'hit',
    'not met: long run short' -> 'missed: long run short'), anything else kept as 'partial: <original>' with a warning."""
    if value in (None, "") or EXIT_RESULT_RE.match(value):
        return value, None
    text = value.strip()
    low = text.lower()
    for phrase, word in EXIT_WORDS:
        if low == phrase or (low.startswith(phrase) and not low[len(phrase)].isalnum()):
            note = text[len(phrase):].lstrip(" :;,.-\u2013\u2014").strip()
            return (f"{word}: {note}" if note else word)[:300], None
    out = f"partial: {text}"[:300]
    return out, f"exit_result {value!r} is not hit/partial/missed/cut; imported as {out!r}"


# ---------- small converters ----------

def none_if_empty(s):
    s = (s or "").strip()
    return s or None


def split_list(s):
    return [x.strip() for x in (s or "").split(";") if x.strip()]


def join_list(items):
    return "; ".join(items or [])


def num(s):
    """'7' -> 7, '7.0' -> 7.0 (a float stays a float so '7.0' renders back as '7.0'), anything else -> None."""
    s = (s or "").strip()
    if not re.fullmatch(r"-?\d+(\.\d+)?", s):
        return None
    return float(s) if "." in s else int(s)


def fmt_num(x):
    """Inverse of num: 7 -> '7', 7.0 -> '7.0', 21.0975 -> '21.0975'."""
    if x is None:
        return ""
    return repr(float(x)) if isinstance(x, float) else str(x)


def fmt_g(x):
    """Computed numbers (log distances, rollups): 16.0 -> '16'."""
    return "" if x is None else f"{x:g}" if isinstance(x, float) else str(x)


def km_to_m(km):
    """Kilometres -> metres without losing digits: 10 -> 10000, 21.0975 -> 21097.5."""
    if km is None:
        return None
    m = round(km * 1000, 3)
    return int(m) if float(m).is_integer() else m


def m_to_km(m):
    """Inverse of km_to_m: 10000 -> 10, 21097.5 -> 21.0975."""
    if m is None:
        return None
    km = round(m / 1000, 6)
    return int(km) if float(km).is_integer() else km


def value_with_date(s):
    """'72.4 (2027-01-10)' -> (72.4, '2027-01-10')."""
    m = re.fullmatch(r"\s*(-?[\d.]+)\s*(?:\((\d{4}-\d{2}-\d{2})\))?\s*", s or "")
    return (num(m.group(1)), m.group(2)) if m else (None, None)


def fmt_value_with_date(v, d):
    if v is None:
        return ""
    return f"{fmt_num(v)} ({d})" if d else fmt_num(v)


def clock(s):
    m = re.fullmatch(r"\s*(?:(\d+):)?(\d{1,2}):(\d{2})\s*", s or "")
    if not m:
        return None
    return int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3))


def fmt_mss(sec):
    if sec is None:
        return ""
    sec = int(round(sec))
    return f"{sec // 60}:{sec % 60:02d}"


OPEN_LOW = re.compile(r"^(?:<=|≤|<|up to)\s*(.+)$")
OPEN_HIGH = re.compile(r"^(?:>=|≥|>)\s*(.+)$|^(.+?)\s*\+$")


def rng(s, parse=num):
    """'120-140' -> (120, 140); '<= 131' -> (None, 131); '>= 173' -> (173, None); '5:30-6:00' with parse=clock;
    '' -> (None, None). A cell that doesn't parse gives (None, None): callers warn (read_zones)."""
    s = (s or "").strip()
    if not s:
        return None, None
    if m := OPEN_LOW.match(s):
        return None, parse(m.group(1).strip())
    if m := OPEN_HIGH.match(s):
        return parse((m.group(1) or m.group(2)).strip()), None
    parts = [p.strip() for p in s.split("-", 1)] if "-" in s else [s, s]
    return parse(parts[0]), parse(parts[1])


def fmt_rng(lo, hi, fmt=fmt_num):
    """Inverse of rng; open ends are written as paces.py zones prints them: '<= 131', '>= 173'."""
    if lo is None and hi is None:
        return ""
    if lo is None:
        return f"<= {fmt(hi)}"
    if hi is None:
        return f">= {fmt(lo)}"
    return fmt(lo) if lo == hi else f"{fmt(lo)}-{fmt(hi)}"


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")[:40] or "item"


def mtime_iso(path):
    p = Path(path)
    if not p.exists():
        return None
    return dt.datetime.fromtimestamp(p.stat().st_mtime, dt.timezone.utc).replace(microsecond=0).isoformat()


def read(path):
    p = Path(path)
    return p.read_text() if p.exists() else ""


def get_section(text, title):
    m = re.search(rf"^## {re.escape(title)}[ \t]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1).strip() if m else ""


def set_section(text, title, body):
    body = (body or "").strip()
    block = f"## {title}\n\n{body}\n\n" if body else f"## {title}\n\n"
    pat = re.compile(rf"^## {re.escape(title)}[ \t]*\n.*?(?=^## |\Z)", re.M | re.S)
    if pat.search(text):
        return pat.sub(lambda _m: block, text, count=1).rstrip("\n") + "\n"
    return text.rstrip("\n") + "\n\n" + block.rstrip("\n") + "\n"


def section_bullets(text, title):
    return [ln[2:].strip() for ln in get_section(text, title).splitlines() if ln.startswith("- ") and ln[2:].strip()]


def set_bullet(text, key, value):
    line = f"- **{key}:** {value}".rstrip()
    pat = re.compile(rf"^- \*\*{re.escape(key)}:\*\*.*$", re.M)
    if pat.search(text):
        return pat.sub(lambda _m: line, text, count=1)
    return text.rstrip("\n") + "\n" + line + "\n"


def bullets(text):
    return {k: v for k, v in wsl.bullet_fields(text).items()}


def table(text, first):
    return wsl.read_table(text, first)[1]


def put_table(text, headers, rows):
    return wsl.replace_table(text, headers, rows, headers[0])


def template_text(rel):
    from . import TEMPLATES
    p = TEMPLATES / "workspace" / rel
    return re.sub(r"\{\{\w+\}\}", "", p.read_text()) if p.exists() else ""


def base_text(ws, key):
    p = ws.path(key)
    if p.exists():
        return p.read_text()
    return template_text(str(Path(ws.config.get("paths", {}).get(key, wsl.DEFAULT_PATHS[key]))))


def iso_week(d):
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def monday(d):
    return d - dt.timedelta(days=d.weekday())


# ---------- read ----------

def read_profile(ws):
    cfg = ws.config
    t = read(ws.path("profile"))
    b = bullets(t)
    st = bullets(read(ws.path("status")))
    w, wd = value_with_date(st.get("Weight (kg)"))
    return {
        "_updated_at": mtime_iso(ws.path("profile")),
        "name": none_if_empty(b.get("Name")) or none_if_empty(cfg.get("athlete", {}).get("name")),
        "birth_year": num(b.get("Birth year")), "sex": none_if_empty(b.get("Sex")),
        "height_cm": num(b.get("Height (cm)")), "weight": {"kg": w, "date": wd},
        "units": cfg.get("athlete", {}).get("units", "metric"),
        "timezone": none_if_empty(cfg.get("athlete", {}).get("timezone")),
        "languages": split_list(b.get("Languages")), "experience_years": num(b.get("Experience (years)")),
        "experience_level": none_if_empty(b.get("Experience level")), "sports": split_list(b.get("Sports")),
        "modules_on": list(cfg.get("modules", [])), "max_hr": num(b.get("Max HR")),
        "resting_hr_baseline": num(b.get("Resting HR baseline")),
    }


def parse_fixed(s):
    out = []
    for item in split_list(s):
        parts = item.split()
        if len(parts) >= 3 and re.fullmatch(r"\d{1,2}:\d{2}", parts[1]):
            out.append({"day": parts[0], "time": parts[1], "what": " ".join(parts[2:])})
        elif len(parts) >= 2:
            out.append({"day": parts[0], "time": None, "what": " ".join(parts[1:])})
        else:  # free text such as "none": kept whole in `what`, day empty
            out.append({"day": "", "time": None, "what": item})
    return out


def read_schedule(ws):
    b = bullets(read(ws.path("profile")))
    ll, lld = value_with_date(b.get("Life load (1-5)"))
    return {
        "_updated_at": mtime_iso(ws.path("profile")),
        "available_days": split_list(b.get("Available days")), "blocked_days": split_list(b.get("Blocked days")),
        "long_day": none_if_empty(b.get("Long day")), "quality_days": split_list(b.get("Quality days")),
        "hours_per_week": num(b.get("Hours per week")), "max_session_min": num(b.get("Max session (min)")),
        "max_weekday_minutes": num(b.get("Max weekday (min)")), "time_of_day": none_if_empty(b.get("Time of day")),
        "strength_pref": none_if_empty(b.get("Strength preference")), "fixed_sessions": parse_fixed(b.get("Fixed sessions")),
        "life_load": {"value": ll if isinstance(ll, int) else None, "date": lld},
    }


def read_health(ws):
    t = read(ws.path("status"))
    b = bullets(t)
    ill = (b.get("Illness now") or "").strip().lower()
    m = re.search(r"\d{4}-\d{2}-\d{2}", ill)
    return {
        "_updated_at": mtime_iso(ws.path("status")),
        "conditions": [{"id": r["ID"], "status": r["Status"] if r["Status"] in ("active", "history", "prevention") else "active",
                        "note": none_if_empty(r.get("Note")), "since": none_if_empty(r.get("Since")), "updated_at": None}
                       for r in table(t, "ID") if r.get("ID")],
        "medications_affecting_training": [{"name_or_class": r["Medication or class"], "effect": none_if_empty(r.get("Effect")),
                                            "since": none_if_empty(r.get("Since"))}
                                           for r in table(t, "Medication or class") if r.get("Medication or class")],
        "illness_now": {"value": ill.startswith("yes"), "date": m.group(0) if m else None},
        "injury_flags": split_list(b.get("Injury flags")),
    }


def read_coach_sections(ws):
    cfg = ws.config
    ts = mtime_iso(ws.root / wsl.CONFIG)
    con, store, meth = cfg.get("connector", {}), cfg.get("storage", {}), cfg.get("method", {})
    ob = cfg.get("onboarding") or {"status": "complete", "last_step": 9, "updated_at": None}
    return {
        "onboarding": {"_updated_at": ts, "status": ob.get("status", "complete"), "last_step": int(ob.get("last_step", 9)),
                       "updated_at": ob.get("updated_at")},
        "connectors": {"_updated_at": ts, "primary": con.get("primary") or "none", "watch_push": bool(con.get("watch_push")),
                       "last_sync_at": con.get("last_sync_at"),
                       "store": {"tier": store.get("mode"), "location_hint": store.get("ledger_path")}},
        "method": {"_updated_at": ts, "name": none_if_empty(meth.get("name")), "chosen_by": meth.get("chosen_by") or None,
                   "why": none_if_empty(meth.get("why")), "adopted_on": meth.get("adopted_on") or None,
                   "variant": none_if_empty(meth.get("variant"))},
    }


def outcome(text):
    text = none_if_empty(text)
    return {"time_s": clock(text) if text else None, "text": text}


def parse_checkpoints(s):
    out = []
    for item in split_list(s):
        m = re.fullmatch(r"(?:(\d{4}-\d{2}-\d{2})\s+)?(.+?)(?:\s*=\s*(.+?))?(?:\s*\((\w[\w ]*)\))?", item)
        if m:
            out.append({"date": m.group(1), "marker": m.group(2).strip(), "value": none_if_empty(m.group(3)),
                        "status": none_if_empty(m.group(4))})
    return out


def fmt_checkpoints(cps):
    out = []
    for c in cps:
        s = " ".join(x for x in (c.get("date"), c["marker"]) if x)
        if c.get("value"):
            s += f" = {c['value']}"
        if c.get("status"):
            s += f" ({c['status']})"
        out.append(s)
    return join_list(out)


GOAL_HEADERS = ["ID", "Goal", "Type", "Priority", "Date", "Sport", "Distance (km)", "Dream", "Target", "Floor", "Odds", "Checkpoints"]


def read_goals(ws):
    goals = []
    for r in table(read(ws.path("goals")), "ID"):
        if not r.get("Goal"):
            continue
        km = num(r.get("Distance (km)"))
        goals.append({"id": r.get("ID") or slug(r["Goal"]), "type": "non_race" if r.get("Type", "").startswith("non") else "race",
                      "priority": r.get("Priority") if r.get("Priority") in ("A", "B", "C") else None,
                      "name": r["Goal"], "date": none_if_empty(r.get("Date")), "sport": none_if_empty(r.get("Sport")),
                      "distance_m": km_to_m(km),
                      "dream": outcome(r.get("Dream")), "target": outcome(r.get("Target")), "floor": outcome(r.get("Floor")),
                      "odds_label": none_if_empty(r.get("Odds")), "checkpoints": parse_checkpoints(r.get("Checkpoints")),
                      "updated_at": None})
    return goals


ZONE_HEADERS = ["Zone", "Plain words", "HR (bpm)", "Pace (/km)", "Power (W)", "Swim (/100m)"]
# A pace-only athlete's table (paces.py zones --pace-only) adds RPE after Pace and writes HR as "n/a".
ZONE_HEADERS_RPE = ["Zone", "Plain words", "HR (bpm)", "Pace (/km)", "RPE", "Power (W)", "Swim (/100m)"]
HR_NA = "n/a"


def read_zones(ws, warnings=None):
    warnings = [] if warnings is None else warnings
    t = read(ws.path("zones"))
    b = bullets(t)
    z = {"_updated_at": mtime_iso(ws.path("zones")),
         "anchor": {"type": none_if_empty(b.get("Anchor type")), "value": none_if_empty(b.get("Anchor value")),
                    "source": none_if_empty(b.get("Anchor source")), "tested_on": none_if_empty(b.get("Tested on"))},
         "hr": [], "pace": [], "power": [], "swim": [], "reanchor_history": []}
    for r in table(t, "Zone"):
        if not r.get("Zone"):
            continue
        def cell(head, parse=num):
            lo, hi = rng(r.get(head), parse)
            text = (r.get(head) or "").strip()
            if text and fmt_rng(lo, hi, fmt_num if parse is num else fmt_mss) != re.sub(r"\s+", " ", text).replace("≤", "<=").replace("≥", ">="):
                if lo is None and hi is None:
                    warnings.append(f"zones.md {r['Zone']} {head} {text!r} is not a number or range (low-high, <= N, >= N): "
                                    "it stays in the workspace and is left out of the Ledger")
            return lo, hi
        hr_na = (r.get("HR (bpm)") or "").strip().lower() == HR_NA
        lo, hi = (None, None) if hr_na else cell("HR (bpm)")
        row = {"zone": r["Zone"], "words": none_if_empty(r.get("Plain words")), "low": lo, "high": hi}
        if hr_na:
            row["hr_na"] = True
        if none_if_empty(r.get("RPE")):
            row["rpe"] = r["RPE"].strip()
        z["hr"].append(row)
        if r.get("Pace (/km)"):
            lo, hi = cell("Pace (/km)", clock)
            z["pace"].append({"zone": r["Zone"], "low_s_per_km": lo, "high_s_per_km": hi})
        if r.get("Power (W)"):
            lo, hi = cell("Power (W)")
            z["power"].append({"zone": r["Zone"], "low": lo, "high": hi})
        if r.get("Swim (/100m)"):
            lo, hi = cell("Swim (/100m)", clock)
            z["swim"].append({"zone": r["Zone"], "low_s_per_100m": lo, "high_s_per_100m": hi})
    z["reanchor_history"] = [{"date": none_if_empty(r.get("Date")), "old": none_if_empty(r.get("Old")),
                              "new": none_if_empty(r.get("New")), "reason": none_if_empty(r.get("Reason"))}
                             for r in table(t, "Date")][-5:]
    return z


SEASON_HEADERS = ["ID", "Block", "Start", "End", "Purpose", "Exit criteria", "Status", "Exit result"]


def read_season_json(ws):
    """The season file (schemas/season.schema.json) as a dict, or None when absent or unreadable."""
    p = ws.path("season_json")
    try:
        data = json.loads(p.read_text())
    except (OSError, json.JSONDecodeError):
        return None
    return sm.normalize_season(data) if isinstance(data, dict) else None  # exit_criteria as a string -> array


BLOCK_FIELDS = ("id", "name", "phase", "purpose", "start", "end", "emphasis", "exit_criteria", "status", "exit_result")


def read_season(ws):
    rows = table(read(ws.path("season")), "ID")
    blocks = [{"id": r.get("ID") or slug(r["Block"]), "name": r["Block"], "purpose": none_if_empty(r.get("Purpose")),
               "start": none_if_empty(r.get("Start")), "end": none_if_empty(r.get("End")),
               "exit_criteria": split_list(r.get("Exit criteria")), "status": none_if_empty(r.get("Status")),
               "exit_result": none_if_empty(r.get("Exit result")), "phase": None, "emphasis": None}
              for r in rows if r.get("Block")]
    sj = read_season_json(ws) or {}
    by_id = {b["id"]: b for b in blocks}
    for jb in sj.get("blocks", []):
        if not isinstance(jb, dict) or not jb.get("id"):
            continue
        b = by_id.get(jb["id"])
        if b is None:
            b = {k: ([] if k == "exit_criteria" else None) for k in BLOCK_FIELDS}
            b["id"], b["name"] = jb["id"], jb.get("name") or jb["id"]
            blocks.append(b)
            by_id[b["id"]] = b
        for k in BLOCK_FIELDS:  # the season file is richer; its values win where it has them
            if jb.get(k) not in (None, "", []):
                b[k] = jb[k]
    stamps = [s for s in (mtime_iso(ws.path("season")), mtime_iso(ws.path("season_json"))) if s]
    races = sorted((r for r in sj.get("races", []) if isinstance(r, dict) and r.get("id")), key=lambda r: (r.get("date") or "", r["id"]))
    return {"_updated_at": max(stamps) if stamps else None, "id": sj.get("id"), "year": sj.get("year"),
            "objective": sj.get("objective"), "calendar": [r.get("goal_id") or r["id"] for r in races], "blocks": blocks}


def race_plan_path(ws, r):
    if r.get("plan_file"):
        return (ws.path("season_json").parent / r["plan_file"]).resolve()
    return ws.path("races") / f"{r['id']}.json"


def read_races(ws, warnings):
    """One item per race on the season calendar, keyed by goal id: status, result, autopsy and the race-day plan."""
    sj = read_season_json(ws) or {}
    out = []
    for r in sorted((r for r in sj.get("races", []) if isinstance(r, dict) and r.get("id")), key=lambda r: (r.get("date") or "", r["id"])):
        plan = None
        pp = race_plan_path(ws, r)
        if pp.is_file():
            try:
                plan = json.loads(pp.read_text())
            except json.JSONDecodeError as e:
                warnings.append(f"{pp}: not valid JSON ({e.msg}); the race-day plan was left out of the Ledger")
        autopsy = none_if_empty(get_section(read(ws.path("races") / f"{r['id']}.md"), "Autopsy")) or r.get("autopsy")
        if autopsy and len(autopsy) > 400:
            warnings.append(f"race {r['id']}: autopsy over 400 characters; the Ledger carries the first 400, the workspace keeps it whole")
        out.append({"id": r.get("goal_id") or r["id"], "slug": r["id"], "role": r.get("role"), "format": r.get("format"),
                    "status": r.get("status") or "planned", "result": r.get("result"), "autopsy": cap(autopsy, 400),
                    "plan": plan, "updated_at": None})
    return out


RACE_SPORTS = ("run", "trail_run", "triathlon", "duathlon", "bike", "swim", "open_water", "other")
CHECKPOINT_STATUS = ("pending", "met", "partial", "missed")


def race_sport(goal_sport):
    s = (goal_sport or "").lower().replace(" ", "_")
    if s in RACE_SPORTS:
        return s
    for word, sport in (("trail", "trail_run"), ("tri", "triathlon"), ("du", "duathlon"), ("open", "open_water"),
                        ("swim", "swim"), ("bik", "bike"), ("cycl", "bike"), ("ride", "bike"), ("run", "run")):
        if s.startswith(word) or word in s:
            return sport
    return "other"


def race_copy_from_goal(race, g):
    """Sync a season-file race from its goal. Only the copies sync: Dream / Target / Floor, odds and checkpoints
    are rewritten from Goals (their home). Name, date, priority, sport and distance are filled from the goal only
    when the race has none: the race keeps its own name ("Riverside Half Marathon" for the goal "Spring half").
    Returns the race."""
    for key, val in (("name", g.get("name")), ("date", g.get("date")), ("priority", g.get("priority"))):
        if val and not race.get(key):
            race[key] = val
    if "sport" not in race:
        race["sport"] = race_sport(g.get("sport"))
    if g.get("distance_m") is not None and race.get("distance_km") is None:
        race["distance_km"] = m_to_km(g["distance_m"])
    for t in ("dream", "target", "floor"):
        text = (g.get(t) or {}).get("text")
        if text:
            race[t] = text
        else:
            race.pop(t, None)
    if g.get("odds_label"):
        race["odds"] = g["odds_label"]
    else:
        race.pop("odds", None)
    cps = []
    for c in g.get("checkpoints", []):
        if not c.get("date"):
            continue
        cp = {"date": c["date"], "marker": c["marker"]}
        if c.get("value"):
            cp["value"] = c["value"]
        st = (c.get("status") or "").lower()
        if st in CHECKPOINT_STATUS:
            cp["status"] = st
        cps.append(cp)
    if cps:
        race["checkpoints"] = cps
    else:
        race.pop("checkpoints", None)
    race.setdefault("priority", "C")
    race.setdefault("status", "planned")
    return race


def goal_from_race(r):
    """A goal for a season-file race that has none yet (the Ledger must carry its tiers under goals)."""
    def tier(t):
        text = r.get(t)
        return {"time_s": clock(text) if text else None, "text": text}
    return {"id": r.get("goal_id") or r["id"], "type": "race", "priority": r.get("priority"), "name": r.get("name") or r["id"],
            "date": r.get("date"), "sport": r.get("sport"),
            "distance_m": km_to_m(r["distance_km"]) if isinstance(r.get("distance_km"), (int, float)) else None,
            "dream": tier("dream"), "target": tier("target"), "floor": tier("floor"), "odds_label": r.get("odds"),
            "checkpoints": [{"date": c.get("date"), "marker": c["marker"], "value": c.get("value"), "status": c.get("status")}
                            for c in r.get("checkpoints", []) if isinstance(c, dict) and c.get("marker")],
            "updated_at": None}


def sync_season_json(ws, goals):
    """Rewrite the season file's race tiers, dates and checkpoints from Goals. Returns True when the file changed."""
    sj = read_season_json(ws)
    if not sj:
        return False
    by_goal = {g["id"]: g for g in goals}
    before = json.dumps(sj, sort_keys=True)
    for r in sj.get("races", []):
        if isinstance(r, dict) and (r.get("goal_id") or r.get("id")) in by_goal:
            race_copy_from_goal(r, by_goal[r.get("goal_id") or r["id"]])
    if json.dumps(sj, sort_keys=True) == before:
        return False
    ws.path("season_json").write_text(json.dumps(sj, indent=2, ensure_ascii=False) + "\n")
    return True


LINEAGE_HISTORY_HEADERS = ["Lineage", "Date", "Summary", "Score", "Decision"]
LINEAGE_HISTORY_KEEP = 6  # instances per lineage in the Ledger; the workspace table keeps them all
DECISIONS_PHR = ("push", "hold", "regress")


def read_lineage_history(text):
    """{lineage id: [instances in file order]} from the block's Lineage history table."""
    out = {}
    for r in table(text, "Lineage"):
        if not (r.get("Lineage") and r.get("Date") and r.get("Summary")):
            continue
        dec = (r.get("Decision") or "").strip().lower()
        out.setdefault(r["Lineage"], []).append({"date": r["Date"], "summary": r["Summary"], "score": num(r.get("Score")),
                                                 "decision": dec if dec in DECISIONS_PHR else None})
    return out


def read_block(ws):
    t = read(ws.path("block"))
    b = bullets(t)
    hist = read_lineage_history(t)
    return {"_updated_at": mtime_iso(ws.path("block")), "id": none_if_empty(b.get("ID")), "name": none_if_empty(b.get("Block")),
            "start": none_if_empty(b.get("Start")), "end": none_if_empty(b.get("End")), "purpose": none_if_empty(b.get("Purpose")),
            "weekly_template": [{"day": r["Day"], "session": r["Session"]} for r in table(t, "Day") if r.get("Day") and r.get("Session")],
            "anchor_lineages": [{"id": r["ID"], "name": r["Name"], "rule": none_if_empty(r.get("Rule")),
                                 "last": none_if_empty(r.get("Last")), "best": none_if_empty(r.get("Best")),
                                 "history": hist.get(r["ID"], [])}
                                for r in table(t, "ID") if r.get("ID") and r.get("Name")],
            "deload_pattern": none_if_empty(b.get("Deload pattern"))}


STATUS_RE = re.compile(r"^- \*\*Status:\*\*[ \t]*(\w*)", re.M | re.I)


def read_week(ws, wid):
    js = ws.path("weeks") / f"{wid}.json"
    if not js.exists():
        return None
    try:
        week = json.loads(js.read_text())
    except json.JSONDecodeError:
        return None
    md = ws.path("weeks") / f"{wid}.md"
    status = None
    if md.exists():
        m = STATUS_RE.search(md.read_text()) or re.search(r"status:\**\s*(draft|confirmed|done)", md.read_text(), re.I)
        status = m.group(1).lower() if m else None
    status = status if status in ("draft", "confirmed", "done") else week.get("status", "draft")
    return {"_updated_at": mtime_iso(js), "id": f"wk_{wid}", "status": status, "week": week, "done_activity_ids": []}


def key_note(analysis):
    if not analysis or analysis.strip() == NO_ANALYSIS:
        return None
    para = analysis.strip().split("\n\n")[0].replace("\n", " ").strip()
    return para if len(para) <= 200 else para[:199].rstrip() + "…"


def entry_to_activity(e):
    return {"id": f"act_{e['source']}_{e['id']}", "date": e["date"], "sport": e["sport"],
            "km": e["distance_km"], "moving_s": e["moving_s"], "avg_hr": e["avg_hr"],
            "classification": e["classification"], "score_1to10": e["score"], "rpe": e["rpe"],
            "key_note": key_note(e["analysis"]), "updated_at": None}


def agg(acts):
    by = {}
    for a in acts:
        fam = wm.SPORT_FAMILY.get(a.get("sport") or "other", "other")
        b = by.setdefault(fam, {"km": 0.0, "h": 0.0})
        b["km"] += a.get("km") or 0
        b["h"] += (a.get("moving_s") or 0) / 3600
    return {f: {"km": round(v["km"], 2), "h": round(v["h"], 2)} for f, v in sorted(by.items())}


def add_by(a, b):
    out = {f: dict(v) for f, v in a.items()}
    for f, v in b.items():
        cur = out.setdefault(f, {"km": 0.0, "h": 0.0})
        cur["km"] = round(cur["km"] + v["km"], 2)
        cur["h"] = round(cur["h"] + v["h"], 2)
    return dict(sorted(out.items()))


def read_rollups(ws):
    p = ws.path("training_log") / ROLLUPS_FILE
    if not p.exists():
        return {"weekly": [], "monthly": []}
    data = json.loads(p.read_text())
    return {"weekly": data.get("weekly", []), "monthly": data.get("monthly", [])}


def read_activities_and_load(ws, as_of):
    cutoff = as_of - dt.timedelta(days=RECENT_DAYS)  # recent = date > cutoff
    first_load_week = monday(as_of) - dt.timedelta(weeks=LOAD_WEEKS - 1)
    acts = [entry_to_activity(e) for e in wsl.all_entries(ws) if e["activity_id"] and e["date"] and e["date"] <= as_of.isoformat()]
    recent = sorted([a for a in acts if a["date"] > cutoff.isoformat()], key=lambda a: (a["date"], a["id"]))
    older = [a for a in acts if a["date"] <= cutoff.isoformat()]
    imported = read_rollups(ws)

    weekly, monthly = {}, {}
    for a in older:
        d = dt.date.fromisoformat(a["date"])
        if d >= first_load_week:
            weekly.setdefault(iso_week(d), []).append(a)
        else:
            monthly.setdefault(a["date"][:7], []).append(a)
    w_roll = [{"week_id": k, "by_sport": agg(v), "sessions": len(v),
               "key_session_ids": sorted(a["id"] for a in v if (a.get("score_1to10") or 0) >= 8)[:5],
               "best_score": max((a["score_1to10"] for a in v if a.get("score_1to10") is not None), default=None)}
              for k, v in weekly.items()]
    have_w = {r["week_id"] for r in w_roll}
    w_roll += [r for r in imported["weekly"] if r["week_id"] not in have_w and r["week_id"] >= iso_week(first_load_week)]
    m_roll = [{"month": k, "by_sport": agg(v), "sessions": len(v)} for k, v in monthly.items()]
    have_m = {r["month"] for r in m_roll}
    year_ago = (as_of - dt.timedelta(days=365)).isoformat()[:7]
    m_roll += [r for r in imported["monthly"] if r["month"] not in have_m]
    m_roll = sorted([r for r in m_roll if r["month"] >= year_ago], key=lambda r: r["month"])
    w_roll = sorted(w_roll, key=lambda r: r["week_id"])

    load = []
    roll_by_week = {r["week_id"]: r for r in w_roll}
    for i in range(LOAD_WEEKS):
        wk_start = first_load_week + dt.timedelta(weeks=i)
        wid = iso_week(wk_start)
        rec = [a for a in recent if monday(dt.date.fromisoformat(a["date"])) == wk_start]
        r = roll_by_week.get(wid)
        by = add_by(agg(rec), r["by_sport"] if r else {})
        done = len(rec) + ((r.get("sessions") or 0) if r else 0)
        planned = None
        js = ws.path("weeks") / f"{wid}.json"
        if js.exists():
            try:
                planned = sum(1 for d in json.loads(js.read_text())["days"] for s in d["sessions"] if s.get("sport") != "rest")
            except (json.JSONDecodeError, KeyError, TypeError):
                planned = None
        if by or planned:
            load.append({"week_id": wid, "by_sport": by, "pct_moderate_plus": None, "sessions_planned": planned,
                         "sessions_done": done})
    longest = max(recent, key=lambda a: (a.get("km") or 0, a.get("moving_s") or 0), default=None)
    ts = mtime_iso(ws.path("training_log"))
    activities = {"_updated_at": ts, "recent": recent, "weekly_rollups": w_roll, "monthly_rollups": m_roll}
    load_sec = {"_updated_at": ts, "weekly": load, "ctl": None, "atl": None, "tsb": None,
                "longest_recent": {"sport": longest["sport"] or "other", "km": longest["km"], "moving_s": longest["moving_s"],
                                   "date": longest["date"]} if longest else None}
    return activities, load_sec


READINESS_HEADERS = ["Date", "Sleep (h, score)", "HRV", "RHR", "Energy", "Soreness", "Stress/illness", "Call", "Note"]
READINESS_CELLS = [("hrv", "HRV"), ("rhr", "RHR"), ("energy", "Energy"), ("soreness", "Soreness"),
                   ("stress_illness", "Stress/illness")]  # the Sleep cell has its own parser: split_sleep
SLEEP_RE = re.compile(r"\s*(?:(\d+(?:\.\d+)?)\s*h\b)?\s*,?\s*(?:(\d+(?:\.\d+)?)(?![\d.:]))?\s*(.*?)\s*", re.S)
CHECKIN_KEYS = ("energy", "soreness", "stress_illness")
LEAD_RE = re.compile(r"\s*(-?\d+(?:\.\d+)?)(?![\d.])\s*(.*?)\s*")


def split_cell(cell, checkin=False):
    """A readiness cell -> (value, context). readiness.md writes the number first, then its context:
    '58 (7d 61, band 60-66)' -> (58, '(7d 61, band 60-66)'). Check-in items are scores 1-5: a cell
    with no score stays a string ('none' -> ('none', None)); a measurement cell with no number keeps
    its text as context so nothing is lost ('n/a' -> (None, 'n/a'))."""
    text = (cell or "").strip() if not isinstance(cell, (int, float)) else str(cell)
    if not text:
        return None, None
    m = LEAD_RE.fullmatch(text)
    value = num(m.group(1)) if m else None
    if checkin and not (isinstance(value, int) and 1 <= value <= 5):
        return text, None
    if value is None:
        return None, text
    return value, (m.group(2) or None)


def split_sleep(cell):
    """The readiness Sleep cell -> (sleep_hours, sleep_score, context). Hours carry an 'h', the score is a bare
    number: '7.0 h, 83' -> (7.0, 83, None); '6.5 h' -> (6.5, None, None); '80' -> (None, 80, None);
    '7.0 h, 83 (woke twice)' -> (7.0, 83, '(woke twice)'); 'n/a' -> (None, None, 'n/a')."""
    text = (cell or "").strip()
    if not text:
        return None, None, None
    m = SLEEP_RE.fullmatch(text)
    hours, score, rest = num(m.group(1)), num(m.group(2)), m.group(3)
    if hours is None and score is None:
        return None, None, text
    return hours, score, rest or None


def join_sleep(hours, score, context):
    """Inverse of split_sleep: (7.0, 83, None) -> '7.0 h, 83'; (None, 80, None) -> '80'."""
    parts = []
    if isinstance(hours, (int, float)) and not isinstance(hours, bool):
        parts.append(f"{fmt_num(hours)} h")
    if isinstance(score, (int, float)) and not isinstance(score, bool):
        parts.append(fmt_num(score))
    return " ".join(x for x in (", ".join(parts), context or "") if x)


def sleep_header(headers):
    return next((h for h in headers if h.lower().startswith("sleep")), "Sleep")


def join_cell(value, context):
    """Inverse of split_cell: the workspace cell for a Ledger value and its context."""
    v = fmt_num(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else (value or "")
    return " ".join(x for x in (v, context or "") if x)


def normalize_readiness(rows):
    """Check-in items given as strings ('4', '3 (calf)') become ints 1-5, the rest goes to context. A Ledger from
    before sleep_hours (sleep_score 7.2 with context 'h, 80') is split into hours and score. In place."""
    for r in rows:
        ctx = r.get("context") or {}
        old = ctx.get("sleep_score") or ""
        if isinstance(r.get("sleep_score"), (int, float)) and r.get("sleep_hours") is None and re.match(r"h\b", old):
            hours, score, rest = split_sleep(f"{fmt_num(r['sleep_score'])} {old}")
            r["sleep_hours"], r["sleep_score"] = hours, score
            if rest:
                ctx["sleep_score"] = rest
            else:
                ctx.pop("sleep_score", None)
            if not ctx:
                r.pop("context", None)
        for key in CHECKIN_KEYS:
            v = r.get(key)
            if isinstance(v, str):
                value, ctx = split_cell(v, checkin=True)
                if isinstance(value, int):
                    r[key] = value
                    if ctx:
                        r.setdefault("context", {})[key] = ctx
    return rows


def read_readiness(ws, as_of, days=RECENT_DAYS):
    """readiness section: rows of the last `days` days up to as_of (days=None: every row up to as_of)."""
    cutoff = (as_of - dt.timedelta(days=days)).isoformat() if days is not None else ""
    text = read(ws.path("readiness"))
    rows = []
    sleep_col = sleep_header(wsl.read_table(text, "Date")[0])
    for r in table(text, "Date"):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r.get("Date", "")) or not (cutoff < r["Date"] <= as_of.isoformat()):
            continue
        row = {"date": r["Date"]}
        context = {}
        hours, score, ctx = split_sleep(r.get(sleep_col))
        for key, v in (("sleep_hours", hours), ("sleep_score", score)):
            if v is not None:
                row[key] = v
        if ctx:
            context["sleep_score"] = ctx
        for key, head in READINESS_CELLS:
            row[key], ctx = split_cell(r.get(head), checkin=key in CHECKIN_KEYS)
            if ctx:
                context[key] = ctx
        row.update({"call": CALL.get((r.get("Call") or "").strip().upper()), "note": none_if_empty(r.get("Note"))})
        if context:
            row["context"] = context
        rows.append(row)
    rows.sort(key=lambda r: r["date"])
    return {"_updated_at": mtime_iso(ws.path("readiness")), "recent": rows, "baselines": baselines(text, as_of)}


BASELINE_KEY = "Stored baseline"  # readiness-log bullet holding a baseline imported from a Ledger
BASELINE_FIELDS = ("hrv_mean", "hrv_sd", "rhr_mean", "window_days", "computed_on")


def baselines(readiness_text, as_of):
    """readiness.baselines from the full workspace readiness log: the 60-day HRV and RHR baseline
    (readiness.md, The baseline) as trends.py baseline computes it; window_days is the span covered.
    A stored baseline (imported from a Ledger) wins when the log covers a shorter window."""
    import trends  # scripts/ is on sys.path for every caller (ledger.py, tests)
    b = trends.ledger_baselines(trends.norm_readiness(trends.readiness_rows_from_text(readiness_text)), as_of)
    stored = parse_baseline(bullets(readiness_text).get(BASELINE_KEY))
    if stored and (stored.get("window_days") or 0) > (b.get("window_days") or 0):
        return stored
    return b


def parse_baseline(s):
    if not s:
        return None
    kv = dict(re.findall(r"(\w+) (\S+?)(?:,|$)", s))
    out = {k: (None if kv.get(k) in (None, "none") else kv[k] if k == "computed_on" else num(kv[k])) for k in BASELINE_FIELDS}
    if out["window_days"] is not None:
        out["window_days"] = int(out["window_days"])
    return {k: v for k, v in out.items() if v is not None}  # a value not computed is left out, never null


def fmt_baseline(b):
    def v(k):
        x = b.get(k)
        return "none" if x is None else x if k == "computed_on" else fmt_num(x)
    return ", ".join(f"{k} {v(k)}" for k in BASELINE_FIELDS)


DECISION_HEADERS = ["ID", "Date", "Decision", "Data", "Owner", "Would change if", "Revisit", "Status"]
OPEN_STATUS = ("", "active", "open")


def read_decisions(ws):
    t = read(ws.path("decisions"))
    opened, closed, counter = [], [], {}
    for r in table(t, "ID"):
        if not r.get("Decision"):
            continue
        rid = r.get("ID")
        if not rid:
            d = (r.get("Date") or "00000000").replace("-", "")
            counter[d] = counter.get(d, 0) + 1
            rid = f"dec_{d}_{counter[d]}"
        item = {"id": rid, "date": none_if_empty(r.get("Date")), "decision": r["Decision"], "data": none_if_empty(r.get("Data")),
                "owner": none_if_empty(r.get("Owner")), "would_change_if": none_if_empty(r.get("Would change if")),
                "revisit_on": none_if_empty(r.get("Revisit")), "status": none_if_empty(r.get("Status")), "updated_at": None}
        (opened if (r.get("Status") or "").strip().lower() in OPEN_STATUS else closed).append(item)
    summary = none_if_empty(get_section(t, "Archive summary"))
    if len(closed) > 20:
        extra = f"{len(closed) - 20} older closed decisions are in the workspace decisions log."
        summary = f"{summary} {extra}" if summary else extra
    closed = sorted(closed, key=lambda d: (d["date"] or "", d["id"]))[-20:]
    return {"_updated_at": mtime_iso(ws.path("decisions")), "open": opened, "closed_recent": closed, "archive_summary": summary}


PROGRESS_HEADERS = ["ID", "Marker", "Protocol", "Noise band", "Baseline", "Last", "Best", "Trend", "Next test"]
YOY_TITLE = "Year over year"
YOY_HEADERS = ["Marker", "A year ago", "Now", "Change"]
YOY_KEYS = (("year_ago", "A year ago"), ("now", "Now"), ("change", "Change"))


def read_progress(ws):
    t = read(ws.path("progress"))
    wins = []
    for line in section_bullets(t, "Wins"):
        m = re.fullmatch(r"(\d{4}-\d{2}-\d{2}):\s*(.+)", line)
        wins.append({"date": m.group(1), "text": m.group(2)} if m else {"date": None, "text": line})
    return {"_updated_at": mtime_iso(ws.path("progress")), "next_test": none_if_empty(bullets(t).get("Next test")),
            "markers": [{"id": r.get("ID") or slug(r["Marker"]), "name": r["Marker"],
                         **{k: none_if_empty(r.get(h)) for k, h in (("protocol", "Protocol"), ("noise_band", "Noise band"),
                            ("baseline", "Baseline"), ("last", "Last"), ("best", "Best"), ("trend", "Trend"), ("next_test", "Next test"))}}
                        for r in table(t, "ID") if r.get("Marker")],
            "wins": wins[-20:],
            "year_over_year": [{"marker": r["Marker"], **{k: none_if_empty(r.get(h)) for k, h in YOY_KEYS}}
                               for r in table(get_section(t, YOY_TITLE), "Marker") if r.get("Marker")][:20]}


PORTRAIT_REL = "data/athlete/portrait.md"
PORTRAIT_LISTS = [("loves", "Loves"), ("hates", "Hates"), ("dislikes", "Dislikes"),
                  ("what_works_on_them", "What works on them"), ("voice_notes", "Voice notes")]


def cap(text, n):
    if not text:
        return None
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def keep_full(existing, new, n):
    """The workspace text when the Ledger holds its capped copy (cap(existing, n) == new), else the Ledger's:
    a field shortened for the Ledger is never shortened in the workspace on the way back."""
    return existing if existing and new and cap(existing.strip(), n) == new else new


PORTRAIT_TITLES = ["Story"] + [title for _k, title in PORTRAIT_LISTS] + ["Overrides pattern"]
SECTION_SPLIT = re.compile(r"^## [^\n]*$", re.M)


def split_preamble(text, template_rel):
    """(head, rest_before_first_section, sections_text): head is the H1 plus the template's intro paragraph when
    the file still has it; the rest of the preamble is the athlete's own text."""
    m = SECTION_SPLIT.search(text)
    pre, body = (text[:m.start()], text[m.start():]) if m else (text, "")
    tpl = template_text(template_rel)
    tm = SECTION_SPLIT.search(tpl)
    tpl_pre = (tpl[:tm.start()] if tm else tpl).strip()
    lines = pre.strip().splitlines()
    h1 = lines[0] if lines and lines[0].startswith("# ") else ""
    rest = "\n".join(lines[1:] if h1 else lines).strip()
    intro = "\n".join(tpl_pre.splitlines()[1:]).strip() if tpl_pre.startswith("# ") else tpl_pre
    if intro and rest.startswith(intro):
        return "\n\n".join(x for x in (h1, intro) if x), rest[len(intro):].strip(), body
    return h1, rest, body


def sections(text):
    """[(title, body)] of the '## ' sections, in order."""
    marks = list(SECTION_SPLIT.finditer(text))
    return [(m.group(0)[3:].strip(), text[m.end():(marks[i + 1].start() if i + 1 < len(marks) else len(text))].strip())
            for i, m in enumerate(marks)]


def read_portrait(ws, warnings=None):
    """The portrait's template sections, plus `notes`: everything else, verbatim (bullets or prose above the
    sections, sections the template doesn't have, lines in a list section that aren't bullets), with a warning."""
    warnings = [] if warnings is None else warnings
    t = read(ws.path("portrait"))
    _head, pre, body = split_preamble(t, PORTRAIT_REL)
    notes = [pre] if pre else []
    story = none_if_empty(get_section(t, "Story"))
    if story and len(story) > 600:
        warnings.append("portrait.md: Story over 600 characters; the Ledger carries the first 600, the workspace keeps it whole")
    out = {"_updated_at": mtime_iso(ws.path("portrait")), "story": cap(story, 600)}
    for key, title in PORTRAIT_LISTS:
        out[key] = [ln[2:].strip() for ln in get_section(t, title).splitlines() if ln.startswith(("- ", "* ")) and ln[2:].strip()]
        stray = [ln for ln in get_section(t, title).splitlines() if ln.strip() and not ln.startswith(("- ", "* "))]
        if stray:
            notes.append(f"{title}: " + "\n".join(stray))
    out["overrides_pattern"] = none_if_empty(get_section(t, "Overrides pattern"))
    notes += [f"## {title}\n\n{text}".rstrip() for title, text in sections(body) if title not in PORTRAIT_TITLES]
    out["notes"] = "\n\n".join(notes) or None
    if out["notes"]:
        warnings.append("portrait.md: text outside the template's sections (or not written as '- ' bullets) is kept "
                        "verbatim in portrait.notes")
    return out


def read_summaries(ws):
    t = read(ws.path("status"))
    return {"_updated_at": mtime_iso(ws.path("status")),
            "season_so_far": cap(none_if_empty(get_section(t, "Season so far")), 800),
            "last_session": cap(none_if_empty(get_section(t, "Last session")), 300)}


def read_card(ws):
    """coach-card.md verbatim (the card travels whole: it is what the athlete pastes into other agents)."""
    p = ws.path("card")
    return {"_updated_at": mtime_iso(p), "text": p.read_text() if p.exists() else None}


def read_workspace(ws, as_of):
    """Sections for the Ledger. Problems that don't stop an export are listed under "_warnings"."""
    coach = read_coach_sections(ws)
    activities, load = read_activities_and_load(ws, as_of)
    warnings = []
    goals = read_goals(ws)
    have = {g["id"] for g in goals}
    for r in (read_season_json(ws) or {}).get("races", []):
        gid = isinstance(r, dict) and (r.get("goal_id") or r.get("id"))
        if gid and gid not in have:
            goals.append(goal_from_race(r))
            have.add(gid)
            warnings.append(f"season race '{gid}' has no goal in {ws.path('goals').name}; the Ledger carries it as one. "
                            "Add it to Goals, which is the home of its tiers")
    return {"_warnings": warnings, "races": read_races(ws, warnings),
        "onboarding": coach["onboarding"], "profile": read_profile(ws), "health": read_health(ws),
        "schedule": read_schedule(ws), "connectors": coach["connectors"], "method": coach["method"],
        "goals": goals, "zones": read_zones(ws, warnings), "season": read_season(ws), "block_current": read_block(ws),
        "week_current": read_week(ws, iso_week(as_of)), "week_next": read_week(ws, iso_week(as_of + dt.timedelta(days=7))),
        "load": load, "activities": activities, "readiness": read_readiness(ws, as_of), "progress": read_progress(ws),
        "decisions": read_decisions(ws), "portrait": read_portrait(ws, warnings), "card": read_card(ws), "summaries": read_summaries(ws),
        "conflicts": list(ws.config.get("ledger", {}).get("conflicts", []))[-10:],
    }


# ---------- write ----------

class Writer:
    def __init__(self, ws):
        self.ws = ws
        self.changed = []

    def put(self, path, text):
        path = Path(path)
        if path.exists() and path.read_text() == text:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        self.changed.append(path)


def write_workspace(ws, L, config_extra=None):
    """Write Ledger sections into the workspace files. Returns the list of changed paths."""
    w = Writer(ws)
    p, sch, h = L["profile"], L["schedule"], L["health"]

    t = base_text(ws, "profile")
    for key, val in (("Name", p.get("name") or ""), ("Birth year", fmt_num(p.get("birth_year"))), ("Sex", p.get("sex") or ""),
                     ("Height (cm)", fmt_num(p.get("height_cm"))), ("Languages", join_list(p.get("languages"))),
                     ("Experience (years)", fmt_num(p.get("experience_years"))), ("Experience level", p.get("experience_level") or ""),
                     ("Sports", join_list(p.get("sports"))), ("Max HR", fmt_num(p.get("max_hr"))),
                     ("Resting HR baseline", fmt_num(p.get("resting_hr_baseline"))),
                     ("Available days", join_list(sch.get("available_days"))), ("Blocked days", join_list(sch.get("blocked_days"))),
                     ("Long day", sch.get("long_day") or ""), ("Quality days", join_list(sch.get("quality_days"))),
                     ("Hours per week", fmt_num(sch.get("hours_per_week"))), ("Max session (min)", fmt_num(sch.get("max_session_min"))),
                     ("Max weekday (min)", fmt_num(sch.get("max_weekday_minutes"))), ("Time of day", sch.get("time_of_day") or ""),
                     ("Strength preference", sch.get("strength_pref") or ""),
                     ("Fixed sessions", join_list(" ".join(x for x in (f["day"], f.get("time"), f["what"]) if x)
                                                  for f in sch.get("fixed_sessions", []))),
                     ("Life load (1-5)", fmt_value_with_date((sch.get("life_load") or {}).get("value"), (sch.get("life_load") or {}).get("date")))):
        t = set_bullet(t, key, val)
    w.put(ws.path("profile"), t)

    t = base_text(ws, "status")
    ill = h.get("illness_now") or {"value": False}
    t = set_bullet(t, "Illness now", ("yes" + (f" ({ill['date']})" if ill.get("date") else "")) if ill.get("value") else "no")
    t = set_bullet(t, "Injury flags", join_list(h.get("injury_flags")))
    wt = p.get("weight") or {}
    t = set_bullet(t, "Weight (kg)", fmt_value_with_date(wt.get("kg"), wt.get("date")))
    t = put_table(t, ["ID", "Status", "Since", "Note"],
                  [{"ID": c["id"], "Status": c["status"], "Since": c.get("since") or "", "Note": c.get("note") or ""}
                   for c in h.get("conditions", [])])
    t = put_table(t, ["Medication or class", "Effect", "Since"],
                  [{"Medication or class": m["name_or_class"], "Effect": m.get("effect") or "", "Since": m.get("since") or ""}
                   for m in h.get("medications_affecting_training", [])])
    t = set_section(t, "Season so far", keep_full(get_section(t, "Season so far"), L["summaries"].get("season_so_far"), 800) or "")
    t = set_section(t, "Last session", keep_full(get_section(t, "Last session"), L["summaries"].get("last_session"), 300) or "")
    w.put(ws.path("status"), t)

    t = base_text(ws, "goals")
    t = put_table(t, GOAL_HEADERS, [{
        "ID": g["id"], "Goal": g["name"], "Type": g["type"], "Priority": g.get("priority") or "", "Date": g.get("date") or "",
        "Sport": g.get("sport") or "", "Distance (km)": fmt_num(m_to_km(g.get("distance_m"))),
        "Dream": (g.get("dream") or {}).get("text") or "", "Target": (g.get("target") or {}).get("text") or "",
        "Floor": (g.get("floor") or {}).get("text") or "", "Odds": g.get("odds_label") or "",
        "Checkpoints": fmt_checkpoints(g.get("checkpoints", []))} for g in L["goals"]])
    w.put(ws.path("goals"), t)

    z = L["zones"]
    t = base_text(ws, "zones")
    a = z.get("anchor") or {}
    for key, val in (("Anchor type", a.get("type")), ("Anchor value", a.get("value")), ("Anchor source", a.get("source")),
                     ("Tested on", a.get("tested_on"))):
        t = set_bullet(t, key, val or "")
    names = [x["zone"] for x in z.get("hr", [])]
    for sect in ("pace", "power", "swim"):
        names += [x["zone"] for x in z.get(sect, []) if x["zone"] not in names]
    by = {s: {x["zone"]: x for x in z.get(s, [])} for s in ("hr", "pace", "power", "swim")}
    rows = []
    for n in names:
        hr, pc, pw, sw = by["hr"].get(n, {}), by["pace"].get(n), by["power"].get(n), by["swim"].get(n)
        rows.append({"Zone": n, "Plain words": hr.get("words") or "", "RPE": hr.get("rpe") or "",
                     "HR (bpm)": HR_NA if hr.get("hr_na") else fmt_rng(hr.get("low"), hr.get("high")),
                     "Pace (/km)": fmt_rng(pc["low_s_per_km"], pc["high_s_per_km"], fmt_mss) if pc else "",
                     "Power (W)": fmt_rng(pw["low"], pw["high"]) if pw else "",
                     "Swim (/100m)": fmt_rng(sw["low_s_per_100m"], sw["high_s_per_100m"], fmt_mss) if sw else ""})
    t = put_table(t, ZONE_HEADERS_RPE if any(x.get("rpe") for x in z.get("hr", [])) else ZONE_HEADERS, rows)
    t = put_table(t, ["Date", "Old", "New", "Reason"], [{"Date": r.get("date") or "", "Old": r.get("old") or "",
                                                         "New": r.get("new") or "", "Reason": r.get("reason") or ""}
                                                        for r in z.get("reanchor_history", [])])
    w.put(ws.path("zones"), t)

    for b in L["season"].get("blocks", []):
        b["exit_result"], warning = normalize_exit_result(b.get("exit_result"))
        if warning:
            print(f"warning: block {b.get('id')}: {warning}", file=sys.stderr)
    t = base_text(ws, "season")
    t = put_table(t, SEASON_HEADERS, [{"ID": b["id"], "Block": b["name"], "Start": b.get("start") or "", "End": b.get("end") or "",
                                       "Purpose": b.get("purpose") or "", "Exit criteria": join_list(b.get("exit_criteria")),
                                       "Status": b.get("status") or "", "Exit result": b.get("exit_result") or ""}
                                      for b in L["season"]["blocks"]])
    w.put(ws.path("season"), t)
    write_season_json(ws, w, L)

    bc = L["block_current"]
    t = base_text(ws, "block")
    for key, val in (("ID", bc.get("id")), ("Block", bc.get("name")), ("Start", bc.get("start")), ("End", bc.get("end")),
                     ("Purpose", bc.get("purpose")), ("Deload pattern", bc.get("deload_pattern"))):
        t = set_bullet(t, key, val or "")
    t = put_table(t, ["Day", "Session"], [{"Day": x["day"], "Session": x["session"]} for x in bc.get("weekly_template", [])])
    t = put_table(t, ["ID", "Name", "Rule", "Last", "Best"], [{"ID": x["id"], "Name": x["name"], "Rule": x.get("rule") or "",
                                                                "Last": x.get("last") or "", "Best": x.get("best") or ""}
                                                               for x in bc.get("anchor_lineages", [])])
    t = put_lineage_history(t, bc.get("anchor_lineages", []))
    w.put(ws.path("block"), t)

    for slot in ("week_current", "week_next"):
        s = L.get(slot)
        if not s:
            continue
        wid = s["id"][3:]
        w.put(ws.path("weeks") / f"{wid}.json", json.dumps(s["week"], indent=2, ensure_ascii=False) + "\n")
        md = ws.path("weeks") / f"{wid}.md"
        t = md.read_text() if md.exists() else f"# Week {wid}\n\n- **Status:** {s['status']}\n"
        if STATUS_RE.search(t):
            t = STATUS_RE.sub(f"- **Status:** {s['status']}", t, count=1)
        else:
            t = set_bullet(t, "Status", s["status"])
        w.put(md, t)

    write_activities(ws, w, L["activities"])

    t = base_text(ws, "readiness")
    have = wsl.read_table(t, "Date")[0]
    heads = have if len(have) == len(READINESS_HEADERS) else READINESS_HEADERS  # keep an existing header's wording
    names = dict(zip(READINESS_HEADERS, heads))
    existing = {r["Date"]: r for r in table(t, "Date") if r.get("Date")}
    for r in L["readiness"]["recent"]:
        ctx = r.get("context") or {}
        cells = {names[head]: join_cell(r.get(key), ctx.get(key)) for key, head in READINESS_CELLS}
        cells[names["Sleep (h, score)"]] = join_sleep(r.get("sleep_hours"), r.get("sleep_score"), ctx.get("sleep_score"))
        existing[r["date"]] = {heads[0]: r["date"], **cells, names["Call"]: CALL_WORD.get(r.get("call"), ""),
                               names["Note"]: r.get("note") or ""}
    t = put_table(t, heads, [existing[k] for k in sorted(existing)])
    b = L["readiness"].get("baselines") or {}
    own = baselines(t, dt.date.fromisoformat(b["computed_on"])) if b.get("computed_on") else {}
    if b.get("window_days") and b["window_days"] > (own.get("window_days") or 0):
        # the log itself covers a shorter window: keep the Ledger's value, above the table so appended rows stay in it
        line = f"- **{BASELINE_KEY}:** {fmt_baseline(b)}"
        if BASELINE_KEY in bullets(t):
            t = set_bullet(t, BASELINE_KEY, fmt_baseline(b))
        else:
            t = re.sub(r"^\| Date", lambda _m: line + "\n\n| Date", t, count=1, flags=re.M)
    w.put(ws.path("readiness"), t)

    t = base_text(ws, "decisions")
    rows = {r["ID"]: r for r in table(t, "ID") if r.get("ID")}
    order = [r["ID"] for r in table(t, "ID") if r.get("ID")]
    for d in L["decisions"]["closed_recent"] + L["decisions"]["open"]:
        if d["id"] not in rows:
            order.append(d["id"])
        rows[d["id"]] = {"ID": d["id"], "Date": d.get("date") or "", "Decision": d["decision"], "Data": d.get("data") or "",
                         "Owner": d.get("owner") or "", "Would change if": d.get("would_change_if") or "",
                         "Revisit": d.get("revisit_on") or "", "Status": d.get("status") or ""}
    order.sort(key=lambda i: (rows[i]["Date"], i))
    t = put_table(t, DECISION_HEADERS, [rows[i] for i in order])
    t = set_section(t, "Archive summary", L["decisions"].get("archive_summary") or "")
    w.put(ws.path("decisions"), t)

    pr = L["progress"]
    t = base_text(ws, "progress")
    t = set_bullet(t, "Next test", pr.get("next_test") or "")
    t = put_table(t, PROGRESS_HEADERS, [{"ID": m["id"], "Marker": m["name"], "Protocol": m.get("protocol") or "",
                                         "Noise band": m.get("noise_band") or "", "Baseline": m.get("baseline") or "",
                                         "Last": m.get("last") or "", "Best": m.get("best") or "", "Trend": m.get("trend") or "",
                                         "Next test": m.get("next_test") or ""} for m in pr.get("markers", [])])
    intro = "\n".join(ln for ln in get_section(t, "Wins").splitlines() if not ln.startswith("- ")).strip()
    wins = "\n".join(f"- {x['date']}: {x['text']}" if x.get("date") else f"- {x['text']}" for x in pr.get("wins", []))
    t = set_section(t, "Wins", "\n\n".join(x for x in (intro, wins) if x))
    yoy = get_section(t, YOY_TITLE)
    if pr.get("year_over_year") or yoy:
        yoy_rows = [{"Marker": y["marker"], **{h: y.get(k) or "" for k, h in YOY_KEYS}} for y in pr.get("year_over_year", [])]
        t = set_section(t, YOY_TITLE, put_table(yoy, YOY_HEADERS, yoy_rows).strip())
    w.put(ws.path("progress"), t)

    po = L["portrait"]
    t = base_text(ws, "portrait")
    head, _pre, body = split_preamble(t, PORTRAIT_REL)
    body = "".join(f"## {title}\n\n{text}\n\n" if text else f"## {title}\n\n" for title, text in sections(body)
                   if title in PORTRAIT_TITLES)  # sections the template lacks are in notes: written above the sections
    t = "\n\n".join(x for x in (head, (po.get("notes") or "").strip()) if x) + "\n\n" + body
    t = set_section(t, "Story", keep_full(get_section(t, "Story"), po.get("story"), 600) or "")
    for key, title in PORTRAIT_LISTS:
        t = set_section(t, title, "\n".join(f"- {x}" for x in po.get(key, [])))
    t = set_section(t, "Overrides pattern", po.get("overrides_pattern") or "")
    w.put(ws.path("portrait"), t)

    card = L.get("card") or {}
    if card.get("text"):
        w.put(ws.path("card"), card["text"])

    cfg = json.loads((ws.root / wsl.CONFIG).read_text())
    cfg.setdefault("athlete", {})
    if L.get("created_at") and L["created_at"] != f"{cfg.get('created')}T00:00:00+00:00":  # a date-only value is the same instant
        cfg["created"] = L["created_at"]
    cfg["athlete"]["name"] = p.get("name") or cfg["athlete"].get("name", "")
    cfg["athlete"]["units"] = p.get("units", "metric")
    if p.get("timezone"):
        cfg["athlete"]["timezone"] = p["timezone"]
    cfg["modules"] = list(p.get("modules_on", cfg.get("modules", [])))
    con = L["connectors"]
    cfg["connector"] = {**cfg.get("connector", {}), "primary": con["primary"], "watch_push": con.get("watch_push", False)}
    if con.get("last_sync_at"):
        cfg["connector"]["last_sync_at"] = con["last_sync_at"]
    m = L["method"]
    cfg["method"] = {k: v for k, v in (("name", m.get("name") or ""), ("chosen_by", m.get("chosen_by") or ""),
                                       ("why", m.get("why")), ("adopted_on", m.get("adopted_on")),
                                       ("variant", m.get("variant"))) if v is not None}
    ob = L["onboarding"]
    cfg["onboarding"] = {"status": ob["status"], "last_step": ob.get("last_step", 9), "updated_at": ob.get("updated_at")}
    if L.get("conflicts") or "conflicts" in cfg.setdefault("ledger", {}):
        cfg["ledger"]["conflicts"] = L.get("conflicts", [])[-10:]
    if config_extra:
        cfg["ledger"].update(config_extra)
    w.put(ws.root / wsl.CONFIG, json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    ws.config = cfg
    if ws.path("card").exists():  # coach.json is the home of the setup facts: the card's Setup follows it
        text, _changes = wsl.sync_card_setup(ws.path("card").read_text(), cfg)
        w.put(ws.path("card"), text)
    return w.changed


def put_lineage_history(text, lineages):
    """Union the Ledger's lineage instances into the block's history table: rows already in the workspace stay
    (the Ledger keeps only the last few), a Ledger row replaces the workspace row of the same lineage and date,
    and the table is kept in date order. No table and nothing to write leaves the text as it is."""
    headers, existing = wsl.read_table(text, "Lineage")
    rows = {(r.get("Lineage"), r.get("Date")): r for r in existing if r.get("Lineage") and r.get("Date")}
    order = [k for k in rows]
    for lin in lineages:
        for h in lin.get("history", []):
            key = (lin["id"], h["date"])
            if key not in rows:
                order.append(key)
            rows[key] = {"Lineage": lin["id"], "Date": h["date"], "Summary": h["summary"],
                         "Score": fmt_num(h.get("score")), "Decision": h.get("decision") or ""}
    if not headers and not rows:
        return text
    order.sort(key=lambda k: k[1])  # stable: same-day rows keep their order
    body = [rows[k] for k in order]
    if headers:
        return put_table(text, LINEAGE_HISTORY_HEADERS, body)
    marker = re.search(r"^## Exit criteria", text, re.M)
    block = "## Lineage history\n\n" + wsl.write_table(LINEAGE_HISTORY_HEADERS, body) + "\n\n"
    return text[:marker.start()] + block + text[marker.start():] if marker else text.rstrip("\n") + "\n\n" + block.rstrip("\n") + "\n"


def write_season_json(ws, w, L):
    """Season file and race files from the Ledger: blocks and calendar from `season`, tiers from `goals`,
    status / result / autopsy / plan from `races`. A plan missing from the Ledger (compacted) leaves the file alone."""
    S = L["season"]
    sj = read_season_json(ws) or {}
    goals = {g["id"]: g for g in L["goals"]}
    items = {x["id"]: x for x in L.get("races", [])}
    existing = {}
    for r in sj.get("races", []):
        if isinstance(r, dict) and r.get("id"):
            existing[r.get("goal_id") or r["id"]] = r
    calendar = S.get("calendar")
    if calendar is None:  # a Ledger from before the calendar existed: keep the file's races
        calendar = list(existing)
    races = []
    for gid in calendar:
        item = items.get(gid, {})
        r = dict(existing.get(gid) or {})
        r["id"] = r.get("id") or item.get("slug") or gid.replace("_", "-")
        if r["id"] != gid:
            r["goal_id"] = gid
        if gid in goals:
            race_copy_from_goal(r, goals[gid])
        for key in ("role", "format", "result"):
            if key in item:
                if item[key] is None:
                    r.pop(key, None)
                else:
                    r[key] = item[key]
        # the autopsy's home is the race's .md (## Autopsy), copied into season.json; a workspace that keeps it in only
        # one of the two keeps it there, so a round trip adds no file and no key
        mp = ws.path("races") / f"{r['id']}.md"
        md = read(mp)
        in_json, in_md = "autopsy" in r, bool(get_section(md, "Autopsy"))
        md_home = in_md or not in_json
        if "autopsy" in item:
            if item["autopsy"] is None:
                r.pop("autopsy", None)
            elif in_json or not in_md:
                r["autopsy"] = keep_full(r.get("autopsy"), item["autopsy"], 400)
        r["status"] = item.get("status") or r.get("status") or "planned"
        r.setdefault("priority", "C")
        if item.get("plan"):
            w.put(race_plan_path(ws, r), json.dumps(item["plan"], indent=2, ensure_ascii=False) + "\n")
        if item.get("autopsy") and md_home:
            w.put(mp, set_section(md or f"# {r.get('name') or r['id']}\n", "Autopsy",
                                  keep_full(get_section(md, "Autopsy"), item["autopsy"], 400)))
        races.append(r)
    races.sort(key=lambda r: (r.get("date") or "", r["id"]))
    blocks = []
    for b in S.get("blocks", []):
        jb = {k: b[k] for k in BLOCK_FIELDS if b.get(k) not in (None, "", [])}
        blocks.append(jb)
    dates = [b.get("start") for b in S.get("blocks", []) if b.get("start")] + [r.get("date") for r in races if r.get("date")]
    year = S.get("year") or sj.get("year") or (int(min(dates)[:4]) if dates else dt.date.today().year)
    out = {"schema_version": "1.0", "id": S.get("id") or sj.get("id") or f"season-{year}", "year": year}
    objective = S.get("objective") if "objective" in S else sj.get("objective")
    if objective:
        out["objective"] = objective
    for key in ("title", "units"):
        if sj.get(key):
            out[key] = sj[key]
    out["races"], out["blocks"] = races, blocks
    if sj.get("notes"):
        out["notes"] = sj["notes"]
    w.put(ws.path("season_json"), json.dumps(out, indent=2, ensure_ascii=False) + "\n")


def write_activities(ws, w, A):
    have = {e["activity_id"] for e in wsl.all_entries(ws) if e["activity_id"]}
    for a in A.get("recent", []):
        aid = a["id"][4:]  # act_<source>_<id> -> <source>_<id>
        if aid in have:
            continue
        lines = [f"## Workout: {SPORT_HEADING.get(a.get('sport') or 'other', 'Other')}"]
        if a.get("km") is not None:
            lines.append(f"- **Distance:** {fmt_g(a['km'])} km")
        if a.get("moving_s") is not None:
            lines.append(f"- **Moving Time:** {wsl.seconds_to_clock(a['moving_s'])}")
        lines.append(f"- **Avg HR:** {a['avg_hr']} bpm" if a.get("avg_hr") is not None else "- **Avg HR:** n/a")
        if a.get("rpe") is not None:
            lines.append(f"- **RPE:** {fmt_g(a['rpe'])}")
        if a.get("classification"):
            lines.append(f"- **Classification:** {a['classification']}")
        if a.get("score_1to10") is not None:
            lines.append(f"- **Quality score:** {fmt_g(a['score_1to10'])}")
        lines += ["", "### Coach Analysis", a.get("key_note") or NO_ANALYSIS, "", f"*Activity ID: {aid}*", ""]
        day = ws.log_dir_for(a["date"]) / f"{a['date']}.md"
        text = day.read_text().rstrip("\n") + "\n\n" if day.exists() else f"# Training Log: {a['date']}\n\n"
        w.put(day, text + "\n".join(lines))
        have.add(aid)
    # history the workspace has no logs for
    logged_weeks, logged_months = set(), set()
    recent_ids = {a["id"][4:] for a in A.get("recent", [])}
    for e in wsl.all_entries(ws):  # logs the rollups don't already describe
        if e["date"] and e["activity_id"] not in recent_ids:
            logged_weeks.add(iso_week(dt.date.fromisoformat(e["date"])))
            logged_months.add(e["date"][:7])
    roll = read_rollups(ws)
    wk = {r["week_id"]: r for r in roll["weekly"]}
    mo = {r["month"]: r for r in roll["monthly"]}
    for r in A.get("weekly_rollups", []):
        if r["week_id"] not in logged_weeks:
            wk[r["week_id"]] = r
    for r in A.get("monthly_rollups", []):
        if r["month"] not in logged_months:
            mo[r["month"]] = r
    if wk or mo:
        w.put(ws.path("training_log") / ROLLUPS_FILE,
              json.dumps({"note": "History imported from an Athlete Ledger for weeks and months with no daily logs.",
                          "weekly": [wk[k] for k in sorted(wk)], "monthly": [mo[k] for k in sorted(mo)]}, indent=2) + "\n")
