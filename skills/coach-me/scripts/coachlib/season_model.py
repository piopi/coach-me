"""Load and check season.json (schemas/season.schema.json) and race-day plans (schemas/race.schema.json),
plus the date helpers the season and race pages share."""
import datetime as dt
import json
import re
from pathlib import Path

from . import SCHEMAS
from .jsonschema_lite import validate

PHASES = {  # phase -> (plain label, colour variable from the week page palette, one-line meaning)
    "base": ("Base", "var(--i-easy)", "Aerobic engine and durability"),
    "build": ("Build", "var(--i-tempo)", "Race-specific work grows"),
    "peak": ("Peak", "var(--i-threshold)", "Sharpest, most race-like weeks"),
    "taper": ("Taper", "var(--i-recovery)", "Less volume, keep the edge"),
    "recovery": ("Recovery", "var(--i-mobility)", "Absorb and reset"),
    "bridge": ("Bridge", "var(--i-steady)", "Change of sport: the new one becomes routine"),
    "transition": ("Transition", "var(--i-rest)", "Unstructured, play"),
}
TIERS = ("dream", "target", "floor")
TIER_LABEL = {"dream": "Dream", "target": "Target", "floor": "Floor"}
SPORT_LABEL = {"run": "Run", "trail_run": "Trail run", "triathlon": "Triathlon", "duathlon": "Duathlon",
               "bike": "Bike", "swim": "Swim", "open_water": "Open-water swim", "other": "Race"}
DONE_STATUS = ("done", "dnf", "cancelled")
BLOCK_CLOSED = ("done", "cut")  # block statuses that need a scored exit_result
EXIT_RESULTS = ("hit", "partial", "missed", "cut")  # the leading word of a block's exit_result
CONFIDENCE = {  # race prediction confidence (racing.md section 1) -> chip colour
    "solid": "var(--i-easy)", "rough": "var(--i-tempo)", "guess": "var(--i-vo2)"}
ODDS = {  # odds label -> chip colour
    "stretch bet": "var(--i-vo2)", "on the edge": "var(--i-tempo)", "on track": "var(--i-easy)",
    "in the bag": "var(--i-recovery)"}


class ModelError(Exception):
    """Raised with a list of problems; str() is ready to print."""

    def __init__(self, problems):
        self.problems = problems
        super().__init__("\n".join(problems))


def load_schema(name):
    return json.loads((SCHEMAS / name).read_text())


def read_json(path):
    path = Path(path)
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        raise ModelError([f"{path}: file not found"])
    except json.JSONDecodeError as e:
        raise ModelError([f"{path}: not valid JSON (line {e.lineno}, column {e.colno}: {e.msg})"])


def _date(value, path, errors):
    try:
        return dt.date.fromisoformat(value)
    except (TypeError, ValueError):
        errors.append(f"{path}: {value!r} is not a real date (YYYY-MM-DD)")
        return None


# ---------- season ----------

def normalize_exit_criteria(value):
    """A block's exit_criteria as an array: a string (a hand-written or chat-written season file) is split
    on ';' like the season.md column, so "30 km weeks; long run 14 km" -> ["30 km weeks", "long run 14 km"]."""
    if isinstance(value, str):
        return [x.strip() for x in value.split(";") if x.strip()]
    return value


def normalize_season(season):
    """In place: block exit_criteria given as a string become an array. Returns the season."""
    for b in season.get("blocks", []) if isinstance(season, dict) else []:
        if isinstance(b, dict) and isinstance(b.get("exit_criteria"), str):
            b["exit_criteria"] = normalize_exit_criteria(b["exit_criteria"])
    return season


def check_season(season, today=None):
    """Schema check, then the rules JSON Schema can't express. Returns (errors, warnings).
    Block exit_criteria written as a string are normalized to an array first (normalize_season)."""
    today = today or dt.date.today()
    normalize_season(season)
    errors = validate(season, load_schema("season.schema.json"))
    if errors:
        return errors, []
    warnings = []
    ids = {}
    spans = []
    for i, b in enumerate(season["blocks"]):
        p = f"$.blocks[{i}]"
        if b["id"] in ids:
            errors.append(f"{p}.id: '{b['id']}' already used at {ids[b['id']]}; ids must be unique")
        ids[b["id"]] = p
        a, z = _date(b["start"], f"{p}.start", errors), _date(b["end"], f"{p}.end", errors)
        if a and z:
            if z < a:
                errors.append(f"{p}.end: {z} is before start {a}")
            else:
                spans.append((a, z, i))
        status, result = b.get("status"), exit_word(b)
        if status in BLOCK_CLOSED and not result:
            warnings.append(f"{p}: block '{b['name']}' is {status}; write its exit_result "
                            f"({' / '.join(EXIT_RESULTS)}, then ': ' and what the exit criteria showed)")
        if status == "cut" and result and result != "cut":
            errors.append(f"{p}.exit_result: block '{b['name']}' is cut, so its exit_result starts with 'cut', not '{result}'")
        if result == "cut" and status != "cut":
            errors.append(f"{p}.status: exit_result says 'cut' but status is '{status}'; set status to 'cut'")
        if result and status not in BLOCK_CLOSED + ("extended",):
            warnings.append(f"{p}: block '{b['name']}' has an exit_result but status '{status}'; a reviewed block is done, extended or cut")
        if status == "cut" and z and z > today:
            errors.append(f"{p}.end: block '{b['name']}' is cut but ends {z}, after today; set end to the last day trained")
        if not b.get("exit_criteria") and b["phase"] in ("base", "build", "peak", "bridge"):
            warnings.append(f"{p}: block '{b['name']}' has no exit_criteria; the block review needs them")
    spans.sort()
    for (a1, z1, i1), (a2, z2, i2) in zip(spans, spans[1:]):
        if a2 <= z1:
            errors.append(f"$.blocks[{i2}].start: {a2} overlaps block $.blocks[{i1}] (ends {z1}); blocks follow each other")
    if [i for _a, _z, i in spans] != sorted(i for _a, _z, i in spans):
        warnings.append("$.blocks: not in date order; the page sorts them, the file reads better sorted")
    active = [b["id"] for b in season["blocks"] if b.get("status") == "active"]
    if len(active) > 1:
        errors.append(f"$.blocks: {len(active)} blocks are active ({', '.join(active)}); only one can be")
    for i, r in enumerate(season["races"]):
        p = f"$.races[{i}]"
        if r["id"] in ids:
            errors.append(f"{p}.id: '{r['id']}' already used at {ids[r['id']]}; ids must be unique")
        ids[r["id"]] = p
        day = _date(r["date"], f"{p}.date", errors)
        if "distance_km" not in r and "format" not in r:
            errors.append(f"{p}: race '{r['name']}' needs distance_km or format")
        if r["priority"] == "A" and not r.get("target"):
            errors.append(f"{p}: A race '{r['name']}' needs a target (and ideally dream and floor)")
        if r["status"] in ("done", "dnf") and not r.get("result"):
            errors.append(f"{p}: race '{r['name']}' is {r['status']}; record its result")
        for k, c in enumerate(r.get("checkpoints", [])):
            cd = _date(c["date"], f"{p}.checkpoints[{k}].date", errors)
            if cd and day and cd > day:
                errors.append(f"{p}.checkpoints[{k}].date: {cd} is after the race ({day}); checkpoints come before it")
        if day and r["status"] in ("done", "dnf") and day > today:
            warnings.append(f"{p}: race '{r['name']}' is marked {r['status']} but its date {day} is in the future")
    return errors, warnings


def exit_word(block):
    """'hit' / 'partial' / 'missed' / 'cut' from a block's exit_result, or None."""
    text = block.get("exit_result") or ""
    word = text.split(":", 1)[0].strip()
    return word if word in EXIT_RESULTS else None


def load_season(path, today=None):
    """Read and check a season file. Returns (season, warnings); raises ModelError."""
    season = read_json(path)
    errors, warnings = check_season(season, today)
    if errors:
        raise ModelError([f"{path}: {e}" for e in errors])
    return season, warnings


def season_span(season):
    """(first day, last day) the timeline shows: whole months around every block, race and checkpoint."""
    days = []
    for b in season["blocks"]:
        days += [dt.date.fromisoformat(b["start"]), dt.date.fromisoformat(b["end"])]
    for r in season["races"]:
        days.append(dt.date.fromisoformat(r["date"]))
        days += [dt.date.fromisoformat(c["date"]) for c in r.get("checkpoints", [])]
    if not days:
        y = season["year"]
        return dt.date(y, 1, 1), dt.date(y, 12, 31)
    a, z = min(days), max(days)
    a = a.replace(day=1)
    z = (z.replace(day=1) + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1)
    return a, z


def months(a, z):
    out, d = [], a.replace(day=1)
    while d <= z:
        out.append(d)
        d = (d + dt.timedelta(days=32)).replace(day=1)
    return out


def current_block(season, today):
    for b in sorted(season["blocks"], key=lambda b: b["start"]):
        if b["start"] <= today.isoformat() <= b["end"]:
            return b
    return None


def next_race(season, today, priority=None):
    """The next planned race on or after today (optionally of one priority)."""
    races = [r for r in season["races"] if r["status"] == "planned" and r["date"] >= today.isoformat()
             and (priority is None or r["priority"] == priority)]
    return min(races, key=lambda r: r["date"]) if races else None


def days_until(date_text, today):
    return (dt.date.fromisoformat(date_text) - today).days


def countdown_words(days):
    if days == 0:
        return "today"
    if days == 1:
        return "tomorrow"
    if days < 0:
        n = -days
        return f"{n} day{'s' if n != 1 else ''} ago"
    if days < 21:
        return f"in {days} days"
    w, d = divmod(days, 7)
    return f"in {w} weeks" + (f" and {d} day{'s' if d != 1 else ''}" if d else "")


# ---------- race-day plan ----------

def clock_minutes(text):
    h, m = text.split(":")
    return int(h) * 60 + int(m)


def check_race(plan):
    """Schema check, then order and placement rules. Returns (errors, warnings)."""
    errors = validate(plan, load_schema("race.schema.json"))
    if errors:
        return errors, []
    warnings = []
    _date(plan["race"]["date"], "$.race.date", errors)
    dist = plan["race"].get("distance_km")
    prev_end = None
    for i, s in enumerate(plan["sections"]):
        p = f"$.sections[{i}]"
        if s["to_km"] <= s["from_km"]:
            errors.append(f"{p}: to_km {s['to_km']:g} must be after from_km {s['from_km']:g}")
        if prev_end is not None:
            if s["from_km"] < prev_end:
                errors.append(f"{p}.from_km: {s['from_km']:g} overlaps the previous section (ends at km {prev_end:g})")
            elif s["from_km"] > prev_end:
                warnings.append(f"{p}.from_km: gap from km {prev_end:g} to {s['from_km']:g}; the course should be covered end to end")
        elif s["from_km"] != 0:
            warnings.append(f"{p}.from_km: the first section starts at km {s['from_km']:g}, not at the start line")
        prev_end = s["to_km"]
    if dist and prev_end is not None and abs(prev_end - dist) > 0.05 * dist:
        warnings.append(f"$.sections: they end at km {prev_end:g} but the race is {dist:g} km")
    if not any(s.get("hr_ceiling") for s in plan["sections"]):
        warnings.append("$.sections: no hr_ceiling anywhere; give at least the opening section one so the start stays controlled")
    last = None
    for i, f in enumerate(plan["fuelling"]):
        p = f"$.fuelling[{i}]"
        if "time" not in f and "km" not in f:
            errors.append(f"{p}: '{f['what']}' needs a time (h:mm on the race clock) or a km")
            continue
        key = ("t", clock_minutes(f["time"])) if "time" in f else ("k", f["km"])
        if last and last[0] == key[0] and key[1] < last[1]:
            errors.append(f"{p}: out of order (comes before the line above it); list fuel in race order")
        last = key
        if dist and f.get("km") is not None and f["km"] > dist:
            errors.append(f"{p}.km: {f['km']:g} is past the finish ({dist:g} km)")
    for t in TIERS:
        if not plan["prediction"][t]["time"].strip():
            errors.append(f"$.prediction.{t}.time: must not be blank")
    return errors, warnings


def load_race(path):
    plan = read_json(path)
    errors, warnings = check_race(plan)
    if errors:
        raise ModelError([f"{path}: {e}" for e in errors])
    return plan, warnings


def parse_duration(text):
    """'1:45:00' or '45:30' -> seconds; None when the text is not a clock time."""
    m = re.fullmatch(r"\s*(?:(\d+):)?(\d{1,2}):(\d{2})\s*", text or "")
    if not m:
        return None
    return int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3))


def fuel_totals(plan):
    """Total carbs (g) and fluid (ml) in the schedule, and carbs per hour against the Target time when it is a clock time."""
    carbs = sum(f.get("carbs_g") or 0 for f in plan["fuelling"])
    fluid = sum(f.get("fluid_ml") or 0 for f in plan["fuelling"])
    secs = parse_duration(plan["prediction"]["target"]["time"])
    per_hour = round(carbs / (secs / 3600)) if secs and carbs else None
    return {"carbs_g": carbs, "fluid_ml": fluid, "carbs_per_hour": per_hour, "target_s": secs}


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")[:40] or "race"
