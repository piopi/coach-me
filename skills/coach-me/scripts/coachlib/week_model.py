"""Load and check a week.json (schemas/week.schema.json) and the helpers every renderer shares."""
import datetime as dt
import json
from pathlib import Path

from . import SCHEMAS
from .jsonschema_lite import validate

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

# intensity key -> (plain label, light colour, dark colour, rank for "how hard")
INTENSITY = {
    "rest": ("Rest", "#c9d1cc", "#3a4540", 0),
    "recovery": ("Recovery", "#a9c6d2", "#4f7685", 1),
    "easy": ("Easy", "#6aa98d", "#5fa386", 2),
    "steady": ("Steady", "#b7b34a", "#b0ac4c", 3),
    "tempo": ("Tempo", "#d9a33a", "#dcaa48", 4),
    "threshold": ("Threshold", "#df7a35", "#e5864a", 5),
    "vo2": ("Hard intervals", "#c4405a", "#d65c74", 6),
    "race": ("Race", "#8e2f6d", "#c0569b", 7),
    "strength": ("Strength", "#5f5c8e", "#8c88c4", 3),
    "mobility": ("Mobility", "#8fa5b8", "#7d93a6", 1),
}

STEP_DEFAULT_INTENSITY = {
    "warmup": "easy", "cooldown": "easy", "active": "steady", "interval": "threshold",
    "recovery": "recovery", "rest": "rest",
}

SPORT_LABEL = {
    "run": "Run", "trail_run": "Trail run", "bike": "Bike", "indoor_bike": "Indoor bike",
    "swim": "Swim", "open_water": "Open-water swim", "strength": "Strength",
    "mobility": "Mobility", "walk": "Walk", "hike": "Hike", "rest": "Rest", "other": "Other",
}

# sport -> the family used for weekly totals
SPORT_FAMILY = {
    "run": "run", "trail_run": "run", "bike": "bike", "indoor_bike": "bike", "swim": "swim",
    "open_water": "swim", "strength": "strength", "mobility": "mobility", "walk": "other",
    "hike": "other", "rest": "rest", "other": "other",
}

TARGET_NAMES = {"pace": "Pace", "hr": "Heart rate", "power": "Power", "rpe": "Effort", "other": "Also"}

TARGET_UNITS = {
    "pace": {"s/km", "s/mi", "s/100m", "s/100yd"},
    "hr": {"bpm", "%hrmax"},
    "power": {"w", "%ftp"},
    "rpe": {"rpe"},
}


class WeekError(Exception):
    """Raised with a list of problems; str() is ready to print."""

    def __init__(self, problems):
        self.problems = problems
        super().__init__("\n".join(problems))


def load_schema(name="week.schema.json"):
    return json.loads((SCHEMAS / name).read_text())


def load(path, allow_incomplete=False):
    """Read and check a week file. Returns (week, warnings); raises WeekError on problems."""
    path = Path(path)
    try:
        week = json.loads(path.read_text())
    except FileNotFoundError:
        raise WeekError([f"{path}: file not found"])
    except json.JSONDecodeError as e:
        raise WeekError([f"{path}: not valid JSON (line {e.lineno}, column {e.colno}: {e.msg})"])
    errors, warnings = check(week, allow_incomplete)
    if errors:
        raise WeekError([f"{path}: {e}" for e in errors])
    return week, warnings


def check(week, allow_incomplete=False):
    """Schema check, then the rules JSON Schema can't express. Returns (errors, warnings).
    allow_incomplete: content still to be written (fallbacks of a key session, a strength session's
    exercises) is a warning, not an error, so a mid-week edit can go out while another day is unfinished."""
    errors = validate(week, load_schema())
    if errors:
        return errors, []
    warnings = []
    # dates
    try:
        start = dt.date.fromisoformat(week["start_date"])
    except ValueError:
        return [f"$.start_date: {week['start_date']!r} is not a real date"], []
    year, wk, weekday = start.isocalendar()
    if weekday != 1:
        errors.append(f"$.start_date: {start} is a {start:%A}; the week starts on Monday")
    if f"{year}-W{wk:02d}" != week["week"]:
        errors.append(f"$.week: {week['week']} does not match start_date {start} (ISO week {year}-W{wk:02d})")
    for i, day in enumerate(week["days"]):
        want = start + dt.timedelta(days=i)
        if day["date"] != want.isoformat():
            errors.append(f"$.days[{i}].date: is {day['date']}, expected {want} ({DAY_NAMES[i]})")
    # sessions
    seen = {}
    incomplete = []  # missing content, not a broken file: warnings with allow_incomplete
    for i, day in enumerate(week["days"]):
        for j, s in enumerate(day["sessions"]):
            p = f"$.days[{i}].sessions[{j}]"
            if s["id"] in seen:
                errors.append(f"{p}.id: '{s['id']}' already used at {seen[s['id']]}; ids must be unique")
            seen[s["id"]] = p
            if s.get("key") and not s.get("fallbacks") and s["intensity"] != "race":  # a race's plan B is its race page
                incomplete.append(f"{p}: key session '{s['title']}' needs fallbacks (tiers for a bad day)")
            w = s.get("watch") or {}
            if w.get("status") in ("sent", "updated") and w.get("date") and w["date"] != day["date"]:
                warnings.append(f"{p}: '{s['id']}' moved after push (on the watch for {w['date']}, now {day['date']}): "
                                "update or delete on the watch")
            elif w.get("status") == "exported" and w.get("date") and w["date"] != day["date"]:
                warnings.append(f"{p}: '{s['id']}' moved after export (file made for {w['date']}, now {day['date']}): "
                                "re-export it and tell the athlete to replace the old file or calendar event")
            tiers = [f["tier"] for f in s.get("fallbacks", [])]
            if tiers != sorted(set(tiers)):
                errors.append(f"{p}.fallbacks: tiers must be unique and ascending, got {tiers}")
            if s["sport"] == "strength" and not s.get("exercises"):
                incomplete.append(f"{p}: strength session '{s['title']}' needs an ordered exercises table")
            if s["sport"] == "rest" and s["intensity"] != "rest":
                errors.append(f"{p}.intensity: a rest session has intensity 'rest'")
            if s.get("exercises") and s["sport"] not in ("strength", "mobility", "other"):
                warnings.append(f"{p}: exercises on a {s['sport']} session are shown but not exported")
            for k, step in enumerate(s.get("steps", [])):
                errors.extend(_check_step(step, f"{p}.steps[{k}]", depth=1))
            dist = s.get("distance")
            if dist and week["units"] == "imperial" and dist["unit"] in ("km", "m") and s["sport"] not in ("swim", "open_water"):
                warnings.append(f"{p}.distance: athlete uses imperial units but this is in {dist['unit']}")
            if s["sport"] != "rest" and "duration_min" not in s and estimate_seconds(s.get("steps", [])) is None:
                warnings.append(f"{p}: no duration_min and steps don't add up to a time; the strip shows it without a length")
    if allow_incomplete:
        warnings = [f"incomplete: {x}" for x in incomplete] + warnings
    else:
        errors += incomplete
    return errors, warnings


def _check_step(step, p, depth):
    errors = []
    if step["type"] == "repeat":
        if "count" not in step or "steps" not in step:
            errors.append(f"{p}: a repeat step needs 'count' (2-99) and 'steps'")
        if "duration" in step or "target" in step:
            errors.append(f"{p}: a repeat step has no duration or target; put them on its child steps")
        if depth >= 2:
            errors.append(f"{p}: repeats nest at most one level deep (watches drop deeper nesting)")
        for k, child in enumerate(step.get("steps", [])):
            errors.extend(_check_step(child, f"{p}.steps[{k}]", depth + 1))
        return errors
    if "count" in step or "steps" in step:
        errors.append(f"{p}: only type 'repeat' takes 'count' and 'steps'")
    d = step.get("duration")
    if d is None:
        errors.append(f"{p}: needs a duration ({{\"type\": \"time\", \"value\": seconds}}, distance in metres, or open)")
    elif d["type"] == "open" and "value" in d:
        errors.append(f"{p}.duration: an open duration has no value")
    elif d["type"] != "open" and "value" not in d:
        unit = "seconds" if d["type"] == "time" else "metres"
        errors.append(f"{p}.duration: a {d['type']} duration needs a value in {unit}")
    t = step.get("target")
    if t and t["type"] != "open":
        missing = [k for k in ("low", "high", "unit") if k not in t]
        if missing:
            errors.append(f"{p}.target: a {t['type']} target needs {', '.join(missing)}")
        else:
            if t["unit"] not in TARGET_UNITS[t["type"]]:
                errors.append(f"{p}.target.unit: '{t['unit']}' is not a {t['type']} unit (use one of {sorted(TARGET_UNITS[t['type']])})")
            if t["low"] > t["high"]:
                errors.append(f"{p}.target: low {t['low']} is above high {t['high']} (for pace, low is the faster number)")
            if t["type"] == "rpe" and not (1 <= t["low"] <= t["high"] <= 10):
                errors.append(f"{p}.target: RPE runs 1-10")
            if t["unit"] in ("%hrmax",) and t["high"] > 100:
                errors.append(f"{p}.target: %hrmax above 100")
            if t["unit"] == "bpm" and not (40 <= t["low"] and t["high"] <= 230):
                errors.append(f"{p}.target: heart rate {t['low']}-{t['high']} bpm is outside 40-230")
            if t["unit"] in ("s/km", "s/mi") and not (120 <= t["low"] and t["high"] <= 1500):
                errors.append(f"{p}.target: pace {t['low']}-{t['high']} {t['unit']} looks wrong (pace is seconds per unit, e.g. 330 = 5:30)")
    elif t and any(k in t for k in ("low", "high", "unit")):
        errors.append(f"{p}.target: an open target has no low/high/unit")
    return errors


# ---------- shared helpers ----------

def days_with_dates(week):
    start = dt.date.fromisoformat(week["start_date"])
    for i, day in enumerate(week["days"]):
        yield DAY_NAMES[i], start + dt.timedelta(days=i), day


def all_sessions(week):
    for name, date, day in days_with_dates(week):
        for s in day["sessions"]:
            yield name, date, s


def flatten_steps(steps):
    """Expand repeats into a flat list of plain steps, in execution order."""
    out = []
    for step in steps:
        if step["type"] == "repeat":
            for _ in range(step["count"]):
                out.extend(flatten_steps(step["steps"]))
        else:
            out.append(step)
    return out


def pace_midpoint_s_per_m(target):
    if not target or target["type"] != "pace":
        return None
    per = {"s/km": 1000, "s/mi": 1609.344, "s/100m": 100, "s/100yd": 91.44}[target["unit"]]
    return (target["low"] + target["high"]) / 2 / per


def step_seconds(step):
    d = step["duration"]
    if d["type"] == "time":
        return d["value"]
    if d["type"] == "distance":
        spm = pace_midpoint_s_per_m(step.get("target"))
        return d["value"] * spm if spm else None
    return None


def estimate_seconds(steps):
    """Total seconds of a step list, or None if any step's length is unknown."""
    total = 0.0
    for step in flatten_steps(steps):
        s = step_seconds(step)
        if s is None:
            return None
        total += s
    return total


def session_minutes(s):
    if "duration_min" in s:
        return s["duration_min"]
    sec = estimate_seconds(s.get("steps", []))
    return round(sec / 60) if sec else 0


def step_intensity(step):
    return step.get("intensity") or STEP_DEFAULT_INTENSITY.get(step["type"], "steady")


def fmt_minutes(m):
    m = int(round(m))
    if m < 60:
        return f"{m} min"
    h, r = divmod(m, 60)
    return f"{h} h" if r == 0 else f"{h} h {r:02d}"


def fmt_seconds(sec):
    """A step length, exact: whole minutes as 'N min' (or 'H h MM'), under 2 min as '90 s', else 'm:ss min'."""
    if sec % 60 == 0 and sec >= 60:
        return fmt_minutes(sec / 60)
    if sec < 120:
        return f"{sec:g} s"
    return f"{fmt_clock(sec)} min"


def fmt_clock(sec):
    sec = int(round(sec))
    m, s = divmod(sec, 60)
    if m >= 60:
        h, m = divmod(m, 60)
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def fmt_distance(value_m, units):
    if units == "imperial":
        mi = value_m / 1609.344
        return f"{mi:.2f} mi".replace(".00 ", " ") if mi >= 0.5 else f"{value_m / 0.9144:.0f} yd"
    return f"{value_m / 1000:g} km" if value_m >= 1000 else f"{value_m:g} m"


def fmt_target(t):
    if not t or t["type"] == "open":
        return ""
    if t["type"] == "pace":
        lo, hi = fmt_clock(t["low"]), fmt_clock(t["high"])
        unit = t["unit"][1:]
        return f"{lo}{unit}" if lo == hi else f"{lo}-{hi}{unit}"
    lo, hi = f"{t['low']:g}", f"{t['high']:g}"
    unit = {"bpm": " bpm", "%hrmax": "% max HR", "w": " W", "%ftp": "% FTP", "rpe": ""}[t["unit"]]
    rng = lo if lo == hi else f"{lo}-{hi}"
    return f"RPE {rng}" if t["type"] == "rpe" else f"{rng}{unit}"


def fmt_step(step, units):
    d = step["duration"]
    if d["type"] == "time":
        length = fmt_seconds(d["value"])
    elif d["type"] == "distance":
        length = fmt_distance(d["value"], units)
    else:
        length = "until lap press"
    label = step.get("label") or step["type"].capitalize()
    target = fmt_target(step.get("target"))
    return f"{label} {length}" + (f" @ {target}" if target else "")


def describe_steps(steps, units):
    """Plain-text lines for a step list, repeats shown as 'N x (...)'."""
    lines = []
    for step in steps:
        if step["type"] == "repeat":
            inner = " + ".join(fmt_step(c, units) if c["type"] != "repeat" else "; ".join(describe_steps([c], units)) for c in step["steps"])
            lines.append(f"{step['count']} x ({inner})")
        else:
            lines.append(fmt_step(step, units))
    return lines


def session_distance_m(s):
    d = s.get("distance")
    if not d:
        return 0.0
    return d["value"] * {"km": 1000, "mi": 1609.344, "m": 1, "yd": 0.9144}[d["unit"]]


def totals(week):
    """Per sport family: minutes, metres, sessions. Ordered by minutes."""
    out = {}
    for _n, _d, s in all_sessions(week):
        fam = SPORT_FAMILY[s["sport"]]
        if fam == "rest":
            continue
        t = out.setdefault(fam, {"minutes": 0, "metres": 0.0, "sessions": 0})
        t["minutes"] += session_minutes(s)
        t["metres"] += session_distance_m(s)
        t["sessions"] += 1
    return dict(sorted(out.items(), key=lambda kv: -kv[1]["minutes"]))


def tier_letter(n):
    """week.json tier 1-6 is fallback tier A-F (references/planning.md section 8; A = as prescribed)."""
    return "ABCDEF"[n - 1] if isinstance(n, int) and 1 <= n <= 6 else str(n)


def lower_first(text):
    return text[:1].lower() + text[1:]
