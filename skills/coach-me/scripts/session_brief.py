#!/usr/bin/env python3
"""Session-start brief: what is due today in this athlete workspace. Wire it as a session-start
hook or run it first thing; its stdout is meant for the agent's context.

    python3 -I scripts/session_brief.py [--workspace DIR] [--today YYYY-MM-DD]

Reads coach.json for paths and prints: today's date, the MEMORY line (coach-card.md present, its Setup
filled and agreeing with coach.json, and what the memory check must confirm is reachable in this agent:
watch connector, storage location, Sheet log), FOLD (day files holding readiness or decision rows a chat
session wrote -> workspace_tool.py fold), connector, latest log, duplicate activity
IDs, log-lint problems, this week's plan (missing / draft / week page missing or stale; no NO PLAN on
Sunday when next week is planned, nor in the day after onboarding finished), next
week's plan (NO PLAN YET from Saturday, the weekend before it; this week's own missing plan is
the NO PLAN line), the current block from season.json (past its end -> block review first;
none active -> start the next), races from season.json (RACE WEEK inside a race's taper window,
RACE FINISHED when a race date passed with no result; a race with a result or status done / dnf /
cancelled triggers neither), next test date, decisions due for revisit,
whether readiness is logged today, in workspace+ledger mode the Ledger state (LEDGER: newer copy
at storage.ledger_path -> import; export due), a multi-week trend line (hours, form, run spikes;
"not enough history" under 28 days, counted from the first log or readiness row) and the overreach verdict from trends.py. Lines with
"->" are actions. season.json is the home of blocks and races; without it the block comes from
block-current.md, with a warning.

{windows}

No workspace found: prints the onboarding pointer and exits 0 (a hook must not fail).
Exit codes: 0 brief printed, 2 bad arguments.
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # keep the skill folder free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
from coachlib import workspace as wsl  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent
STATUS_RE = re.compile(r"status:\**\s*(draft|confirmed|done)", re.I)
# RACE WEEK window: days before a planned race (by priority) when the brief sends the coach to Race week
# (racing.md). A races of marathon / ultra / 70.3 length and longer taper longer.
TAPER_WINDOW_DAYS = {"A-long": 14, "A": 7, "B": 7, "C": 3}
LONG_RACE_RE = re.compile(r"(?<!half )(?<!half-)marathon|ultra|70\.3|140\.6|iron ?man|half[- ]iron", re.I)
LEDGER_EXPORT_DAYS = 7  # workspace+ledger: export at least this often so the chat copy stays current
WINDOWS_HELP = ("RACE WEEK windows (days before a planned race in season.json): "
                f"A, marathon / ultra / 70.3 and longer: {TAPER_WINDOW_DAYS['A-long']} days; "
                f"A, shorter: {TAPER_WINDOW_DAYS['A']} days; B: {TAPER_WINDOW_DAYS['B']} days; C: {TAPER_WINDOW_DAYS['C']} days.")
__doc__ = __doc__.replace("{windows}", WINDOWS_HELP)


def is_long_race(r):
    km = r.get("distance_km") or 0
    if r.get("sport") in ("run", "trail_run") and km >= 42:
        return True
    if r.get("sport") in ("triathlon", "duathlon") and km >= 110:
        return True
    return bool(LONG_RACE_RE.search(f"{r.get('format') or ''} {r.get('name') or ''}"))


def taper_window(r):
    pri = r.get("priority") or "C"
    if pri == "A" and is_long_race(r):
        return TAPER_WINDOW_DAYS["A-long"]
    return TAPER_WINDOW_DAYS.get(pri, TAPER_WINDOW_DAYS["C"])


def iso_week(d):
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def week_status(weeks_dir, wid):
    """(exists, status or None) from YYYY-Www.md (the record), else YYYY-Www.json."""
    md, js = weeks_dir / f"{wid}.md", weeks_dir / f"{wid}.json"
    status = None
    if md.exists():
        m = STATUS_RE.search(md.read_text())
        status = m.group(1).lower() if m else None
    if status is None and js.exists():
        try:
            status = json.loads(js.read_text()).get("status")
        except json.JSONDecodeError:
            status = "unreadable JSON"
    return md.exists() or js.exists(), status


def just_onboarded(cfg, today):
    """Onboarding finished today or yesterday (coach.json onboarding.status complete, updated_at)."""
    ob = cfg.get("onboarding") or {}
    try:
        done = dt.date.fromisoformat(str(ob.get("updated_at") or "")[:10])
    except ValueError:
        return False
    return ob.get("status") == "complete" and 0 <= (today - done).days <= 1


def read_season(ws):
    """(season.json dict or None, a problem line or None). The brief never fails on it."""
    p = ws.path("season_json")
    if not p.exists():
        return None, (f"Season: no season.json -> blocks and races live in {p.relative_to(ws.root)} (season.md is the "
                      "human view); reading the block from block-current.md, races are not checked")
    try:
        data = json.loads(p.read_text())
    except json.JSONDecodeError as e:
        return None, f"Season: season.json is not valid JSON ({e.msg}) -> fix it (season_page.py season --check)"
    if not isinstance(data, dict):
        return None, "Season: season.json is not an object -> fix it (season_page.py season --check)"
    data.setdefault("blocks", [])
    data.setdefault("races", [])
    return data, None


def block_lines(season, today, say):
    blocks = [b for b in season["blocks"] if isinstance(b, dict) and b.get("id")]
    t = today.isoformat()
    active = [b for b in blocks if b.get("status") == "active"]
    if not active:  # no status written: the block whose dates hold today, unless planned or closed
        active = [b for b in blocks if b.get("status") in (None, "", "extended") and b.get("start", "") <= t <= b.get("end", "")]
    if active:
        b = active[0]
        name = f"{b['id']} {b.get('name', '')}".strip()
        if b.get("end") and b["end"] < t:
            say(f"Block {name} ended {b['end']} -> run the BLOCK REVIEW before coaching from it")
        else:
            say(f"Current block {name} ends {b.get('end') or 'no end date'}")
        return
    due = sorted((b for b in blocks if b.get("status") == "planned" and b.get("start", "9") <= t), key=lambda b: b["start"])
    if due:
        b = due[0]
        say(f"Block: no active block; {b['id']} {b.get('name', '')} was due to start {b['start']} -> start it today "
            "(season.json status active, block-current.md)")
    else:
        say("Block: no active block in season.json -> write the next block; it starts today (planning.md section 2)")


def race_lines(season, today, say):
    upcoming = []
    for r in season["races"]:
        if not isinstance(r, dict) or not r.get("date") or r.get("status", "planned") != "planned" or r.get("result"):
            continue  # a race with a result (or done / dnf / cancelled) has no race week left
        try:
            days = (dt.date.fromisoformat(r["date"]) - today).days
        except ValueError:
            continue
        name = r.get("name") or r.get("id", "race")
        if days < 0 and not r.get("result"):
            say(f"RACE FINISHED: {name} on {r['date']} -> run After a race (racing.md), then record the result in season.json")
        elif 0 <= days <= taper_window(r):
            say(f"RACE WEEK: {name} {'today' if days == 0 else f'in {days} day' + ('s' if days != 1 else '')} "
                "-> run Race week (racing.md)")
        elif days > 0:
            upcoming.append((days, name, r.get("priority", "C")))
    if upcoming:
        days, name, pri = min(upcoming)
        say(f"Next race: {name} ({pri}) in {days} days")


def ledger_lines(ws, today, say):
    """workspace+ledger mode: a newer chat copy to import, or an export that is due."""
    cfg = ws.config
    led = cfg.get("ledger") or {}
    rev, lid = int(led.get("rev") or 0), led.get("ledger_id")
    raw = (cfg.get("storage") or {}).get("ledger_path")
    if not raw:
        say("LEDGER: no storage.ledger_path -> workspace_tool.py set storage.ledger_path=<file or folder of the chat copy>")
    else:
        where = Path(raw).expanduser()
        if not where.is_absolute():
            where = ws.root / where
        files = sorted(where.glob("athlete-ledger*.json")) if where.is_dir() else [where] if where.is_file() else []
        best = None
        for f in files:
            try:
                L = json.loads(f.read_text())
                r = int(L.get("rev"))
            except (OSError, ValueError, TypeError, AttributeError):
                continue
            if r > rev and (not lid or L.get("ledger_id") == lid) and (best is None or r > best[0]):
                best = (r, f)
        if best:
            say(f"LEDGER: newer ledger at {best[1]} (rev {best[0]}) -> ledger.py import (before any export)")
            return
    last = led.get("last_export")
    if not last:
        say("LEDGER: export due (never exported) -> ledger.py export at session end")
        return
    try:
        ago = (today - dt.date.fromisoformat(str(last)[:10])).days
    except ValueError:
        say(f"LEDGER: export due (last export unreadable: {last}) -> ledger.py export at session end")
        return
    if ago >= LEDGER_EXPORT_DAYS:
        say(f"LEDGER: export due (last export {ago} days ago) -> ledger.py export at session end")


def memory_lines(ws, say):
    """The memory check's inputs (references/storage/index.md, Memory check)."""
    cfg = ws.config
    card = ws.path("card")
    if not card.exists():
        say(f"MEMORY: no {card.name} -> workspace_tool.py card-sync creates it from coach.json; fill Bio and Preferences "
            "with the athlete this session")
    else:
        empty, mismatch, n = wsl.card_report(card.read_text(), cfg)
        problems = []
        if empty:
            problems.append(f"Setup empty: {', '.join(empty)}")
        if mismatch:
            problems.append("Setup differs from coach.json: " + ", ".join(f"{lab} (card {c}, coach.json {j})" for lab, c, j in mismatch))
        blank = wsl.card_blank_sections(card.read_text())
        if blank:
            problems.append(f"{' and '.join(blank)} blank")
        if n > wsl.CARD_MAX_LINES:
            problems.append(f"{n} lines, over {wsl.CARD_MAX_LINES}")
        if problems:
            fixes = (["workspace_tool.py card-sync"] if mismatch else []) + \
                    (["fill Setup with workspace_tool.py set"] if empty else []) + \
                    (["fill them from the portrait and profile, then show the athlete"] if blank else []) + \
                    (["trim it to about 60 lines"] if n > wsl.CARD_MAX_LINES else [])
            say(f"MEMORY: card {'; '.join(problems)} -> {'; '.join(fixes)}")
        else:
            say(f"MEMORY: card ok ({n} lines)")
    st = cfg.get("storage") or {}
    need = [f"watch connector {(cfg.get('connector') or {}).get('primary') or 'none'}",
            f"storage {st.get('location') or 'not set'}"]
    if st.get("sheet") and st["sheet"] != "none":
        need.append(f"Sheet log {st['sheet']}")
    say(f"Memory check: confirm this agent reaches {', '.join(need)}; for each one missing, tell the athlete in one line "
        "how to connect it and say what you can't see")
    held = [p for p in ws.logs() if wsl.day_row_sections(p.read_text())]
    if held:
        say(f"FOLD: {len(held)} day file(s) hold readiness or decision rows -> workspace_tool.py fold before the check-in")


def brief(ws, today):
    out = []
    say = out.append
    cfg = ws.config
    say("## Session brief")
    say(f"Today: {today} ({today:%A})")
    memory_lines(ws, say)
    conn = cfg.get("connector", {}).get("primary", "manual")
    say(f"Connector: {conn}. Pull activities newer than the latest log; run log_check.py on each before writing.")

    logs = ws.logs()
    say(f"Latest daily log: {logs[-1].relative_to(ws.root) if logs else 'none yet'}")
    synced = (cfg.get("history") or {}).get("synced_through")
    if synced:
        say(f"History synced through {synced} (data/history/): pull only activities after it and after the latest log")
    seen, dupes = {}, set()
    lint_bad = 0
    cutoff = (today - dt.timedelta(days=14)).isoformat()
    sys.path.insert(0, str(SCRIPTS))
    from log_lint import lint_file  # noqa: E402
    for p in logs:
        for e in wsl.parse_day(p)[1]:
            if e["activity_id"]:
                if e["activity_id"] in seen:
                    dupes.add(e["activity_id"])
                seen[e["activity_id"]] = p
        if (wsl.file_date(p) or "") >= cutoff:
            lint_bad += len(lint_file(p)[0])
    if dupes:
        say(f"DUPLICATE activity IDs: {', '.join(sorted(dupes))} -> merge them (log_check.py --scan)")
    if lint_bad:
        say(f"Log lint: {lint_bad} problem(s) in the last 14 days -> run log_lint.py and fix before any summary")

    say("### Ritual triggers")
    weeks_dir = ws.path("weeks")
    this_week = iso_week(today)
    exists, status = week_status(weeks_dir, this_week)
    nxt = iso_week(today + dt.timedelta(days=7))
    n_exists, n_status = week_status(weeks_dir, nxt)
    if not exists:
        if today.isoweekday() == 7 and n_exists:
            say(f"This week ({this_week}): no plan, last day; next week is planned")
        elif just_onboarded(cfg, today):
            say(f"This week ({this_week}): no plan; onboarding just finished, week 1 is the first planned week")
        else:
            say(f"This week ({this_week}): NO PLAN -> run the weekly plan ritual (life check, then the week)")
    else:
        if status not in ("confirmed", "done"):
            say(f"This week ({this_week}): {status or 'status unknown'} -> confirm it with the athlete before anything goes to the watch")
        page = weeks_dir / f"week-{this_week}.html"
        js = weeks_dir / f"{this_week}.json"
        if js.exists():
            if not page.exists():
                say(f"Week page missing -> python3 -I {SCRIPTS}/week_page.py {js.relative_to(ws.root)}")
            elif page.stat().st_mtime < js.stat().st_mtime:
                say("Week page older than the week JSON -> re-render it (week_page.py)")
    if n_exists:
        say(f"Next week ({nxt}): {n_status or 'status unknown'}")
    elif today.isoweekday() in (6, 7):  # the weekend before it; on Monday "next week" is a week away
        say(f"Next week ({nxt}): NO PLAN YET -> run the weekly plan ritual")
    else:
        say(f"Next week ({nxt}): not planned yet (due from Saturday)")

    season, season_problem = read_season(ws)
    if season_problem:
        say(season_problem)
    if season and season.get("blocks"):
        block_lines(season, today, say)
    else:
        block = ws.path("block")
        if block.exists():
            end = wsl.find_date(block.read_text(), "End")
            if end and end < today.isoformat():
                say(f"Block ended {end} -> run the BLOCK REVIEW before coaching from it")
            elif end:
                say(f"Current block ends {end}")
            else:
                say("Current block has no End date -> write the first block (or its End: line)")
    if season:
        race_lines(season, today, say)
    progress = ws.path("progress")
    if progress.exists():
        nt = wsl.find_date(progress.read_text(), "Next test")
        if nt and nt <= today.isoformat():
            say(f"Test due ({nt}) -> run the MONTHLY CHECKPOINT")
        elif nt:
            say(f"Next test: {nt}")
    decisions = ws.path("decisions")
    if decisions.exists():
        _h, rows = wsl.read_table(decisions.read_text())
        due = [r.get("ID", "?") for r in rows
               if r.get("Status", "").lower().startswith("active") or r.get("Status", "").lower().startswith("open")
               if re.match(r"\d{4}-\d{2}-\d{2}", r.get("Revisit", "")) and r["Revisit"] <= today.isoformat()]
        if due:
            say(f"Decisions due for revisit: {', '.join(due)}")
    readiness = ws.path("readiness")
    logged = readiness.exists() and any(r.get("Date") == today.isoformat()
                                        for r in wsl.read_table(readiness.read_text())[1])
    say("Readiness: logged today" if logged else "Readiness: not logged today -> run the check-in")
    if (cfg.get("storage") or {}).get("mode") == "workspace+ledger":
        ledger_lines(ws, today, say)
    from trends import brief_lines  # noqa: E402
    for line in brief_lines(ws, today):
        say(line)
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 2)[2],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace")
    ap.add_argument("--today", help="override today's date (YYYY-MM-DD); default: today in coach.json's athlete.timezone, "
                                    "else the system date. week_page.py and season_page.py use the same default and flag")
    a = ap.parse_args(argv)
    try:
        ws = wsl.Workspace(wsl.find(explicit=a.workspace))
    except wsl.WorkspaceError:
        print("## Session brief\nNo athlete workspace (coach.json) here -> new athlete: run onboarding "
              "(references/onboarding.md), which ends with coach_init.py. Chat mode: load the Ledger instead.")
        return 0
    try:
        today = dt.date.fromisoformat(a.today) if a.today else ws.today()
    except ValueError:
        print(f"error: --today {a.today!r} is not YYYY-MM-DD", file=sys.stderr)
        return 2
    print(brief(ws, today))
    return 0


if __name__ == "__main__":
    sys.exit(main())
