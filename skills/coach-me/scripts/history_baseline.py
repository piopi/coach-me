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
  name         optional  title

Prints, for the 4 weeks, 12 weeks and 12 months up to --as-of (default: the latest activity):
weekly volume by sport (mean km and hours per week) and the peak week; the longest session per
sport in the last 30 days and 12 months (spike guard); consistency (weeks with a session, sessions
per week, every gap of 14+ days); races and all-out efforts flagged race=true; data gaps (no HR,
short window); and, when --max-hr and --rest-hr are given, the share of time moderate or harder
(activities whose average HR is above LT1: --lt1-hr, else the template ~69% of HR reserve, labelled
as a template). Every number is computed from the file; anything that can't be is printed "no data".

Exit codes: 0 printed, 1 the file has problems (each printed as "row N: field: problem"), 2 usage.
"""
import argparse
import csv
import datetime as dt
import json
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
        acts.append({
            "date": date, "sport": sport, "family": FAMILY[sport], "duration_s": dur,
            "distance_m": to_num(r.get("distance_m"), "distance_m", i, errors),
            "elevation_m": to_num(r.get("elevation_m"), "elevation_m", i, errors),
            "avg_hr": to_num(r.get("avg_hr"), "avg_hr", i, errors, True),
            "max_hr": to_num(r.get("max_hr"), "max_hr", i, errors, True),
            "id": f"{r['source']}_{r['id']}" if r.get("source") and r.get("id") else r.get("id"),
            "race": race, "name": r.get("name") or "",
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


def baseline(acts, as_of, max_hr=None, rest_hr=None, lt1_hr=None):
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
    return res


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
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 2)[2],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--as-of", help="end date of the windows (default: latest activity)")
    ap.add_argument("--max-hr", type=int)
    ap.add_argument("--rest-hr", type=int)
    ap.add_argument("--lt1-hr", type=int, help="LT1 heart rate if known (else the template boundary)")
    ap.add_argument("--json", action="store_true", help="print the facts as JSON")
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
    r = baseline(acts, as_of, a.max_hr, a.rest_hr, a.lt1_hr)
    print(json.dumps(r, indent=2) if a.json else report(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
