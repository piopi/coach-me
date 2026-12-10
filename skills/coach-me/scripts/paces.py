#!/usr/bin/env python3
"""Running pace and HR-zone arithmetic: every pace or zone the coach states is computed here, never recalled.

    python3 -I scripts/paces.py vdot --race 10k 46:00
    python3 -I scripts/paces.py riegel --race hm 1:45:00 --to m [--exponent 1.06]
    python3 -I scripts/paces.py threshold --race 10k 46:00
    python3 -I scripts/paces.py goal --time 3:30:00 --dist m
    python3 -I scripts/paces.py zones --max-hr 188 --rest-hr 52 [--lt1 150] [--lthr 172]
    python3 -I scripts/paces.py zones --pace-only --race 10k 52:00       # no HR: pace + RPE zones
    python3 -I scripts/paces.py sanity --threshold 4:40 --easy 5:40-6:15 [--logged-easy 5:20-5:35] [--race 10k 46:00]

zones prints the zones.md table shape (Zone, Plain words, HR (bpm), Pace, Power, Swim) so it pastes as the
zone table; "<= N" and ">= N" mark the open-ended Z1 and Z5. sanity's feel check allows 10 s/km: logged easy
runs fail it only when they beat the computed band's fast end by more than that (GPS and day-to-day noise).
zones --pace-only (athletes with no HR) prints the same table with an RPE column after Pace and "n/a" for HR:
Z2 = Daniels E, Z4b = 97.5-100% of threshold (T) speed, Z4a = 95-97.5%, Z3 between Z4a and E, Z1 slower
than E, Z5 faster than T; RPE (1-10) per zone is the coach convention in zones-and-tests.md.

DIST: 1500, mile, 3k, 5k, 10k, 15k, hm (half), m (marathon), a km value (12, 12km, 12k),
metres (800m) or miles (13.1mi). TIME: h:mm:ss or mm:ss. PACE: m:ss per km, or m:ss/mi.
Add --json to any subcommand for machine-readable output.

Methods (sources):
- VDOT: Daniels-Gilbert equations (Daniels & Gilbert 1979, Oxygen Power), as in
  references/science/zones-and-tests.md. Race equivalents solve the same equations for time, so they
  run a few seconds faster than Daniels' printed Table 1 (VDOT 50: 3:10:40 vs 3:10:49 marathon).
- Training paces from VDOT (calibrated against Daniels' Running Formula Table 2):
  E/L fast end = 70% of VDOT, slow end = 62% (published E range, e.g. 5:07-5:38/km at VDOT 50);
  M = the marathon race equivalent; T = 88%; I = 97.5%; R = I minus 6 s per 400 m.
  At VDOT 30/40/50/60/70 these land within ~2 s/km of the table.
- Riegel (1981): t2 = t1 x (d2/d1)^1.06. Threshold = pace sustainable ~60 min (Riegel solved for 60 min);
  a 5k also gives threshold speed = 5k speed x 0.935 (zones-and-tests.md).
- Goal % table: pace convention = goal pace x (2 - X/100); speed convention = goal pace / (X/100)
  (references/methods/canova.md).
- HR zones: heart-rate reserve (Karvonen) with the template %HRR boundaries of zones-and-tests.md
  (HRR_TEMPLATE below mirrors that table; tests/test_paces.py fails on drift).

Exit codes: 0 done (sanity: all checks pass), 1 sanity check failed, 2 usage error.
"""
import argparse
import json
import math
import re
import sys

sys.dont_write_bytecode = True

MILE_KM = 1.609344
NAMED_KM = {"1500": 1.5, "mile": MILE_KM, "3k": 3.0, "3000": 3.0, "5k": 5.0, "5000": 5.0, "10k": 10.0,
            "10000": 10.0, "15k": 15.0, "hm": 21.0975, "half": 21.0975, "m": 42.195, "marathon": 42.195}
EQUIVALENTS = (("1500", 1.5), ("Mile", MILE_KM), ("3k", 3.0), ("5k", 5.0), ("10k", 10.0),
               ("15k", 15.0), ("Half marathon", 21.0975), ("Marathon", 42.195))

# Training intensities as a fraction of VDOT (see the module docstring for the calibration).
E_FAST, E_SLOW, T_FRAC, I_FRAC = 0.70, 0.62, 0.88, 0.975
R_FASTER_PER_400 = 6.0  # seconds per 400 m faster than I pace

# Template %HRR upper boundaries, one per zone, mirrored from the "Zone names (canonical)" table in
# references/science/zones-and-tests.md (the home of these numbers). Re-derive from the athlete's own
# LT1/LT2 when the data exists. Z2's ceiling is LT1 (--lt1 replaces it).
HRR_TEMPLATE = (("Z1 Recovery", 0.58), ("Z2 Easy", 0.69), ("Z3 Steady / marathon", 0.79),
                ("Z4a Sub-threshold", 0.85), ("Z4b Threshold (LT2)", 0.88), ("Z5 VO2 / speed", 1.00))

# Plain words per zone, mirrored from the same table; the markdown output uses the zones.md table shape.
ZONE_WORDS = {"Z1 Recovery": "very easy, could chat forever", "Z2 Easy": "easy, chatty",
              "Z3 Steady / marathon": "comfortably steady, short sentences", "Z4a Sub-threshold": "controlled hard, 1-2 reps left",
              "Z4b Threshold (LT2)": "hard, sustainable ~1 h racing", "Z5 VO2 / speed": "very hard, few words"}
ZONES_MD_HEADERS = ("Zone", "Plain words", "HR (bpm)", "Pace (/km)", "Power (W)", "Swim (/100m)")
PACE_ONLY_HEADERS = ("Zone", "Plain words", "HR (bpm)", "Pace (/km)", "RPE", "Power (W)", "Swim (/100m)")
# RPE (1-10) per zone for pace-only tables, mirrored from zones-and-tests.md (Pace-only athletes); a coach
# convention anchored to the talk test and the RPE the planning references give (easy 3-4, sub-threshold 6-7).
ZONE_RPE = {"Z1 Recovery": "2-3", "Z2 Easy": "3-4", "Z3 Steady / marathon": "5-6", "Z4a Sub-threshold": "6-7",
            "Z4b Threshold (LT2)": "7-8", "Z5 VO2 / speed": "9-10"}
# Threshold-speed fractions splitting Z4a / Z4b / Z3 for pace-only tables (zones-and-tests.md, Running paces:
# sub-threshold 95-97% mid, 98-100% high; the split sits between them).
Z4B_FRAC, Z4A_FRAC = 0.975, 0.95
FEEL_TOLERANCE_S = 10  # s/km: logged easy runs may beat the band's fast end by this much before the feel check fails

RIEGEL_CAVEAT = ("Caveat: Riegel assumes the athlete is equally trained for both distances; it is "
                 "optimistic upward (especially to the marathon for recreational runners, Vickers & "
                 "Vertosick 2016) and on hilly or hot courses. One method among several (racing.md, section 1).")


class UsageError(Exception):
    pass


# ---------- parsing and formatting ----------

def parse_dist(text):
    """Distance text -> km."""
    t = text.strip().lower().replace(" ", "")
    if t in NAMED_KM:
        return NAMED_KM[t]
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(km|k|mi|m)?", t)
    if not m:
        raise UsageError(f"distance {text!r}: use 5k, 10k, hm, m, a km value, 800m or 13.1mi")
    v, unit = float(m.group(1)), m.group(2)
    km = v * MILE_KM if unit == "mi" else v / 1000 if unit == "m" else v
    if km <= 0:
        raise UsageError(f"distance {text!r} must be positive")
    return km


def parse_time(text):
    """'h:mm:ss' or 'mm:ss' -> seconds."""
    m = re.fullmatch(r"\s*(?:(\d+):)?(\d{1,3}):(\d{2}(?:\.\d+)?)\s*", text or "")
    if not m or float(m.group(3)) >= 60 or (m.group(1) and int(m.group(2)) >= 60):
        raise UsageError(f"time {text!r}: use h:mm:ss or mm:ss")
    secs = int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    if secs <= 0:
        raise UsageError(f"time {text!r} must be positive")
    return secs


def parse_pace(text):
    """'4:35', '4:35/km' or '7:22/mi' -> seconds per km."""
    t = text.strip().lower()
    per_mile = t.endswith("/mi")
    t = re.sub(r"/(km|mi)$", "", t)
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", t)
    if not m or int(m.group(2)) >= 60:
        raise UsageError(f"pace {text!r}: use m:ss per km, or m:ss/mi")
    s = int(m.group(1)) * 60 + int(m.group(2))
    if s <= 0:
        raise UsageError(f"pace {text!r} must be positive")
    return s / MILE_KM if per_mile else s


def parse_pace_range(text):
    """'5:30-6:00' -> (fast, slow) in s/km, whichever order it was written in."""
    unit = "/mi" if text.strip().lower().endswith("/mi") else ""
    parts = re.sub(r"/(km|mi)$", "", text.strip().lower()).split("-")
    if len(parts) != 2:
        raise UsageError(f"pace range {text!r}: use LO-HI, e.g. 5:30-6:00")
    a, b = parse_pace(parts[0] + unit), parse_pace(parts[1] + unit)
    return min(a, b), max(a, b)


def fmt_time(secs):
    s = int(round(secs))
    h, rem = divmod(s, 3600)
    return f"{h}:{rem // 60:02d}:{rem % 60:02d}" if h else f"{rem // 60}:{rem % 60:02d}"


def fmt_pace(sec_per_km, per_mile=False):
    s = int(round(sec_per_km * (MILE_KM if per_mile else 1)))
    return f"{s // 60}:{s % 60:02d}"


def both(sec_per_km):
    return f"{fmt_pace(sec_per_km)}/km ({fmt_pace(sec_per_km, True)}/mi)"


# ---------- Daniels-Gilbert ----------

def vo2_at(v):
    """Oxygen cost (ml/kg/min) of running at v metres per minute."""
    return -4.60 + 0.182258 * v + 0.000104 * v * v


def frac_vo2max(t_min):
    """Fraction of VO2max sustainable for t minutes."""
    return 0.8 + 0.1894393 * math.exp(-0.012778 * t_min) + 0.2989558 * math.exp(-0.1932605 * t_min)


def vdot(km, secs):
    t = secs / 60
    return vo2_at(km * 1000 / t) / frac_vo2max(t)


def speed_for_vo2(vo2):
    """Inverse of vo2_at: metres per minute."""
    a, b, c = 0.000104, 0.182258, -4.60 - vo2
    return (-b + math.sqrt(b * b - 4 * a * c)) / (2 * a)


def race_time(vd, km):
    """Time (s) for km at this VDOT: bisection on the Daniels-Gilbert equations."""
    lo, hi = 1.0, 60 * 24 * 60.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if vdot(km, mid) > vd:
            lo = mid  # too fast: more time
        else:
            hi = mid
    return (lo + hi) / 2


def pace_at_frac(vd, frac):
    return 60000 / speed_for_vo2(vd * frac)  # s/km


def training_paces(vd):
    i = pace_at_frac(vd, I_FRAC)
    return {"E": (pace_at_frac(vd, E_FAST), pace_at_frac(vd, E_SLOW)),
            "M": race_time(vd, 42.195) / 42.195,
            "T": pace_at_frac(vd, T_FRAC),
            "I": i,
            "R": i - R_FASTER_PER_400 * 2.5}


def riegel(secs, km, to_km, exponent=1.06):
    return secs * (to_km / km) ** exponent


def riegel_threshold(km, secs, exponent=1.06):
    """Pace (s/km) sustainable for 60 minutes by Riegel."""
    d60 = km * (3600 / secs) ** (1 / exponent)
    return 3600 / d60


# ---------- subcommands ----------

def cmd_vdot(a):
    km, secs = parse_dist(a.race[0]), parse_time(a.race[1])
    vd = vdot(km, secs)
    tp = training_paces(vd)
    data = {"race": {"km": round(km, 4), "time": fmt_time(secs)}, "vdot": round(vd, 1),
            "equivalents": {n: fmt_time(race_time(vd, d)) for n, d in EQUIVALENTS},
            "paces_per_km": {"E": [fmt_pace(tp["E"][0]), fmt_pace(tp["E"][1])],
                             **{k: fmt_pace(tp[k]) for k in "MTIR"}},
            "paces_per_mile": {"E": [fmt_pace(tp["E"][0], True), fmt_pace(tp["E"][1], True)],
                               **{k: fmt_pace(tp[k], True) for k in "MTIR"}},
            "per_400_s": {"T": round(tp["T"] * 0.4), "I": round(tp["I"] * 0.4), "R": round(tp["R"] * 0.4)}}
    if a.json:
        return data
    out = [f"VDOT {data['vdot']} from {fmt_time(secs)} over {km:g} km (Daniels-Gilbert equations).", "",
           "| Race | Equivalent |", "|---|---|"]
    out += [f"| {n} | {t} |" for n, t in data["equivalents"].items()]
    out += ["", "| Pace | per km | per mile | per 400 m |", "|---|---|---|---|",
            f"| E (easy / long) | {fmt_pace(tp['E'][0])}-{fmt_pace(tp['E'][1])} | "
            f"{fmt_pace(tp['E'][0], True)}-{fmt_pace(tp['E'][1], True)} | |",
            f"| M (marathon) | {fmt_pace(tp['M'])} | {fmt_pace(tp['M'], True)} | |"]
    out += [f"| {k} ({w}) | {fmt_pace(tp[k])} | {fmt_pace(tp[k], True)} | {data['per_400_s'][k]} s |"
            for k, w in (("T", "threshold"), ("I", "interval"), ("R", "repetition"))]
    out += ["", "Plan from outdoor races; a treadmill result overstates outdoor fitness. E is a ceiling on "
            "pace, not a target: easy runs go by feel (zones-and-tests.md).",
            "Run `paces.py sanity` before these paces ship."]
    return "\n".join(out)


def cmd_riegel(a):
    km, secs, to_km = parse_dist(a.race[0]), parse_time(a.race[1]), parse_dist(a.to)
    t2 = riegel(secs, km, to_km, a.exponent)
    data = {"from": {"km": round(km, 4), "time": fmt_time(secs)}, "to": {"km": round(to_km, 4)},
            "exponent": a.exponent, "time": fmt_time(t2), "pace_per_km": fmt_pace(t2 / to_km),
            "pace_per_mile": fmt_pace(t2 / to_km, True), "caveat": RIEGEL_CAVEAT}
    if a.json:
        return data
    return (f"Riegel (exponent {a.exponent:g}): {fmt_time(secs)} over {km:g} km -> {fmt_time(t2)} over "
            f"{to_km:g} km, {both(t2 / to_km)}.\n{RIEGEL_CAVEAT}")


def cmd_threshold(a):
    km, secs = parse_dist(a.race[0]), parse_time(a.race[1])
    r = riegel_threshold(km, secs, a.exponent)
    t = training_paces(vdot(km, secs))["T"]
    est = {"riegel": r, "vdot_t": t}
    if abs(km - 5) < 0.01:
        est["5k_x_0.935"] = (secs / km) / 0.935
    gap = abs(r - t)
    data = {"estimates_per_km": {k: fmt_pace(v) for k, v in est.items()},
            "gap_s_per_km": round(gap, 1), "agree": gap <= 5}
    if a.json:
        return data
    out = [f"Threshold (pace sustainable ~60 min) from {fmt_time(secs)} over {km:g} km:",
           f"- Riegel (exponent {a.exponent:g}): {both(r)}",
           f"- VDOT T pace: {both(t)}"]
    if "5k_x_0.935" in est:
        out.append(f"- 5k speed x 0.935: {both(est['5k_x_0.935'])}")
    out.append(f"Gap Riegel vs VDOT: {gap:.0f} s/km. " + (
        "They agree (within ~5 s/km)." if gap <= 5 else
        "Beyond ~5 s/km: explain it (race length far from 60 min, course, heat) or cross-check with a "
        "device threshold or a test before publishing (zones-and-tests.md, Pace sanity check)."))
    return "\n".join(out)


def cmd_goal(a):
    km, secs = parse_dist(a.dist), parse_time(a.time)
    mp = secs / km
    rows = []
    for pct in range(80, 116, 5):
        x = pct / 100
        rows.append({"pct": pct, "pace_convention": mp * (2 - x), "speed_convention": mp / x})
    if a.json:
        return {"goal_pace_per_km": fmt_pace(mp), "rows": [
            {"pct": r["pct"], "pace_convention_per_km": fmt_pace(r["pace_convention"]),
             "speed_convention_per_km": fmt_pace(r["speed_convention"]),
             "pace_convention_per_mile": fmt_pace(r["pace_convention"], True),
             "speed_convention_per_mile": fmt_pace(r["speed_convention"], True)} for r in rows]}
    out = [f"Goal {fmt_time(secs)} over {km:g} km = {both(mp)}.", "",
           "| % of goal | % of pace (MP x (2 - X)) | % of speed (MP / X) |", "|---|---|---|"]
    out += [f"| {r['pct']}% | {both(r['pace_convention'])} | {both(r['speed_convention'])} |" for r in rows]
    out += ["", "Pick one convention for the whole block and say which (methods/canova.md); "
            "recompute whenever the Target moves."]
    return "\n".join(out)


def pace_only_zones(km, secs):
    """Zone rows by pace for an athlete with no HR: [(zone, lo_s, hi_s)], lo = faster, None = open end."""
    tp = training_paces(vdot(km, secs))
    t = round(tp["T"])
    e_fast, e_slow = round(tp["E"][0]), round(tp["E"][1])
    b4b, b4a = round(tp["T"] / Z4B_FRAC), round(tp["T"] / Z4A_FRAC)
    return [("Z1 Recovery", e_slow + 1, None), ("Z2 Easy", e_fast, e_slow), ("Z3 Steady / marathon", b4a + 1, e_fast - 1),
            ("Z4a Sub-threshold", b4b + 1, b4a), ("Z4b Threshold (LT2)", t, b4b), ("Z5 VO2 / speed", None, t - 1)]


def cmd_zones_pace_only(a):
    if not a.race:
        raise UsageError("--pace-only needs --race DIST TIME (a recent outdoor race or time trial)")
    km, secs = parse_dist(a.race[0]), parse_time(a.race[1])
    rows = pace_only_zones(km, secs)
    if any(lo is not None and hi is not None and lo > hi for _z, lo, hi in rows):
        raise UsageError("this race gives overlapping pace zones; check the distance and time")

    def cell(lo, hi):
        if lo is None:
            return f"<= {fmt_pace(hi)}"
        if hi is None:
            return f">= {fmt_pace(lo)}"
        return f"{fmt_pace(lo)}-{fmt_pace(hi)}"
    data = {"race": {"km": round(km, 4), "time": fmt_time(secs)}, "vdot": round(vdot(km, secs), 1), "hr": None,
            "zones": [{"zone": z, "pace_per_km": cell(lo, hi), "rpe": ZONE_RPE[z], "words": ZONE_WORDS[z]} for z, lo, hi in rows]}
    if a.json:
        return data
    out = [f"Pace-only zones from {fmt_time(secs)} over {km:g} km (VDOT {data['vdot']}); no HR, so HR is n/a.",
           "The table has the zones.md shape with an RPE column: paste it as the zone table. Easy and recovery runs still "
           "go by RPE and the talk test; the pace is a ceiling (zones-and-tests.md, Pace-only athletes).", "",
           "| " + " | ".join(PACE_ONLY_HEADERS) + " |", "|" + "---|" * len(PACE_ONLY_HEADERS)]
    out += [f"| {z['zone']} | {z['words']} | n/a | {z['pace_per_km']} | {z['rpe']} | | |" for z in data["zones"]]
    out += ["", "Derivation: Z2 = Daniels E; Z4b = 97.5-100% of threshold speed (VDOT T); Z4a = 95-97.5%; Z3 between Z4a "
            "and E; Z1 slower than E; Z5 faster than T. Run `paces.py threshold` and `paces.py sanity` before it ships."]
    return "\n".join(out)


def cmd_zones(a):
    if a.pace_only:
        return cmd_zones_pace_only(a)
    if a.max_hr is None or a.rest_hr is None:
        raise UsageError("zones needs --max-hr and --rest-hr (or --pace-only --race DIST TIME when there is no HR)")
    hmax, rest = a.max_hr, a.rest_hr
    if not (25 <= rest < hmax <= 240):
        raise UsageError("need 25 <= --rest-hr < --max-hr <= 240")
    hrr = hmax - rest
    bounds = [[name, frac, True] for name, frac in HRR_TEMPLATE]
    if a.lt1:
        if not (rest < a.lt1 < hmax):
            raise UsageError("--lt1 must sit between --rest-hr and --max-hr")
        bounds[1][1], bounds[1][2] = (a.lt1 - rest) / hrr, False
    zones, lo = [], rest
    for name, frac, template in bounds:
        hi = round(rest + frac * hrr)
        zones.append({"zone": name, "lo_bpm": lo, "hi_bpm": hi, "hi_pct_hrr": round(frac * 100), "template": template})
        lo = hi + 1
    data = {"max_hr": hmax, "rest_hr": rest, "hrr": hrr, "zones": zones}
    note = []
    if a.lthr:
        pct = (a.lthr - rest) / hrr * 100
        lo4b, hi4b = HRR_TEMPLATE[3][1] * 100, HRR_TEMPLATE[4][1] * 100
        inside = lo4b < pct <= hi4b + 0.5
        data["lthr"] = {"bpm": a.lthr, "pct_hrr": round(pct, 1), "inside_template_z4b": inside}
        note.append(f"LTHR {a.lthr} bpm = {pct:.0f}% HRR: " + (
            "inside the template Z4b band." if inside else
            "outside the template Z4b band; re-derive the Z4a/Z4b/Z5 boundaries around it "
            "(zones-and-tests.md) and say so."))
    if a.json:
        return data
    out = [f"HRR zones: HRmax {hmax}, RHR {rest}, reserve {hrr} bpm (boundary = RHR + %HRR x HRR).",
           "The table has the zones.md shape: paste it as the zone table (pace, power and swim columns come from paces.py vdot "
           "or a test).", "", "| " + " | ".join(ZONES_MD_HEADERS) + " |", "|" + "---|" * len(ZONES_MD_HEADERS)]
    derivation = []
    for z in zones:
        bpm = f"<= {z['hi_bpm']}" if z["lo_bpm"] == rest else (
            f">= {z['lo_bpm']}" if z["zone"].startswith("Z5") else f"{z['lo_bpm']}-{z['hi_bpm']}")
        src = "template" if z["template"] else "athlete LT1"
        out.append(f"| {z['zone']} | {ZONE_WORDS.get(z['zone'], '')} | {bpm} | | | |")
        derivation.append(f"{z['zone'].split()[0]} " + (f"top {z['hi_pct_hrr']}% HRR" if not z["zone"].startswith("Z5") else "above")
                          + f" ({src})")
    out += ["", "Derivation: " + "; ".join(derivation) + "."]
    out += note
    out += ["", "Template boundaries come from one athlete's anchors (zones-and-tests.md): replace them with "
            "this athlete's LT1 and LT2 as soon as the data exists, and say which are still template."]
    return "\n".join(out)


def cmd_sanity(a):
    thr = parse_pace(a.threshold)
    e_fast, e_slow = parse_pace_range(a.easy)
    checks, fallback = [], None

    def check(name, ok, why):
        checks.append({"check": name, "pass": ok, "why": why})

    check("monotonic", e_fast > thr,
          f"easy fast end {fmt_pace(e_fast)} is {'slower' if e_fast > thr else 'not slower'} than threshold {fmt_pace(thr)}")
    if a.race:
        km, secs = parse_dist(a.race[0]), parse_time(a.race[1])
        t = training_paces(vdot(km, secs))["T"]
        r = riegel_threshold(km, secs)
        gap = min(abs(thr - t), abs(thr - r))
        check("threshold agrees", gap <= 5,
              f"threshold {fmt_pace(thr)} vs VDOT T {fmt_pace(t)} / Riegel {fmt_pace(r)} from the race: "
              f"closest is {gap:.0f} s/km away (limit ~5)")
    if a.logged_easy:
        l_fast, l_slow = parse_pace_range(a.logged_easy)
        faster = l_fast < e_fast - FEEL_TOLERANCE_S
        check("feel check", not faster,
              f"logged easy runs {fmt_pace(l_fast)}-{fmt_pace(l_slow)} vs computed easy band {fmt_pace(e_fast)}-{fmt_pace(e_slow)}"
              + (f": they run more than {FEEL_TOLERANCE_S} s/km faster than the band" if faster else
                 f": within the {FEEL_TOLERANCE_S} s/km tolerance" if l_fast < e_fast else ""))
        if faster:
            fallback = ("Easy runs are faster than the computed band: either the pace source is stale or "
                        "understated (old race, treadmill, hot day) or the easy runs are not easy. Until a fresh "
                        "race or test re-anchors the paces, prescribe easy runs by RPE 3-4 and the talk test with an "
                        "HR cap at the Z2 ceiling (paces.py zones), not by pace; read the pace afterwards. If HR "
                        "sits under the cap at those paces, the band is the problem: retest.")
        elif l_slow > e_slow:
            checks[-1]["why"] += ": slower than the band (fine on trails, heat or recovery days; not a failure)"
    ok = all(c["pass"] for c in checks)
    data = {"pass": ok, "checks": checks, "fallback": fallback}
    if a.json:
        return data, ok
    out = [f"{'PASS' if c['pass'] else 'FAIL'} {c['check']}: {c['why']}" for c in checks]
    out.append("Pace sanity: PASS" if ok else "Pace sanity: FAIL; fix the table before anyone sees it")
    if fallback:
        out.append("Fallback: " + fallback)
    out.append("Also check by hand: source quality and conditions (zones-and-tests.md, Pace sanity check).")
    return "\n".join(out), ok


def build_parser():
    ap = argparse.ArgumentParser(
        prog="paces.py", description="Running pace and HR-zone arithmetic (VDOT, Riegel, threshold, goal %, HRR zones, pace sanity check).",
        epilog="DIST: 1500, mile, 3k, 5k, 10k, 15k, hm, m, km value, 800m, 13.1mi. TIME: h:mm:ss or mm:ss. "
               "PACE: m:ss per km or m:ss/mi. Exit codes: 0 ok, 1 sanity failed, 2 usage.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def race_arg(p, required=True, help_text="race distance and time, e.g. --race 10k 46:00"):
        p.add_argument("--race", nargs=2, metavar=("DIST", "TIME"), required=required, help=help_text)

    def json_arg(p):
        p.add_argument("--json", action="store_true", help="print JSON instead of markdown")

    p = sub.add_parser("vdot", help="VDOT, race equivalents and Daniels training paces from a race")
    race_arg(p); json_arg(p)
    p = sub.add_parser("riegel", help="Riegel prediction from one race to another distance")
    race_arg(p)
    p.add_argument("--to", required=True, metavar="DIST", help="distance to predict")
    p.add_argument("--exponent", type=float, default=1.06, help="Riegel exponent (default 1.06)")
    json_arg(p)
    p = sub.add_parser("threshold", help="threshold pace (~60-min race pace) by Riegel and by VDOT T, and their gap")
    race_arg(p)
    p.add_argument("--exponent", type=float, default=1.06, help="Riegel exponent (default 1.06)")
    json_arg(p)
    p = sub.add_parser("goal", help="%% of goal pace table, 80-115%%, in pace and speed conventions")
    p.add_argument("--time", required=True, metavar="TIME", help="goal finish time")
    p.add_argument("--dist", required=True, metavar="DIST", help="goal race distance")
    json_arg(p)
    p = sub.add_parser("zones", help="heart-rate-reserve zone table")
    p.add_argument("--max-hr", type=int, help="HRmax, bpm (from races or max tests); required unless --pace-only")
    p.add_argument("--rest-hr", type=int, help="resting HR, bpm (7-day mean); required unless --pace-only")
    p.add_argument("--pace-only", action="store_true",
                   help="no HR: zones by pace and RPE from --race, HR column n/a")
    race_arg(p, required=False, help_text="with --pace-only: a recent outdoor race or time trial, e.g. --race 10k 52:00")
    p.add_argument("--lt1", type=int, help="LT1 HR, bpm: replaces the template Z2 ceiling")
    p.add_argument("--lthr", type=int, help="LTHR (LT2), bpm: checked against the template Z4b band")
    json_arg(p)
    p = sub.add_parser("sanity", help="pace sanity check: pass/fail and a fallback when easy runs beat the band")
    p.add_argument("--threshold", required=True, metavar="PACE", help="threshold pace")
    p.add_argument("--easy", required=True, metavar="LO-HI", help="computed easy band, e.g. 5:30-6:05")
    p.add_argument("--logged-easy", metavar="LO-HI",
                   help="pace range of the athlete's logged easy runs (feel check: fails only when their fast end beats "
                        f"the band's fast end by more than {FEEL_TOLERANCE_S} s/km)")
    race_arg(p, required=False, help_text="optional race (DIST TIME) to check the threshold against VDOT T and Riegel")
    json_arg(p)
    return ap


def main(argv=None):
    ap = build_parser()
    a = ap.parse_args(argv)
    try:
        if a.cmd == "sanity":
            out, ok = cmd_sanity(a)
        else:
            out, ok = {"vdot": cmd_vdot, "riegel": cmd_riegel, "threshold": cmd_threshold,
                       "goal": cmd_goal, "zones": cmd_zones}[a.cmd](a), True
    except UsageError as e:
        ap.error(str(e))
    print(json.dumps(out, indent=2) if a.json else out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
