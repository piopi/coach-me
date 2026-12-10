#!/usr/bin/env python3
"""Render the season timeline or a race-day card as one self-contained, mobile-first HTML page (or markdown).

    python3 -I scripts/season_page.py season SEASON.json            # writes season-<year>.html next to it, opens it
    python3 -I scripts/season_page.py race RACE.json                # writes race-<id>.html next to it, opens it
    python3 -I scripts/season_page.py season SEASON.json --markdown # the chat season template (season.md section 7)
    python3 -I scripts/season_page.py season SEASON.json --write-md --no-open  # page + refresh season.md's table
    python3 -I scripts/season_page.py race RACE.json --check        # validate only
    python3 -I scripts/season_page.py season SEASON.json --artifact # self-contained HTML on stdout, for a chat artifact
    python3 -I scripts/season_page.py season SEASON.json --today 2027-01-20 --out page.html --no-open

season: months axis, blocks as coloured phase bands, races as flags sized by priority (A largest),
checkpoints as dots, a "you are here" marker, the countdown to the next race, and each block
expandable with its purpose and exit criteria. Input: schemas/season.schema.json; a block's
exit_criteria may be one string, split on ';' into the array the schema wants.
race: the three outcome tiers side by side, go/no-go checks, the course in sections with pacing per
tier and HR ceilings, bail rules, the fuelling timeline, a kit checklist and the morning's logistics.
Input: schemas/race.schema.json.

Every problem is printed as "<file>: <json path>: <what to fix>". Pages have no network
dependencies and share the week page's look, light and dark. --artifact prints the page to stdout
for a chat artifact (claude.ai with code execution): no links to local files (the race-day plan link
is left out), no outside resources. "Today" is the --today date, else the date in the athlete's
timezone of the workspace holding the file, else the system date (the same default as session_brief.py
and week_page.py). The page opens in a browser only on an interactive terminal (or with --open);
agents pass --no-open. --write-md (season) also refreshes season.md's block table from season.json.
--markdown prints the chat season template of references/season.md section 7.

Exit codes: 0 written, 1 the input file has problems, 2 bad usage or unwritable output.
"""
import argparse
import datetime as dt
import html
import sys
import webbrowser
from pathlib import Path

sys.dont_write_bytecode = True  # keep the skill folder free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
from coachlib import season_model as sm  # noqa: E402
from coachlib import workspace as wsl  # noqa: E402
import week_page  # noqa: E402  (shared palette, type and icons)

E = html.escape
TOKENS = week_page.CSS.split("*{box-sizing")[0]  # :root palette + dark mode, one home in week_page.py
RACE_ICON = {"run": "run", "trail_run": "trail_run", "triathlon": "swim", "duathlon": "bike", "bike": "bike",
             "swim": "swim", "open_water": "open_water", "other": "other"}
CHECK_MARK = {"met": "Met", "partial": "Partly met", "missed": "Missed", "pending": "Coming up"}


def d(text):
    return dt.date.fromisoformat(text)


def short(day, year=False):
    return f"{day.day} {day:%b}" + (f" {day.year}" if year else "")


def span_text(a, b):
    a, b = d(a), d(b)
    return f"{short(a, a.year != b.year)} - {short(b, True)}"


def weeks_in(a, b):
    return -(-((d(b) - d(a)).days + 1) // 7)


def race_distance(r):
    bits = []
    if r.get("distance_km"):
        bits.append(f"{r['distance_km']:g} km")
    if r.get("format"):
        bits.append(r["format"])
    return ", ".join(bits)


BASE_CSS = """
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 var(--body);font-variant-numeric:tabular-nums}
main{max-width:46rem;margin:0 auto;padding:1.25rem 1rem 3rem}
a{color:inherit}:focus-visible{outline:3px solid var(--accent);outline-offset:2px;border-radius:6px}
header .when{margin:0;color:var(--muted);font-size:.95rem}
h1{font:650 clamp(1.55rem,5.4vw,2.35rem)/1.15 var(--display);letter-spacing:-.012em;margin:.35rem 0 .5rem;max-width:30ch;text-wrap:balance}
header .ctx{margin:0;color:var(--muted);max-width:60ch}
h2{font:650 1.1rem var(--display);margin:2rem 0 .6rem}
.chip{flex:none;font-size:.78rem;font-weight:600;padding:.15rem .6rem;border-radius:99px;white-space:nowrap;
background:color-mix(in srgb,var(--c,var(--line)) 26%,transparent);border:1.5px solid var(--c,var(--line))}
.ic{width:1.4rem;height:1.4rem;flex:none;color:var(--accent)}
@media print{details>*{display:block}.noprint{display:none}}
"""

SEASON_CSS = """
.tl{margin:1.4rem -.25rem .4rem;background:var(--card);border:1px solid var(--line);border-radius:18px;overflow-x:auto;
-webkit-overflow-scrolling:touch;scrollbar-width:thin}
.tl svg{display:block;width:100%;min-width:40rem;height:auto}
.tl text{fill:var(--muted);font:12px var(--body)}.tl .mo{font-weight:600}
.tl .lbl{fill:var(--ink);font:600 12px var(--body)}.tl .rl{fill:var(--ink);font:600 11.5px var(--body)}
.tl .tick{stroke:var(--line)}.tl .now{stroke:var(--ink);stroke-width:2}.tl .nowt{fill:var(--ink);font:650 12px var(--display)}
.tl .pole{stroke:var(--ink);stroke-width:1.5}.tl .flag{fill:var(--i-race)}.tl .flag.done{fill:var(--muted)}
.tl .flag.off{fill:none;stroke:var(--muted);stroke-dasharray:3 2}
.tl .cp{fill:var(--card);stroke:var(--ink);stroke-width:1.5}.tl .cp.met{fill:var(--i-easy);stroke:var(--i-easy)}
.tl .cp.missed{fill:var(--i-vo2);stroke:var(--i-vo2)}.tl .cp.partial{fill:var(--i-tempo);stroke:var(--i-tempo)}
.tl .past{fill:var(--paper);opacity:.4}
.tl a:focus-visible{outline:none}.tl a:focus-visible rect,.tl a:focus-visible path{stroke:var(--accent);stroke-width:3}
.legend{display:flex;flex-wrap:wrap;gap:.35rem .9rem;font-size:.8rem;color:var(--muted);margin:.3rem .3rem 0}
.legend i{display:inline-block;width:.7rem;height:.7rem;border-radius:3px;margin-right:.3rem;vertical-align:-.05rem}
.races{list-style:none;padding:0;margin:0;display:grid;gap:.55rem}
.race{display:grid;grid-template-columns:3.6rem 1fr;gap:.2rem .9rem;background:var(--card);border:1px solid var(--line);
border-radius:16px;padding:.85rem 1rem}
.race.past{opacity:.78}
.rd{grid-row:span 3;text-align:center;border-right:1px solid var(--line);padding-right:.7rem;line-height:1.1}
.rd b{display:block;font:650 1.6rem var(--display)}.rd span{font-size:.8rem;color:var(--muted)}
.rh{display:flex;flex-wrap:wrap;align-items:baseline;gap:.25rem .6rem}
.rh h3{font:650 1.08rem/1.25 var(--display);margin:0}
.pri{font:650 .72rem var(--body);padding:.08rem .5rem;border-radius:99px;border:1.5px solid var(--i-race);color:var(--ink)}
.pri.A{background:var(--i-race);color:var(--paper);border-color:var(--i-race)}
.rm{margin:0;font-size:.88rem;color:var(--muted)}
.tiers{display:grid;grid-template-columns:repeat(3,1fr);gap:.4rem;margin:.55rem 0 .2rem}
.tiers div{background:var(--paper);border-radius:10px;padding:.35rem .55rem;min-width:0}
.tiers dt{font-size:.74rem;color:var(--muted)}.tiers dd{margin:0;font-weight:600;font-size:.9rem;overflow-wrap:anywhere}
.tiers .t{box-shadow:inset 0 0 0 1.5px var(--ink)}.tiers .long{grid-column:1/-1}
@media (max-width:30rem){.race{grid-template-columns:2.6rem 1fr;gap:.2rem .7rem;padding:.8rem .8rem}.rd{padding-right:.5rem}.rd b{font-size:1.35rem}}
.cps{list-style:none;margin:.4rem 0 0;padding:0;font-size:.86rem}
.cps li{display:flex;gap:.5rem;align-items:baseline;padding:.12rem 0}
.cps i{flex:none;width:.6rem;height:.6rem;border-radius:50%;border:1.5px solid var(--ink);display:inline-block}
.cps .met i{background:var(--i-easy);border-color:var(--i-easy)}.cps .missed i{background:var(--i-vo2);border-color:var(--i-vo2)}
.cps .partial i{background:var(--i-tempo);border-color:var(--i-tempo)}.cps small{color:var(--muted)}
.result{margin:.45rem 0 0;font-size:.92rem}.autopsy{margin:.25rem 0 0;font-size:.88rem;color:var(--muted);max-width:62ch}
.planlink{display:inline-block;margin-top:.45rem;font-size:.88rem;font-weight:600;color:var(--accent)}
.block{background:var(--card);border:1px solid var(--line);border-radius:16px;margin:.5rem 0;overflow:hidden;
border-left:.5rem solid var(--c)}
.block summary{display:grid;grid-template-columns:1fr auto;gap:.1rem .6rem;padding:.75rem 1rem;cursor:pointer;list-style:none}
.block summary::-webkit-details-marker{display:none}
.block summary b{font:650 1.02rem var(--display)}.block summary .bm{grid-column:1;font-size:.85rem;color:var(--muted)}
.block summary .chip{grid-row:1/span 2;grid-column:2;align-self:center}
.block.now{box-shadow:0 0 0 2px var(--ink)}
.bb{padding:0 1rem .9rem}.bb p{margin:.2rem 0 .5rem;max-width:62ch}.bb .ph{color:var(--muted);font-size:.9rem}
.exit{margin:.2rem 0 0;padding:0;list-style:none}.exit li{padding:.15rem 0 .15rem 1.6rem;position:relative}
.exit li::before{content:"";position:absolute;left:.2rem;top:.45rem;width:.8rem;height:.8rem;border:1.5px solid var(--ink);border-radius:4px}
.exit.done li::before{background:var(--accent);border-color:var(--accent)}
.bb .res{font-size:.9rem;margin-top:.5rem}
"""

RACE_CSS = """
.tier3{display:grid;grid-template-columns:repeat(3,1fr);gap:.5rem;margin:1.4rem 0 .4rem}
.tier{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:.8rem .75rem;min-width:0}
.tier.t{border:2px solid var(--ink)}
.tier h2{margin:0;font:600 .85rem var(--body);color:var(--muted)}
.tier .tm{font:650 clamp(1.15rem,5vw,1.7rem)/1.15 var(--display);margin:.2rem 0 .35rem;overflow-wrap:anywhere}
.tier .chip{display:inline-block;font-size:.72rem}.tier .how{margin:.45rem 0 0;font-size:.84rem;color:var(--muted)}
.risks{font-size:.88rem;color:var(--muted);margin:.4rem .2rem 0}.risks b{color:var(--ink)}
.box{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:.4rem 1rem}
.gng{list-style:none;margin:0;padding:0}.gng li{display:grid;grid-template-columns:1.6rem 1fr;gap:.1rem .5rem;padding:.6rem 0;border-bottom:1px solid var(--line)}
.gng li:last-child{border-bottom:0}.gng input{width:1.15rem;height:1.15rem;margin:.2rem 0 0;accent-color:var(--accent)}
.gng b{font-weight:650}.gng span{grid-column:2;font-size:.9rem}.gng small{grid-column:2;font-size:.84rem;color:var(--muted)}
.strip{display:flex;height:2.6rem;border-radius:10px;overflow:hidden;gap:2px;margin:.3rem 0 .2rem;position:relative}
.strip span{display:flex;align-items:center;padding:0 .4rem;font-size:.74rem;font-weight:600;color:var(--ink);overflow:hidden;white-space:nowrap;
background:color-mix(in srgb,var(--c) 55%,var(--card))}
.fuelmarks{position:relative;height:1.1rem}.fuelmarks i{position:absolute;top:.2rem;width:.7rem;height:.7rem;margin-left:-.35rem;border-radius:50%;
background:var(--i-steady);border:2px solid var(--card)}
.kms{display:flex;justify-content:space-between;font-size:.74rem;color:var(--muted)}
.secs{list-style:none;margin:.6rem 0 0;padding:0}
.secs li{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:.7rem .9rem;margin:.45rem 0;border-left:.45rem solid var(--c)}
.sh{display:flex;flex-wrap:wrap;gap:.2rem .6rem;align-items:baseline}.sh b{font:650 1rem var(--display)}.sh span{font-size:.85rem;color:var(--muted)}
.sh .cap{margin-left:auto;font-size:.8rem;font-weight:650;color:var(--ink);padding:.05rem .5rem;border-radius:99px;border:1.5px solid var(--i-vo2)}
.pace{display:grid;grid-template-columns:1fr 1fr;gap:.35rem;margin:.45rem 0 .1rem}
.pace div{background:var(--paper);border-radius:9px;padding:.25rem .5rem;min-width:0}.pace dt{font-size:.72rem;color:var(--muted)}
.pace dd{margin:0;font-size:.86rem;font-weight:600;overflow-wrap:anywhere}.pace .t{box-shadow:inset 0 0 0 1.5px var(--ink);grid-column:1/-1}
.secs .terrain,.secs .cue{margin:.2rem 0 0;font-size:.86rem}.secs .terrain{color:var(--muted)}
.bail{background:color-mix(in srgb,var(--i-vo2) 15%,var(--card));border:1.5px solid var(--i-vo2);border-radius:16px;padding:.8rem 1rem}
.bail h2{margin:0 0 .35rem}.bail ol{margin:0;padding-left:1.2rem}.bail li{margin:.35rem 0}.bail b{font-weight:650}
.fuel{list-style:none;margin:0;padding:0 0 0 .2rem;border-left:3px solid var(--i-steady);margin-left:2.6rem}
.fuel li{position:relative;padding:.35rem 0 .35rem .9rem}
.fuel li::before{content:"";position:absolute;left:-.5rem;top:.75rem;width:.7rem;height:.7rem;border-radius:50%;background:var(--i-steady);border:2px solid var(--paper)}
.fuel .at{position:absolute;left:-3.1rem;top:.4rem;width:2.3rem;text-align:right;font-weight:650;font-size:.88rem}
.fuel small{color:var(--muted);margin-left:.35rem}
.ftot{font-size:.88rem;color:var(--muted);margin:.5rem 0 0}
.kit{list-style:none;margin:0;padding:0;columns:2 14rem;column-gap:1.2rem}.kit li{break-inside:avoid;padding:.25rem 0}
.kit label{display:flex;gap:.55rem;align-items:flex-start;cursor:pointer}.kit input{width:1.1rem;height:1.1rem;margin:.2rem 0 0;accent-color:var(--accent);flex:none}
.kit input:checked+span{text-decoration:line-through;color:var(--muted)}
.morning{list-style:none;margin:0;padding:0}.morning li{display:grid;grid-template-columns:3.6rem 1fr;gap:.6rem;padding:.4rem 0;border-bottom:1px solid var(--line)}
.morning li:last-child{border-bottom:0}.morning b{font:650 .95rem var(--display)}.morning em{font-style:normal;color:var(--muted);font-size:.8rem;display:block}
@media (max-width:30rem){.tier{padding:.6rem .5rem}.tier .how{display:none}}
"""

KIT_JS = """(function(){var k='race-kit-'+document.body.dataset.race;var s={};try{s=JSON.parse(localStorage.getItem(k)||'{}')}catch(e){}
document.querySelectorAll('input[data-k]').forEach(function(c){c.checked=!!s[c.dataset.k];c.addEventListener('change',function(){
s[c.dataset.k]=c.checked;try{localStorage.setItem(k,JSON.stringify(s))}catch(e){}})})})();"""

SCROLL_JS = """(function(){var t=document.querySelector('.tl'),n=document.querySelector('.tl [data-now]');
if(t&&n&&t.scrollWidth>t.clientWidth){var x=parseFloat(n.dataset.now)/760*t.scrollWidth;t.scrollLeft=Math.max(0,x-t.clientWidth/2)}})();"""


def page(title, meta, css, body, js="", body_attr=""):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
{meta}<meta name="generator" content="coach-me season_page.py">
<title>{E(title)}</title><style>{TOKENS}{BASE_CSS}{css}</style></head>
<body{body_attr}><main>
{body}
</main>{f"<script>{js}</script>" if js else ""}</body></html>
"""


# ---------- season ----------

def timeline_svg(season, today):
    a, z = sm.season_span(season)
    total = (z - a).days + 1
    W, L, R = 760, 14, 14
    inner = W - L - R

    def x(day):
        return L + ((day - a).days / total) * inner

    band_y, band_h, cp_y, axis_y = 92, 34, 142, 168
    out = []
    for m in sm.months(a, z):
        mx = x(m)
        out.append(f'<line class="tick" x1="{mx:.1f}" y1="{band_y - 6}" x2="{mx:.1f}" y2="{axis_y - 12}"/>')
        nxt = (m + dt.timedelta(days=32)).replace(day=1)
        mid = (mx + x(min(nxt, z + dt.timedelta(days=1)))) / 2
        out.append(f'<text class="mo" x="{mid:.1f}" y="{axis_y}" text-anchor="middle">{m:%b}</text>')
        if m.month == 1 or m == a.replace(day=1):  # the year under its first month
            out.append(f'<text x="{mid:.1f}" y="{axis_y + 14}" text-anchor="middle">{m.year}</text>')
    for b in sorted(season["blocks"], key=lambda b: b["start"]):
        bx, bx2 = x(d(b["start"])), x(d(b["end"]) + dt.timedelta(days=1))
        w = max(bx2 - bx - 1.5, 2)
        colour = sm.PHASES[b["phase"]][1]
        label = ""
        if w > len(b["name"]) * 7 + 10:
            label = f'<text class="lbl" x="{bx + 6:.1f}" y="{band_y + band_h / 2 + 4}">{E(b["name"])}</text>'
        out.append(f'<a href="#b-{E(b["id"])}"><title>{E(b["name"])}, {E(sm.PHASES[b["phase"]][0])}: {E(span_text(b["start"], b["end"]))}</title>'
                   f'<rect x="{bx:.1f}" y="{band_y}" width="{w:.1f}" height="{band_h}" rx="7" style="fill:{colour}"/>{label}</a>')
    if a <= today <= z:  # shade what is behind us
        out.append(f'<rect class="past" x="{L}" y="{band_y}" width="{x(today) - L:.1f}" height="{band_h}" rx="7" pointer-events="none"/>')
    for r in season["races"]:
        for c in r.get("checkpoints", []):
            cx = x(d(c["date"]))
            out.append(f'<circle class="cp {E(c.get("status", "pending"))}" cx="{cx:.1f}" cy="{cp_y}" r="5">'
                       f'<title>{E(c["marker"])}, {E(short(d(c["date"])))} ({E(r["name"])})</title></circle>')
    size = {"A": (60, 26, 17), "B": (44, 18, 12), "C": (32, 12, 9)}
    for r in sorted(season["races"], key=lambda r: "CBA".index(r["priority"])):  # A drawn last, on top
        rx = x(d(r["date"]))
        pole, fw, fh = size[r["priority"]]
        top = band_y - pole
        cls = {"done": " done", "dnf": " done", "cancelled": " off"}.get(r["status"], "")
        label = ""
        if r["priority"] == "A":
            anchor = "end" if rx > W - 140 else "start"
            lx = rx - 4 if anchor == "end" else rx + fw + 5
            label = f'<text class="rl" x="{lx:.1f}" y="{top + 12}" text-anchor="{anchor}">{E(r["name"])}</text>'
        out.append(f'<a href="#r-{E(r["id"])}"><title>{E(r["name"])} ({r["priority"]} race), {E(short(d(r["date"]), True))}</title>'
                   f'<line class="pole" x1="{rx:.1f}" y1="{top}" x2="{rx:.1f}" y2="{band_y + band_h}"/>'
                   f'<path class="flag{cls}" d="M{rx:.1f} {top} h{fw} l-{fw * .28:.1f} {fh / 2:.1f} l{fw * .28:.1f} {fh / 2:.1f} h-{fw} z"/>{label}</a>')
    now = ""
    if a <= today <= z:
        nx = x(today)
        anchor = "end" if nx > W - 60 else ("start" if nx < 60 else "middle")
        now = (f'<g data-now="{nx:.1f}"><line class="now" x1="{nx:.1f}" y1="{band_y - 8}" x2="{nx:.1f}" y2="{cp_y + 9}"/>'
               f'<circle cx="{nx:.1f}" cy="{band_y - 8}" r="3.5" style="fill:var(--ink)"/>'
               f'<text class="nowt" x="{nx:.1f}" y="{cp_y + 24}" text-anchor="{anchor}">You are here</text></g>')
        # month label sits below the marker text; nudge the axis down when they would collide
    label = (f"Season timeline from {short(a, True)} to {short(z, True)}: {len(season['blocks'])} blocks, "
             f"{len(season['races'])} races")
    body = "".join(out).replace(f'y="{axis_y}"', f'y="{axis_y + 18}"').replace(f'y="{axis_y + 14}"', f'y="{axis_y + 32}"')
    return (f'<div class="tl"><svg viewBox="0 0 {W} {axis_y + 42}" role="img" aria-label="{E(label)}">'
            f'{body}{now}</svg></div>')


def season_legend(season):
    used = []
    for b in season["blocks"]:
        if b["phase"] not in used:
            used.append(b["phase"])
    used.sort(key=list(sm.PHASES).index)
    items = "".join(f'<span><i style="background:{sm.PHASES[p][1]}"></i>{sm.PHASES[p][0]}</span>' for p in used)
    return (f'<p class="legend">{items}<span><i style="background:var(--i-race)"></i>Race (bigger flag = higher priority)</span>'
            f'<span><i style="border-radius:50%;box-shadow:inset 0 0 0 1.5px var(--ink)"></i>Checkpoint</span></p>')


def tier_cells(r):
    cells = []
    for t in sm.TIERS:
        if r.get(t):
            cls = " ".join(c for c in ("t" if t == "target" else "", "long" if len(r[t]) > 18 else "") if c)
            cls = f' class="{cls}"' if cls else ""
            cells.append(f'<div{cls}><dt>{sm.TIER_LABEL[t]}</dt><dd>{E(r[t])}</dd></div>')
    return f'<dl class="tiers">{"".join(cells)}</dl>' if cells else ""


def race_item(r, today, base_dir, out_dir, artifact=False):
    day = d(r["date"])
    left = (day - today).days
    meta = [sm.SPORT_LABEL[r["sport"]]]
    if race_distance(r):
        meta.append(race_distance(r))
    if r["status"] == "planned":
        meta.append(sm.countdown_words(left))
    elif r["status"] == "cancelled":
        meta.append("cancelled")
    if r.get("odds") and r["status"] == "planned":
        meta.append(f"odds: {r['odds']}")
    parts = [f'<div class="rh"><h3>{E(r["name"])}</h3><span class="pri {r["priority"]}">{r["priority"]} race</span></div>',
             f'<p class="rm">{E(", ".join(meta))}</p>']
    past = r["status"] != "planned"
    if r["status"] in ("done", "dnf"):
        res = r.get("result") or {}
        bits = [x for x in (res.get("time"), res.get("placing")) if x]
        reached = res.get("tier_reached")
        head = "Did not finish" if r["status"] == "dnf" else "Result"
        txt = f'<b>{head}:</b> {E(", ".join(bits)) if bits else ""}'
        if reached:
            txt += f' ({E(reached if reached == "below floor" else sm.TIER_LABEL[reached] + " reached")})'
        if res.get("note"):
            txt += f'. {E(res["note"])}'
        parts.append(f'<p class="result">{txt}</p>')
        if r.get("autopsy"):
            parts.append(f'<p class="autopsy">{E(r["autopsy"])}</p>')
    else:
        parts.append(tier_cells(r))
        cps = []
        for c in sorted(r.get("checkpoints", []), key=lambda c: c["date"]):
            st = c.get("status", "pending")
            val = f" = {E(c['value'])}" if c.get("value") else ""
            cps.append(f'<li class="{E(st)}"><i></i><span>{E(short(d(c["date"])))}: {E(c["marker"])}{val} '
                       f'<small>{CHECK_MARK[st]}</small></span></li>')
        if cps:
            parts.append(f'<ul class="cps" aria-label="Checkpoints">{"".join(cps)}</ul>')
    plan = plan_path(r, base_dir)
    if plan and plan.is_file() and not past and not artifact:  # an artifact has no files beside it
        href = plan.with_name(f"race-{r['id']}.html")
        try:
            rel = href.relative_to(out_dir)
        except ValueError:
            rel = Path("..") / href.relative_to(out_dir.parent) if out_dir.parent in href.parents else href
        parts.append(f'<a class="planlink" href="{E(str(rel))}">Race-day plan</a>')
    return (f'<li id="r-{E(r["id"])}" class="race{" past" if past else ""}"><div class="rd"><b>{day.day}</b>'
            f'<span>{day:%b}</span></div><div>{"".join(parts)}</div></li>')


def plan_path(r, base_dir):
    if r.get("plan_file"):
        return (base_dir / r["plan_file"]).resolve()
    return (base_dir.parent / "races" / f"{r['id']}.json").resolve()


def block_item(b, today, current):
    label, colour, meaning = sm.PHASES[b["phase"]]
    n = weeks_in(b["start"], b["end"])
    bits = [span_text(b["start"], b["end"]), f"{n} week{'s' if n != 1 else ''}"]
    if current:
        wk = (today - d(b["start"])).days // 7 + 1
        bits.append(f"you are in week {wk}")
    status = b.get("status") or ("active" if current else "planned")
    chip = {"planned": "Planned", "active": "Now", "done": "Done", "extended": "Extended", "cut": "Cut short"}[status]
    body = [f'<p class="ph">{E(label)}: {E(meaning.lower())}'
            + (f'. Leans on {E(b["emphasis"])}.' if b.get("emphasis") else ".") + "</p>"]
    if b.get("purpose"):
        body.append(f'<p>{E(b["purpose"])}</p>')
    if b.get("exit_criteria"):
        done = " done" if status == "done" else ""
        body.append(f'<p class="ph">Move on when</p><ul class="exit{done}">'
                    + "".join(f"<li>{E(c)}</li>" for c in b["exit_criteria"]) + "</ul>")
    if b.get("exit_result"):
        body.append(f'<p class="res"><b>How it ended:</b> {E(b["exit_result"])}</p>')
    is_open = " open" if current else ""
    now = " now" if current else ""
    return (f'<details id="b-{E(b["id"])}" class="block{now}" style="--c:{colour}"{is_open}><summary><b>{E(b["name"])}</b>'
            f'<span class="bm">{E(", ".join(bits))}</span><span class="chip" style="--c:{colour}">{chip}</span></summary>'
            f'<div class="bb">{"".join(body)}</div></details>')


def render_season(season, today, base_dir=Path("."), out_dir=None, artifact=False):
    out_dir = out_dir or base_dir
    title = season.get("title") or f"Season {season['year']}"
    nxt_a = sm.next_race(season, today, "A")
    nxt = sm.next_race(season, today)
    cur = sm.current_block(season, today)
    if nxt_a:
        h1 = f"{nxt_a['name']} {sm.countdown_words(sm.days_until(nxt_a['date'], today))}"
    elif nxt:
        h1 = f"{nxt['name']} {sm.countdown_words(sm.days_until(nxt['date'], today))}"
    else:
        h1 = season.get("objective") or title
    ctx = []
    if season.get("objective") and (nxt_a or nxt):
        ctx.append(season["objective"])
    if cur:
        ctx.append(f"You are in {cur['name']}, week {(today - d(cur['start'])).days // 7 + 1} of {weeks_in(cur['start'], cur['end'])}.")
    if nxt and nxt_a and nxt["id"] != nxt_a["id"]:
        ctx.append(f"Next race first: {nxt['name']} {sm.countdown_words(sm.days_until(nxt['date'], today))}.")
    races = "".join(race_item(r, today, base_dir, out_dir, artifact) for r in sorted(season["races"], key=lambda r: r["date"]))
    blocks = "".join(block_item(b, today, cur is not None and b["id"] == cur["id"])
                     for b in sorted(season["blocks"], key=lambda b: b["start"]))
    body = (f'<header><p class="when">{E(title)}, as of {E(short(today, True))}</p><h1>{E(h1)}</h1>'
            + "".join(f'<p class="ctx">{E(c)}</p>' for c in ctx) + "</header>"
            + timeline_svg(season, today) + season_legend(season)
            + (f'<section aria-label="Races"><h2>Races</h2><ul class="races">{races}</ul></section>' if races else
               '<section><h2>Races</h2><p>No races yet. Tell your coach the next event you want to aim at.</p></section>')
            + (f'<section aria-label="Blocks"><h2>Blocks, in order</h2>{blocks}</section>' if blocks else ""))
    return page(title, f'<meta name="season" content="{E(season["id"])}">', SEASON_CSS, body, SCROLL_JS)


# The chat season template (references/season.md section 7 holds it verbatim; tests keep them in step).
MD_HERE = "**You are here:**"
MD_RACES_HEAD = "| Date | Race | Pri | Dream / Target / Floor | Status |"
MD_BLOCKS_HEAD = "| Block | Phase | Dates | Purpose | Exit criteria |"


def here_line(season, today):
    """'**You are here:** 20 Jan 2027, Build block (week 4 of 8). Next race: X (A) in 8 weeks.'"""
    cur = sm.current_block(season, today)
    if cur:
        where = (f"{cur['name']} block (week {(today - d(cur['start'])).days // 7 + 1} of "
                 f"{weeks_in(cur['start'], cur['end'])})")
    elif season["blocks"] and today.isoformat() < min(b["start"] for b in season["blocks"]):
        where = "before the first block"
    else:
        where = "between blocks"
    nxt = sm.next_race(season, today)
    race = (f" Next race: {nxt['name']} ({nxt['priority']}) {sm.countdown_words(sm.days_until(nxt['date'], today))}."
            if nxt else " No race ahead on the calendar.")
    return f"{MD_HERE} {short(today, True)}, {where}.{race}"


def season_markdown(season, today):
    title = season.get("title") or f"Season {season['year']}"
    cur = sm.current_block(season, today)
    lines = [f"## {title}" + (f": {season['objective']}" if season.get("objective") else ""), here_line(season, today)]
    lines += ["", MD_RACES_HEAD, "|---|---|---|---|---|"]
    for r in sorted(season["races"], key=lambda r: r["date"]):
        tiers = " / ".join(r.get(t) or "-" for t in sm.TIERS)
        status = r["status"]
        if status in ("done", "dnf") and r.get("result", {}).get("time"):
            status += f": {r['result']['time']}"
        lines.append(f"| {r['date']} | {r['name']} ({race_distance(r)}) | {r['priority']} | {tiers} | {status} |")
    lines += ["", MD_BLOCKS_HEAD, "|---|---|---|---|---|"]
    for b in sorted(season["blocks"], key=lambda b: b["start"]):
        here = " (now)" if cur and b["id"] == cur["id"] else ""
        lines.append(f"| {b['name']}{here} | {sm.PHASES[b['phase']][0]} | {span_text(b['start'], b['end'])} | "
                     f"{b.get('purpose', '')} | {'; '.join(b.get('exit_criteria', []))} |")
    for r in sorted(season["races"], key=lambda r: r["date"]):
        if r["status"] == "planned" and r.get("checkpoints"):
            lines += ["", f"Checkpoints for {r['name']}:"]
            lines += [f"- {c['date']} {c['marker']}" + (f" = {c['value']}" if c.get("value") else "")
                      + f" ({c.get('status', 'pending')})" for c in sorted(r["checkpoints"], key=lambda c: c["date"])]
    return "\n".join(lines) + "\n"


def write_season_md(season, season_path, md_path=None):
    """Refresh the block table of data/plans/season.md (the human view) from season.json, keeping the
    file's other text. Same table and cell format as ledger.py import writes. Returns the path written."""
    from coachlib import ledger_map as lm
    md_path = Path(md_path) if md_path else Path(season_path).resolve().parent / "season.md"
    text = md_path.read_text() if md_path.exists() else lm.template_text("data/plans/season.md")
    rows = [{"ID": b["id"], "Block": b["name"], "Start": b.get("start") or "", "End": b.get("end") or "",
             "Purpose": b.get("purpose") or "", "Exit criteria": lm.join_list(b.get("exit_criteria")),
             "Status": b.get("status") or "", "Exit result": b.get("exit_result") or ""}
            for b in sorted(season["blocks"], key=lambda b: b["start"])]
    md_path.write_text(lm.put_table(text, lm.SEASON_HEADERS, rows))
    return md_path


# ---------- race ----------

SECTION_COLOURS = ["var(--i-easy)", "var(--i-steady)", "var(--i-tempo)", "var(--i-threshold)", "var(--i-vo2)"]


def section_colour(i, n):
    """Effort rises through the race: colour sections from easy to hard by their position."""
    return SECTION_COLOURS[min(len(SECTION_COLOURS) - 1, round(i / max(n - 1, 1) * (len(SECTION_COLOURS) - 1)))]


def fuel_km(f, plan, totals):
    if f.get("km") is not None:
        return f["km"]
    dist = plan["race"].get("distance_km")
    if dist and totals["target_s"]:
        return min(dist, sm.clock_minutes(f["time"]) * 60 / totals["target_s"] * dist)
    return None


def render_race(plan, today):
    race = plan["race"]
    day = d(race["date"])
    left = (day - today).days
    totals = sm.fuel_totals(plan)
    when = [f"{day:%a} {day.day} {day:%b %Y}"]
    if race.get("start_time"):
        when.append(f"start {race['start_time']}")
    if race.get("place"):
        when.append(race["place"])
    ctx = [x for x in (race_distance(race), sm.countdown_words(left) if left >= 0 else "") if x]
    head = (f'<header><p class="when">{E(", ".join(when))}</p><h1>{E(race["name"])}</h1>'
            f'<p class="ctx">{E(". ".join(ctx[:1]).strip() + (" " + ctx[1] if len(ctx) > 1 else ""))}.</p>'
            + (f'<p class="ctx">{E(plan["objective"])}</p>' if plan.get("objective") else "")
            + (f'<p class="ctx">{E(plan["weather"])}</p>' if plan.get("weather") else "") + "</header>")
    pr = plan["prediction"]
    tiers = []
    for t in sm.TIERS:
        x = pr[t]
        cls = " t" if t == "target" else ""
        conf = x["confidence"]
        colour = sm.CONFIDENCE[conf]
        odds = (f'<span class="chip" style="--c:{sm.ODDS[x["odds"]]}">{E(x["odds"])}</span>' if x.get("odds") else "")
        tiers.append(f'<article class="tier{cls}"><h2>{sm.TIER_LABEL[t]}</h2><p class="tm">{E(x["time"])}</p>'
                     f'<span class="chip" style="--c:{colour}">{E(conf)}</span>{odds}'
                     + (f'<p class="how">{E(x["how"])}</p>' if x.get("how") else "") + "</article>")
    risks = ""
    if pr.get("key_risks"):
        risks = f'<p class="risks"><b>What could cost time:</b> {E("; ".join(pr["key_risks"]))}.</p>'
    gng = "".join(f'<li><input type="checkbox" aria-label="{E(c["check"])} checked" data-k="g{i}">'
                  f'<b>{E(c["check"])}</b><span>Go if: {E(c["go_if"])}</span>'
                  + (f'<small>Otherwise: {E(c["otherwise"])}</small>' if c.get("otherwise") else "") + "</li>"
                  for i, c in enumerate(plan["go_no_go"]))
    secs = plan["sections"]
    start, end = secs[0]["from_km"], secs[-1]["to_km"]
    length = (end - start) or 1
    strip = "".join(f'<span style="width:{(s["to_km"] - s["from_km"]) / length * 100:.2f}%;--c:{section_colour(i, len(secs))}" '
                    f'title="{E(s["name"])}">{E(s["name"])}</span>' for i, s in enumerate(secs))
    marks = []
    for f in plan["fuelling"]:
        k = fuel_km(f, plan, totals)
        if k is not None and start <= k <= end:
            marks.append(f'<i style="left:{(k - start) / length * 100:.2f}%" title="{E(f["what"])}"></i>')
    items = []
    for i, s in enumerate(secs):
        pace = "".join(f'<div{" class=t" if t == "target" else ""}><dt>{sm.TIER_LABEL[t]}</dt><dd>{E(s["pacing"][t])}</dd></div>'
                       for t in ("target", "dream", "floor") if s["pacing"].get(t))  # Target first: it is the plan
        cap = f'<span class="cap">HR under {s["hr_ceiling"]}</span>' if s.get("hr_ceiling") else ""
        items.append(f'<li style="--c:{section_colour(i, len(secs))}"><div class="sh"><b>{E(s["name"])}</b>'
                     f'<span>km {s["from_km"]:g}-{s["to_km"]:g}</span>{cap}</div>'
                     + (f'<p class="terrain">{E(s["terrain"])}</p>' if s.get("terrain") else "")
                     + f'<dl class="pace">{pace}</dl>'
                     + (f'<p class="cue">{E(s["cue"])}</p>' if s.get("cue") else "") + "</li>")
    course = (f'<section aria-label="The course"><h2>The course, section by section</h2>'
              f'<div class="fuelmarks" aria-hidden="true">{"".join(marks)}</div><div class="strip">{strip}</div>'
              f'<div class="kms"><span>km {start:g}</span><span>km {end:g}</span></div>'
              f'<ol class="secs">{"".join(items)}</ol></section>')
    bail = "".join(f'<li><b>If</b> {E(sm_lower(b["if"]))}: <b>{E(b["then"])}</b></li>' for b in plan["bail_rules"])
    fuel = ""
    if plan["fuelling"]:
        rows = []
        for f in plan["fuelling"]:
            at = f["time"] if "time" in f else f"km {f['km']:g}"
            extra = ", ".join(x for x in (f"{f['carbs_g']:g} g carbs" if f.get("carbs_g") else "",
                                          f"{f['fluid_ml']:g} ml" if f.get("fluid_ml") else "") if x)
            rows.append(f'<li><span class="at">{E(at)}</span>{E(f["what"])}' + (f'<small>{E(extra)}</small>' if extra else "") + "</li>")
        tot = []
        if totals["carbs_g"]:
            tot.append(f"{totals['carbs_g']:g} g carbs")
        if totals["fluid_ml"]:
            tot.append(f"{totals['fluid_ml']:g} ml fluid")
        line = f"In the plan: {', '.join(tot)}" if tot else ""
        if totals["carbs_per_hour"]:
            line += f", about {totals['carbs_per_hour']} g per hour at the Target time"
        fuel = (f'<section aria-label="Fuelling"><h2>Fuelling, in race order</h2><ol class="fuel">{"".join(rows)}</ol>'
                + (f'<p class="ftot">{E(line)}.</p>' if line else "") + "</section>")
    kit = ""
    if plan.get("kit"):
        kit = ('<section aria-label="Kit"><h2>Kit checklist</h2><ul class="kit">'
               + "".join(f'<li><label><input type="checkbox" data-k="k{i}"><span>{E(k)}</span></label></li>'
                         for i, k in enumerate(plan["kit"])) + "</ul></section>")
    lg = plan.get("logistics") or {}
    steps = []
    for key, label in (("wake", "Wake"), ("breakfast", "Breakfast"), ("travel", "Travel"), ("arrive_by", "Arrive by"),
                       ("warm_up", "Warm-up")):
        if lg.get(key):
            val = lg[key]
            clock = val if key in ("wake", "arrive_by") else ""
            text = "" if clock else val
            if not clock and len(val) > 5 and val[2] == ":" and val[:2].isdigit() and val[5:7] == ": ":
                clock, text = val[:5], val[7:8].upper() + val[8:]
            steps.append(f'<li><b>{E(clock)}</b><span><em>{label}</em>{E(text)}</span></li>')
    if race.get("start_time"):
        steps.append(f'<li><b>{E(race["start_time"])}</b><span><em>Start</em>Go time</span></li>')
    if lg.get("after"):
        steps.append(f'<li><b></b><span><em>After</em>{E(lg["after"])}</span></li>')
    morning = (f'<section aria-label="Race morning"><h2>Race morning</h2><div class="box"><ol class="morning">{"".join(steps)}</ol></div></section>'
               if steps else "")
    body = (head + f'<section class="tier3" aria-label="Outcome tiers">{"".join(tiers)}</section>{risks}'
            + f'<section aria-label="Go or no-go"><h2>Before you start: go or no-go</h2><div class="box"><ul class="gng">{gng}</ul></div></section>'
            + morning + course
            + f'<section class="bail" aria-label="Bail rules" style="margin-top:2rem"><h2>Bail rules</h2><ol>{bail}</ol></section>'
            + fuel + kit)
    return page(f"{race['name']}: race-day plan", f'<meta name="race" content="{E(race["id"])}">', RACE_CSS, body,
                KIT_JS, f' data-race="{E(race["id"])}"')


def race_markdown(plan, today):
    race, pr = plan["race"], plan["prediction"]
    day = d(race["date"])
    lines = [f"**{race['name']}**, {day:%a} {day.day} {day:%b %Y}" + (f", start {race['start_time']}" if race.get("start_time") else "")
             + f" ({sm.countdown_words((day - today).days)})"]
    if plan.get("objective"):
        lines.append(plan["objective"])
    lines += ["", "| Dream | Target | Floor |", "|---|---|---|",
              "| " + " | ".join(f"{pr[t]['time']} ({pr[t]['confidence']}" + (f", {pr[t]['odds']}" if pr[t].get("odds") else "") + ")"
                        for t in sm.TIERS) + " |"]
    if pr.get("key_risks"):
        lines += ["", "Risks: " + "; ".join(pr["key_risks"])]
    lines += ["", "**Go / no-go**"] + [f"- {c['check']}: go if {sm_lower(c['go_if'])}" + (f"; otherwise: {c['otherwise']}" if c.get("otherwise") else "")
                                       for c in plan["go_no_go"]]
    lines += ["", "| Section | km | Target | Dream | Floor | HR cap |", "|---|---|---|---|---|---|"]
    for s in plan["sections"]:
        p = s["pacing"]
        lines.append(f"| {s['name']} | {s['from_km']:g}-{s['to_km']:g} | {p['target']} | {p.get('dream', '')} | {p.get('floor', '')} | "
                     f"{s.get('hr_ceiling', '')} |")
    lines += ["", "**Bail rules**"] + [f"- If {sm_lower(b['if'])}: {b['then']}" for b in plan["bail_rules"]]
    if plan["fuelling"]:
        lines += ["", "**Fuelling**"]
        for f in plan["fuelling"]:
            at = f["time"] if "time" in f else f"km {f['km']:g}"
            extra = ", ".join(x for x in (f"{f['carbs_g']:g} g" if f.get("carbs_g") else "", f"{f['fluid_ml']:g} ml" if f.get("fluid_ml") else "") if x)
            lines.append(f"- {at}: {f['what']}" + (f" ({extra})" if extra else ""))
    if plan.get("kit"):
        lines += ["", "**Kit**"] + [f"- [ ] {k}" for k in plan["kit"]]
    lg = plan.get("logistics") or {}
    if lg:
        lines += ["", "**Morning**"] + [f"- {k.replace('_', ' ').capitalize()}: {v}" for k, v in lg.items()]
    return "\n".join(lines) + "\n"


def sm_lower(text):
    return text[:1].lower() + text[1:] if text[1:2].islower() else text


# ---------- main ----------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 2)[2],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=["season", "race"], help="season: a season.json; race: a race-day plan")
    ap.add_argument("file", help="path to the JSON file")
    ap.add_argument("--out", help="output path (default: season-<year>.html or race-<id>.html next to the input)")
    ap.add_argument("--markdown", action="store_true", help="print compact markdown instead of HTML")
    ap.add_argument("--check", action="store_true", help="validate only")
    ap.add_argument("--today", help="date for 'you are here' and countdowns, YYYY-MM-DD (default: today in the athlete's "
                    "timezone from the workspace's coach.json, else the system date; same as session_brief.py)")
    ap.add_argument("--no-open", action="store_true",
                    help="don't open the page in a browser; recommended for agents re-rendering or checking a page "
                         "(nothing opens anyway when stdout is not a terminal, unless --open)")
    ap.add_argument("--open", action="store_true", help="open the page even when stdout is not a terminal")
    ap.add_argument("--write-md", nargs="?", const="", metavar="SEASON_MD",
                    help="season only: also refresh the block table of season.md (default: next to the season file) "
                         "from season.json, the human view the rituals keep in step")
    ap.add_argument("--artifact", action="store_true",
                    help="print a self-contained HTML page for a chat artifact to stdout (with --out: write it there)")
    a = ap.parse_args(argv)
    try:
        today = dt.date.fromisoformat(a.today) if a.today else wsl.today_for(a.file)
    except ValueError:
        print(f"error: --today {a.today!r} is not YYYY-MM-DD", file=sys.stderr)
        return 2
    schema = "schemas/season.schema.json" if a.kind == "season" else "schemas/race.schema.json"
    try:
        data, warnings = sm.load_season(a.file, today) if a.kind == "season" else sm.load_race(a.file)
    except sm.ModelError as e:
        print(str(e), file=sys.stderr)
        print(f"FIX: {len(e.problems)} problem(s) in the {a.kind} file; see {schema}", file=sys.stderr)
        return 1
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    if a.check:
        name = f"season {data['year']}" if a.kind == "season" else data["race"]["name"]
        print(f"OK: {a.file} is a valid {a.kind} file ({name})")
        return 0
    if a.write_md is not None:
        if a.kind != "season":
            print("error: --write-md is for a season file", file=sys.stderr)
            return 2
        try:
            print(f"refreshed {write_season_md(data, a.file, a.write_md or None)}", file=sys.stderr)
        except OSError as e:
            print(f"cannot write season.md: {e}", file=sys.stderr)
            return 2
    if a.markdown:
        md = season_markdown(data, today) if a.kind == "season" else race_markdown(data, today)
        if a.out:
            Path(a.out).write_text(md)
            print(a.out)
        else:
            sys.stdout.write(md)
        return 0
    src = Path(a.file).resolve()
    default = f"season-{data['year']}.html" if a.kind == "season" else f"race-{data['race']['id']}.html"
    out = Path(a.out).resolve() if a.out else src.parent / default
    html_text = (render_season(data, today, src.parent, out.parent, a.artifact) if a.kind == "season"
                 else render_race(data, today))
    if a.artifact and not a.out:
        sys.stdout.write(html_text)
        return 0
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html_text)
    except OSError as e:
        print(f"cannot write {out}: {e}", file=sys.stderr)
        return 2
    print(out)
    if week_page.should_open(a) and not a.artifact:
        webbrowser.open(out.as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
