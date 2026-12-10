#!/usr/bin/env python3
"""Render a week.json into one self-contained, mobile-first HTML week page (or markdown).

    python3 -I scripts/week_page.py WEEK.json                 # writes week-<id>.html next to it and opens it
    python3 -I scripts/week_page.py WEEK.json --out page.html --no-open
    python3 -I scripts/week_page.py WEEK.json --markdown      # the chat template (rituals.md, Week page), for any chat
    python3 -I scripts/week_page.py WEEK.json --artifact      # small self-contained HTML on stdout, for a chat artifact
    python3 -I scripts/week_page.py WEEK.json --check         # validate only
    python3 -I scripts/week_page.py WEEK.json --check --allow-incomplete   # mid-week edit, another day unfinished
    python3 -I scripts/week_page.py WEEK.json --today 2027-01-20 --no-open

The input must follow schemas/week.schema.json; every problem is printed as
"<file>: <json path>: <what to fix>". The page has no network dependencies: CSS and icons are
inline, and exercise photos are embedded as data URIs, so it works offline. When the week's photos
total more than 500 KB they are linked by relative path instead (a warning says so), so the page
stays light; --link-images always links. --artifact is the page for a chat artifact (claude.ai with
code execution): printed to stdout, no photos inside, each exercise a text card with its cue and a
link to its public free-exercise-db photo when it has a `ref`; no other outside resource.
It carries <meta name="week" content="YYYY-Www"> so session_brief.py can tell when it is stale.
"Today" (--today, else the date in the athlete's timezone of the workspace holding the week file, else the
system date) is marked when it falls in the week; session_brief.py and
season_page.py take the same --today, so pass one date to all three. The page opens in a browser only
on an interactive terminal (or with --open); agents pass --no-open.
The week's if_then plans and notes render under the days on every surface (HTML, --artifact, --markdown).

Checks: errors fail (exit 1); warnings print and pass. --allow-incomplete turns missing content
(a key session's fallbacks, a strength session's exercises) into warnings, so a confirmed week can be
edited mid-week while another day is unfinished. Race sessions (intensity "race") need no fallbacks:
the race page (season_page.py race) holds the race-day plan. A session on the watch (watch.status
sent or updated) whose day differs from watch.date warns "moved after push: update or delete on the
watch"; watch.external_id is the connector's id, the session id is ours. A draft week ends with a
confirm question: "send all / key sessions only / change something" when the athlete's connector can push
to the watch (coach.json connector.watch_push, or --watch-push yes), else "looks good / change something".
Step lengths are exact: whole minutes as "N min", under 2 minutes in seconds ("90 s"), else "m:ss min".

Exit codes: 0 written, 1 the week file has problems, 2 bad usage or unwritable output.
"""
import argparse
import base64
import datetime as dt
import html
import json
import mimetypes
import os
import sys
import webbrowser
from pathlib import Path

sys.dont_write_bytecode = True  # keep the skill folder free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
from coachlib import week_model as wm  # noqa: E402
from coachlib import workspace as wsl  # noqa: E402

E = html.escape

ICONS = {  # 24x24 stroke icons, currentColor
    "run": '<circle cx="14" cy="4.5" r="2"/><path d="M7 21l3.5-6 3 2.5V22M9 11l3-3.5 3.5 2 2 3.5h3M12 7.5L8.5 9 6 12"/>',
    "bike": '<circle cx="6" cy="16" r="4"/><circle cx="18" cy="16" r="4"/><path d="M6 16l4-8h5l3 8M10 8l2 8h-6M13 5h3"/>',
    "swim": '<path d="M2 17c2 1.5 4 1.5 6 0s4-1.5 6 0 4 1.5 6 0M2 21c2 1.5 4 1.5 6 0s4-1.5 6 0 4 1.5 6 0"/><circle cx="17" cy="7" r="2"/><path d="M4 13l5-5 4 3 3-2"/>',
    "strength": '<path d="M3 9v6M6 6v12M18 6v12M21 9v6M6 12h12"/>',
    "mobility": '<circle cx="12" cy="4.5" r="2"/><path d="M4 11c3 1 5 1 8 1s5 0 8-1M12 12v4l-4 5M12 16l4 5"/>',
    "walk": '<path d="M3 20l6-10 4 6 3-4 5 8z"/>',
    "rest": '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
    "other": '<circle cx="12" cy="12" r="7"/><path d="M12 8v4l3 2"/>',
}
ICON_FOR = {"run": "run", "trail_run": "run", "bike": "bike", "indoor_bike": "bike", "swim": "swim",
            "open_water": "swim", "strength": "strength", "mobility": "mobility", "walk": "walk",
            "hike": "walk", "rest": "rest", "other": "other"}
FAMILY_LABEL = {"run": "Run", "bike": "Bike", "swim": "Swim", "strength": "Strength",
                "mobility": "Mobility", "other": "Other"}
FAMILY_COLOUR = {"run": "var(--i-easy)", "bike": "var(--i-steady)", "swim": "var(--i-recovery)",
                 "strength": "var(--i-strength)", "mobility": "var(--i-mobility)", "other": "var(--i-rest)"}
EMBED_LIMIT = 500_000  # bytes of photos above which the page links them instead of embedding
PHOTO_URL = "https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/exercises/{ref}/{n}.jpg"  # exercise_images.py DB_IMG
RACE_NOTE = "pacing, fuelling, go / no-go and bail rules are on your race page."
WATCH_LABEL = {"not_sent": "Not on your watch yet", "sent": "On your watch", "updated": "Updated on your watch",
               "exported": "Calendar/file exported"}


def icon(sport, cls="ic"):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS[ICON_FOR[sport]]}</svg>')


def date_range(week):
    days = list(wm.days_with_dates(week))
    a, b = days[0][1], days[-1][1]
    if a.month == b.month:
        return f"{a.day}-{b.day} {b:%b %Y}"
    if a.year == b.year:
        return f"{a.day} {a:%b} - {b.day} {b:%b %Y}"
    return f"{a.day} {a:%b %Y} - {b.day} {b:%b %Y}"


# ---------- pieces ----------

def skyline(week, today=None):
    """The week as an effort skyline: one column per day, bar height = minutes, colour = intensity."""
    longest = max([wm.session_minutes(s) for _n, _d, s in wm.all_sessions(week)] + [30])
    cols = []
    for name, date, day in wm.days_with_dates(week):
        sessions = [s for s in day["sessions"] if s["sport"] != "rest"]
        bars, mins = [], 0
        for s in sessions:
            m = wm.session_minutes(s)
            mins += m
            h = max(8, round(m / longest * 100)) if m else 8
            key = ' key' if s.get("key") else ''
            done = ' done' if s.get("done") else ''
            bars.append(f'<span class="bar{key}{done}" style="height:{h}%;background:var(--i-{s["intensity"]})" '
                        f'title="{E(s["title"])}"></span>')
        if not bars:
            bars.append('<span class="bar flat"></span>')
        icons = "".join(icon(s["sport"], "ic sm") for s in sessions[:2]) or icon("rest", "ic sm faint")
        label = wm.fmt_minutes(mins) if mins else "Rest"
        now = " today" if date == today else ""
        cols.append(f'<a class="col{now}" href="#d-{name.lower()}"><span class="icons">{icons}</span>'
                    f'<span class="bars">{"".join(bars)}</span><b>{name}</b><span class="dd">{date.day}</span>'
                    f'<span class="mins">{label}</span></a>')
    return f'<nav class="skyline" aria-label="The week, one column per day">{"".join(cols)}</nav>'


def legend(week):
    used = []
    for _n, _d, s in wm.all_sessions(week):
        if s["intensity"] not in used and s["intensity"] != "rest":
            used.append(s["intensity"])
    used.sort(key=lambda k: wm.INTENSITY[k][3])
    items = "".join(f'<span><i style="background:var(--i-{k})"></i>{wm.INTENSITY[k][0]}</span>' for k in used)
    return f'<p class="legend">{items}<span><i class="keymark"></i>Key session</span></p>'


def totals_bar(week):
    t = wm.totals(week)
    total = sum(v["minutes"] for v in t.values()) or 1
    segs, labels = [], []
    for fam, v in t.items():
        if not v["minutes"]:
            continue
        pct = v["minutes"] / total * 100
        segs.append(f'<span style="width:{pct:.2f}%;background:{FAMILY_COLOUR[fam]}"></span>')
        dist = ""
        if v["metres"]:
            dist = f', {wm.fmt_distance(v["metres"], week["units"])}'
        labels.append(f'<li><i style="background:{FAMILY_COLOUR[fam]}"></i><b>{FAMILY_LABEL[fam]}</b> '
                      f'{wm.fmt_minutes(v["minutes"])}{dist}</li>')
    return (f'<section class="totals" aria-label="Weekly totals"><h2>{wm.fmt_minutes(total)} of training this week</h2>'
            f'<div class="tbar">{"".join(segs)}</div><ul>{"".join(labels)}</ul></section>')


def steps_svg(steps):
    flat = wm.flatten_steps(steps)
    if not flat:
        return ""
    weights = []
    for st in flat:
        sec = wm.step_seconds(st)
        weights.append(sec if sec else (120 if st["duration"]["type"] == "open" else 300))
    total = sum(weights)
    width, x, out = 600.0, 0.0, []
    for st, w in zip(flat, weights):
        k = wm.step_intensity(st)
        bw = w / total * width
        h = 10 + wm.INTENSITY[k][3] * 6
        out.append(f'<rect x="{x:.1f}" y="{56 - h}" width="{max(bw - 1.5, 1):.1f}" height="{h}" rx="2" '
                   f'style="fill:var(--i-{k})"><title>{E(st.get("label") or st["type"])}</title></rect>')
        x += bw
    return f'<svg class="steps" viewBox="0 0 600 56" preserveAspectRatio="none" role="img" aria-label="Session shape">{"".join(out)}</svg>'


def image_src(ref, base_dir, link_images, warnings, out_dir=None):
    if ref.startswith("data:"):
        return ref
    p = (base_dir / ref)
    if not p.is_file():
        warnings.append(f"image not found, skipped: {p}")
        return None
    if link_images:
        return Path(os.path.relpath(p.resolve(), Path(out_dir or base_dir).resolve())).as_posix()
    mime = mimetypes.guess_type(p.name)[0] or "image/jpeg"
    return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"


def photo_bytes(week, base_dir):
    """Total size of the existing exercise photo files the week names."""
    total = 0
    for _n, _d, s in wm.all_sessions(week):
        for e in s.get("exercises", []):
            for ref in e.get("images", []):
                p = Path(base_dir) / ref
                if not ref.startswith("data:") and p.is_file():
                    total += p.stat().st_size
    return total


def text_cards(ex):
    """Artifact mode: one text card per exercise, its cue and a link to its public photo when it has a ref."""
    cards = []
    for e in ex:
        cue = f'<p>{E(e["cue"])}</p>' if e.get("cue") else ""
        link = ""
        if e.get("ref"):
            links = " / ".join(f'<a href="{E(PHOTO_URL.format(ref=e["ref"], n=n))}" target="_blank" rel="noopener">{w}</a>'
                               for n, w in ((0, "start"), (1, "end")))
            link = f'<p class="plink">Photos: {links}</p>'
        cards.append(f'<div class="tcard"><b>{E(e["name"])}</b>{cue}{link}</div>')
    return f'<div class="tcards">{"".join(cards)}</div>'


def exercises_block(ex, base_dir, link_images, warnings, artifact=False, out_dir=None):
    rows = []
    for i, e in enumerate(ex, 1):
        cue = f'<small>{E(e["cue"])}</small>' if e.get("cue") else ""
        rows.append(f'<tr><td class="n">{i}</td><td>{E(e["name"])}{cue}</td><td>{E(e["dose"])}</td>'
                    f'<td class="n">{E(e.get("rounds", ""))}</td><td class="n">{E(e.get("time", ""))}</td></tr>')
    rows = "".join(rows)
    table = (f'<table class="ex"><thead><tr><th>#</th><th>In this order</th><th>Reps or hold</th><th>Rounds</th>'
             f'<th>Time</th></tr></thead><tbody>{rows}</tbody></table>')
    if artifact:
        return table + text_cards(ex)
    cards = []
    for e in ex:
        srcs = [s for s in (image_src(r, base_dir, link_images, warnings, out_dir) for r in e.get("images", [])) if s]
        if srcs:
            imgs = "".join(f'<img src="{E(s)}" alt="{E(e["name"])}, position {i}" loading="lazy">' for i, s in enumerate(srcs, 1))
            data = f' data-exercise="{E(e["ref"])}"' if e.get("ref") else ""
            cards.append(f'<figure class="photo"{data}><div class="ph">{imgs}</div>'
                         f'<figcaption>{E(e["name"])}</figcaption></figure>')
    return table + (f'<div class="photos">{"".join(cards)}</div>' if cards else "")


def session_block(s, units, base_dir, link_images, warnings, artifact=False, out_dir=None):
    label, *_ = wm.INTENSITY[s["intensity"]]
    meta = []
    m = wm.session_minutes(s)
    if m:
        meta.append(wm.fmt_minutes(m))
    if s.get("distance"):
        meta.append(f'{s["distance"]["value"]:g} {s["distance"]["unit"]}')
    if s.get("time_of_day"):
        meta.append(s["time_of_day"])
    parts = [f'<div class="sess-h">{icon(s["sport"])}<div><h3>{E(s["title"])}'
             f'{"<span class=keytag>Key session</span>" if s.get("key") else ""}</h3>'
             f'<p class="meta">{E(", ".join(meta))}</p></div>'
             f'<span class="chip" style="--c:var(--i-{s["intensity"]})">{E(label)}</span></div>',
             f'<p class="purpose">{E(s["purpose"])}</p>']
    if s.get("intensity_label"):
        parts.append(f'<p class="feel">How it should feel: {E(s["intensity_label"])}</p>')
    tg = s.get("targets") or {}
    if tg:
        parts.append('<dl class="targets">' + "".join(
            f'<div><dt>{wm.TARGET_NAMES[k]}</dt><dd>{E(v)}</dd></div>' for k, v in tg.items()) + '</dl>')
    if s.get("steps"):
        lines = "".join(f"<li>{E(line)}</li>" for line in wm.describe_steps(s["steps"], units))
        parts.append(f'<div class="shape">{steps_svg(s["steps"])}<ol class="steplist">{lines}</ol></div>')
    if s.get("exercises"):
        parts.append(exercises_block(s["exercises"], base_dir, link_images, warnings, artifact, out_dir))
    if s.get("alternative"):
        parts.append(f'<p class="alt"><b>Swap if needed:</b> {E(s["alternative"])}</p>')
    if s["intensity"] == "race" and not s.get("fallbacks"):
        parts.append(f'<p class="alt"><b>Race day:</b> {E(RACE_NOTE)}</p>')
    if s.get("fallbacks"):
        tiers = "".join(f'<li><b class="tier">{wm.tier_letter(f["tier"])}</b>, if {E(wm.lower_first(f["when"]))}: {E(f["do"])}</li>'
                        for f in s["fallbacks"])
        parts.append(f'<div class="fallback"><p>If the day is off, step down in this order</p><ul class="tiers">{tiers}</ul></div>')
    w = s.get("watch")
    if w and s["sport"] not in ("rest",):
        parts.append(f'<p class="watch {w["status"]}">{E(WATCH_LABEL[w["status"]])}</p>')
    done = " done" if s.get("done") else ""
    return f'<article class="sess{done}">{"".join(parts)}</article>'


def rest_note(note):
    """A rest day's note that already says rest ("Rest after the long run") is the day's title on its own."""
    return bool(note) and note.strip().lower().startswith("rest")


def day_block(name, date, day, units, base_dir, link_images, warnings, today=None, artifact=False, out_dir=None):
    sessions = day["sessions"]
    real = [s for s in sessions if s["sport"] != "rest"]
    note_text = day.get("note")
    if not real and rest_note(note_text):
        title, note_text = note_text, None
    else:
        title = ", ".join(s["title"] for s in real) or "Rest day"
    mins = sum(wm.session_minutes(s) for s in real)
    dots = "".join(f'<i style="background:var(--i-{s["intensity"]})"></i>' for s in real) or '<i class="restdot"></i>'
    is_open = " open" if any(s.get("key") for s in real) else ""
    note = f'<p class="note">{E(note_text)}</p>' if note_text else ""
    body = "".join(session_block(s, units, base_dir, link_images, warnings, artifact, out_dir) for s in sessions)
    if not real and not body:
        body = '<p class="purpose">Nothing planned. Rest is when the work of the last days turns into fitness.</p>'
    now = " today" if date == today else ""
    is_open = " open" if now else is_open
    return (f'<details id="d-{name.lower()}" class="day{now}"{is_open}><summary><span class="dn"><b>{name}</b> {date.day} {date:%b}</span>'
            f'<span class="dots">{dots}</span><span class="dt">{E(title)}</span>'
            f'<span class="dm">{wm.fmt_minutes(mins) if mins else ""}</span></summary>{note}{body}</details>')


CSS = """
:root{--paper:#eef1ec;--card:#f9fbf8;--ink:#1c2b25;--muted:#5b6b63;--line:#d4ddd6;--accent:#2f6b57;
--i-rest:#c9d1cc;--i-recovery:#a9c6d2;--i-easy:#6aa98d;--i-steady:#b7b34a;--i-tempo:#d9a33a;--i-threshold:#df7a35;
--i-vo2:#c4405a;--i-race:#8e2f6d;--i-strength:#5f5c8e;--i-mobility:#8fa5b8;
--display:ui-rounded,"SF Pro Rounded","Nunito","Avenir Next","Segoe UI Variable Display",system-ui,sans-serif;
--body:"Avenir Next","Segoe UI",system-ui,-apple-system,sans-serif;color-scheme:light dark}
@media (prefers-color-scheme:dark){:root{--paper:#111916;--card:#17211d;--ink:#e3eae5;--muted:#95a59d;--line:#283631;--accent:#7cc3a6;
--i-rest:#3a4540;--i-recovery:#4f7685;--i-easy:#5fa386;--i-steady:#b0ac4c;--i-tempo:#dcaa48;--i-threshold:#e5864a;
--i-vo2:#d65c74;--i-race:#c0569b;--i-strength:#8c88c4;--i-mobility:#7d93a6}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 var(--body);font-variant-numeric:tabular-nums}
main{max-width:46rem;margin:0 auto;padding:1.25rem 1rem 3rem}
a{color:inherit}:focus-visible{outline:3px solid var(--accent);outline-offset:2px;border-radius:6px}
header .when{margin:0;color:var(--muted);font-size:.95rem}
h1{font:650 clamp(1.55rem,5.4vw,2.35rem)/1.15 var(--display);letter-spacing:-.012em;margin:.35rem 0 .5rem;max-width:30ch;text-wrap:balance}
header .ctx{margin:0;color:var(--muted);max-width:60ch}
.skyline{display:grid;grid-template-columns:repeat(7,1fr);gap:.35rem;margin:1.5rem 0 .4rem;padding:.9rem .5rem .6rem;
background:var(--card);border:1px solid var(--line);border-radius:18px}
.col{display:flex;flex-direction:column;align-items:center;text-decoration:none;gap:.15rem;min-width:0;padding:.2rem 0;border-radius:10px}
.col:hover{background:color-mix(in srgb,var(--line) 45%,transparent)}
.icons{height:1.1rem;display:flex;gap:1px;color:var(--muted)}
.bars{height:7.5rem;width:100%;display:flex;flex-direction:column-reverse;align-items:center;gap:3px;margin:.3rem 0 .35rem;
border-bottom:2px solid var(--line)}
.bar{display:block;width:min(2.4rem,72%);border-radius:7px 7px 3px 3px;min-height:6px}
.bar.key{box-shadow:inset 0 0 0 2px var(--ink)}.bar.done{opacity:.45}
.bar.flat{height:4px;min-height:4px;background:var(--line);border-radius:2px}
.col b{font:650 .92rem var(--display)}.col .dd{font-size:.75rem;color:var(--muted);line-height:1}.col .mins{font-size:.72rem;color:var(--muted);white-space:nowrap}
.legend{display:flex;flex-wrap:wrap;gap:.35rem .9rem;font-size:.8rem;color:var(--muted);margin:.2rem .3rem 1.4rem}
.legend i,.totals i{display:inline-block;width:.7rem;height:.7rem;border-radius:3px;margin-right:.3rem;vertical-align:-.05rem}
.legend .keymark{background:transparent;box-shadow:inset 0 0 0 2px var(--ink)}
.totals h2,.days>h2{font:650 1.1rem var(--display);margin:0 0 .6rem}
.tbar{display:flex;height:.9rem;border-radius:99px;overflow:hidden;gap:2px;background:var(--line)}
.tbar span{display:block}
.totals ul{list-style:none;padding:0;margin:.6rem 0 0;display:flex;flex-wrap:wrap;gap:.3rem 1.2rem;font-size:.9rem}
.days{margin-top:2rem}
.day{background:var(--card);border:1px solid var(--line);border-radius:16px;margin:.55rem 0;overflow:hidden}
.day summary{display:grid;grid-template-columns:5.4rem auto 1fr auto;align-items:center;gap:.6rem;padding:.8rem 1rem;cursor:pointer;list-style:none}
.day summary::-webkit-details-marker{display:none}
.day summary::after{content:"";grid-column:4;display:none}
.dn{font-size:.85rem;color:var(--muted);white-space:nowrap}.dn b{color:var(--ink);font:650 1rem var(--display);margin-right:.15rem}
.dots{display:flex;gap:3px}.dots i{width:.65rem;height:.65rem;border-radius:50%;display:block}.dots .restdot{background:var(--line)}
.dt{font-weight:600;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.day[open] .dt{white-space:normal}
.dm{font-size:.85rem;color:var(--muted);white-space:nowrap}
.day>.note{margin:0 1rem .4rem;font-size:.88rem;color:var(--muted)}
.sess{border-top:1px solid var(--line);padding:.9rem 1rem 1rem}.sess.done{opacity:.6}
.day.today{box-shadow:inset 4px 0 0 var(--accent)}.col.today b{color:var(--accent);text-decoration:underline}
.sess-h{display:flex;gap:.65rem;align-items:flex-start}.sess-h>div{flex:1;min-width:0}
.ic{width:1.6rem;height:1.6rem;flex:none;color:var(--accent)}.ic.sm{width:1rem;height:1rem;color:var(--muted)}.ic.faint{opacity:.5}
.sess h3{font:650 1.08rem/1.25 var(--display);margin:0}
.keytag{font:600 .7rem var(--body);margin-left:.45rem;padding:.08rem .45rem;border-radius:99px;border:1.5px solid var(--ink);vertical-align:.15rem}
.meta{margin:.1rem 0 0;font-size:.85rem;color:var(--muted)}
.chip{flex:none;font-size:.78rem;font-weight:600;padding:.2rem .6rem;border-radius:99px;background:color-mix(in srgb,var(--c) 26%,transparent);
border:1.5px solid var(--c)}
.purpose{margin:.7rem 0 .2rem;max-width:62ch}.feel{margin:.2rem 0;color:var(--muted);font-size:.92rem}
.targets{display:grid;grid-template-columns:repeat(auto-fit,minmax(9.5rem,1fr));gap:.5rem;margin:.8rem 0}
.targets div{background:var(--paper);border-radius:10px;padding:.45rem .65rem}
.targets dt{font-size:.75rem;color:var(--muted)}.targets dd{margin:0;font-weight:600;font-size:.92rem}
.shape{margin:.8rem 0}.steps{width:100%;height:3.5rem;display:block}
.steplist{margin:.5rem 0 0;padding-left:1.3rem;font-size:.9rem}.steplist li{margin:.1rem 0}
.alt{font-size:.92rem;margin:.6rem 0}
.fallback{background:color-mix(in srgb,var(--i-tempo) 14%,var(--card));border-radius:12px;padding:.6rem .8rem;margin:.6rem 0;font-size:.9rem}
.fallback p{margin:0 0 .25rem;font-weight:600}.fallback ul{margin:0;padding-left:0;list-style:none}
.tier{display:inline-block;min-width:1.3rem;text-align:center;border-radius:6px;background:var(--card);margin-right:.1rem}
.ifthen{margin-top:1.6rem;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:.9rem 1rem}
.ifthen h2{font:650 1.05rem var(--display);margin:0 0 .4rem}.ifthen ul{margin:0;padding-left:1.2rem}.ifthen p{margin:.5rem 0 0}
.watch{font-size:.8rem;color:var(--muted);margin:.6rem 0 0}.watch.sent,.watch.updated,.watch.exported{color:var(--accent);font-weight:600}
table.ex{width:100%;border-collapse:collapse;font-size:.88rem;margin:.8rem 0}
.ex th{text-align:left;font-weight:600;color:var(--muted);font-size:.78rem;padding:.3rem .4rem;border-bottom:1.5px solid var(--line)}
.ex td{padding:.45rem .4rem;border-bottom:1px solid var(--line);vertical-align:top}.ex td.n{white-space:nowrap}
.ex small{display:block;color:var(--muted);font-size:.8rem}
.photos{display:grid;grid-template-columns:repeat(auto-fill,minmax(9rem,1fr));gap:.6rem}
.photo{margin:0;border:1px solid var(--line);border-radius:12px;overflow:hidden}.ph{display:flex}
.ph img{width:50%;flex:1;aspect-ratio:1;object-fit:cover;background:var(--paper)}
.photo figcaption{font-size:.8rem;padding:.35rem .5rem}
.tcards{display:grid;grid-template-columns:repeat(auto-fill,minmax(11rem,1fr));gap:.5rem}
.tcard{border:1px solid var(--line);border-radius:12px;padding:.5rem .65rem;font-size:.85rem}
.tcard p{margin:.2rem 0 0;color:var(--muted)}.tcard .plink a{color:var(--accent)}
.confirm{margin-top:2.2rem;padding:1.2rem;border-radius:18px;background:var(--ink);color:var(--paper)}
.confirm h2{font:650 1.2rem var(--display);margin:0 0 .25rem}.confirm p{margin:0 0 .9rem;opacity:.8;font-size:.92rem}
.choices{display:flex;flex-wrap:wrap;gap:.5rem}
.choices button{font:600 .92rem var(--body);padding:.6rem 1rem;border-radius:99px;border:1.5px solid currentColor;
background:transparent;color:inherit;cursor:pointer}
.choices button:first-child{background:var(--paper);color:var(--ink);border-color:var(--paper)}
.confirm output{display:block;margin-top:.7rem;font-size:.85rem;min-height:1.2em;opacity:.85}
@media (max-width:30rem){.day summary{grid-template-columns:5rem auto 1fr;}.dm{display:none}
.col .mins{font-size:.64rem}.bars{height:6rem}}
@media (prefers-reduced-motion:no-preference){.day[open]>.sess{animation:in .18s ease-out}@keyframes in{from{transform:translateY(-4px)}}}
@media print{.confirm{display:none}.day{break-inside:avoid}details>*{display:block}}
"""

JS = """document.querySelectorAll('.choices button').forEach(b=>b.addEventListener('click',()=>{
const t=b.dataset.say,o=document.querySelector('.confirm output');
const done=()=>{o.textContent='Copied "'+t+'". Paste it to your coach.'};
if(navigator.clipboard){navigator.clipboard.writeText(t).then(done,()=>{o.textContent='Tell your coach: "'+t+'"'})}
else{o.textContent='Tell your coach: "'+t+'"'}}));"""


CONFIRM_PUSH = ('<p>Nothing goes to your watch until you say so. Tell your coach one of these.</p>'
                '<div class="choices"><button type="button" data-say="Send all">Send all</button>'
                '<button type="button" data-say="Send key sessions only">Key sessions only</button>'
                '<button type="button" data-say="Change something">Change something</button>'
                '<button type="button" data-say="Not now">Not now</button></div>')
CONFIRM_NO_PUSH = ('<p>Tell your coach one of these. "Looks good" and your coach makes the calendar and watch files.</p>'
                   '<div class="choices"><button type="button" data-say="Looks good">Looks good</button>'
                   '<button type="button" data-say="Change something">Change something</button></div>')

# The chat template (references/rituals.md, Week page, holds it verbatim; tests keep them in step).
MD_LEGEND = "🟩 easy · 🟨 steady · 🟧 threshold · 🟥 hard · 🟪 strength · ⬜ rest"
MD_TABLE_HEAD = "| Day | Session | Time | Effort |"
MD_FIELDS = ("**Purpose:**", "**Targets:**", "**Steps:**", "**Shape:**", "**Swap:**", "**If the day is off:**")
MD_PUSH = "**Happy with it?** Reply: **send all**, **key sessions only**, **change something** or **not now**."
MD_NO_PUSH = "**Happy with it?** Reply: **looks good** (I'll make calendar/watch files) or **change something**."
MD_NO_CODE = "**Happy with it?** Reply: **looks good** (I'll write a calendar file) or **change something**."
MD_IF_THEN = "**If-then plans:**"
MD_NOTES = "**Notes:**"
EMOJI = {"rest": "⬜", "recovery": "🟩", "easy": "🟩", "steady": "🟨", "tempo": "🟧", "threshold": "🟧",
         "vo2": "🟥", "race": "🟥", "strength": "🟪", "mobility": "🟪"}
BAR_WIDTH = 24
BAR_CHAR = {0: "▁", 1: "▁", 2: "▁", 3: "▃", 4: "▅", 5: "▆", 6: "█", 7: "█"}  # by intensity rank


def watch_push_for(path):
    """coach.json connector.watch_push of the workspace holding path; False when there is none (chat mode)."""
    try:
        root = wsl.find(start=Path(path).resolve().parent)
        return bool(json.loads((root / wsl.CONFIG).read_text()).get("connector", {}).get("watch_push"))
    except (wsl.WorkspaceError, OSError, ValueError):
        return False


def plans_block(week):
    """The week's if-then plans and notes (week.json if_then, notes) as one section; empty when neither is set."""
    items = "".join(f"<li>{E(x)}</li>" for x in week.get("if_then", []))
    plans = f'<h2>If-then plans</h2><ul>{items}</ul>' if items else ""
    notes = f'<p><b>Notes:</b> {E(week["notes"])}</p>' if week.get("notes") else ""
    if not (plans or notes):
        return ""
    return f'<section class="ifthen" aria-label="If-then plans">{plans}{notes}</section>'


def render_html(week, base_dir=Path("."), link_images=False, today=None, push=True, artifact=False, out_dir=None):
    """Return (html, warnings). today: the date to mark (None: no mark). push: the athlete's connector can
    send workouts to the watch (coach.json connector.watch_push); the confirm footer asks accordingly.
    artifact: no photos inside, exercises as text cards linking their public photos. Photos over EMBED_LIMIT
    in total are linked relative to out_dir (default base_dir) instead of embedded."""
    warnings = []
    units = week["units"]
    if not artifact and not link_images and photo_bytes(week, base_dir) > EMBED_LIMIT:
        link_images = True
        warnings.append(f"exercise photos total {photo_bytes(week, base_dir) // 1000} KB (over {EMBED_LIMIT // 1000} KB): "
                        "linked instead of embedded; keep the page next to its images folder")
    title = week.get("title") or f"Week of {date_range(week)}"
    ifthen = plans_block(week)
    days = "".join(day_block(n, d, day, units, base_dir, link_images, warnings, today, artifact, out_dir)
                   for n, d, day in wm.days_with_dates(week))
    ctx = f'<p class="ctx">{E(week["context"])}</p>' if week.get("context") else ""
    status = {"draft": "Draft plan", "confirmed": "Confirmed plan", "done": "Finished week"}.get(week.get("status", "draft"))
    if week.get("status") in ("confirmed", "done"):
        confirm = ""
    else:
        confirm = ('<section class="confirm" aria-label="Confirm the week"><h2>Happy with it?</h2>'
                   + (CONFIRM_PUSH if push else CONFIRM_NO_PUSH) + '<output aria-live="polite"></output></section>')
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="week" content="{E(week['week'])}"><meta name="generator" content="coach-me week_page.py{' --artifact' if artifact else ''}">
<title>{E(title)}</title><style>{CSS}</style></head>
<body><main>
<header><p class="when">{E(title)}, {E(status)}</p><h1>{E(week['objective'])}</h1>{ctx}</header>
{skyline(week, today)}{legend(week)}
{totals_bar(week)}
<section class="days" aria-label="Each day"><h2>Each day and what it does</h2>{days}</section>
{ifthen}{confirm}
</main>{f"<script>{JS}</script>" if confirm else ""}</body></html>
"""
    return page, warnings


def text_bar(steps):
    """One-line shape of a session: one character per slice of time, taller = harder."""
    flat = wm.flatten_steps(steps)
    if not flat:
        return ""
    weights = [wm.step_seconds(st) or (120 if st["duration"]["type"] == "open" else 300) for st in flat]
    total = sum(weights)
    return "".join(BAR_CHAR[wm.INTENSITY[wm.step_intensity(st)][3]] * max(1, round(w / total * BAR_WIDTH))
                   for st, w in zip(flat, weights))


def effort_cell(s):
    return f"{EMOJI[s['intensity']]} {wm.INTENSITY[s['intensity']][0]}"


def render_markdown(week, push=True):
    """The chat template of references/rituals.md (Week page): header, legend, 7-day table, then one
    block per key, strength or race session, then the if-then plans and notes, then the confirm line."""
    units = week["units"]
    lines = [f"## {week.get('title') or 'Week of ' + date_range(week)}: {week['objective']}"]
    if week.get("context"):
        lines.append(week["context"])
    lines += ["", MD_LEGEND, "", MD_TABLE_HEAD, "|---|---|---|---|"]
    for name, date, day in wm.days_with_dates(week):
        real = [s for s in day["sessions"] if s["sport"] != "rest"]
        note = day.get("note")
        if not real:
            title = note if rest_note(note) else ("Rest" + (f"; {note}" if note else ""))
            lines.append(f"| {name} {date.day} | {title} | | {EMOJI['rest']} Rest |")
            continue
        for i, s in enumerate(real):
            m = wm.session_minutes(s)
            title = f"**{s['title']}** (key)" if s.get("key") else s["title"]
            if note and i == 0:
                title += f"; {note}"
            lines.append(f"| {name} {date.day} | {title} | {wm.fmt_minutes(m) if m else ''} | {effort_cell(s)} |")
    t = wm.totals(week)
    lines += ["", "**Totals:** " + ", ".join(
        f"{FAMILY_LABEL[f]} {wm.fmt_minutes(v['minutes'])}" + (f" ({wm.fmt_distance(v['metres'], units)})" if v["metres"] else "")
        for f, v in t.items() if v["minutes"])]
    for name, date, s in wm.all_sessions(week):
        if not s.get("key") and not s.get("exercises") and s["intensity"] != "race":
            continue
        lines += ["", f"### {name} {date.day}: {s['title']}", f"- {MD_FIELDS[0]} {s['purpose']}"]
        tg = s.get("targets") or {}
        if tg:
            lines.append(f"- {MD_FIELDS[1]} " + " · ".join(f"{wm.TARGET_NAMES[k]}: {v}" for k, v in tg.items()))
        steps = wm.describe_steps(s.get("steps", []), units)
        if steps:
            lines.append(f"- {MD_FIELDS[2]}")
            lines += [f"   {i}. {line}" for i, line in enumerate(steps, 1)]
            lines.append(f"- {MD_FIELDS[3]} `{text_bar(s['steps'])}`")
        for i, e in enumerate(s.get("exercises", []), 1):
            if i == 1:
                lines.append(f"- {MD_FIELDS[2]}")
            rounds = e.get("rounds")
            rounds = rounds and (f"{rounds} round" if rounds == "1" else f"{rounds} rounds")
            extra = ", ".join(x for x in (rounds, e.get("time")) if x)
            cue = f". {e['cue']}" if e.get("cue") else ""
            photo = f" ([photo]({PHOTO_URL.format(ref=e['ref'], n=0)}))" if e.get("ref") else ""
            lines.append(f"   {i}. {e['name']}: {e['dose']}" + (f" ({extra})" if extra else "") + cue + photo)
        if s.get("alternative"):
            lines.append(f"- {MD_FIELDS[4]} {s['alternative']}")
        if s["intensity"] == "race" and not s.get("fallbacks"):
            lines.append(f"- Race day: {RACE_NOTE}")
        if s.get("fallbacks"):
            lines.append(f"- {MD_FIELDS[5]}")
            lines += [f"   - {wm.tier_letter(f['tier'])}, if {wm.lower_first(f['when'])}: {f['do']}" for f in s["fallbacks"]]
    if week.get("if_then"):
        lines += ["", MD_IF_THEN] + [f"- {x}" for x in week["if_then"]]
    if week.get("notes"):
        lines += ["", f"{MD_NOTES} {week['notes']}"]
    if week.get("status") not in ("confirmed", "done"):
        lines += ["", MD_PUSH if push else MD_NO_PUSH]
    return "\n".join(lines) + "\n"


def should_open(a):
    """Open the written page in a browser: --open always; --no-open never; else only on an interactive terminal."""
    if a.open:
        return True
    return not a.no_open and sys.stdout.isatty()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 epilog="Exit codes: 0 ok, 1 week file has problems, 2 usage/output error.")
    ap.add_argument("week", help="path to a week.json")
    ap.add_argument("--out", help="output path (default: week-<id>.html next to the input)")
    ap.add_argument("--markdown", action="store_true",
                    help="print the chat template (rituals.md, Week page) instead of HTML")
    ap.add_argument("--artifact", action="store_true",
                    help="print a small self-contained HTML page for a chat artifact: no photos inside, exercises as "
                         "text cards linking their public photos (with --out: write it there)")
    ap.add_argument("--check", action="store_true", help="validate only")
    ap.add_argument("--allow-incomplete", action="store_true",
                    help="missing fallbacks or exercises are warnings, not errors (mid-week edits)")
    ap.add_argument("--today", help="date to mark as today, YYYY-MM-DD (default: today in the athlete's timezone from "
                                    "the workspace's coach.json, else the system date; same as session_brief.py)")
    ap.add_argument("--no-open", action="store_true",
                    help="don't open the page in a browser; recommended for agents re-rendering or checking a page "
                         "(nothing opens anyway when stdout is not a terminal, unless --open)")
    ap.add_argument("--open", action="store_true", help="open the page even when stdout is not a terminal")
    ap.add_argument("--watch-push", choices=["yes", "no"],
                    help="confirm footer: offer sending to the watch (yes) or just looks good / change something (no); "
                         "default: coach.json connector.watch_push of the workspace holding the week file, else no")
    ap.add_argument("--link-images", action="store_true",
                    help="reference exercise photos by path instead of embedding them (automatic above 500 KB of photos)")
    a = ap.parse_args(argv)
    try:
        today = dt.date.fromisoformat(a.today) if a.today else wsl.today_for(a.week)
    except ValueError:
        print(f"error: --today {a.today!r} is not YYYY-MM-DD", file=sys.stderr)
        return 2
    try:
        week, warnings = wm.load(a.week, a.allow_incomplete)
    except wm.WeekError as e:
        print(str(e), file=sys.stderr)
        print(f"FIX: {len(e.problems)} problem(s) in the week file; see schemas/week.schema.json", file=sys.stderr)
        return 1
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    if a.check:
        print(f"OK: {a.week} is a valid week ({week['week']})")
        return 0
    push = a.watch_push == "yes" if a.watch_push else watch_push_for(a.week)
    if a.markdown:
        md = render_markdown(week, push)
        if a.out:
            Path(a.out).write_text(md)
            print(a.out)
        else:
            sys.stdout.write(md)
        return 0
    src = Path(a.week).resolve()
    out = Path(a.out) if a.out else src.parent / f"week-{week['week']}.html"
    page, warns = render_html(week, src.parent, a.link_images, today, push, a.artifact, out.parent)
    for w in warns:
        print(f"warning: {w}", file=sys.stderr)
    if a.artifact and not a.out:
        sys.stdout.write(page)
        return 0
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page)
    except OSError as e:
        print(f"cannot write {out}: {e}", file=sys.stderr)
        return 2
    print(out)
    if should_open(a) and not a.artifact:
        webbrowser.open(out.resolve().as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
