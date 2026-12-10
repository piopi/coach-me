#!/usr/bin/env python3
"""Change an athlete workspace's settings and close blocks, without hand-editing JSON.

    python3 -I scripts/workspace_tool.py set KEY=VALUE [KEY=VALUE ...]
    python3 -I scripts/workspace_tool.py close-block --result hit|partial|missed|cut [--end DATE] [--note TEXT]
    python3 -I scripts/workspace_tool.py card-sync
    python3 -I scripts/workspace_tool.py fold
    python3 -I scripts/workspace_tool.py status

set          writes known coach.json keys (dotted), all or nothing; prints old -> new for each.
             Keys and values:
               onboarding.status        in_progress | complete
               onboarding.last_step     0-9 (last completed onboarding step)
               storage.mode             workspace | workspace+ledger
               storage.location         where the coaching folder lives, <place>:<path>: local:<dir>/,
                                        google-drive:coach-me/, onedrive:coach-me/, dropbox:coach-me/, ...
               storage.sheet            the Sheet log's name and place, e.g. google-sheets:Coach Me log; none
               storage.ledger_path      where the chat copy of the Ledger lives (a file, or a folder of
                                        athlete-ledger-*.json, e.g. a synced Drive folder); null clears it
               method.name              a file name in references/methods/ (without .md)
               method.variant           a named variant of the method, e.g. strict-polarized (80-20.md,
                                        Intensity distribution); empty clears it. Shown on the card's
                                        Method line: "80-20 (strict-polarized)"
               method.chosen_by         athlete | coach
               method.why               one line: why this method for this athlete
               method.adopted_on        YYYY-MM-DD
               connector.primary        strava | garmin | coros | ... (as coach_init.py --connector)
               connector.watch_push     true | false
               athlete.name / athlete.units (metric | imperial) / athlete.timezone (IANA name)
               modules                  comma list of road, trail, triathlon, bike, swim, strength
               history.synced_through   YYYY-MM-DD: synced history is in data/history/ up to this day;
                                        session start pulls only newer activities
             Setting any onboarding.* key also stamps onboarding.updated_at. coach.json is the home of the
             setup facts; setting connector.primary, storage.location, storage.sheet, athlete.units,
             athlete.timezone, method.name or method.variant also rewrites that line of coach-card.md's Setup section.
card-sync    makes coach-card.md agree with coach.json: creates it from the template when missing (Bio,
             Preferences, Personal rules and What works for me left for the coach to fill), adds any
             template section an older card lacks, then rewrites its Setup lines from coach.json. Prints
             each section added and each line it changed.
fold         moves the readiness and decision rows a chat session wrote into daily log files (sections
             "## Readiness" and "## Decisions" in data/training-log/YYYY/MM/YYYY-MM-DD.md) into
             data/readiness-log.md (by date) and data/decisions-log.md (by ID), then removes those sections.
             A day-file row replaces a log row with the same date or ID (it is the newer one). A table whose
             headers differ from the log's is left in place and reported.
close-block  closes the current block at its block review (or cuts it mid-block): moves
             data/plans/block-current.md to data/plans/blocks/<id>.md, leaves an empty block-current.md
             for the next block, and in data/plans/season.json (the home of blocks) sets the block's
             status (done, or cut), exit_result ("<result>" or "<result>: <note>") and end. --end is the
             last day trained in it (default: the block's planned end, or today if that is later than
             today; a block is never backdated past its planned end). The season.md row follows.
status       prints onboarding, storage and Ledger state, connector, method, schema version, the
             card's state and the current block from season.json.

The workspace is found from --workspace, $COACH_WORKSPACE or the nearest coach.json above cwd.
Exit codes: 0 done, 1 refused (nothing to close, target file exists, season.json unreadable),
2 bad usage, unknown key or bad value (nothing written), no workspace.
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # keep the skill folder free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
from coachlib import TEMPLATES  # noqa: E402
from coachlib import season_model as sm  # noqa: E402
from coachlib import workspace as wsl  # noqa: E402
import coach_init  # noqa: E402  (one home for the connector, module and storage choices)


def _date(v):
    try:
        dt.date.fromisoformat(v)
    except ValueError:
        raise ValueError("needs a date YYYY-MM-DD")
    return v


def _choice(*allowed):
    def parse(v):
        if v not in allowed:
            raise ValueError(f"must be one of {', '.join(allowed)}")
        return v
    return parse


def _text(v):
    if not v.strip():
        raise ValueError("must not be empty")
    return v.strip()


def _nullable_text(v):
    return None if v.strip().lower() in ("", "null", "none") else v.strip()


def _step(v):
    if not re.fullmatch(r"\d", v):
        raise ValueError("must be a step number 0-9")
    return int(v)


def _bool(v):
    if v.lower() not in ("true", "false"):
        raise ValueError("must be true or false")
    return v.lower() == "true"


def _tz(v):
    try:
        from zoneinfo import ZoneInfo
        ZoneInfo(v)
    except Exception:
        raise ValueError("must be an IANA timezone like Europe/London")
    return v


def _modules(v):
    items = [x.strip() for x in v.split(",") if x.strip()]
    bad = [x for x in items if x not in coach_init.MODULES]
    if bad:
        raise ValueError(f"unknown {', '.join(bad)} (choose from {', '.join(coach_init.MODULES)})")
    return items


def _location(v):
    v = v.strip()
    if not coach_init.LOCATION_RE.fullmatch(v):
        raise ValueError("is <place>:<path>, e.g. local:/Users/sam/coach-me/ or google-drive:coach-me/")
    return v


def _sheet(v):
    return v.strip() or "none"


def _method(v):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", v):
        raise ValueError("is a method file name like default-pyramidal or 80-20")
    return v


def _variant(v):
    v = v.strip()
    if v and not re.fullmatch(r"[a-z0-9][a-z0-9-]*", v):
        raise ValueError("is a short slug like strict-polarized (empty clears it)")
    return v or None


KEYS = {
    "onboarding.status": _choice("in_progress", "complete"),
    "onboarding.last_step": _step,
    "storage.mode": _choice(*coach_init.STORAGE),
    "storage.location": _location,
    "storage.sheet": _sheet,
    "storage.ledger_path": _nullable_text,
    "method.name": _method,
    "method.variant": _variant,
    "method.chosen_by": _choice("athlete", "coach"),
    "method.why": _text,
    "method.adopted_on": _date,
    "connector.primary": _choice(*coach_init.CONNECTORS),
    "connector.watch_push": _bool,
    "athlete.name": _text,
    "athlete.units": _choice("metric", "imperial"),
    "athlete.timezone": _tz,
    "modules": _modules,
    "history.synced_through": _date,
}


def now_iso():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def config_path(ws):
    return ws.root / wsl.CONFIG


def write_config(ws, cfg):
    config_path(ws).write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")


def cmd_set(ws, pairs):
    changes, problems = [], []
    for pair in pairs:
        if "=" not in pair:
            problems.append(f"{pair!r}: write KEY=VALUE, e.g. onboarding.status=complete")
            continue
        key, raw = pair.split("=", 1)
        key = key.strip()
        if key not in KEYS:
            problems.append(f"{key}: unknown key (known: {', '.join(KEYS)})")
            continue
        try:
            changes.append((key, KEYS[key](raw)))
        except ValueError as e:
            problems.append(f"{key}={raw}: {e}")
    if problems:
        for p in problems:
            print(f"error: {p}", file=sys.stderr)
        print("nothing was written", file=sys.stderr)
        return 2
    cfg = json.loads(config_path(ws).read_text())
    for key, value in changes:
        section, _, leaf = key.partition(".")
        if not leaf:
            old = cfg.get(section)
            cfg[section] = value
        else:
            node = cfg.setdefault(section, {})
            old = node.get(leaf)
            node[leaf] = value
        print(f"{key}: {json.dumps(old) if not isinstance(old, str) else old} -> "
              f"{json.dumps(value) if not isinstance(value, str) else value}")
    if any(k.startswith("onboarding.") for k, _ in changes):
        cfg.setdefault("onboarding", {})["updated_at"] = now_iso()
    write_config(ws, cfg)
    mirrored = {key for _label, key in wsl.CARD_SETUP} | wsl.CARD_SETUP_ALSO
    if any(k in mirrored for k, _ in changes):
        card = ws.path("card")
        if card.exists():
            text, card_changes = wsl.sync_card_setup(card.read_text(), cfg)
            if card_changes:
                card.write_text(text)
            for label, _old, new in card_changes:
                print(f"{card.name}: Setup {label} -> {new}")
        else:
            print(f"note: no {card.name}; workspace_tool.py card-sync creates it from coach.json")
    return 0


# ---------- coach card ----------

def cmd_card_sync(ws):
    card = ws.path("card")
    cfg = json.loads(config_path(ws).read_text())
    if card.exists():
        text = card.read_text()
    else:
        text = (TEMPLATES / "workspace" / "coach-card.md").read_text()
        name = (cfg.get("athlete") or {}).get("name") or ""
        text = text.replace("{{athlete_name}}", name)
        text = re.sub(r"\{\{\w+\}\}", "", text)
        print(f"created {card.relative_to(ws.root)} from the template; fill Bio, Preferences and Personal rules")
    text_in = text
    text, added = wsl.add_missing_card_sections(text, (TEMPLATES / "workspace" / "coach-card.md").read_text())
    for title in added:
        print(f"added section: {title}")
    new, changes = wsl.sync_card_setup(text, cfg)
    if new != text_in or not card.exists():
        card.write_text(new)
    for label, old, value in changes:
        print(f"Setup {label}: {old or '(empty)'} -> {value}")
    if not changes:
        print("card Setup already matches coach.json")
    return 0


# ---------- day rows ----------

def _merge_rows(log_path, kind, key, rows_in, headers_in):
    t = log_path.read_text()
    headers, rows = wsl.read_table(t, key)
    if headers and [h.lower() for h in headers] != [h.lower() for h in headers_in]:
        return None
    if not headers:
        headers = headers_in
    by = {r.get(key): r for r in rows if r.get(key)}
    order = [r.get(key) for r in rows if r.get(key)]
    for r in rows_in:
        k = r.get(headers_in[0])
        if not k:
            continue
        if k not in by:
            order.append(k)
        by[k] = dict(zip(headers, (r.get(h, "") for h in headers_in)))
    if kind == "Readiness":
        order = sorted(order)
    log_path.write_text(wsl.replace_table(t, headers, [by[k] for k in order], key))
    return len(rows_in)


def cmd_fold(ws):
    targets = {"Readiness": (ws.path("readiness"), "Date"), "Decisions": (ws.path("decisions"), "ID")}
    moved, left = 0, []
    for p in ws.logs():
        text = p.read_text()
        found = wsl.day_row_sections(text)
        if not found:
            continue
        keep = text
        for kind, m in reversed(found):
            log_path, key = targets[kind]
            headers, rows = wsl.read_table(m.group(2))
            if not log_path.exists() or not headers or headers[0].lower() != key.lower():
                left.append(f"{p.relative_to(ws.root)}: {kind} table must start with a {key} column")
                continue
            n = _merge_rows(log_path, kind, key, rows, headers)
            if n is None:
                left.append(f"{p.relative_to(ws.root)}: {kind} headers differ from {log_path.name}; left in place")
                continue
            moved += n
            keep = keep[:m.start()] + keep[m.end():]
        if keep != text:
            p.write_text(re.sub(r"\n{3,}", "\n\n", keep).rstrip("\n") + "\n")
    for line in left:
        print(f"warning: {line}", file=sys.stderr)
    print(f"folded {moved} row(s) into the readiness and decisions logs" if moved else "nothing to fold")
    return 1 if left else 0


# ---------- blocks ----------

def read_season(ws):
    p = ws.path("season_json")
    if not p.exists():
        return None
    return json.loads(p.read_text())


def active_block(season, today):
    """The block season.json marks active, else the non-planned block whose dates hold today."""
    blocks = (season or {}).get("blocks", [])
    act = [b for b in blocks if b.get("status") == "active"]
    if act:
        return act[0]
    for b in blocks:
        if b.get("status") not in ("planned",) + sm.BLOCK_CLOSED and b.get("start", "") <= today.isoformat() <= b.get("end", ""):
            return b
    return None


def cmd_close_block(ws, result, end, note, today):
    block_md = ws.path("block")
    text = block_md.read_text() if block_md.exists() else ""
    fields = wsl.bullet_fields(text)
    bid = fields.get("ID", "").strip()
    if not bid:
        print(f"refused: {block_md.relative_to(ws.root)} has no block ID (- **ID:** ...); there is no current block to close",
              file=sys.stderr)
        return 1
    dest = ws.path("block").parent / "blocks" / f"{bid}.md"
    if dest.exists():
        print(f"refused: {dest.relative_to(ws.root)} already exists; rename it or fix the block ID first", file=sys.stderr)
        return 1
    try:
        season = read_season(ws)
    except json.JSONDecodeError as e:
        print(f"refused: {ws.path('season_json').relative_to(ws.root)} is not valid JSON ({e.msg}); fix it first", file=sys.stderr)
        return 1
    blk = next((b for b in (season or {}).get("blocks", []) if b.get("id") == bid), None)
    planned_end = (blk or {}).get("end") or fields.get("End", "").strip() or None
    start = (blk or {}).get("start") or fields.get("Start", "").strip() or None
    if end is None:
        end = min(x for x in (planned_end, today.isoformat()) if x)
    if start and end < start:
        print(f"error: --end {end} is before the block's start {start}", file=sys.stderr)
        return 2
    status = "cut" if result == "cut" else "done"
    exit_result = f"{result}: {note}" if note else result
    if len(exit_result) > 200:
        print("error: --note is too long; the exit result holds 200 characters", file=sys.stderr)
        return 2
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text)
    block_md.write_text((TEMPLATES / "workspace" / "data" / "plans" / "block-current.md").read_text())
    print(f"moved {block_md.relative_to(ws.root)} -> {dest.relative_to(ws.root)}; block-current.md is empty for the next block")
    if blk is not None:
        blk.update(status=status, exit_result=exit_result, end=end)
        ws.path("season_json").write_text(json.dumps(season, indent=2, ensure_ascii=False) + "\n")
        print(f"season.json: block {bid} {status} ({exit_result}), ends {end}")
    elif season is None:
        print("warning: no season.json; write the block there (status, exit_result, end): it is the home of blocks",
              file=sys.stderr)
    else:
        print(f"warning: season.json has no block '{bid}'; add it with status {status}, exit_result and end",
              file=sys.stderr)
    sp = ws.path("season")
    if sp.exists():
        st = sp.read_text()
        headers, rows = wsl.read_table(st, "ID")
        hit = [r for r in rows if r.get("ID") == bid]
        if hit:
            for r in hit:
                r.update({"End": end, "Status": status, "Exit result": exit_result})
            sp.write_text(wsl.replace_table(st, headers, rows, "ID"))
    print("next: write the next block (block-current.md and its season.json entry) starting the day after; "
          "a block that ended while they kept training: the next one starts today")
    return 0


def cmd_status(ws, today):
    cfg = ws.config
    ob = cfg.get("onboarding", {})
    st = cfg.get("storage", {})
    led = cfg.get("ledger", {})
    out = [f"Workspace: {ws.root}",
           f"Schema version: {cfg.get('schema_version', 'missing')}"
           + ("" if cfg.get("schema_version") == wsl.SCHEMA_VERSION else f" (this skill writes {wsl.SCHEMA_VERSION})"),
           f"Onboarding: {ob.get('status', 'unknown')} (last step {ob.get('last_step', '?')}, updated {ob.get('updated_at') or 'never'})",
           f"Storage: {st.get('mode', 'workspace')}" + (f", ledger at {st['ledger_path']}" if st.get("ledger_path") else ""),
           f"Ledger: rev {led.get('rev', 0)}, last export {led.get('last_export') or 'never'}, "
           f"last import {led.get('last_import') or 'never'}",
           f"Storage location: {st.get('location') or 'not set'}; Sheet log: {st.get('sheet') or 'none'}",
           f"Connector: {cfg.get('connector', {}).get('primary', 'none')}"
           + (", pushes to the watch" if cfg.get("connector", {}).get("watch_push") else ""),
           f"Method: {cfg.get('method', {}).get('name') or 'not chosen'}"
           + (f" (since {cfg['method']['adopted_on']})" if cfg.get("method", {}).get("adopted_on") else "")]
    card = ws.path("card")
    if card.exists():
        empty, mismatch, n = wsl.card_report(card.read_text(), cfg)
        out.append(f"Card: {card.name}, {n} lines" + (f"; Setup empty: {', '.join(empty)}" if empty else "")
                   + (f"; Setup differs from coach.json: {', '.join(m[0] for m in mismatch)}" if mismatch else ""))
    else:
        out.append(f"Card: no {card.name} (workspace_tool.py card-sync creates it)")
    if cfg.get("history", {}).get("synced_through"):
        out.append(f"History synced through: {cfg['history']['synced_through']}")
    try:
        season = read_season(ws)
        if season is None:
            out.append("Block: no season.json")
        else:
            b = active_block(season, today)
            out.append(f"Block: {b['id']} {b.get('name', '')} ({b.get('status') or 'no status'}, {b.get('start')} to {b.get('end')})"
                       if b else "Block: no active block in season.json")
    except json.JSONDecodeError:
        out.append("Block: season.json is not valid JSON")
    print("\n".join(out))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 2)[2],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--workspace")
    common.add_argument("--today", help="override today's date (YYYY-MM-DD)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("set", parents=[common], help="change coach.json keys: KEY=VALUE ...")
    p.add_argument("pairs", nargs="+", metavar="KEY=VALUE")
    p = sub.add_parser("close-block", parents=[common], help="archive the current block and score it in season.json")
    p.add_argument("--result", required=True, choices=sm.EXIT_RESULTS, help="how the exit criteria came out; cut = stopped early")
    p.add_argument("--end", help="last day of the block, YYYY-MM-DD (default: its planned end, or today if earlier)")
    p.add_argument("--note", help="one line on what the exit criteria showed, or why it was cut")
    sub.add_parser("card-sync", parents=[common], help="create coach-card.md if missing and mirror coach.json into its Setup")
    sub.add_parser("fold", parents=[common], help="move day-file readiness and decision rows into their logs")
    sub.add_parser("status", parents=[common], help="onboarding, storage, Ledger, method and current block")
    a = ap.parse_args(argv)
    for flag in ("today", "end"):
        v = getattr(a, flag, None)
        if v:
            try:
                dt.date.fromisoformat(v)
            except ValueError:
                print(f"error: --{flag} {v!r} is not YYYY-MM-DD", file=sys.stderr)
                return 2
    try:
        ws = wsl.Workspace(wsl.find(explicit=a.workspace))
    except wsl.WorkspaceError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    today = dt.date.fromisoformat(a.today) if a.today else ws.today()
    if a.cmd == "set":
        return cmd_set(ws, a.pairs)
    if a.cmd == "card-sync":
        return cmd_card_sync(ws)
    if a.cmd == "fold":
        return cmd_fold(ws)
    if a.cmd == "close-block":
        return cmd_close_block(ws, a.result, a.end, a.note, today)
    return cmd_status(ws, today)


if __name__ == "__main__":
    sys.exit(main())
