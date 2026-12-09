#!/usr/bin/env python3
"""Baseline facts from an athlete's activity history (onboarding step 3).

    python3 -I scripts/history_baseline.py activities.jsonl [--as-of YYYY-MM-DD]
    python3 -I scripts/history_baseline.py activities.csv --max-hr 188 --rest-hr 52 [--lt1-hr 150] [--json]

Input: a normalized activities file, one activity per row, built by the agent from whatever the
connector returned. JSON lines (.jsonl/.ndjson/.json: one object per line, or a JSON array) or
CSV with a header row. Fields:
  date         required  YYYY-MM-DD or an ISO datetime (local time of the start)
  sport        required  run, trail_run, bike, indoor_bike, swim, open_water, walk, hike,
                         strength, mobility, other (common platform names like Ride, VirtualRide,
                         TrailRun, Swim, WeightTraining are mapped)
  duration_s   required  moving time in seconds
  distance_m   optional  metres
  elevation_m  optional  total ascent, metres
  avg_hr       optional  bpm
  max_hr       optional  bpm
  source       optional  strava, garmin, coros, ... (with id it forms the activity id)
  id           optional  the platform's activity id
  race         optional  true for races and all-out efforts (CSV: true/1/yes)
  name         optional  title (keywords like "tempo", "4x1km", "long", "hills", "parkrun" type the session)
  laps         optional  JSON only: [{"duration_s", "distance_m", "avg_hr"}, ...] the watch's laps; repeated
                         fast/slow laps mark an interval session

Prints, for the 4 weeks, 12 weeks and 12 months up to --as-of (default: the latest activity):
weekly volume by sport (mean km and hours per week) and the peak week; the longest session per
sport in the last 30 days and 12 months (spike guard); consistency (weeks with a session, sessions
per week, every gap of 14+ days); races and all-out efforts flagged race=true; data gaps (no HR,
short window); and, when --max-hr and --rest-hr are given, the share of time moderate or harder
(activities whose average HR is above LT1: --lt1-hr, else the template ~69% of HR reserve, labelled
as a template). Every number is computed from the file; anything that can't be is printed "no data".

The training fingerprint (always in --json as "fingerprint"; --fingerprint prints only it) reads the
last 12 weeks, plus a 12-month summary: sessions per week by sport, which weekdays they train, the
typical long-session day and length, sessions per week by type in the workout library's categories
(easy, long, threshold/tempo, VO2/intervals, hills, race/test, strength, cross), time below / around /
above threshold by HR (LT1 = --lt1-hr, LT2 = --lthr, else template %HRR boundaries, labelled), and the
closest method with a confidence word (solid / rough / guess) and its reasons. Each session is typed
from its name, its lap structure, its HR against the boundaries, then its duration; the rules and every
threshold they use sit in one table, FINGERPRINT_RULES (coach convention unless a source is named).

Exit codes: 0 printed, 1 the file has problems (each printed as "row N: field: problem"), 2 usage.
"""
import argparse
import csv
import datetime as dt
import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

SPORT_ALIASES = {
    "run": "run", "running": "run", "treadmill": "run", "virtualrun": "run", "trail_run": "trail_run",
    "trailrun": "trail_run", "trail running": "trail_run", "bike": "bike", "ride": "bike", "cycling": "bike",
    "road_biking": "bike", "gravelride": "bike", "mountainbikeride": "bike", "ebikeride": "bike",
    "indoor_bike": "indoor_bike", "virtualride": "indoor_bike", "indoor_cycling": "indoor_bike",
    "swim": "swim", "swimming": "swim", "lap_swimming": "swim", "pool_swim": "swim",
    "open_water": "open_water", "open_water_swimming": "open_water", "walk": "walk", "walking": "walk",
    "hike": "hike", "hiking": "hike", "strength": "strength", "weighttraining": "strength",
    "strength_training": "strength", "workout": "other", "crossfit": "strength", "mobility": "mobility",
    "yoga": "mobility", "pilates": "mobility", "other": "other",
}
FAMILY = {"run": "run", "trail_run": "run", "bike": "bike", "indoor_bike": "bike", "swim": "swim",
          "open_water": "swim", "walk": "walk/hike", "hike": "walk/hike", "strength": "strength",
          "mobility": "mobility", "other": "other"}
TEMPLATE_LT1_PCT_HRR = 0.69  # references/science/zones-and-tests.md example template; re-derive per athlete
TEMPLATE_LT2_PCT_HRR = 0.86  # same template: Z4b threshold starts ~86% HRR (around LT2); re-derive per athlete


GAP_DAYS = 14  # a break of this many days or more is a gap


def to_num(v, field, row, errors, integer=False):
    if v in (None, ""):
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        errors.append(f"row {row}: {field}: {v!r} is not a number")
        return None
    if x < 0:
        errors.append(f"row {row}: {field}: negative")
        return None
    return int(round(x)) if integer else x


def load(path):
    p = Path(path)
    text = p.read_text()
    raw = []
    if p.suffix.lower() == ".csv":
        raw = list(csv.DictReader(text.splitlines()))
    else:
        stripped = text.strip()
        if stripped.startswith("["):
            raw = json.loads(stripped)
        else:
            for i, line in enumerate(text.splitlines(), 1):
                if line.strip():
                    try:
                        raw.append(json.loads(line))
                    except json.JSONDecodeError as e:
                        raise ValueError(f"row {i}: not valid JSON ({e.msg})")
    acts, errors = [], []
    for i, r in enumerate(raw, 1):
        if not isinstance(r, dict):
            errors.append(f"row {i}: not an object")
            continue
        d = str(r.get("date", ""))[:10]
        try:
            date = dt.date.fromisoformat(d)
        except ValueError:
            errors.append(f"row {i}: date: {r.get('date')!r} is not YYYY-MM-DD")
            continue
        sport_raw = str(r.get("sport", "")).strip()
        sport = SPORT_ALIASES.get(sport_raw.lower().replace(" ", "_")) or SPORT_ALIASES.get(sport_raw.lower())
        if not sport:
            errors.append(f"row {i}: sport: {sport_raw!r} unknown (use {', '.join(sorted(set(SPORT_ALIASES.values())))})")
            continue
        dur = to_num(r.get("duration_s"), "duration_s", i, errors)
        if dur is None:
            errors.append(f"row {i}: duration_s: required (moving seconds)")
            continue
        race = r.get("race")
        race = race if isinstance(race, bool) else str(race).strip().lower() in ("true", "1", "yes")
        laps = []
        if r.get("laps") not in (None, ""):
            if not isinstance(r["laps"], list):
                errors.append(f"row {i}: laps: a list of {{duration_s, distance_m, avg_hr}} objects")
            else:
                for j, lp in enumerate(r["laps"], 1):
                    ld = to_num(lp.get("duration_s"), f"laps[{j}].duration_s", i, errors) if isinstance(lp, dict) else None
                    if not ld:
                        errors.append(f"row {i}: laps[{j}]: needs duration_s > 0")
                        continue
                    laps.append({"duration_s": ld, "distance_m": to_num(lp.get("distance_m"), f"laps[{j}].distance_m", i, errors),
                                 "avg_hr": to_num(lp.get("avg_hr"), f"laps[{j}].avg_hr", i, errors, True)})
        acts.append({
            "date": date, "sport": sport, "family": FAMILY[sport], "duration_s": dur,
            "distance_m": to_num(r.get("distance_m"), "distance_m", i, errors),
            "elevation_m": to_num(r.get("elevation_m"), "elevation_m", i, errors),
            "avg_hr": to_num(r.get("avg_hr"), "avg_hr", i, errors, True),
            "max_hr": to_num(r.get("max_hr"), "max_hr", i, errors, True),
            "id": f"{r['source']}_{r['id']}" if r.get("source") and r.get("id") else r.get("id"),
            "race": race, "name": r.get("name") or "", "laps": laps,
        })
    return acts, errors


def fmt_h(sec):
    m = int(round(sec / 60))
    return f"{m // 60}:{m % 60:02d}"


def fmt_pace(sec_per_km):
    s = int(round(sec_per_km))
    return f"{s // 60}:{s % 60:02d}/km"


def year_days(as_of):
    """Days in the 12 months ending on as_of, inclusive: 365, or 366 when the span holds a 29 February."""
    try:
        start = as_of.replace(year=as_of.year - 1)
    except ValueError:  # as_of is 29 February
        start = as_of.replace(year=as_of.year - 1, day=28)
    return (as_of - start).days


def baseline(acts, as_of, max_hr=None, rest_hr=None, lt1_hr=None, lthr=None):
    res = {"as_of": as_of.isoformat()}
    ydays = year_days(as_of)
    acts = [a for a in acts if a["date"] <= as_of]
    if not acts:
        res["first"] = None
        return res
    first = min(a["date"] for a in acts)
    res["first"], res["activities"] = first.isoformat(), len(acts)
    res["span_days"] = (as_of - first).days + 1

    vol = {}
    for label, weeks in (("4w", 4), ("12w", 12), ("12mo", 52)):
        start = as_of - dt.timedelta(days=weeks * 7 - 1)
        eff_weeks = min(weeks, max(1, ((as_of - max(start, first)).days + 1) / 7))
        by = defaultdict(lambda: {"km": 0.0, "h": 0.0, "n": 0})
        for a in acts:
            if a["date"] >= start:
                b = by[a["family"]]
                b["km"] += (a["distance_m"] or 0) / 1000
                b["h"] += a["duration_s"] / 3600
                b["n"] += 1
        vol[label] = {"weeks": round(eff_weeks, 1), "short": eff_weeks < weeks,
                      "per_week": {f: {"km": round(v["km"] / eff_weeks, 1), "h": round(v["h"] / eff_weeks, 2),
                                       "sessions": round(v["n"] / eff_weeks, 1)} for f, v in sorted(by.items())}}
    res["volume"] = vol

    year_start = as_of - dt.timedelta(days=ydays - 1)
    year = [a for a in acts if a["date"] >= year_start]
    weeks = defaultdict(lambda: defaultdict(lambda: {"km": 0.0, "h": 0.0}))
    for a in year:
        y, w, _ = a["date"].isocalendar()
        wk = weeks[f"{y}-W{w:02d}"][a["family"]]
        wk["km"] += (a["distance_m"] or 0) / 1000
        wk["h"] += a["duration_s"] / 3600
    peak = max(weeks.items(), key=lambda kv: sum(v["h"] for v in kv[1].values()), default=None)
    res["peak_week"] = None if not peak else {
        "week": peak[0], "h": round(sum(v["h"] for v in peak[1].values()), 2),
        "by_sport": {f: {"km": round(v["km"], 1), "h": round(v["h"], 2)} for f, v in sorted(peak[1].items())}}

    longest = {}
    for label, days in (("30d", 30), ("12mo", ydays)):
        start = as_of - dt.timedelta(days=days - 1)
        best = {}
        for a in acts:
            if a["date"] < start:
                continue
            cur = best.get(a["family"])
            key = (a["distance_m"] or 0, a["duration_s"])
            if cur is None or key >= ((cur["distance_m"] or 0), cur["duration_s"]):
                best[a["family"]] = a
        longest[label] = {f: {"date": a["date"].isoformat(), "km": round((a["distance_m"] or 0) / 1000, 2) or None,
                              "duration": fmt_h(a["duration_s"]), "name": a["name"]} for f, a in sorted(best.items())}
    res["longest"] = longest

    active_weeks = {a["date"].isocalendar()[:2] for a in year}
    n_weeks = min(52, max(1, -(-((as_of - max(year_start, first)).days + 1) // 7)))
    dates = sorted({a["date"] for a in year})
    gaps = []
    prev = max(year_start, first) - dt.timedelta(days=1)
    for d in dates + [as_of + dt.timedelta(days=1)]:
        if (d - prev).days - 1 >= GAP_DAYS:
            gaps.append({"from": (prev + dt.timedelta(days=1)).isoformat(), "to": (d - dt.timedelta(days=1)).isoformat(),
                         "days": (d - prev).days - 1})
        prev = d
    res["consistency"] = {"weeks_with_session": len(active_weeks), "weeks_counted": n_weeks,
                          "sessions_per_week": round(len(year) / n_weeks, 1), "gaps_14d_plus": gaps}

    res["races"] = [{"date": a["date"].isoformat(), "sport": a["sport"], "name": a["name"],
                     "km": round(a["distance_m"] / 1000, 2) if a["distance_m"] else None,
                     "time": fmt_h(a["duration_s"]) if a["duration_s"] < 3600 * 10 else None,
                     "pace": fmt_pace(a["duration_s"] / (a["distance_m"] / 1000))
                     if a["distance_m"] and FAMILY[a["sport"]] == "run" else None}
                    for a in sorted(year, key=lambda a: a["date"]) if a["race"]]

    with_hr = [a for a in year if a["avg_hr"]]
    res["hr_coverage"] = round(len(with_hr) / len(year), 2) if year else 0
    res["max_hr_seen"] = max((a["max_hr"] or 0 for a in year), default=0) or None
    if max_hr and rest_hr and with_hr:
        boundary = lt1_hr or round(rest_hr + TEMPLATE_LT1_PCT_HRR * (max_hr - rest_hr))
        mod = sum(a["duration_s"] for a in with_hr if a["avg_hr"] > boundary)
        tot = sum(a["duration_s"] for a in with_hr)
        res["intensity_mix"] = {"boundary_bpm": boundary, "boundary_source": "lt1_hr" if lt1_hr else "template ~69% HRR",
                                "moderate_or_harder_share": round(mod / tot, 2),
                                "method": "activity average HR above the boundary (per activity, not per second)"}
    else:
        res["intensity_mix"] = None

    gaps_data = []
    # short history: the first activity comes 14+ days into the 12-month window (a shorter lead-in is
    # just days without training, the same threshold as the gaps above)
    if (first - year_start).days >= GAP_DAYS:
        gaps_data.append(f"only {res['span_days']} days of history (12 months = {ydays} days wanted)")
    if res["hr_coverage"] < 0.5:
        gaps_data.append(f"HR on {int(res['hr_coverage'] * 100)}% of activities")
    if not res["races"]:
        gaps_data.append("no races or all-out efforts flagged")
    if not any(a["distance_m"] for a in year):
        gaps_data.append("no distances")
    res["data_gaps"] = gaps_data
    res["fingerprint"] = fingerprint(acts, as_of, max_hr, rest_hr, lt1_hr, lthr)
    return res


# ---------------------------------------------------------------- training fingerprint
# How the athlete trains now, read from history (onboarding step 3, method choice at step 6).

CATEGORIES = ["easy", "long", "threshold", "vo2", "hills", "race", "strength", "cross"]  # workout library families
CATEGORY_WORDS = {"easy": "easy", "long": "long", "threshold": "threshold/tempo", "vo2": "VO2/intervals",
                  "hills": "hills", "race": "race/test", "strength": "strength", "cross": "cross"}
QUALITY = ("threshold", "vo2", "hills")  # the sessions that take a quality slot (references/planning.md section 3)
ENDURANCE = ("run", "bike", "swim")
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

# FINGERPRINT_RULES: the one table behind the fingerprint. Every threshold is coach convention (a rule for
# reading history, not physiology) unless its comment names a source. Change a rule here and nowhere else.
FINGERPRINT_RULES = {
    "window_weeks": 12,
    # Session typing: tried in order, the first rule that matches types the session.
    "sessions": [
        ("race", "flag", None),             # the row says race=true
        ("strength", "family", ("strength",)),
        ("cross", "family", ("walk/hike", "mobility", "other")),
        ("race", "name", r"\brace\b|parkrun|time[ -]?trial|\btt\b|\btest\b|half[ -]marathon|marathon(?! ?pace)"),
        ("hills", "name", r"\bhills?\b|hill repeats|\bclimbs?\b|uphill"),
        ("threshold", "name", r"tempo|threshold|\blt\b|cruise|sweet ?spot|\bftp\b|\bcss\b|sub-?t\b|steady state"
                              r"|marathon pace|\bmp\b|over-?unders?|norwegian"),
        ("vo2", "name", r"vo2|interval|\d+ ?x ?\d+|\breps\b|track|fartlek|30/30|speed|sprints?"),
        ("long", "name", r"\blong\b|\blsd\b"),
        ("easy", "name", r"easy|recovery|\bz[12]\b|aerobic|commute|shake ?out"),
        ("hills", "laps+climb", 30),        # interval laps on a course climbing 30+ m per km
        ("intervals", "laps", 0.15),        # 3+ fast lap groups, fast laps 15%+ quicker than slow ones (HR: 8%+)
        ("long", "duration", {"run": 75, "bike": 150, "swim": 60, "x_median": 1.4}),  # min minutes AND 1.4 x the sport's median
        ("threshold", "hr", 0.5),           # average HR past the midpoint between LT1 and LT2
        ("easy", "default", None),
    ],
    "lap_hr_gap": 0.08,                     # HR-only laps: fast group's HR 8%+ above the slow group's
    "vo2_rep_max_s": 300,                   # interval reps up to 5 min are VO2 work (Daniels' Running Formula: I-pace bouts 3-5 min)
    "main_sport_share": 0.15,               # a sport with 15%+ of endurance time is a main sport (else it's cross-training)
    "usual_day_share": 0.5,                 # a weekday trained in half the weeks or more is a usual day
    # Closest method: tried in order, the first test that passes names it. f = the features below.
    "methods": [
        ("default-pyramidal", "irregular or new: the first-timer path",
         lambda f: f["consistency"] < 0.6 or f["sessions_pw"] < 2.5),
        ("80-20", "multi-sport, 80/20-like", lambda f: len(f["main_sports"]) >= 2 and f["below"] >= 0.75),
        ("default-pyramidal", "multi-sport, pyramidal-like", lambda f: len(f["main_sports"]) >= 2),
        ("maffetone", "Maffetone-like: HR-capped aerobic",
         lambda f: f["basis"] == "hr" and f["quality_pw"] <= 0.25 and f["around"] + f["above"] <= 0.05),
        ("norwegian", "Norwegian-like: frequent threshold reps",
         lambda f: f["threshold_reps_pw"] >= 1.5 and f["vo2_pw"] <= 0.5),
        ("hansons", "Hansons-like: many run days, capped long run",
         lambda f: f["run_days_pw"] >= 5.5 and 0 < f["long_share"] <= 0.25 and f["quality_pw"] >= 1.5),
        ("pfitzinger", "Pfitzinger-like: mileage, medium-long and LT runs",
         lambda f: f["run_days_pw"] >= 5 and f["medium_long_pw"] >= 0.75 and f["threshold_pw"] >= 0.75),
        ("80-20", "80/20-like: easy truly easy, hard truly hard",
         lambda f: f["below"] >= 0.75 and f["above"] >= f["around"] and f["quality_pw"] >= 1),
        ("default-pyramidal", "threshold-heavy: closest is the default pyramidal",
         lambda f: f["around"] >= 0.25 or f["threshold_pw"] >= 2),
        ("default-pyramidal", "pyramidal-like", lambda f: True),
    ],
    # Confidence: one point each; 3 = solid, 2 = rough, else guess. The irregular rule is never solid.
    "confidence": {"hr_coverage": 0.6, "sessions": 24, "structured_quality": 0.5},
    "medium_long_of_long": 0.65,            # a non-long run 65%+ of the typical long run is a medium-long run
}


def _boundaries(max_hr, rest_hr, lt1_hr, lthr):
    lt1 = lt1_hr or (round(rest_hr + TEMPLATE_LT1_PCT_HRR * (max_hr - rest_hr)) if max_hr and rest_hr else None)
    lt2 = lthr or (round(rest_hr + TEMPLATE_LT2_PCT_HRR * (max_hr - rest_hr)) if max_hr and rest_hr else None)
    src = ("LT1 " + ("--lt1-hr" if lt1_hr else "template ~69% HRR") + ", LT2 " + ("--lthr" if lthr else "template ~86% HRR")
           if lt1 and lt2 else None)
    return (lt1, lt2, src) if lt1 and lt2 and lt2 > lt1 else (None, None, None)


def _param(signal):
    return next(p for _c, sig, p in FINGERPRINT_RULES["sessions"] if sig == signal)


def interval_work_laps(laps):
    """The work laps when laps alternate fast and slow (3+ separate fast groups), else None. Speed when every
    lap has a distance, else lap HR."""
    if len(laps) < 5:
        return None
    if all(lp["distance_m"] for lp in laps):
        vals, gap = [lp["distance_m"] / lp["duration_s"] for lp in laps], _param("laps")
    elif all(lp["avg_hr"] for lp in laps):
        vals, gap = [lp["avg_hr"] for lp in laps], FINGERPRINT_RULES["lap_hr_gap"]
    else:
        return None
    lo, hi = min(vals), max(vals)
    if hi < lo * (1 + gap):
        return None
    mid = (lo + hi) / 2
    fast = [v >= mid for v in vals]
    groups = sum(1 for i, f in enumerate(fast) if f and (i == 0 or not fast[i - 1]))
    return [lp for lp, f in zip(laps, fast) if f] if groups >= 3 else None


def type_session(a, ctx):
    """(category, how it was typed) for one activity. ctx: lt1, lt2, median duration per family."""
    name = (a.get("name") or "").lower()
    for cat, signal, param in FINGERPRINT_RULES["sessions"]:
        if signal == "flag" and a.get("race"):
            return cat, "race flag"
        if signal == "family" and a["family"] in param:
            return cat, "sport"
        if a["family"] not in ENDURANCE:
            continue
        if signal == "name" and name and re.search(param, name):
            return cat, "name"
        if signal in ("laps+climb", "laps"):
            work = interval_work_laps(a.get("laps") or [])
            if not work:
                continue
            if signal == "laps+climb":
                if a.get("elevation_m") and a.get("distance_m") and a["elevation_m"] / (a["distance_m"] / 1000) >= param:
                    return "hills", "laps"
                continue
            hrs = [lp["avg_hr"] for lp in work if lp["avg_hr"]]
            if ctx["lt2"] and hrs:
                return ("vo2" if statistics.mean(hrs) >= ctx["lt2"] else "threshold"), "laps"
            rep = statistics.median(lp["duration_s"] for lp in work)
            return ("vo2" if rep <= FINGERPRINT_RULES["vo2_rep_max_s"] else "threshold"), "laps"
        if signal == "duration":
            med = ctx["median_s"].get(a["family"])
            if med and a["duration_s"] >= max(param[a["family"]] * 60, param["x_median"] * med):
                return cat, "duration"
        if signal == "hr" and a.get("avg_hr") and ctx["lt1"]:
            if a["avg_hr"] >= ctx["lt1"] + param * (ctx["lt2"] - ctx["lt1"]):
                return cat, "HR"
        if signal == "default":
            return cat, "default"
    return "easy", "default"


def _shares(acts, lt1, lt2):
    """Time below / around / above threshold: by HR (laps when they carry HR) when boundaries exist, else by type."""
    end = [a for a in acts if a["family"] in ENDURANCE]
    acc = {"below": 0.0, "around": 0.0, "above": 0.0}
    with_hr = [a for a in end if a["avg_hr"] or any(lp["avg_hr"] for lp in a.get("laps") or [])]
    if lt1 and with_hr:
        for a in with_hr:
            pieces = [(lp["duration_s"], lp["avg_hr"]) for lp in a.get("laps") or [] if lp["avg_hr"]] or [(a["duration_s"], a["avg_hr"])]
            for s, h in pieces:
                acc["below" if h <= lt1 else "around" if h <= lt2 else "above"] += s
        basis, cov = "hr", len(with_hr) / len(end)
    else:
        for a in end:
            t = a["type"]
            acc["below" if t in ("easy", "long", "cross") else "around" if t == "threshold" else "above"] += a["duration_s"]
        basis, cov = "type", 0.0
    tot = sum(acc.values())
    return ({k: round(v / tot, 2) for k, v in acc.items()} if tot else {"below": 0, "around": 0, "above": 0}), basis, cov


def _period(acts, as_of, weeks, first, ctx):
    start = as_of - dt.timedelta(days=weeks * 7 - 1)
    win = [a for a in acts if start <= a["date"] <= as_of]
    eff = min(weeks, max(1, ((as_of - max(start, first)).days + 1) / 7))
    n_weeks = max(1, -(-((as_of - max(start, first)).days + 1) // 7))
    for a in win:
        a["type"], a["typed_by"] = type_session(a, ctx)
    fam = defaultdict(int)
    for a in win:
        fam[a["family"]] += 1
    types = {c: round(sum(1 for a in win if a["type"] == c) / eff, 1) for c in CATEGORIES}
    active = {a["date"].isocalendar()[:2] for a in win}
    return win, eff, n_weeks, {f: round(n / eff, 1) for f, n in sorted(fam.items())}, types, len(active)


def fingerprint(acts, as_of, max_hr=None, rest_hr=None, lt1_hr=None, lthr=None):
    """The training fingerprint dict (see the module doc); None when there is no activity."""
    R = FINGERPRINT_RULES
    acts = [dict(a) for a in acts if a["date"] <= as_of]
    if not acts:
        return None
    first = min(a["date"] for a in acts)
    lt1, lt2, src = _boundaries(max_hr, rest_hr, lt1_hr, lthr)
    w_start = as_of - dt.timedelta(days=R["window_weeks"] * 7 - 1)
    recent = [a for a in acts if a["date"] >= w_start]
    median_s = {f: statistics.median(a["duration_s"] for a in recent if a["family"] == f)
                for f in ENDURANCE if any(a["family"] == f for a in recent)}
    ctx = {"lt1": lt1, "lt2": lt2, "median_s": median_s}
    win, eff, n_weeks, per_sport, types, active = _period(acts, as_of, R["window_weeks"], first, ctx)
    res = {"window": {"from": max(w_start, first).isoformat(), "to": as_of.isoformat(), "weeks": round(eff, 1)}}
    if not win:
        res["summary"] = f"no activities in the last {R['window_weeks']} weeks"
        return res
    res["sessions_per_week"] = round(len(win) / eff, 1)
    res["per_sport_per_week"] = per_sport
    res["days_per_week"] = round(len({a["date"] for a in win}) / eff, 1)
    day_weeks = {d: len({a["date"].isocalendar()[:2] for a in win if a["date"].weekday() == i}) for i, d in enumerate(WEEKDAYS)}
    res["weekdays"] = {d: round(n / n_weeks, 2) for d, n in day_weeks.items()}
    res["usual_days"] = [d for d, s in res["weekdays"].items() if s >= R["usual_day_share"]]
    res["types_per_week"] = types
    res["typed_by"] = {k: sum(1 for a in win if a["typed_by"] == k) for k in sorted({a["typed_by"] for a in win})}
    # long session per endurance sport: the typed long sessions, else each week's longest
    end_time = {f: sum(a["duration_s"] for a in win if a["family"] == f) for f in ENDURANCE}
    tot_end = sum(end_time.values())
    main = [f for f in ENDURANCE if tot_end and end_time[f] / tot_end >= R["main_sport_share"]]
    res["main_sports"] = main
    longs = {}
    for f in main:
        cand = [a for a in win if a["family"] == f and a["type"] == "long"]
        if not cand:
            by_week = defaultdict(list)
            for a in win:
                if a["family"] == f:
                    by_week[a["date"].isocalendar()[:2]].append(a)
            cand = [max(v, key=lambda a: a["duration_s"]) for v in by_week.values()]
        days = [WEEKDAYS[a["date"].weekday()] for a in cand]
        day = max(WEEKDAYS, key=lambda d: (days.count(d), -WEEKDAYS.index(d)))
        kms = [a["distance_m"] / 1000 for a in cand if a["distance_m"]]
        longs[f] = {"day": day, "on_that_day": round(days.count(day) / len(days), 2),
                    "typical": fmt_h(statistics.median(a["duration_s"] for a in cand)),
                    "typical_km": round(statistics.median(kms), 1) if kms else None, "per_week": round(len(cand) / eff, 1)}
    res["long_session"] = longs
    shares, basis, cov = _shares(win, lt1, lt2)
    res["intensity"] = dict(shares, basis=basis, hr_coverage=round(cov, 2),
                            boundaries=({"lt1_bpm": lt1, "lt2_bpm": lt2, "source": src} if basis == "hr" else None))
    res["consistency"] = {"weeks_with_session": active, "weeks_counted": n_weeks}
    # method features
    runs = [a for a in win if a["family"] == "run"]
    run_time = sum(a["duration_s"] for a in runs)
    long_runs = [a for a in runs if a["type"] == "long"]
    long_typ = statistics.median(a["duration_s"] for a in long_runs) if long_runs else None
    med_long = [a for a in runs if a["type"] != "long" and long_typ and a["duration_s"] >= R["medium_long_of_long"] * long_typ]
    f = {"consistency": active / n_weeks, "sessions_pw": len(win) / eff, "main_sports": main,
         "below": shares["below"], "around": shares["around"], "above": shares["above"], "basis": basis,
         "quality_pw": sum(types[c] for c in QUALITY), "threshold_pw": types["threshold"], "vo2_pw": types["vo2"],
         "threshold_reps_pw": sum(1 for a in win if a["type"] == "threshold" and a["typed_by"] == "laps") / eff
         + sum(1 for a in win if a["type"] == "threshold" and a["typed_by"] == "name" and re.search(r"\d+ ?x", a["name"])) / eff,
         "run_days_pw": len({a["date"] for a in runs}) / eff,
         "long_share": (sum(a["duration_s"] for a in long_runs) / run_time) if run_time else 0,
         "medium_long_pw": len(med_long) / eff}
    idx, (mid, label, _test) = next((i, m) for i, m in enumerate(R["methods"]) if m[2](f))
    reasons = []
    if basis == "hr":
        reasons.append(f"~{round(shares['below'] * 100)}% of time below LT1, {round(shares['around'] * 100)}% around threshold, "
                       f"{round(shares['above'] * 100)}% above (HR)")
    else:
        reasons.append(f"~{round(shares['below'] * 100)}% of time in easy and long sessions (by session type, no HR)")
    reasons.append(f"{f['quality_pw']:.1f} quality/week (threshold {types['threshold']:g}, VO2 {types['vo2']:g}, hills {types['hills']:g})")
    for sp, ls in longs.items():
        reasons.append(f"long {sp} {ls['day']} (~{ls['typical']})")
    reasons.append(f"{res['sessions_per_week']:g} sessions/week, {active} of {n_weeks} weeks trained")
    if mid == "norwegian":
        reasons.append(f"{f['threshold_reps_pw']:.1f} threshold rep sessions/week")
    if mid in ("hansons", "pfitzinger"):
        reasons.append(f"{f['run_days_pw']:.1f} run days/week" + (f", {f['medium_long_pw']:.1f} medium-long/week" if mid == "pfitzinger" else ""))
    C = R["confidence"]
    quality = [a for a in win if a["type"] in QUALITY]
    structured = sum(1 for a in quality if a["typed_by"] in ("name", "laps")) / len(quality) if quality else (1 if basis == "hr" else 0)
    pts = (cov >= C["hr_coverage"]) + (len(win) >= C["sessions"]) + (structured >= C["structured_quality"])
    conf = "solid" if pts == 3 and idx != 0 else "rough" if pts >= 2 else "guess"
    res["method"] = {"closest": mid, "label": label, "confidence": conf, "reasons": reasons}
    # 12 months, same typing
    y_acts, y_eff, y_weeks, y_sport, y_types, y_active = _period(acts, as_of, 52, first, ctx)
    y_shares, y_basis, _ = _shares(y_acts, lt1, lt2)
    res["year"] = {"weeks": round(y_eff, 1), "sessions_per_week": round(len(y_acts) / y_eff, 1), "per_sport_per_week": y_sport,
                   "types_per_week": y_types, "weeks_with_session": y_active, "weeks_counted": y_weeks,
                   "intensity": dict(y_shares, basis=y_basis)}
    res["summary"] = f"{label} ({conf}): " + "; ".join(reasons)
    return res


def fingerprint_report(fp):
    if not fp:
        return "Here's how you train now: no data"
    if "method" not in fp:
        return f"Here's how you train now: {fp['summary']}"
    w = fp["window"]
    sports = ", ".join(f"{f} {n:g}" for f, n in fp["per_sport_per_week"].items())
    out = [f"Here's how you train now (last {w['weeks']:g} weeks, {w['from']} to {w['to']})",
           f"- About {fp['sessions_per_week']:g} sessions a week ({sports}) on {fp['days_per_week']:g} days; "
           f"usual days: {', '.join(fp['usual_days']) or 'none fixed'}"]
    for sp, ls in fp["long_session"].items():
        out.append(f"- Long {sp}: usually {ls['day']} ({int(ls['on_that_day'] * 100)}% of them), about {ls['typical']}"
                   + (f", {ls['typical_km']:g} km" if ls["typical_km"] else ""))
    out.append("- Per week by type: " + ", ".join(f"{CATEGORY_WORDS[c]} {n:g}" for c, n in fp["types_per_week"].items() if n))
    im = fp["intensity"]
    out.append(f"- Intensity: {int(im['below'] * 100)}% below LT1, {int(im['around'] * 100)}% around threshold, "
               f"{int(im['above'] * 100)}% above " + (f"(HR on {int(im['hr_coverage'] * 100)}% of sessions; {im['boundaries']['source']})"
                                                     if im["basis"] == "hr" else "(by session type: no HR anchors)"))
    c = fp["consistency"]
    out.append(f"- Consistency: {c['weeks_with_session']} of {c['weeks_counted']} weeks with a session")
    m = fp["method"]
    out.append(f"- Closest method: {m['label']} ({m['closest']}.md), {m['confidence']}: {'; '.join(m['reasons'])}")
    y = fp["year"]
    out.append(f"- Last 12 months: {y['sessions_per_week']:g} sessions/week, {y['weeks_with_session']} of {y['weeks_counted']} weeks; "
               + ", ".join(f"{CATEGORY_WORDS[c]} {n:g}" for c, n in y["types_per_week"].items() if n) + " per week")
    out.append("- Typed by: " + ", ".join(f"{k} {n}" for k, n in fp["typed_by"].items()))
    return "\n".join(out)


def report(r):
    if not r.get("first"):
        return f"No activities on or before {r['as_of']}: baseline is 'no data'."
    out = [f"Baseline as of {r['as_of']}: {r['activities']} activities since {r['first']}", "",
           "Weekly volume (mean per week)", "| Window | Sport | km | hours | sessions |", "|---|---|---|---|---|"]
    for label, v in r["volume"].items():
        name = {"4w": "4 weeks", "12w": "12 weeks", "12mo": "12 months"}[label]
        if v["short"]:
            name += f" (only {v['weeks']:g} wk of data)"
        if not v["per_week"]:
            out.append(f"| {name} | no data | | | |")
        for f, x in v["per_week"].items():
            out.append(f"| {name} | {f} | {x['km']:g} | {x['h']:g} | {x['sessions']:g} |")
    if r["peak_week"]:
        p = r["peak_week"]
        parts = ", ".join(f"{f} {x['km']:g} km / {x['h']:g} h" for f, x in p["by_sport"].items())
        out += ["", f"Peak week (12 months): {p['week']}, {p['h']:g} h ({parts})"]
    out += ["", "Longest session per sport (spike guard)"]
    for label, name in (("30d", "last 30 days"), ("12mo", "last 12 months")):
        items = r["longest"][label]
        txt = "; ".join(f"{f} {x['km']:g} km in {x['duration']} on {x['date']}" if x["km"] else f"{f} {x['duration']} on {x['date']}"
                        for f, x in items.items()) or "no data"
        out.append(f"- {name}: {txt}")
    c = r["consistency"]
    out += ["", f"Consistency: {c['weeks_with_session']} of {c['weeks_counted']} weeks with a session, "
                f"{c['sessions_per_week']:g} sessions/week"]
    for g in c["gaps_14d_plus"]:
        out.append(f"- gap: {g['from']} to {g['to']} ({g['days']} days)")
    out += ["", "Races and all-out efforts"]
    out += [f"- {x['date']} {x['sport']} {x['name']}".rstrip() + (f": {x['km']:g} km" if x["km"] else "")
            + (f" in {x['time']}" if x["time"] else "") + (f" ({x['pace']})" if x["pace"] else "") for x in r["races"]] or ["- no data"]
    out += ["", f"HR recorded on {int(r['hr_coverage'] * 100)}% of activities"
                + (f"; highest HR seen {r['max_hr_seen']} bpm (a floor for HRmax, not HRmax)" if r["max_hr_seen"] else "")]
    im = r["intensity_mix"]
    if im:
        out.append(f"Moderate-or-harder share: {int(im['moderate_or_harder_share'] * 100)}% of time "
                   f"(boundary {im['boundary_bpm']} bpm, {im['boundary_source']}; {im['method']})")
    else:
        out.append("Moderate-or-harder share: no data (give --max-hr and --rest-hr)")
    out += ["", "Data gaps: " + ("; ".join(r["data_gaps"]) or "none")]
    out += ["", fingerprint_report(r.get("fingerprint"))]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 2)[2],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--as-of", help="end date of the windows (default: latest activity)")
    ap.add_argument("--max-hr", type=int)
    ap.add_argument("--rest-hr", type=int)
    ap.add_argument("--lt1-hr", type=int, help="LT1 heart rate if known (else the template boundary)")
    ap.add_argument("--lthr", type=int, help="threshold (LT2) heart rate if known (else the template boundary)")
    ap.add_argument("--fingerprint", action="store_true", help="print only the training fingerprint (with --json: its JSON)")
    ap.add_argument("--json", action="store_true", help="print the facts as JSON (the fingerprint included)")
    a = ap.parse_args(argv)
    try:
        acts, errors = load(a.file)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"error: {a.file}: {e}", file=sys.stderr)
        return 2 if isinstance(e, OSError) else 1
    if errors:
        for e in errors:
            print(e, file=sys.stderr)
        print(f"FIX: {len(errors)} problem(s) in {a.file}; see --help for the fields", file=sys.stderr)
        return 1
    if bool(a.max_hr) != bool(a.rest_hr):
        print("error: give --max-hr and --rest-hr together", file=sys.stderr)
        return 2
    try:
        as_of = dt.date.fromisoformat(a.as_of) if a.as_of else max((x["date"] for x in acts), default=dt.date.today())
    except ValueError:
        print(f"error: --as-of {a.as_of!r} is not YYYY-MM-DD", file=sys.stderr)
        return 2
    r = baseline(acts, as_of, a.max_hr, a.rest_hr, a.lt1_hr, a.lthr)
    if a.fingerprint:
        print(json.dumps(r["fingerprint"], indent=2) if a.json else fingerprint_report(r.get("fingerprint")))
    else:
        print(json.dumps(r, indent=2) if a.json else report(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
