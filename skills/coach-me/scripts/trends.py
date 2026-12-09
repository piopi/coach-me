#!/usr/bin/env python3
"""Multi-week trends: weekly rollups, intensity distribution, training load, overreach check, readiness baselines.

    python3 -I scripts/trends.py weekly [--weeks 8]
    python3 -I scripts/trends.py distribution [--by month|week|block] [--period NAME:FROM:TO] [--sport run|all] [--target PCT]
    python3 -I scripts/trends.py load [--metric auto|trimp|hrtss|srpe] [--lthr BPM] [--sex m|f]
    python3 -I scripts/trends.py overreach
    python3 -I scripts/trends.py baseline [--json]
    python3 -I scripts/trends.py compliance [--weeks 8]
    python3 -I scripts/trends.py response

Every subcommand prints markdown tables and ends with one "Verdict:" line. Every number is computed
from the data; anything that can't be is printed "no data". Under 28 days of history (first
activity to --as-of), load and the weekly trend print "not enough history (N days) for load/trend"
instead of CTL, ATL, form and week-on-week changes. Options shared by all subcommands:
  --workspace DIR    athlete workspace (default: $COACH_WORKSPACE or the nearest coach.json)
  --activities FILE  a normalized activities file instead of the training logs (the format of
                     history_baseline.py: JSON lines, JSON array or CSV with date, sport, duration_s,
                     distance_m, avg_hr, ...). No per-km splits or RPE in that format.
  --readiness FILE   readiness rows instead of the workspace readiness log: a markdown table with
                     Date / HRV / RHR / Energy / Soreness / Stress/illness / Call columns, or JSON
                     lines / CSV with date, hrv, rhr, energy, soreness, stress, call
  --as-of DATE       last day counted (default: today in a workspace, else the latest data)
  --max-hr, --rest-hr  HR anchors (default: Max HR and Resting HR baseline in the profile)
  --lt1-hr BPM       moderate-or-harder boundary (default: top of Z2 in the zones table, else the
                     template ~69% of HR reserve from history_baseline.py, labelled as a template)
  --zones FILE       zones table to read HR zones from (default: the workspace zones file)

weekly        per ISO week: sessions (and planned, from the week JSON), active days, hours, km and
              hours per sport, share of time moderate or harder, training load. Verdict: last 4
              weeks vs the 4 before, consistency.
distribution  time in each HR zone per period, from per-km split HR in the logs where a splits or
              laps table has an HR column, else the activity's average HR (the "HR source" column
              says which). Periods: calendar months (default), ISO weeks, the season's blocks (from
              season.json, the home of blocks; started blocks only, planned ones are skipped; falls
              back to the season.md table with a warning when season.json is missing), or
              explicit --period NAME:YYYY-MM-DD:YYYY-MM-DD (repeatable). Running only by default
              (the zones are running zones); --sport all counts every activity with HR. --target
              is the method's ceiling for moderate-or-harder % (e.g. 20 for 80/20).
load          Banister impulse-response load as the Coggan Performance Management Chart computes it:
              CTL (fitness) = 42-day and ATL (fatigue) = 7-day exponentially weighted daily load,
              CTL_d = CTL_d-1 + (load_d - CTL_d-1) / 42; form (TSB) = CTL - ATL at the end of the
              day (form going into the next day), also as % of CTL; ramp = CTL change over 7 days.
              Load per activity, one unit for the whole history (--metric):
                trimp  Banister TRIMP = minutes x dHR x 0.64 e^(1.92 dHR) (men) or 0.86 e^(1.67 dHR)
                       (women), dHR = HR reserve fraction; per split when splits exist
                hrtss  HR-based TSS estimate = hours x (HR / LTHR)^2 x 100 (needs --lthr)
                srpe   Foster session RPE = RPE (CR-10) x minutes (needs RPE in the logs)
                auto   hrtss with --lthr, else trimp with max and resting HR, else srpe
              Activities missing the input get their sport's median load per hour (imputed,
              counted); sports with no measured activity stay unloaded and are listed. Also prints
              load by sport (7 and 28 days) and the single-run spike guard (any run in the last 7
              days longer than 110% of the longest run in the 30 days before it).
overreach     multi-week signals, each recent window vs the athlete's own baseline before it:
                HRV      7-day mean below baseline - SWC (0.5 x SD) in both of the last 2 weeks,
                         or 3 falling weekly means ending below the band (Plews 2012)
                RHR      7-day mean 5+ bpm over baseline in both of the last 2 weeks
                mood     check-in items (Energy, Soreness, Stress/illness, 1-5) 14-day mean below
                         baseline - SWC, or AMBER/RED on half or more of the last 14 logged days
                stall    running efficiency (speed per heartbeat, runs at or under LT1 when known)
                         over the last 21 days below baseline - SWC while weekly load held or rose
              Verdict: OK (0 signals), WATCH (1), OVERREACH FLAG (2 or more).
baseline      HRV and RHR baselines over the last 60 days (fewer when that's all there is; under
              14 nights: no baseline): mean, SD, SWC band, 7-day means vs the band. --json prints
              the Ledger's readiness.baselines object.
compliance    planned vs done over the last --weeks week JSON files (workspace only): each planned
              session against the daily logs of its week, typed in the workout library's categories
              (history_baseline.py's FINGERPRINT_RULES): done; downgraded (done easier, a fallback tier
              B-F in the log's "- **Fallback tier:**" line, or under 60% of the planned minutes);
              moved (same type on another day of the week); swapped (another sport that day); harder;
              skipped. Logged sessions not on the plan are "extra". Tables by session type and weekday,
              the athlete's overrides (moved, swapped, harder, done as an easier type, extra). Completed
              and on-the-day counts take a fallback tier or a shortened session, not an easier type.
              Verdict: weekdays with 3+ planned sessions done on the day under half the time, types
              completed under 60%, else the plan holds. Under 2 planned weeks or 6 sessions: "not enough history".
response      per started block in season.json (the current one marked "so far", to --as-of): phase and
              emphasis, hours, run km and sessions per week, moderate-or-harder %, CTL at start and end,
              easy-run efficiency (metres per minute per heartbeat at or under LT1, last vs first 3
              weeks), wins dated inside it, mean execution score, exit result, and each anchor lineage's
              first and last instance (tests are lineages too). Then the mean execution score by session
              type. Verdict: the block where fitness rose most, best and weakest executed types. No started
              block: "not enough history".

Exit codes: 0 printed, 1 the activities or readiness file has problems, 2 usage or no data source.
"""
import argparse
import csv
import datetime as dt
import json
import math
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.dont_write_bytecode = True  # keep the skill folder free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
from coachlib import workspace as wsl  # noqa: E402
import history_baseline as hb  # noqa: E402

CTL_DAYS, ATL_DAYS = 42, 7  # Coggan PMC defaults (Allen & Coggan, Training and Racing with a Power Meter)
BASELINE_DAYS = 60  # readiness.md: HRV baseline window
MIN_BASELINE_NIGHTS = 14  # readiness.md: fewer than this, no baseline
RHR_SIGNAL_BPM = 5  # readiness.md: RHR 7-day up 5+ bpm
SPIKE = 1.10  # Frandsen 2025: a run > ~10% longer than the 30-day longest
MIN_HISTORY_DAYS = 28  # below this, CTL / ATL / form and 4-week comparisons are noise (a zero-seeded 42-day CTL)
FAMILY_ORDER = ["run", "bike", "swim", "strength", "walk/hike", "mobility", "other"]
NUM_RE = re.compile(r"-?\d+(?:\.\d+)?")
CLOCK_RE = re.compile(r"^(?:(\d+):)?(\d{1,2}):(\d{2})(?:\.\d+)?$")


class DataError(Exception):
    pass


# ---------------------------------------------------------------- small helpers

def first_num(text):
    m = NUM_RE.search(str(text or ""))
    return float(m.group()) if m else None


def clock_s(text):
    m = CLOCK_RE.match(str(text).strip().split("/")[0].strip())
    if not m:
        return None
    return int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3))


def fmt_h(sec):
    m = int(round(sec / 60))
    return f"{m // 60}:{m % 60:02d}"


def fmt(x, nd=1):
    if x is None:
        return "no data"
    return f"{x:.{nd}f}".rstrip("0").rstrip(".") if nd else f"{x:.0f}"


def monday(d):
    return d - dt.timedelta(days=d.weekday())


def week_id(d):
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def mean(xs):
    xs = [x for x in xs if x is not None]
    return statistics.mean(xs) if xs else None


def sd(xs):
    xs = [x for x in xs if x is not None]
    return statistics.stdev(xs) if len(xs) > 1 else None


def md_tables(text):
    """Every pipe table in text as (headers, rows of cell lists)."""
    lines = text.splitlines()
    out, i = [], 0
    while i < len(lines) - 1:
        if lines[i].strip().startswith("|") and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]):
            headers = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            rows, j = [], i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                rows.append([c.strip() for c in lines[j].strip().strip("|").split("|")])
                j += 1
            out.append((headers, rows))
            i = j
        else:
            i += 1
    return out


# ---------------------------------------------------------------- activities

def parse_splits(text):
    """[(seconds, hr)] from a splits or laps table with an HR column (time column, else pace x distance)."""
    for headers, rows in md_tables(text):
        low = [h.lower() for h in headers]
        hr_i = next((i for i, h in enumerate(low) if re.fullmatch(r"(avg )?hr( \(bpm\))?", h)), None)
        if hr_i is None:
            continue
        time_i = next((i for i, h in enumerate(low) if h in ("time", "split", "split time", "lap time", "moving time")), None)
        pace_i = next((i for i, h in enumerate(low) if h.startswith("pace")), None)
        dist_i = next((i for i, h in enumerate(low) if h.startswith("dist")), None)
        if time_i is None and pace_i is None:
            continue
        pairs = []
        for r in rows:
            r = r + [""] * (len(headers) - len(r))
            hr = first_num(r[hr_i])
            if hr is None or not 60 <= hr <= 230:
                continue
            sec = clock_s(r[time_i]) if time_i is not None else None
            if sec is None and pace_i is not None:
                p = clock_s(r[pace_i])
                d = first_num(r[dist_i]) if dist_i is not None else 1.0
                if p and 120 < p < 1500 and d:
                    sec = p * (d if d < 50 else d / 1000)  # km, or metres in a laps table
            if sec and sec > 0:
                pairs.append((sec, hr))
        if pairs:
            return pairs
    return []


def acts_from_workspace(ws):
    acts = []
    for e in wsl.all_entries(ws):
        if not e["moving_s"] or not e["date"]:
            continue
        try:
            date = dt.date.fromisoformat(e["date"])
        except ValueError:
            continue
        sport = e["sport"] or "other"
        acts.append({"date": date, "sport": sport, "family": hb.FAMILY.get(sport, "other"),
                     "duration_s": e["moving_s"], "distance_km": e["distance_km"], "avg_hr": e["avg_hr"],
                     "rpe": e["rpe"], "splits": parse_splits(e["text"]), "id": e["activity_id"]})
    return acts


def acts_from_file(path):
    try:
        raw, errors = hb.load(path)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        raise DataError(f"{path}: {e}")
    if errors:
        raise DataError("\n".join(errors) + f"\nFIX: {len(errors)} problem(s) in {path}; see history_baseline.py --help")
    return [{"date": a["date"], "sport": a["sport"], "family": a["family"], "duration_s": a["duration_s"],
             "distance_km": a["distance_m"] / 1000 if a["distance_m"] else None, "avg_hr": a["avg_hr"],
             "rpe": None, "splits": [], "id": a["id"]} for a in raw]


def hr_pairs(a, scale=False):
    """(seconds, hr) pieces: per-split when the log has them, else the whole activity at its average HR."""
    if a["splits"]:
        if not scale:
            return a["splits"]
        tot = sum(s for s, _ in a["splits"])
        k = a["duration_s"] / tot if tot else 1
        return [(s * k, h) for s, h in a["splits"]]
    return [(a["duration_s"], a["avg_hr"])] if a["avg_hr"] else []


# ---------------------------------------------------------------- readiness rows

def readiness_rows_from_text(text):
    rows = []
    for headers, cells in md_tables(text):
        low = [h.lower() for h in headers]
        if not low or low[0] != "date":
            continue
        for c in cells:
            r = dict(zip(low, c + [""] * (len(low) - len(c))))
            rows.append(r)
        break
    return rows


def norm_readiness(raw):
    out = {}
    for r in raw:
        r = {str(k).strip().lower(): v for k, v in r.items()}
        try:
            d = dt.date.fromisoformat(str(r.get("date", ""))[:10])
        except ValueError:
            continue
        items = [first_num(r.get(k)) for k in ("energy", "soreness", "stress/illness", "stress")]
        items = [x for x in items if x is not None and 1 <= x <= 5]
        call = str(r.get("call") or "").strip().upper()[:1]
        out[d] = {"date": d, "hrv": first_num(r.get("hrv")), "rhr": first_num(r.get("rhr")),
                  "wellbeing": statistics.mean(items) if items else None,
                  "call": call if call in ("G", "A", "R") else None}
    return [out[k] for k in sorted(out)]


def load_readiness(path):
    p = Path(path)
    try:
        text = p.read_text()
    except OSError as e:
        raise DataError(f"{path}: {e}")
    if p.suffix.lower() == ".md":
        return norm_readiness(readiness_rows_from_text(text))
    if p.suffix.lower() == ".csv":
        return norm_readiness(csv.DictReader(text.splitlines()))
    s = text.strip()
    try:
        raw = json.loads(s) if s.startswith("[") else [json.loads(x) for x in text.splitlines() if x.strip()]
    except json.JSONDecodeError as e:
        raise DataError(f"{path}: not valid JSON ({e.msg})")
    return norm_readiness(r for r in raw if isinstance(r, dict))


# ---------------------------------------------------------------- context

class Ctx:
    """Everything a subcommand needs, from the workspace and/or files and flags."""

    def __init__(self, a):
        self.ws = None
        if a.workspace or not a.activities:
            try:
                self.ws = wsl.Workspace(wsl.find(explicit=a.workspace))
            except wsl.WorkspaceError as e:
                if a.workspace or not a.activities:
                    raise DataError(f"{e} (or pass --activities FILE)")
        self.acts = acts_from_file(a.activities) if a.activities else acts_from_workspace(self.ws)
        if a.readiness:
            self.ready = load_readiness(a.readiness)
        elif self.ws and self.ws.path("readiness").exists():
            self.ready = load_readiness(self.ws.path("readiness"))
        else:
            self.ready = []
        prof = {}
        if self.ws and self.ws.path("profile").exists():
            prof = wsl.bullet_fields(self.ws.path("profile").read_text())
        self.max_hr = a.max_hr or first_num(prof.get("Max HR"))
        self.rest_hr = a.rest_hr or first_num(prof.get("Resting HR baseline"))
        sex = (getattr(a, "sex", None) or prof.get("Sex") or "").strip().lower()
        self.sex = "f" if sex.startswith(("f", "w")) else "m" if sex.startswith("m") else None
        self.lthr = getattr(a, "lthr", None)
        zpath = Path(a.zones) if a.zones else (self.ws.path("zones") if self.ws else None)
        self.zones = read_zones(zpath) if zpath and zpath.exists() else []
        self.lt1, self.lt1_src = self._lt1(a.lt1_hr)
        if a.as_of:
            self.as_of = dt.date.fromisoformat(a.as_of)
        elif self.ws and not a.activities:
            self.as_of = self.ws.today()
        else:
            dates = [x["date"] for x in self.acts] + [r["date"] for r in self.ready]
            self.as_of = max(dates) if dates else dt.date.today()
        self.acts = sorted((x for x in self.acts if x["date"] <= self.as_of), key=lambda x: x["date"])
        self.ready = [r for r in self.ready if r["date"] <= self.as_of]

    def _lt1(self, flag):
        if flag:
            return flag, "--lt1-hr"
        z2 = [z for z in self.zones if z[0].upper().startswith("Z2")]
        if z2:
            return z2[0][2], "top of Z2 in the zones table"
        if self.max_hr and self.rest_hr:
            return round(self.rest_hr + hb.TEMPLATE_LT1_PCT_HRR * (self.max_hr - self.rest_hr)), "template ~69% HRR"
        return None, None

    def planned(self, wid):
        if not self.ws:
            return None
        js = self.ws.path("weeks") / f"{wid}.json"
        try:
            return sum(1 for d in json.loads(js.read_text())["days"] for s in d["sessions"] if s.get("sport") != "rest")
        except (OSError, ValueError, KeyError, TypeError):
            return None


def read_zones(path):
    """[(name, low_bpm, high_bpm)] sorted by low, from the zones table's HR column."""
    for headers, rows in md_tables(Path(path).read_text()):
        low = [h.lower() for h in headers]
        if not low or low[0] != "zone":
            continue
        hr_i = next((i for i, h in enumerate(low) if h.startswith("hr")), None)
        if hr_i is None:
            return []
        zones = []
        for r in rows:
            r = r + [""] * (len(headers) - len(r))
            m = re.match(r"\s*(\d{2,3})\s*[-–]\s*(\d{2,3})", r[hr_i])
            if m and r[0]:
                zones.append((r[0].split()[0], int(m.group(1)), int(m.group(2))))
        return sorted(zones, key=lambda z: z[1])
    return []


def zone_of(hr, zones):
    if hr < zones[0][1]:
        return zones[0][0]
    for name, lo, hi in zones:
        if lo <= hr <= hi + 0.999:
            return name
    if hr > zones[-1][2]:
        return zones[-1][0]
    return "gap"  # between two rows of an incomplete table


# ---------------------------------------------------------------- load model

def trimp(pairs, rest, mx, sex):
    k1, k2 = (0.86, 1.67) if sex == "f" else (0.64, 1.92)
    tot = 0.0
    for sec, hr in pairs:
        x = min(1.0, max(0.0, (hr - rest) / (mx - rest)))
        tot += sec / 60 * x * k1 * math.exp(k2 * x)
    return tot


def pick_metric(ctx, metric):
    if metric == "auto":
        if ctx.lthr:
            return "hrtss"
        if ctx.max_hr and ctx.rest_hr:
            return "trimp"
        if any(a["rpe"] for a in ctx.acts):
            return "srpe"
        return None
    if metric == "hrtss" and not ctx.lthr:
        raise DataError("--metric hrtss needs --lthr")
    if metric == "trimp" and not (ctx.max_hr and ctx.rest_hr):
        raise DataError("--metric trimp needs max and resting HR (profile, or --max-hr and --rest-hr)")
    return metric


def measured_load(a, metric, ctx):
    if metric == "srpe":
        return a["rpe"] * a["duration_s"] / 60 if a["rpe"] else None
    pairs = hr_pairs(a, scale=True)
    if not pairs:
        return None
    if metric == "trimp":
        return trimp(pairs, ctx.rest_hr, ctx.max_hr, ctx.sex)
    return sum(s / 3600 * (h / ctx.lthr) ** 2 * 100 for s, h in pairs)


def compute_loads(ctx, metric):
    """Set a['load'] and a['load_kind'] (measured / imputed / none). Returns coverage counts."""
    per_h = defaultdict(list)
    for a in ctx.acts:
        a["load"] = measured_load(a, metric, ctx)
        a["load_kind"] = "measured" if a["load"] is not None else None
        if a["load"] is not None:
            per_h[a["family"]].append(a["load"] / (a["duration_s"] / 3600))
    med = {f: statistics.median(v) for f, v in per_h.items()}
    cov = {"measured": 0, "imputed": 0, "none": defaultdict(lambda: [0, 0.0])}
    for a in ctx.acts:
        if a["load_kind"]:
            cov["measured"] += 1
        elif a["family"] in med:
            a["load"], a["load_kind"] = med[a["family"]] * a["duration_s"] / 3600, "imputed"
            cov["imputed"] += 1
        else:
            a["load"], a["load_kind"] = 0.0, "none"
            cov["none"][a["family"]][0] += 1
            cov["none"][a["family"]][1] += a["duration_s"]
    return cov


def pmc(ctx):
    """{date: (load, ctl, atl)} from the first activity to as_of (zero-seeded)."""
    if not ctx.acts:
        return {}
    daily = defaultdict(float)
    for a in ctx.acts:
        daily[a["date"]] += a["load"] or 0.0
    out, ctl, atl = {}, 0.0, 0.0
    d = ctx.acts[0]["date"]
    while d <= ctx.as_of:
        x = daily.get(d, 0.0)
        ctl += (x - ctl) / CTL_DAYS
        atl += (x - atl) / ATL_DAYS
        out[d] = (x, ctl, atl)
        d += dt.timedelta(days=1)
    return out


def form_band(pct):
    """intervals.icu form zones (TSB as % of CTL); a practitioner convention."""
    if pct is None:
        return "no data"
    if pct > 20:
        return "transition"
    if pct > 5:
        return "fresh"
    if pct >= -10:
        return "grey zone"
    if pct >= -30:
        return "optimal training"
    return "high risk"


def load_state(ctx, metric="auto"):
    m = pick_metric(ctx, metric)
    if not m:
        return None
    cov = compute_loads(ctx, m)
    series = pmc(ctx)
    if not series:
        return {"metric": m, "cov": cov, "series": {}}
    _, ctl, atl = series[ctx.as_of]
    wk = series.get(ctx.as_of - dt.timedelta(days=7))
    tsb = ctl - atl
    return {"metric": m, "cov": cov, "series": series, "ctl": ctl, "atl": atl, "tsb": tsb,
            "form_pct": tsb / ctl * 100 if ctl > 0 else None,
            "ramp": ctl - wk[1] if wk else None, "span": (ctx.as_of - ctx.acts[0]["date"]).days + 1}


def history_days(ctx):
    """Days from the first activity to as_of (inclusive), or 0."""
    return (ctx.as_of - ctx.acts[0]["date"]).days + 1 if ctx.acts else 0


def thin_history(ctx, with_readiness=False):
    """'not enough history (N days) for load/trend' below MIN_HISTORY_DAYS, else None. with_readiness
    (session brief): the history starts at the first activity or the first readiness row, whichever is older."""
    n = history_days(ctx)
    if with_readiness and ctx.ready:
        n = max(n, (ctx.as_of - ctx.ready[0]["date"]).days + 1)
    if n < MIN_HISTORY_DAYS:
        return f"not enough history ({n} day{'s' if n != 1 else ''}) for load/trend"
    return None


def spikes(ctx, days=7):
    out = []
    runs = [a for a in ctx.acts if a["family"] == "run" and a["distance_km"]]
    for a in runs:
        if a["date"] <= ctx.as_of - dt.timedelta(days=days):
            continue
        prior = [b["distance_km"] for b in runs if a["date"] - dt.timedelta(days=30) <= b["date"] < a["date"]]
        if prior and a["distance_km"] > SPIKE * max(prior):
            out.append((a, max(prior)))
    return out


METRIC_NAME = {"trimp": "Banister TRIMP", "hrtss": "HR-based TSS estimate", "srpe": "session RPE (RPE x min)"}


# ---------------------------------------------------------------- weekly

def week_rows(ctx, n, ls=None):
    end = monday(ctx.as_of)
    rows = []
    for i in range(n - 1, -1, -1):
        start = end - dt.timedelta(weeks=i)
        stop = start + dt.timedelta(days=6)
        acts = [a for a in ctx.acts if start <= a["date"] <= stop]
        fam = defaultdict(lambda: [0.0, 0.0])
        for a in acts:
            fam[a["family"]][0] += a["distance_km"] or 0
            fam[a["family"]][1] += a["duration_s"]
        mod = tot = 0.0
        for a in acts:
            for s, h in hr_pairs(a):
                tot += s
                mod += s if ctx.lt1 and h > ctx.lt1 else 0
        load = sum(a.get("load") or 0 for a in acts) if ls else None
        rows.append({"week": week_id(start), "start": start, "partial": stop > ctx.as_of, "sessions": len(acts),
                     "planned": ctx.planned(week_id(start)), "days": len({a["date"] for a in acts}),
                     "hours": sum(a["duration_s"] for a in acts) / 3600, "fam": fam,
                     "mod_pct": mod / tot * 100 if tot and ctx.lt1 else None, "load": load})
    return rows


def cmd_weekly(ctx, a):
    try:
        ls = load_state(ctx)
    except DataError:
        ls = None
    allrows = week_rows(ctx, max(a.weeks, 9), ls)  # 8 full weeks for the verdict, whatever the table shows
    rows = allrows[-a.weeks:]
    fams = [f for f in FAMILY_ORDER if any(r["fam"].get(f) for r in rows)]
    out = [f"Weekly trend, {a.weeks} weeks to {ctx.as_of}" + (f" (load: {METRIC_NAME[ls['metric']]})" if ls else ""), "",
           "| Week | Sessions | Days | Hours | " + " | ".join(fams) + " | Mod+ % | Load |",
           "|---|---|---|---|" + "---|" * len(fams) + "---|---|"]
    for r in rows:
        cells = []
        for f in fams:
            km, s = r["fam"].get(f, (0, 0))
            cells.append((f"{km:.1f} km / " if km else "") + fmt_h(s) if s else "-")
        sess = f"{r['sessions']}" + (f" of {r['planned']}" if r["planned"] is not None else "")
        out.append(f"| {r['week']}{' (so far)' if r['partial'] else ''} | {sess} | {r['days']} | {r['hours']:.1f} | "
                   + " | ".join(cells) + f" | {fmt(r['mod_pct'], 0)} | {fmt(r['load'], 0) if ls else 'no data'} |")
    out.append("")
    out.append(f"Mod+ % = share of HR-recorded time above {ctx.lt1} bpm ({ctx.lt1_src})" if ctx.lt1
               else "Mod+ %: no data (no zones table, --lt1-hr, or max and resting HR)")
    full = [r for r in allrows if not r["partial"]]
    last4, prev4 = full[-4:], full[-8:-4]
    h4, hp = mean([r["hours"] for r in last4]), mean([r["hours"] for r in prev4])
    empty = sum(1 for r in full if r["sessions"] == 0)
    done_planned = [(r["sessions"], r["planned"]) for r in full if r["planned"]]
    if not ctx.acts:
        verdict = "no data: no activities"
    elif thin_history(ctx):
        verdict = f"{thin_history(ctx)}; needs {MIN_HISTORY_DAYS} days"
    else:
        parts = []
        if h4 is not None:
            parts.append(f"last {len(last4)} full weeks {h4:.1f} h/wk"
                         + (f" ({(h4 - hp) / hp * 100:+.0f}% vs the {len(prev4)} before)" if hp else ""))
        parts.append(f"{len(full) - empty} of {len(full)} full weeks with a session")
        if done_planned:
            parts.append(f"{sum(min(d, p) for d, p in done_planned)} of {sum(p for _, p in done_planned)} planned sessions done")
        mods = [r["mod_pct"] for r in last4 if r["mod_pct"] is not None]
        if mods:
            parts.append(f"moderate-or-harder {statistics.mean(mods):.0f}% of time")
        verdict = "; ".join(parts)
    out += ["", f"Verdict: {verdict}"]
    return "\n".join(out)


# ---------------------------------------------------------------- distribution

def season_blocks(ws):
    """[(id, name, status, start, end)] from season.json, the home of blocks; the season.md table only
    when season.json is missing (with a warning on stderr)."""
    if not ws:
        raise DataError("--by block needs a workspace (season.json)")
    sj = ws.path("season_json")
    out = []
    if sj.exists():
        try:
            data = json.loads(sj.read_text())
        except json.JSONDecodeError as e:
            raise DataError(f"{sj}: not valid JSON ({e.msg})")
        for b in data.get("blocks", []) if isinstance(data, dict) else []:
            try:
                out.append((b["id"], b.get("name", ""), b.get("status"), dt.date.fromisoformat(b["start"]),
                            dt.date.fromisoformat(b["end"])))
            except (KeyError, TypeError, ValueError):
                continue
        return sorted(out, key=lambda x: x[3])
    sm = ws.path("season")
    if not sm.exists():
        raise DataError("--by block needs the workspace season.json")
    print(f"warning: no season.json; reading blocks from {sm.name} (season.json is their home: write it)", file=sys.stderr)
    for headers, rows in md_tables(sm.read_text())[:1]:
        low = [h.lower() for h in headers]
        col = {k: low.index(k) for k in ("status",) if k in low}
        for r in rows:
            if len(r) >= 4 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", r[2]) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", r[3]):
                status = r[col["status"]].strip().lower() if "status" in col and len(r) > col["status"] else None
                out.append((r[0], r[1], status or None, dt.date.fromisoformat(r[2]), dt.date.fromisoformat(r[3])))
    return sorted(out, key=lambda x: x[3])


def periods(ctx, a):
    if a.period:
        res = []
        for p in a.period:
            try:
                name, f, t = p.rsplit(":", 2)
                res.append((name, dt.date.fromisoformat(f), dt.date.fromisoformat(t)))
            except ValueError:
                raise DataError(f"--period {p!r}: use NAME:YYYY-MM-DD:YYYY-MM-DD")
        return res
    if not ctx.acts:
        return []
    first = ctx.acts[0]["date"]
    if a.by == "block":
        res = []
        for bid, name, status, s, e in season_blocks(ctx.ws):
            if status == "planned" or s > ctx.as_of:  # not started: never counted as active
                continue
            res.append((f"{bid} {name}".strip(), s, min(e, ctx.as_of)))
        return res
    if a.by == "week":
        start = max(monday(first), monday(ctx.as_of) - dt.timedelta(weeks=a.last - 1))
        res = []
        while start <= ctx.as_of:
            res.append((week_id(start), start, min(start + dt.timedelta(days=6), ctx.as_of)))
            start += dt.timedelta(weeks=1)
        return res
    res = []
    y, m = ctx.as_of.year, ctx.as_of.month
    for _ in range(a.last):
        s = dt.date(y, m, 1)
        e = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1))
        if e < first:
            break
        res.append((f"{y}-{m:02d}", max(s, first), min(e, ctx.as_of)))
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    return res[::-1]


def cmd_distribution(ctx, a):
    zones = ctx.zones
    names = [z[0] for z in zones]
    plist = periods(ctx, a)
    head = f"Intensity distribution ({'running' if a.sport == 'run' else 'all sports'}) to {ctx.as_of}"
    if not zones and not ctx.lt1:
        return head + "\n\nno data: no zones table with an HR column, no --lt1-hr, no max and resting HR\n\nVerdict: no data"
    cols = names + (["gap"] if zones else []) if zones else ["<= LT1", "> LT1"]
    out = [head, "", "| Period | Days | Run km/wk | Hours/wk | " + " | ".join(f"{c} %" for c in cols) + " | Mod+ % | HR source |",
           "|---|---|---|---|" + "---|" * len(cols) + "---|---|"]
    results, gap_s = [], 0.0
    for name, s, e in plist:
        acts = [x for x in ctx.acts if s <= x["date"] <= e and (a.sport == "all" or x["family"] == "run")]
        days = (e - s).days + 1
        wks = days / 7
        acc, split_s, tot, mod = defaultdict(float), 0.0, 0.0, 0.0
        for x in acts:
            for sec, h in hr_pairs(x):
                key = zone_of(h, zones) if zones else ("> LT1" if h > ctx.lt1 else "<= LT1")
                acc[key] += sec
                tot += sec
                split_s += sec if x["splits"] else 0
                mod += sec if ctx.lt1 and h > ctx.lt1 else 0
        run_km = sum(x["distance_km"] or 0 for x in ctx.acts if s <= x["date"] <= e and x["family"] == "run")
        hours = sum(x["duration_s"] for x in acts) / 3600
        mod_pct = mod / tot * 100 if tot and ctx.lt1 else None
        results.append((name, mod_pct, tot))
        gap_s += acc.get("gap", 0.0)
        zcells = [f"{acc[c] / tot * 100:.0f}" if tot else "no data" for c in cols]
        src = f"splits {split_s / tot * 100:.0f}%" if tot else "no HR"
        out.append(f"| {name} | {days} | {run_km / wks:.1f} | {hours / wks:.1f} | " + " | ".join(zcells)
                   + f" | {fmt(mod_pct, 0)} | {src} |")
    out.append("")
    out.append(f"Zones from {'the zones table' if zones else 'the LT1 boundary only'}; Mod+ = above {ctx.lt1} bpm ({ctx.lt1_src})."
               if ctx.lt1 else "Mod+ %: no data (no LT1 boundary)")
    if gap_s:
        out.append("A 'gap' column above 0 means the zones table skips a band: fill the table.")
    out.append("Average HR reads high when something lifts HR (heat, medication, poor sleep): read against each session's intent.")
    have = [r for r in results if r[1] is not None]
    if not have:
        verdict = "no data: no HR-recorded time in these periods"
    else:
        last = have[-1]
        verdict = f"{last[0]}: moderate-or-harder {last[1]:.0f}% of time"
        if len(have) > 1:
            verdict += f" (previous {have[-2][0]}: {have[-2][1]:.0f}%)"
        if a.target is not None:
            verdict += (f"; over the {a.target:g}% target -> audit easy days against intent" if last[1] > a.target
                        else f"; within the {a.target:g}% target")
    out += ["", f"Verdict: {verdict}"]
    return "\n".join(out)


# ---------------------------------------------------------------- load

def cmd_load(ctx, a):
    ls = load_state(ctx, a.metric)
    if ls is None:
        return ("Training load\n\nno data: no load input (give --lthr, or max and resting HR, or log RPE)\n\n"
                "Verdict: no data")
    out = [f"Training load to {ctx.as_of}: {METRIC_NAME[ls['metric']]}"
           + (" (sex unknown: male coefficients)" if ls["metric"] == "trimp" and not ctx.sex else ""), ""]
    if not ls["series"]:
        return "\n".join(out + ["no data: no activities", "", "Verdict: no data"])
    s = ls["series"]
    thin = thin_history(ctx)
    if thin:  # weekly load sums are facts; CTL / ATL / form from a few days are noise
        out += ["| Week ending | Load |", "|---|---|"]
        for i in range(a.weeks - 1, -1, -1):
            d = ctx.as_of - dt.timedelta(weeks=i)
            if d in s:
                out.append(f"| {d} | {sum(s[d - dt.timedelta(days=k)][0] for k in range(7) if d - dt.timedelta(days=k) in s):.0f} |")
        return "\n".join(out + ["", f"Verdict: {thin}; CTL, ATL and form need {MIN_HISTORY_DAYS} days"])
    out += ["| Week ending | Load | CTL | ATL | Form | Form % | Ramp (CTL/wk) |", "|---|---|---|---|---|---|---|"]
    end = ctx.as_of
    for i in range(a.weeks - 1, -1, -1):
        d = end - dt.timedelta(weeks=i)
        if d not in s:
            continue
        wl = sum(s[d - dt.timedelta(days=k)][0] for k in range(7) if d - dt.timedelta(days=k) in s)
        _, c, t = s[d]
        prev = s.get(d - dt.timedelta(days=7))
        pct = (c - t) / c * 100 if c > 0 else None
        out.append(f"| {d} | {wl:.0f} | {c:.1f} | {t:.1f} | {c - t:+.1f} | {fmt(pct, 0)} | "
                   f"{f'{c - prev[1]:+.1f}' if prev else 'no data'} |")
    out += ["", "| Sport | Last 7 days | Last 28 days |", "|---|---|---|"]
    tot = {k: sum(x["load"] for x in ctx.acts if x["date"] > ctx.as_of - dt.timedelta(days=k)) for k in (7, 28)}
    for f in FAMILY_ORDER:
        v = {k: sum(x["load"] for x in ctx.acts if x["family"] == f and x["date"] > ctx.as_of - dt.timedelta(days=k)) for k in (7, 28)}
        if v[28] or v[7]:
            out.append(f"| {f} | {v[7]:.0f} ({v[7] / tot[7] * 100 if tot[7] else 0:.0f}%) | {v[28]:.0f} ({v[28] / tot[28] * 100 if tot[28] else 0:.0f}%) |")
    cov = ls["cov"]
    out += ["", f"Coverage: {cov['measured']} measured, {cov['imputed']} imputed from their sport's median load per hour"]
    for f, (n, sec) in cov["none"].items():
        out.append(f"- unloaded: {f} {n} session(s), {fmt_h(sec)} h (no input for this metric; counts as 0)")
    if ls["span"] < 2 * CTL_DAYS:
        out.append(f"- CTL warm-up: {ls['span']} days of history; a zero-seeded CTL reaches "
                   f"{(1 - (1 - 1 / CTL_DAYS) ** ls['span']) * 100:.0f}% of a steady load's value by now, so it reads low")
    sp = spikes(ctx)
    out.append("")
    out += [f"Spike guard: {x['date']} run {x['distance_km']:.1f} km > 110% of the 30-day longest ({p:.1f} km)" for x, p in sp] \
        or ["Spike guard: no run in the last 7 days over 110% of the 30-day longest"]
    band = form_band(ls["form_pct"])
    verdict = (f"CTL {ls['ctl']:.1f}, ATL {ls['atl']:.1f}, form {ls['tsb']:+.1f}"
               + (f" ({ls['form_pct']:+.0f}% of CTL: {band})" if ls["form_pct"] is not None else "")
               + (f", ramp {ls['ramp']:+.1f}/wk" if ls["ramp"] is not None else ""))
    if band == "high risk":
        verdict += " -> fatigue is well above fitness: check readiness and the overreach signals before the next hard session"
    if sp:
        verdict += f"; {len(sp)} run spike(s) -> offer the safer variant (planning.md)"
    out += ["", f"Verdict: {verdict}"]
    return "\n".join(out)


# ---------------------------------------------------------------- baselines and overreach

def hrv_baseline(rows, as_of, key, days=BASELINE_DAYS, exclude_recent=0):
    """(mean, sd, n, window_days) of `key` over the `days` before as_of - exclude_recent."""
    end = as_of - dt.timedelta(days=exclude_recent)
    start = end - dt.timedelta(days=days - 1)
    vals = [(r["date"], r[key]) for r in rows if start <= r["date"] <= end and r[key] is not None]
    if len(vals) < MIN_BASELINE_NIGHTS:
        return None
    xs = [v for _, v in vals]
    return {"mean": statistics.mean(xs), "sd": sd(xs) or 0.0, "n": len(xs),
            "window": (end - min(d for d, _ in vals)).days + 1}


def window_mean(rows, key, end, days=7, min_n=3):
    xs = [r[key] for r in rows if end - dt.timedelta(days=days - 1) <= r["date"] <= end and r[key] is not None]
    return statistics.mean(xs) if len(xs) >= min_n else None


def ledger_baselines(rows, as_of):
    """The Ledger's readiness.baselines object: 60-day HRV and RHR baselines, window_days = span covered.
    A baseline not computed (under the minimum nights) is left out, never null; no baseline at all gives {}."""
    hrv, rhr = hrv_baseline(rows, as_of, "hrv"), hrv_baseline(rows, as_of, "rhr")
    if not (hrv or rhr):
        return {}
    out = {"hrv_mean": round(hrv["mean"], 1) if hrv else None,
           "hrv_sd": round(hrv["sd"], 1) if hrv else None,
           "rhr_mean": round(rhr["mean"], 1) if rhr else None,
           "window_days": max(b["window"] for b in (hrv, rhr) if b),
           "computed_on": as_of.isoformat()}
    return {k: v for k, v in out.items() if v is not None}


def cmd_baseline(ctx, a):
    rows, as_of = ctx.ready, ctx.as_of
    hrv, rhr = hrv_baseline(rows, as_of, "hrv"), hrv_baseline(rows, as_of, "rhr")
    if a.json:
        return json.dumps(ledger_baselines(rows, as_of), indent=2)
    out = [f"Readiness baselines as of {as_of} ({BASELINE_DAYS}-day window)", "",
           "| Marker | Nights | Window (days) | Mean | SD | SWC band | 7-day mean | Read |", "|---|---|---|---|---|---|---|---|"]
    reads = []
    for label, b, key in (("HRV", hrv, "hrv"), ("RHR", rhr, "rhr")):
        w7 = window_mean(rows, key, as_of)
        if not b:
            n = sum(1 for r in rows if r[key] is not None and r["date"] > as_of - dt.timedelta(days=BASELINE_DAYS))
            out.append(f"| {label} | {n} | | no data (under {MIN_BASELINE_NIGHTS} nights) | | | {fmt(w7)} | no baseline |")
            reads.append(f"{label} no baseline")
            continue
        swc = 0.5 * b["sd"]
        lo, hi = b["mean"] - swc, b["mean"] + swc
        if key == "hrv":
            read = "no data" if w7 is None else "below band" if w7 < lo else "above band" if w7 > hi else "within band"
        else:
            read = "no data" if w7 is None else (f"{w7 - b['mean']:+.1f} bpm vs baseline" + (" (signal)" if w7 - b["mean"] >= RHR_SIGNAL_BPM else ""))
        short = b["window"] < BASELINE_DAYS
        out.append(f"| {label} | {b['n']} | {b['window']}{' (short)' if short else ''} | {b['mean']:.1f} | {b['sd']:.1f} | "
                   f"{lo:.1f}-{hi:.1f} | {fmt(w7)} | {read} |")
        reads.append(f"{label} 7-day {read}" + (" (short baseline: HRV-only signal is AMBER at most)" if short and key == "hrv" else ""))
    out += ["", "SWC = 0.5 x SD of the daily values (readiness.md). Recompute at each monthly checkpoint and store the"
                " result as the baseline (Ledger: readiness.baselines, --json)."]
    out += ["", "Verdict: " + "; ".join(reads)]
    return "\n".join(out)


def overreach(ctx, ls=None):
    """[(signal, fired True/False/None, detail)]."""
    rows, as_of, res = ctx.ready, ctx.as_of, []
    # HRV: baseline from the 60 days before the last 14
    b = hrv_baseline(rows, as_of, "hrv", exclude_recent=14)
    weeks = [window_mean(rows, "hrv", as_of - dt.timedelta(days=7 * i)) for i in (2, 1, 0)]
    if not b or weeks[-1] is None:
        res.append(("HRV", None, "no data (needs 14+ baseline nights and 3+ readings in the last 7 days)"))
    else:
        lo = b["mean"] - 0.5 * b["sd"]
        two_low = weeks[-2] is not None and weeks[-1] < lo and weeks[-2] < lo
        falling = None not in weeks and weeks[0] > weeks[1] > weeks[2] and weeks[2] < lo
        cv = []
        for i in (1, 0):
            end = as_of - dt.timedelta(days=7 * i)
            xs = [r["hrv"] for r in rows if end - dt.timedelta(days=6) <= r["date"] <= end and r["hrv"] is not None]
            cv.append(statistics.stdev(xs) / statistics.mean(xs) * 100 if len(xs) > 2 and statistics.mean(xs) else None)
        cv_txt = f"; CV {fmt(cv[0])}% -> {fmt(cv[1])}%" if None not in cv else ""
        res.append(("HRV", two_low or falling,
                    f"weekly 7-day means {' / '.join(fmt(w) for w in weeks)} vs band floor {lo:.1f} (baseline {b['mean']:.1f}){cv_txt}"))
    # RHR
    b = hrv_baseline(rows, as_of, "rhr", exclude_recent=14)
    w1, w0 = window_mean(rows, "rhr", as_of - dt.timedelta(days=7)), window_mean(rows, "rhr", as_of)
    if not b or w0 is None:
        res.append(("RHR", None, "no data"))
    else:
        fired = w1 is not None and w0 - b["mean"] >= RHR_SIGNAL_BPM and w1 - b["mean"] >= RHR_SIGNAL_BPM
        res.append(("RHR", fired, f"last two 7-day means {fmt(w1)} / {fmt(w0)} vs baseline {b['mean']:.1f}"))
    # mood / well-being
    recent = [r for r in rows if r["date"] > as_of - dt.timedelta(days=14)]
    b = hrv_baseline(rows, as_of, "wellbeing", exclude_recent=14)
    wb = mean([r["wellbeing"] for r in recent])
    calls = [r["call"] for r in recent if r["call"]]
    ar = sum(1 for c in calls if c in ("A", "R"))
    if (not b or wb is None) and not calls:
        res.append(("mood", None, "no data"))
    else:
        low = bool(b and wb is not None and wb < b["mean"] - 0.5 * b["sd"])
        many = len(calls) >= 4 and ar * 2 >= len(calls)
        detail = []
        if b and wb is not None:
            detail.append(f"check-in mean {wb:.1f}/5 vs baseline {b['mean']:.1f}")
        if calls:
            detail.append(f"AMBER/RED {ar} of {len(calls)} days")
        res.append(("mood", low or many, "; ".join(detail)))
    # performance stall at the same load
    ef = efficiency
    runs = [a for a in ctx.acts if a["family"] == "run" and a["distance_km"] and a["avg_hr"]
            and (not ctx.lt1 or a["avg_hr"] <= ctx.lt1)]
    rec = [ef(a) for a in runs if a["date"] > as_of - dt.timedelta(days=21)]
    base = [ef(a) for a in runs if as_of - dt.timedelta(days=84) < a["date"] <= as_of - dt.timedelta(days=21)]
    if len(rec) < 3 or len(base) < 5:
        res.append(("stall", None, f"no data ({len(rec)} recent and {len(base)} baseline runs with HR; needs 3 and 5)"))
    else:
        def wl(days_from, days_to):
            key = "load" if ls else "duration_s"
            return sum(a.get(key) or 0 for a in ctx.acts
                       if as_of - dt.timedelta(days=days_to) < a["date"] <= as_of - dt.timedelta(days=days_from))
        load_rec, load_base = wl(0, 21) / 3, wl(21, 84) / 9
        held = load_base > 0 and load_rec >= 0.9 * load_base
        floor = statistics.mean(base) - 0.5 * (sd(base) or 0)
        m = statistics.median(rec)
        res.append(("stall", m < floor and held,
                    f"efficiency {m:.3f} vs baseline {statistics.mean(base):.3f} (floor {floor:.3f}); weekly "
                    f"{'load' if ls else 'time'} {load_rec / load_base * 100 if load_base else 0:.0f}% of baseline"))
    return res


def overreach_verdict(sig):
    fired = [s for s, f, _ in sig if f]
    known = [s for s, f, _ in sig if f is not None]
    if not known:
        return "no data", "no data: not enough readiness rows or runs with HR"
    if len(fired) >= 2:
        return "FLAG", (f"OVERREACH FLAG ({', '.join(fired)}) -> make the next week a deload, rule out illness and"
                        " life stress, re-check in 7 days (readiness.md, Trend)")
    if fired:
        return "WATCH", f"WATCH ({fired[0]}) -> keep the plan, re-check in 7 days; a second signal means a deload"
    return "OK", f"OK: no multi-week overreach pattern ({len(known)} of 4 signals checkable)"


def cmd_overreach(ctx, a):
    try:
        ls = load_state(ctx)
    except DataError:
        ls = None
    sig = overreach(ctx, ls)
    out = [f"Overreach check to {ctx.as_of} (recent window vs the athlete's own baseline before it)", "",
           "| Signal | Fired | Detail |", "|---|---|---|"]
    for s, f, d in sig:
        out.append(f"| {s} | {'no data' if f is None else 'YES' if f else 'no'} | {d} |")
    out += ["", "HRV can also rise when an athlete is overreached (parasympathetic saturation): a jump above the band"
                " with falling mood or efficiency counts as a clue too.", "", f"Verdict: {overreach_verdict(sig)[1]}"]
    return "\n".join(out)


# ---------------------------------------------------------------- what works: compliance and response
# Session types come from history_baseline.py's FINGERPRINT_RULES (one home), applied to a planned session's
# library id and title or to a logged entry's heading, classification and lineage.

TYPE_RANK = {"cross": 0, "strength": 0, "easy": 1, "long": 2, "threshold": 3, "hills": 3, "vo2": 4, "race": 5}
INTENSITY_TYPE = {"rest": "easy", "recovery": "easy", "easy": "easy", "steady": "threshold", "tempo": "threshold",
                  "threshold": "threshold", "vo2": "vo2", "race": "race", "strength": "strength", "mobility": "cross"}
CUT_SHORT = 0.6  # coach convention: done in under 60% of the planned minutes counts as downgraded
TIER_RE = re.compile(r"^- \*\*(?:Fallback )?tier:\*\*\s*([A-F1-6])\b", re.M | re.I)
MIN_COMPLIANCE = (2, 6)  # coach convention: at least 2 planned weeks and 6 planned sessions before reading patterns
DAY_FLAG = (3, 0.5)      # coach convention: a weekday with 3+ planned sessions done on the day under half the time
DAY_GOOD = (2, 0.8)      # ... and one done 80%+ of the time is a day they complete
EFF_WEEKS = 3            # efficiency: first vs last 3 weeks of a block
WEEKDAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def lt2_of(ctx):
    z4 = [z for z in ctx.zones if z[0].upper().startswith("Z4B")] or [z for z in ctx.zones if z[0].upper().startswith("Z4")]
    if z4 and z4[0][1]:
        return z4[0][1]
    if ctx.max_hr and ctx.rest_hr:
        return round(ctx.rest_hr + hb.TEMPLATE_LT2_PCT_HRR * (ctx.max_hr - ctx.rest_hr))
    return None


def type_ctx(ctx):
    lt2 = lt2_of(ctx)
    ok = ctx.lt1 and lt2 and lt2 > ctx.lt1
    return {"lt1": ctx.lt1 if ok else None, "lt2": lt2 if ok else None, "median_s": {}}


def planned_type(s):
    fam = hb.FAMILY.get(s.get("sport"), "other")
    text = f"{s.get('id', '')} {s.get('title', '')}".lower().replace("-", " ")
    t, by = hb.type_session({"name": text, "family": fam, "race": s.get("intensity") == "race", "laps": [],
                             "duration_s": (s.get("duration_min") or 0) * 60, "avg_hr": None},
                            {"lt1": None, "lt2": None, "median_s": {}})
    if by == "default":
        t = INTENSITY_TYPE.get(s.get("intensity"), "easy")
    return fam, t


def typed_entries(ctx):
    """Logged entries with family, type, score and fallback tier."""
    if getattr(ctx, "_typed", None) is not None:
        return ctx._typed
    tc, out = type_ctx(ctx), []
    for e in wsl.all_entries(ctx.ws) if ctx.ws else []:
        try:
            date = dt.date.fromisoformat(e["date"])
        except (TypeError, ValueError):
            continue
        if date > ctx.as_of:
            continue
        sport = e["sport"] or "other"
        fam = hb.FAMILY.get(sport, "other")
        name = " ".join(x for x in (e["type"], e["classification"], (e["lineage"] or "").replace("-", " ")) if x)
        t, _by = hb.type_session({"name": name.lower(), "family": fam, "race": False, "laps": [],
                                  "duration_s": e["moving_s"] or 0, "avg_hr": e["avg_hr"]}, tc)
        m = TIER_RE.search(e["text"])
        tier = None if not m else ("ABCDEF".index(m.group(1).upper()) + 1 if m.group(1).isalpha() else int(m.group(1)))
        out.append({"date": date, "family": fam, "type": t, "score": e["score"], "tier": tier,
                    "moving_s": e["moving_s"], "title": e["type"], "key": e["activity_id"] or e["path"] + e["type"]})
    ctx._typed = out
    return out


def week_files(ctx, n):
    if not ctx.ws:
        raise DataError("compliance needs a workspace (the week JSON files and the daily logs)")
    out = []
    for p in sorted(ctx.ws.path("weeks").glob("[0-9][0-9][0-9][0-9]-W[0-9][0-9].json")):
        try:
            data = json.loads(p.read_text())
            start = dt.date.fromisoformat(data["start_date"])
        except (OSError, ValueError, KeyError, TypeError):
            print(f"warning: {p.name}: unreadable week file, skipped", file=sys.stderr)
            continue
        if start <= ctx.as_of:
            out.append((p.stem, start, data))
    return out[-n:]


def compliance(ctx, n):
    """[{week, date, weekday, family, type, key, title, outcome, detail}] for every planned session up to as_of."""
    ents = typed_entries(ctx)
    rows = []
    for wid, start, data in week_files(ctx, n):
        dates = {start + dt.timedelta(days=i) for i in range(7)}
        wk = [e for e in ents if e["date"] in dates]
        used = set()
        planned = []
        for day in data.get("days", []):
            try:
                d = dt.date.fromisoformat(day["date"])
            except (KeyError, TypeError, ValueError):
                continue
            for s in day.get("sessions", []):
                if s.get("sport") == "rest" or d > ctx.as_of:
                    continue
                if d == ctx.as_of and not any(e["date"] == d for e in wk) and not s.get("done"):
                    continue  # today, not done yet: still pending
                planned.append((d, s))
        planned.sort(key=lambda x: (not x[1].get("key"), x[0]))  # key sessions claim their match first
        for d, s in planned:
            fam, pt = planned_type(s)
            row = {"week": wid, "date": d, "weekday": WEEKDAY_NAMES[d.weekday()], "family": fam, "type": pt,
                   "key": bool(s.get("key")), "title": s.get("title", s.get("id", "")), "detail": ""}
            free = [e for e in wk if e["key"] not in used]
            same = [e for e in free if e["date"] == d and e["family"] == fam]
            same.sort(key=lambda e: e["type"] != pt)
            if same:
                e = same[0]
                used.add(e["key"])
                plan_s = (s.get("duration_min") or 0) * 60
                if e["tier"] and e["tier"] >= 2:
                    row["outcome"], row["detail"] = "downgraded", f"fallback tier {'ABCDEF'[e['tier'] - 1]}"
                elif TYPE_RANK[e["type"]] < TYPE_RANK[pt]:
                    row["outcome"], row["detail"] = "downgraded", f"done as {hb.CATEGORY_WORDS[e['type']]}"
                elif TYPE_RANK[e["type"]] > TYPE_RANK[pt]:
                    row["outcome"], row["detail"] = "harder", f"done as {hb.CATEGORY_WORDS[e['type']]}"
                elif plan_s and e["moving_s"] and e["moving_s"] < CUT_SHORT * plan_s:
                    row["outcome"], row["detail"] = "downgraded", f"cut short: {fmt_h(e['moving_s'])} of {fmt_h(plan_s)}"
                else:
                    row["outcome"] = "done"
            elif [e for e in free if e["date"] == d]:
                e = [e for e in free if e["date"] == d][0]
                used.add(e["key"])
                row["outcome"], row["detail"] = "swapped", f"{e['title'] or e['family']} instead"
            else:
                moved = [e for e in free if e["family"] == fam and e["type"] == pt]
                if moved:
                    e = min(moved, key=lambda e: abs((e["date"] - d).days))
                    used.add(e["key"])
                    row["outcome"], row["detail"] = "moved", f"to {WEEKDAY_NAMES[e['date'].weekday()]}"
                elif s.get("done"):
                    row["outcome"], row["detail"] = "done", "marked done, no log"
                else:
                    row["outcome"] = "skipped"
            rows.append(row)
        for e in wk:
            if e["key"] not in used and e["date"] <= ctx.as_of:
                rows.append({"week": wid, "date": e["date"], "weekday": WEEKDAY_NAMES[e["date"].weekday()], "family": e["family"],
                             "type": e["type"], "key": False, "title": e["title"], "outcome": "extra", "detail": "not on the plan"})
    return rows


OUTCOMES = ["done", "downgraded", "moved", "swapped", "harder", "skipped"]


def cmd_compliance(ctx, a):
    rows = compliance(ctx, a.weeks)
    plan = [r for r in rows if r["outcome"] != "extra"]
    weeks = sorted({r["week"] for r in plan})
    head = f"Compliance: planned vs done, {len(weeks)} planned week(s) to {ctx.as_of}"
    if len(weeks) < MIN_COMPLIANCE[0] or len(plan) < MIN_COMPLIANCE[1]:
        return (f"{head}\n\nVerdict: not enough history ({len(plan)} planned sessions in {len(weeks)} week(s); "
                f"needs {MIN_COMPLIANCE[0]} weeks and {MIN_COMPLIANCE[1]} sessions)")
    out = [head, "", "By session type", "| Type | Planned | " + " | ".join(o.capitalize() for o in OUTCOMES) + " | Completed % |",
           "|---|---|" + "---|" * len(OUTCOMES) + "---|"]
    def easier(r):
        return r["outcome"] == "downgraded" and r["detail"].startswith("done as")

    weak_types = []
    for t in hb.CATEGORIES:
        rs = [r for r in plan if r["type"] == t]
        if not rs:
            continue
        c = {o: sum(1 for r in rs if r["outcome"] == o) for o in OUTCOMES}
        pct = (len(rs) - c["skipped"] - c["swapped"] - sum(1 for r in rs if easier(r))) / len(rs) * 100
        if len(rs) >= DAY_FLAG[0] and pct < 60:
            weak_types.append((t, pct))
        out.append(f"| {hb.CATEGORY_WORDS[t]} | {len(rs)} | " + " | ".join(str(c[o]) for o in OUTCOMES) + f" | {pct:.0f} |")
    def on_day(r):  # a fallback tier or a shortened version still counts; done as an easier type does not
        return r["outcome"] in ("done", "harder") or (r["outcome"] == "downgraded" and not easier(r))

    out += ["", "By weekday (on the day = done as planned, harder, at a fallback tier or shortened, on the planned day)",
            "| Day | Planned | Key on the day | On the day | Done easier | Moved away | Swapped | Skipped | On-day % |",
            "|---|---|---|---|---|---|---|---|---|"]
    flags, good = [], []
    for d in WEEKDAY_NAMES:
        rs = [r for r in plan if r["weekday"] == d]
        if not rs:
            continue
        on = sum(1 for r in rs if on_day(r))
        key = [r for r in rs if r["key"]]
        key_on = sum(1 for r in key if on_day(r))
        pct = on / len(rs) * 100
        if len(rs) >= DAY_FLAG[0] and on / len(rs) < DAY_FLAG[1]:
            flags.append((d, on, len(rs)))
        if len(rs) >= DAY_GOOD[0] and on / len(rs) >= DAY_GOOD[1]:
            good.append(d)
        out.append(f"| {d} | {len(rs)} | {f'{key_on} of {len(key)}' if key else '-'} | {on} | {sum(1 for r in rs if easier(r))} | "
                   + " | ".join(str(sum(1 for r in rs if r['outcome'] == o)) for o in ("moved", "swapped", "skipped")) + f" | {pct:.0f} |")
    over = [r for r in rows if r["outcome"] in ("moved", "swapped", "harder", "extra") or easier(r)]
    out += ["", f"Athlete overrides (done differently from the plan): {len(over)}"]
    out += [f"- {r['date']} {r['weekday']}: {r['title']} ({hb.CATEGORY_WORDS[r['type']]}): {r['outcome']}, {r['detail']}"
            for r in over[-10:]] or ["- none"]
    done = sum(1 for r in plan if r["outcome"] == "done")
    parts = []
    for d, on, n in flags:
        parts.append(f"{d}: {on} of {n} done on the day -> keep {d} easy or free, key sessions on "
                     + (", ".join(g for g in good if g != d) or "the days they complete"))
    for t, pct in weak_types:
        parts.append(f"{hb.CATEGORY_WORDS[t]} completed {pct:.0f}% -> check the dose or the day")
    if not parts:
        parts.append(f"the plan holds: {done} of {len(plan)} planned sessions done as written"
                     + (f"; most reliable days {', '.join(good)}" if good else ""))
    out += ["", "Verdict: " + "; ".join(parts)]
    return "\n".join(out)


def season_block_meta(ws):
    try:
        data = json.loads(ws.path("season_json").read_text())
        return {b["id"]: b for b in data.get("blocks", []) if isinstance(b, dict) and "id" in b}
    except (OSError, ValueError, AttributeError):
        return {}


def lineage_history(ws):
    """[(lineage, date, summary, score)] from block-current.md and every past block file."""
    files = [ws.path("block")] + sorted((ws.path("block").parent / "blocks").glob("*.md"))
    out = []
    for p in files:
        if not p.exists():
            continue
        for headers, rows in md_tables(p.read_text()):
            low = [h.lower() for h in headers]
            if not low or low[0] != "lineage" or "date" not in low:
                continue
            di, si = low.index("date"), low.index("summary") if "summary" in low else None
            sc = low.index("score") if "score" in low else None
            for r in rows:
                r = r + [""] * (len(headers) - len(r))
                try:
                    d = dt.date.fromisoformat(r[di][:10])
                except ValueError:
                    continue
                out.append((r[0], d, r[si] if si is not None else "", first_num(r[sc]) if sc is not None else None))
    return sorted(set(out), key=lambda x: (x[1], x[0]))


def wins(ws):
    p = ws.path("progress")
    if not p.exists():
        return []
    return [(dt.date.fromisoformat(m.group(1)), m.group(2).strip())
            for m in re.finditer(r"^- (\d{4}-\d{2}-\d{2}):\s*(.+)$", p.read_text(), re.M)]


def efficiency(a):
    """Metres per minute per heartbeat: running efficiency at easy effort."""
    return (a["distance_km"] * 1000 / (a["duration_s"] / 60)) / a["avg_hr"]


def cmd_response(ctx, a):
    if not ctx.ws:
        raise DataError("response needs a workspace (season.json, block files, daily logs)")
    meta = season_block_meta(ctx.ws)
    blocks = [(bid, name if (st in ("done", "cut", "extended") or e < ctx.as_of) else f"{name} (so far)".strip(), st, s,
               min(e, ctx.as_of)) for bid, name, st, s, e in season_blocks(ctx.ws) if st != "planned" and s <= ctx.as_of]
    try:
        ls = load_state(ctx)
    except DataError:
        ls = None
    series = ls["series"] if ls else {}
    lin, ws_wins, ents = lineage_history(ctx.ws), wins(ctx.ws), typed_entries(ctx)
    out = [f"Response: what each block did, to {ctx.as_of}"]
    results = []
    if blocks:
        out += ["", "| Block | Phase | Weeks | Hours/wk | Run km/wk | Sessions/wk | Mod+ % | CTL start -> end | Easy-run efficiency | Wins | Mean score | Exit |",
                "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for bid, name, status, s, e in blocks:
        m = meta.get(bid, {})
        wks = ((e - s).days + 1) / 7
        acts = [x for x in ctx.acts if s <= x["date"] <= e]
        mod = tot = 0.0
        for x in acts:
            for sec, h in hr_pairs(x):
                tot += sec
                mod += sec if ctx.lt1 and h > ctx.lt1 else 0
        mod_pct = mod / tot * 100 if tot and ctx.lt1 else None
        c0 = series.get(s - dt.timedelta(days=1)) or next((series[d] for d in sorted(series) if s <= d <= e), None)
        c1 = series.get(e)
        dctl = c1[1] - c0[1] if c0 and c1 else None
        easy = [x for x in acts if x["family"] == "run" and x["distance_km"] and x["avg_hr"] and (not ctx.lt1 or x["avg_hr"] <= ctx.lt1)]
        e0 = [efficiency(x) for x in easy if x["date"] < s + dt.timedelta(weeks=EFF_WEEKS)]
        e1 = [efficiency(x) for x in easy if x["date"] > e - dt.timedelta(weeks=EFF_WEEKS)]
        deff = (statistics.mean(e1) / statistics.mean(e0) - 1) * 100 if len(e0) >= 2 and len(e1) >= 2 and wks >= 2 * EFF_WEEKS else None
        scores = [x["score"] for x in ents if s <= x["date"] <= e and x["score"] is not None]
        nwins = sum(1 for d, _t in ws_wins if s <= d <= e)
        phase = m.get("phase", "") + (f"/{m['emphasis']}" if m.get("emphasis") else "")
        results.append({"name": f"{bid} {name}".strip(), "phase": phase, "hours": sum(x["duration_s"] for x in acts) / 3600 / wks,
                        "mod": mod_pct, "dctl": dctl, "deff": deff})
        out.append(f"| {bid} {name} | {phase or 'no data'} | {wks:.1f} | {sum(x['duration_s'] for x in acts) / 3600 / wks:.1f} | "
                   f"{sum(x['distance_km'] or 0 for x in acts if x['family'] == 'run') / wks:.1f} | {len(acts) / wks:.1f} | {fmt(mod_pct, 0)} | "
                   + (f"{c0[1]:.0f} -> {c1[1]:.0f} ({dctl:+.0f})" if dctl is not None else "no data") + " | "
                   + (f"{deff:+.1f}%" if deff is not None else "no data") + f" | {nwins} | {fmt(mean(scores))} | {m.get('exit_result') or status or ''} |")
        bl = [x for x in lin if s <= x[1] <= e]
        for lid in sorted({x[0] for x in bl}):
            xs = [x for x in bl if x[0] == lid]
            sc = [x[3] for x in xs if x[3] is not None]
            out.append(f"|  - {lid} | lineage | {len(xs)} done | {xs[0][2]} -> {xs[-1][2]} | | | | | | | {fmt(mean(sc))} | |")
    if blocks:
        out += ["", "Efficiency = metres per minute per heartbeat on easy runs (at or under LT1), last vs first "
                    f"{EFF_WEEKS} weeks of the block; CTL from `trends.py load`'s metric. Lineage rows: first -> last instance in the block."]
    by_type = defaultdict(list)
    for x in ents:
        if x["score"] is not None:
            by_type[x["type"]].append(x["score"])
    ranked = sorted(((statistics.mean(v), t, len(v)) for t, v in by_type.items() if len(v) >= 2), reverse=True)
    out += ["", "Execution score by session type (all logged sessions with a score)", "| Type | Sessions | Mean score |", "|---|---|---|"]
    out += [f"| {hb.CATEGORY_WORDS[t]} | {n} | {m_:.1f} |" for m_, t, n in ranked] or ["| no data | | |"]
    parts = []
    if not blocks:
        parts.append("not enough history: no block started yet")
    else:
        key = "deff" if any(r["deff"] is not None for r in results) else "dctl"
        have = [r for r in results if r[key] is not None]
        if have:
            best = max(have, key=lambda r: r[key])
            parts.append(f"fitness rose most in {best['name']} ({best['phase'] or 'phase not set'}, {best['hours']:.1f} h/wk"
                         + (f", mod+ {best['mod']:.0f}%" if best["mod"] is not None else "") + "): "
                         + (f"easy-run efficiency {best['deff']:+.1f}%" if key == "deff" else f"CTL {best['dctl']:+.0f}"))
        else:
            parts.append(f"{len(blocks)} closed block(s) but no efficiency or load data to compare")
    if len(ranked) >= 2:
        parts.append(f"best execution on {hb.CATEGORY_WORDS[ranked[0][1]]} ({ranked[0][0]:.1f}, n={ranked[0][2]}), "
                     f"weakest on {hb.CATEGORY_WORDS[ranked[-1][1]]} ({ranked[-1][0]:.1f}, n={ranked[-1][2]})")
    elif not ranked:
        parts.append("no execution scores yet")
    out += ["", "Verdict: " + "; ".join(parts)]
    return "\n".join(out)


# ---------------------------------------------------------------- session brief hook

def brief_lines(ws, today):
    """Two short lines for session_brief.py. Never raises."""
    try:
        ns = argparse.Namespace(workspace=str(ws.root), activities=None, readiness=None, as_of=today.isoformat(),
                                max_hr=None, rest_hr=None, lt1_hr=None, zones=None, sex=None, lthr=None)
        ctx = Ctx(ns)
        if not ctx.acts:
            return ["Trend: no activities logged yet"]
        try:
            ls = load_state(ctx)
        except DataError:
            ls = None
        rows = [r for r in week_rows(ctx, 9, ls) if not r["partial"]]
        h4, hp = mean([r["hours"] for r in rows[-4:]]), mean([r["hours"] for r in rows[-8:-4]])
        thin = thin_history(ctx, with_readiness=True)
        line = f"Trend: {thin}" if thin else (
            f"Trend: last 4 full weeks {h4:.1f} h/wk" + (f" ({(h4 - hp) / hp * 100:+.0f}% vs the 4 before)" if hp else ""))
        if not thin and ls and ls.get("form_pct") is not None:
            line += f"; form {ls['form_pct']:+.0f}% of CTL ({form_band(ls['form_pct'])}), ramp " + (f"{ls['ramp']:+.1f}/wk" if ls["ramp"] is not None else "no data")
        sp = spikes(ctx)
        if sp:
            line += f"; {len(sp)} run spike(s) this week -> trends.py load"
        level, text = overreach_verdict(overreach(ctx, ls))
        over = f"Overreach: {text}" + (" -> trends.py overreach" if level in ("WATCH", "FLAG") else "")
        return [line, over]
    except Exception as e:  # a hook must not fail
        return [f"Trend: unavailable ({type(e).__name__}: {e})"]


# ---------------------------------------------------------------- CLI

def main(argv=None):
    doc = __doc__
    ap = argparse.ArgumentParser(description=doc.split("\n\n")[0], epilog=doc.split("\n\n", 2)[2],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--workspace")
    common.add_argument("--activities", help="normalized activities file (history_baseline.py format)")
    common.add_argument("--readiness", help="readiness rows: markdown table, JSON lines or CSV")
    common.add_argument("--as-of", help="last day counted (YYYY-MM-DD)")
    common.add_argument("--max-hr", type=int)
    common.add_argument("--rest-hr", type=int)
    common.add_argument("--lt1-hr", type=int, help="moderate-or-harder boundary in bpm")
    common.add_argument("--zones", help="zones markdown file with an HR (bpm) column")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("weekly", parents=[common], help="per-week volume by sport, consistency, intensity, load")
    p.add_argument("--weeks", type=int, default=8)
    p = sub.add_parser("distribution", parents=[common], help="time in HR zones by period")
    p.add_argument("--by", choices=["month", "week", "block"], default="month")
    p.add_argument("--last", type=int, default=6, help="number of months or weeks (default 6)")
    p.add_argument("--period", action="append", help="NAME:YYYY-MM-DD:YYYY-MM-DD (repeatable; overrides --by)")
    p.add_argument("--sport", choices=["run", "all"], default="run")
    p.add_argument("--target", type=float, help="method ceiling for moderate-or-harder %%")
    p = sub.add_parser("load", parents=[common], help="CTL / ATL / form / ramp, load by sport, spike guard")
    p.add_argument("--metric", choices=["auto", "trimp", "hrtss", "srpe"], default="auto")
    p.add_argument("--lthr", type=int, help="lactate-threshold HR, for --metric hrtss")
    p.add_argument("--sex", choices=["m", "f"], help="TRIMP weighting (default: the profile's Sex)")
    p.add_argument("--weeks", type=int, default=8)
    sub.add_parser("overreach", parents=[common], help="multi-week HRV / RHR / mood / performance signals")
    p = sub.add_parser("baseline", parents=[common], help="60-day HRV and RHR baselines and SWC band")
    p.add_argument("--json", action="store_true", help="print the Ledger readiness.baselines object")
    p = sub.add_parser("compliance", parents=[common], help="planned vs done by session type and weekday, athlete overrides")
    p.add_argument("--weeks", type=int, default=8, help="planned weeks to read (default 8)")
    sub.add_parser("response", parents=[common], help="per block: distribution, load, efficiency, lineages; execution by type")
    a = ap.parse_args(argv)
    for flag in ("as_of",):
        v = getattr(a, flag)
        if v:
            try:
                dt.date.fromisoformat(v)
            except ValueError:
                print(f"error: --as-of {v!r} is not YYYY-MM-DD", file=sys.stderr)
                return 2
    if bool(a.max_hr) != bool(a.rest_hr):
        print("error: give --max-hr and --rest-hr together", file=sys.stderr)
        return 2
    for k in ("sex", "lthr"):
        if not hasattr(a, k):
            setattr(a, k, None)
    try:
        ctx = Ctx(a)
        cmd = {"weekly": cmd_weekly, "distribution": cmd_distribution, "load": cmd_load,
               "overreach": cmd_overreach, "baseline": cmd_baseline,
               "compliance": cmd_compliance, "response": cmd_response}[a.cmd]
        print(cmd(ctx, a))
    except DataError as e:
        msg = str(e)
        print(f"error: {msg}", file=sys.stderr)
        return 2 if ("coach.json" in msg or "needs" in msg or "--period" in msg) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
