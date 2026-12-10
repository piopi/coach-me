#!/usr/bin/env python3
"""Export a confirmed week as watch and calendar import files, for athletes with no push connector.

    python3 -I scripts/export_workouts.py WEEK.json --out DIR
    python3 -I scripts/export_workouts.py WEEK.json --out DIR --formats fit,ics --only key
    python3 -I scripts/export_workouts.py WEEK.json --out DIR --formats zwo --ftp 240 --threshold-pace 5:00

Formats (default fit,ics):
  fit  one FIT workout file per session (Garmin Connect, COROS, Wahoo, Suunto, intervals.icu import)
  zwo  Zwift workouts for bike and run sessions. Power steps need %ftp targets or --ftp; run pace
       steps need --threshold-pace (min:sec per km). Steps with HR/RPE/open targets become free
       ride segments with the target as on-screen text; nothing is invented.
  ics  one calendar file for the week (each session as an event with purpose, targets, steps)

--only key exports key sessions only; --sessions id1,id2 picks sessions by id. Rest days,
sessions already on the watch (watch.status sent/updated) and sessions already exported for the
same day (watch.status exported, watch.date unchanged) are skipped unless --include-sent; an exported
session that moved day goes out again.
Each exported session is marked in the week file: watch = {status: exported, platform: file, date,
sent_at, file: its file names}, so the week page says "Calendar/file exported" (never "On your
watch") and the next export sends only what is new or moved. --no-write-back leaves the file alone.
Remember the hard rule: export only after the athlete confirmed the week.

Exit codes: 0 files written, 1 the week file has problems or nothing to export, 2 bad usage.
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape, quoteattr

sys.dont_write_bytecode = True  # keep the skill folder free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
from coachlib import fit  # noqa: E402
from coachlib import week_model as wm  # noqa: E402

FIT_SPORT = {
    "run": ("running", "generic"), "trail_run": ("running", "trail"), "bike": ("cycling", "generic"),
    "indoor_bike": ("cycling", "indoor_cycling"), "swim": ("swimming", "lap_swimming"),
    "open_water": ("swimming", "open_water"), "strength": ("training", "strength_training"),
    "mobility": ("training", "flexibility_training"), "walk": ("walking", "generic"),
    "hike": ("hiking", "generic"), "other": ("generic", "generic"),
}
STEP_INTENSITY = {"warmup": "warmup", "cooldown": "cooldown", "active": "active", "interval": "interval",
                  "recovery": "recovery", "rest": "rest"}
PACE_M = {"s/km": 1000, "s/mi": 1609.344, "s/100m": 100, "s/100yd": 91.44}


class ExportError(Exception):
    pass


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40]


# ---------- FIT ----------

def fit_target(t):
    """Map a week.json target to (target_type, target_value, low, high, note)."""
    if not t or t["type"] == "open":
        return fit.TARGET["open"], 0, None, None, ""
    if t["type"] == "pace":
        per = PACE_M[t["unit"]]
        fast, slow = t["low"], t["high"]
        # speed in mm/s; low speed comes from the slower pace
        return (fit.TARGET["speed"], 0, round(per / slow * 1000), round(per / fast * 1000),
                wm.fmt_target(t))
    if t["type"] == "hr":
        off = 100 if t["unit"] == "bpm" else 0
        return fit.TARGET["heart_rate"], 0, round(t["low"]) + off, round(t["high"]) + off, wm.fmt_target(t)
    if t["type"] == "power":
        off = 1000 if t["unit"] == "w" else 0
        return fit.TARGET["power"], 0, round(t["low"]) + off, round(t["high"]) + off, wm.fmt_target(t)
    # RPE has no FIT target: open, with the effort in the notes
    return fit.TARGET["open"], 0, None, None, wm.fmt_target(t)


def fit_steps(steps, out):
    for st in steps:
        if st["type"] == "repeat":
            first = len(out)
            fit_steps(st["steps"], out)
            out.append({"name": f"Repeat {st['count']}x", "duration_type": fit.DURATION["repeat_until_steps_cmplt"],
                        "duration_value": first, "target_value": st["count"]})
            continue
        d = st["duration"]
        if d["type"] == "time":
            dtype, dval = fit.DURATION["time"], round(d["value"] * 1000)
        elif d["type"] == "distance":
            dtype, dval = fit.DURATION["distance"], round(d["value"] * 100)
        else:
            dtype, dval = fit.DURATION["open"], None
        ttype, tval, lo, hi, tnote = fit_target(st.get("target"))
        notes = " ".join(x for x in (tnote, st.get("notes", "")) if x)
        out.append({"name": st.get("label") or st["type"].capitalize(), "notes": notes,
                    "duration_type": dtype, "duration_value": dval, "target_type": ttype,
                    "target_value": tval, "low": lo, "high": hi,
                    "intensity": fit.INTENSITY[STEP_INTENSITY[st["type"]]]})
    return out


def session_fit_steps(s):
    if s.get("steps"):
        return fit_steps(s["steps"], [])
    if s.get("exercises"):
        return [{"name": e["name"], "notes": ", ".join(x for x in (e["dose"], e.get("rounds") and f"{e['rounds']} rounds") if x),
                 "duration_type": fit.DURATION["open"], "target_type": fit.TARGET["open"], "target_value": 0,
                 "intensity": fit.INTENSITY["active"]} for e in s["exercises"]]
    mins = s.get("duration_min")
    return [{"name": s["title"], "notes": s.get("intensity_label", ""),
             "duration_type": fit.DURATION["time"] if mins else fit.DURATION["open"],
             "duration_value": round(mins * 60000) if mins else None,
             "target_type": fit.TARGET["open"], "target_value": 0, "intensity": fit.INTENSITY["active"]}]


def to_fit(s, date, created_unix):
    sport, sub = FIT_SPORT[s["sport"]]
    return fit.encode_workout(s["title"], sport, sub, session_fit_steps(s), created_unix)


# ---------- ZWO ----------

def zwo_power(t, sport, ftp, threshold_pace):
    """Return FTP fraction for a target, or None when it can't be expressed honestly."""
    if not t or t["type"] == "open":
        return None
    mid = (t["low"] + t["high"]) / 2
    if t["type"] == "power" and sport == "bike":
        if t["unit"] == "%ftp":
            return mid / 100
        return mid / ftp if ftp else None
    if t["type"] == "pace" and sport == "run" and threshold_pace:
        per_km = mid * 1000 / PACE_M[t["unit"]]
        return threshold_pace / per_km  # faster than threshold -> above 1.0
    return None


def to_zwo(s, ftp, threshold_pace):
    family = wm.SPORT_FAMILY[s["sport"]]
    if family not in ("bike", "run"):
        raise ExportError(f"{s['id']}: Zwift only takes bike and run sessions")
    if not s.get("steps"):
        raise ExportError(f"{s['id']}: has no steps; add steps to export it to Zwift")
    rows = []
    for st in wm.flatten_steps(s["steps"]):
        sec = wm.step_seconds(st)
        if sec is None:
            if st["duration"]["type"] == "open":
                sec = 300
            else:
                raise ExportError(f"{s['id']}: step '{st.get('label', st['type'])}' is a distance with no pace target, "
                                  "so its length in time is unknown; give it a time duration or a pace target")
        sec = int(round(sec))
        p = zwo_power(st.get("target"), family, ftp, threshold_pace)
        label = xml_escape(" ".join(x for x in (st.get("label", ""), wm.fmt_target(st.get("target"))) if x))
        text = f'<textevent timeoffset="0" message={quoteattr(label)}/>' if label else ""
        if p is None:
            rows.append(f'<FreeRide Duration="{sec}" FlatRoad="1">{text}</FreeRide>')
        elif st["type"] in ("warmup", "cooldown"):
            tag = "Warmup" if st["type"] == "warmup" else "Cooldown"
            t = st["target"]
            ends = [zwo_power({**t, "low": v, "high": v}, family, ftp, threshold_pace) for v in (t["low"], t["high"])]
            lo, hi = min(ends), max(ends)  # Zwift ramps from PowerLow to PowerHigh
            if tag == "Cooldown":
                lo, hi = hi, lo
            rows.append(f'<{tag} Duration="{sec}" PowerLow="{lo:.3f}" PowerHigh="{hi:.3f}">{text}</{tag}>')
        else:
            rows.append(f'<SteadyState Duration="{sec}" Power="{p:.3f}">{text}</SteadyState>')
    sport_type = "run" if family == "run" else "bike"
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<workout_file>\n  <author>coach-me</author>\n'
            f'  <name>{xml_escape(s["title"])}</name>\n  <description>{xml_escape(s["purpose"])}</description>\n'
            f'  <sportType>{sport_type}</sportType>\n  <tags/>\n  <workout>\n    ' + "\n    ".join(rows) +
            "\n  </workout>\n</workout_file>\n")


# ---------- ICS ----------

def ics_escape(text):
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def ics_fold(line):
    raw = line.encode("utf-8")
    if len(raw) <= 75:
        return line
    parts, cur = [], b""
    for ch in line:
        b = ch.encode("utf-8")
        if len(cur) + len(b) > (75 if not parts else 74):
            parts.append(cur)
            cur = b""
        cur += b
    parts.append(cur)
    return "\r\n ".join(p.decode("utf-8") for p in parts)


def session_description(s, units):
    lines = [s["purpose"]]
    if s.get("intensity_label"):
        lines.append(f"How it should feel: {s['intensity_label']}")
    for k, v in (s.get("targets") or {}).items():
        lines.append(f"{wm.TARGET_NAMES[k]}: {v}")
    lines += wm.describe_steps(s.get("steps", []), units)
    for i, e in enumerate(s.get("exercises", []), 1):
        lines.append(f"{i}. {e['name']}: {e['dose']}")
    if s.get("alternative"):
        lines.append(f"Swap: {s['alternative']}")
    for f in s.get("fallbacks", []):
        lines.append(f"Tier {wm.tier_letter(f['tier'])}, if {wm.lower_first(f['when'])}: {f['do']}")
    return "\n".join(lines)


def to_ics(week, picked, tz=None):
    stamp = week["start_date"].replace("-", "") + "T000000Z"
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//coach-me//week plan//EN", "CALSCALE:GREGORIAN",
           f"X-WR-CALNAME:{ics_escape('Training ' + week['week'])}"]
    for date, s in picked:
        mins = wm.session_minutes(s) or 30
        out += ["BEGIN:VEVENT", f"UID:{week['week']}-{s['id']}@coach-me", f"DTSTAMP:{stamp}"]
        if s.get("time_of_day"):
            h, m = map(int, s["time_of_day"].split(":"))
            start = dt.datetime.combine(date, dt.time(h, m))
            end = start + dt.timedelta(minutes=mins)
            tzp = f";TZID={tz}" if tz else ""
            out += [f"DTSTART{tzp}:{start:%Y%m%dT%H%M%S}", f"DTEND{tzp}:{end:%Y%m%dT%H%M%S}"]
        else:
            out += [f"DTSTART;VALUE=DATE:{date:%Y%m%d}", f"DTEND;VALUE=DATE:{date + dt.timedelta(days=1):%Y%m%d}"]
        key = "Key: " if s.get("key") else ""
        out += [f"SUMMARY:{ics_escape(key + s['title'] + ' (' + wm.fmt_minutes(mins) + ')')}",
                f"DESCRIPTION:{ics_escape(session_description(s, week['units']))}",
                f"CATEGORIES:{ics_escape(wm.SPORT_LABEL[s['sport']])}", "TRANSP:TRANSPARENT", "END:VEVENT"]
    out.append("END:VCALENDAR")
    return "\r\n".join(ics_fold(line) for line in out) + "\r\n"


# ---------- main ----------

def parse_pace(text):
    m = re.fullmatch(r"(\d{1,2}):([0-5]\d)", text or "")
    if not m:
        raise argparse.ArgumentTypeError(f"pace must look like 5:00 (min:sec per km), got {text!r}")
    return int(m.group(1)) * 60 + int(m.group(2))


def pick_sessions(week, only, ids, include_sent):
    wanted = set(ids.split(",")) if ids else None
    known = {s["id"] for _n, _d, s in wm.all_sessions(week)}
    if wanted and wanted - known:
        raise ExportError(f"unknown session id(s): {', '.join(sorted(wanted - known))} (known: {', '.join(sorted(known))})")
    picked = []
    for _n, date, s in wm.all_sessions(week):
        if s["sport"] == "rest":
            continue
        if wanted and s["id"] not in wanted:
            continue
        if only == "key" and not s.get("key"):
            continue
        w = s.get("watch") or {}
        if not include_sent and (w.get("status") in ("sent", "updated")
                                 or (w.get("status") == "exported" and w.get("date") == date.isoformat())):
            continue
        picked.append((date, s))
    return picked


def export(week, out_dir, formats, only="all", ids=None, include_sent=False, ftp=None, threshold_pace=None, tz=None):
    """Write files; returns (written paths, skipped messages)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    picked = pick_sessions(week, only, ids, include_sent)
    if not picked:
        raise ExportError("nothing to export (all sessions are rest, already sent, or filtered out)")
    written, skipped = [], []
    files = {s["id"]: [] for _d, s in picked}
    created = dt.datetime.combine(dt.date.fromisoformat(week["start_date"]), dt.time()).replace(tzinfo=dt.timezone.utc).timestamp()
    for date, s in picked:
        base = f"{week['week'].lower()}-{slug(s['id'])}"
        if "fit" in formats:
            p = out_dir / f"{base}.fit"
            p.write_bytes(to_fit(s, date, created))
            written.append(p)
            files[s["id"]].append(p.name)
        if "zwo" in formats and wm.SPORT_FAMILY[s["sport"]] in ("bike", "run"):
            try:
                p = out_dir / f"{base}.zwo"
                p.write_text(to_zwo(s, ftp, threshold_pace))
                written.append(p)
                files[s["id"]].append(p.name)
            except ExportError as e:
                skipped.append(f"zwo skipped: {e}")
    if "ics" in formats:
        p = out_dir / f"{week['week']}.ics"
        p.write_text(to_ics(week, picked, tz), newline="")
        written.append(p)
        for names in files.values():
            names.append(p.name)
    exported = [(date, s["id"], files[s["id"]]) for date, s in picked if files[s["id"]]]
    return written, skipped, exported


def mark_exported(week_path, exported, now=None):
    """Write watch = exported (date, file names, time) into the week file for each exported session.
    Edits the raw JSON so nothing else in the file changes. Returns the number of sessions marked."""
    path = Path(week_path)
    raw = json.loads(path.read_text())
    stamp = (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds")
    by_id = {sid: (date, names) for date, sid, names in exported}
    n = 0
    for day in raw.get("days", []):
        for s in day.get("sessions", []):
            if s.get("id") in by_id:
                date, names = by_id[s["id"]]
                s["watch"] = {"status": "exported", "platform": "file", "date": date.isoformat(),
                              "sent_at": stamp, "file": ", ".join(names)}
                n += 1
    path.write_text(json.dumps(raw, indent=2, ensure_ascii=False) + "\n")
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="Exit codes: 0 written, 1 week problems or nothing to export, 2 usage.")
    ap.add_argument("week")
    ap.add_argument("--out", required=True, help="output directory")
    ap.add_argument("--formats", default="fit,ics", help="comma list of fit, zwo, ics (default fit,ics)")
    ap.add_argument("--only", choices=["all", "key"], default="all")
    ap.add_argument("--sessions", help="comma list of session ids")
    ap.add_argument("--include-sent", action="store_true",
                    help="also export sessions already on the watch or already exported for their day")
    ap.add_argument("--no-write-back", action="store_true",
                    help="don't mark the exported sessions (watch.status exported) in the week file")
    ap.add_argument("--ftp", type=float, help="FTP in watts, for ZWO power steps given in watts")
    ap.add_argument("--threshold-pace", type=parse_pace, help="threshold pace min:sec per km, for ZWO run steps")
    ap.add_argument("--tz", help="IANA timezone for timed calendar events (default: floating local time)")
    a = ap.parse_args(argv)
    formats = {f.strip() for f in a.formats.split(",") if f.strip()}
    if not formats or formats - {"fit", "zwo", "ics"}:
        print(f"--formats takes fit, zwo, ics; got {a.formats!r}", file=sys.stderr)
        return 2
    try:
        week, warnings = wm.load(a.week)
    except wm.WeekError as e:
        print(str(e), file=sys.stderr)
        return 1
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    if week.get("status") == "draft":
        print("warning: this week is still a draft; export after the athlete confirms it", file=sys.stderr)
    try:
        written, skipped, exported = export(week, a.out, formats, a.only, a.sessions, a.include_sent, a.ftp,
                                            a.threshold_pace, a.tz)
    except ExportError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    for p in written:
        print(p)
    for msg in skipped:
        print(msg, file=sys.stderr)
    if not a.no_write_back:
        try:
            n = mark_exported(a.week, exported)
        except (OSError, ValueError) as e:
            print(f"warning: could not mark the exported sessions in {a.week}: {e}", file=sys.stderr)
        else:
            print(f"marked {n} session(s) exported in {a.week}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
