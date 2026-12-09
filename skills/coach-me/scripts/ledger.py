#!/usr/bin/env python3
"""Athlete Ledger: move an athlete between a workspace and web chats (references/storage/ledger.md).

    python3 -I scripts/ledger.py export [--out FILE] [--as-of YYYY-MM-DD] [--no-sync]
    python3 -I scripts/ledger.py import FILE [--force]
    python3 -I scripts/ledger.py validate FILE
    python3 -I scripts/ledger.py compact FILE [--as-of YYYY-MM-DD]
    python3 -I scripts/ledger.py export-log --out DIR [--as-of YYYY-MM-DD]

export   builds the Ledger from the workspace (one home per fact, references/storage/index.md),
         compacts and validates it, bumps rev in coach.json and writes
         athlete-ledger-<YYYY-MM-DD>-r<rev>.json in the workspace root (or FILE).
         Side effect: first it syncs the race copies in data/plans/season.json from
         data/athlete/goals.md, their home: Dream / Target / Floor, odds and checkpoints only, and
         says so on stderr ("synced: ..."). The race keeps its own name, date, priority, sport and
         distance (filled from the goal only when missing). --no-sync leaves season.json alone.
import   validates FILE, merges it into the workspace (straight update or fork merge: lists union by
         id, single sections last-writer-wins on _updated_at, health cautious-wins), rewrites the
         changed markdown, records the merged rev in coach.json, logs the import in decisions-log.md
         and prints every conflict. Refuses a Ledger of a different athlete (ledger_id) unless --force.
         Readiness check-in items written as strings ("4", "3 (calf)") are stored as ints 1-5.
         coach.json then holds rev = the new rev and parent_rev = the rev it came from (straight:
         the Ledger's parent_rev; fork: the larger of the two revs). Exporting and importing back
         into an unchanged workspace rewrites every record byte for byte (tests/test_roundtrip.py).
validate checks FILE against schemas/athlete-ledger.schema.json, the week shape, unique ids, rev
         order, secrets and the size cap; prints each problem with its JSON path.
compact  runs the compaction pass in place (target 40 KB minified, hard cap 60 KB).
export-log writes the workspace's full history as DIR/activities.csv (every daily-log activity) and
         DIR/readiness.csv (every readiness row), with the Sheet log's exact headers
         (references/storage/chat-stores.md, Sheet log), so an athlete moving to chat can import
         their whole history into the Sheet. Writes nothing else and leaves rev alone.

The workspace is found from --workspace, $COACH_WORKSPACE or the nearest coach.json above cwd.
Exit codes: 0 ok, 1 problems (invalid, over the cap, refused import), 2 usage or no workspace.
"""
import argparse
import copy
import csv
import datetime as dt
import json
import re
import sys
import uuid
from pathlib import Path

sys.dont_write_bytecode = True  # keep the skill folder free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
from coachlib import week_model as wm  # noqa: E402
from coachlib import workspace as wsl  # noqa: E402
from coachlib import ledger_map as lm  # noqa: E402
from coachlib import season_model as sm  # noqa: E402
from coachlib.jsonschema_lite import validate as schema_validate  # noqa: E402

SCHEMA_VERSION = wsl.SCHEMA_VERSION  # 1.1: season id/year/objective/calendar, block phase/emphasis, races, readiness context; 1.2: card
TARGET_BYTES = 40 * 1024
CAP_BYTES = 60 * 1024
SINGLE = ["onboarding", "profile", "schedule", "connectors", "method", "zones", "season", "block_current",
          "week_current", "week_next", "portrait", "card", "summaries", "load"]
SECRET_RE = re.compile(r"(access_token|refresh_token|api[_-]?key|password|client_secret|bearer\s+[a-z0-9._-]{12,}|"
                       r"authorization:)", re.I)


def now_iso():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def size(ledger):
    return len(json.dumps(ledger, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))


def load_schema():
    return json.loads((Path(__file__).resolve().parent.parent / "schemas" / "athlete-ledger.schema.json").read_text())


# ---------- validate ----------

def validate(L):
    """Return (errors, warnings)."""
    errors = schema_validate(L, load_schema())
    warnings = []
    if errors:
        return errors, warnings
    if L["parent_rev"] is not None and L["parent_rev"] > L["rev"]:
        errors.append(f"$.parent_rev: {L['parent_rev']} is above rev {L['rev']}")
    major = L["schema_version"].split(".")[0]
    if major != SCHEMA_VERSION.split(".")[0]:
        errors.append(f"$.schema_version: {L['schema_version']} needs a migration to {SCHEMA_VERSION}")
    for slot in ("week_current", "week_next"):
        s = L[slot]
        if s:
            werr, _ = wm.check(s["week"])
            errors += [f"$.{slot}.week{e[1:]}" for e in werr]
            if s["id"] != f"wk_{s['week'].get('week')}":
                errors.append(f"$.{slot}.id: {s['id']} does not match week {s['week'].get('week')}")
    for path, items, key in (("goals", L["goals"], "id"), ("activities.recent", L["activities"]["recent"], "id"),
                             ("readiness.recent", L["readiness"]["recent"], "date"),
                             ("decisions", L["decisions"]["open"] + L["decisions"]["closed_recent"], "id"),
                             ("progress.markers", L["progress"]["markers"], "id"),
                             ("activities.weekly_rollups", L["activities"]["weekly_rollups"], "week_id"),
                             ("races", L.get("races", []), "id")):
        seen = set()
        for it in items:
            if it[key] in seen:
                errors.append(f"$.{path}: duplicate {key} {it[key]!r}")
            seen.add(it[key])
    for i, r in enumerate(L.get("races", [])):
        if r.get("plan"):
            perr, _ = sm.check_race(r["plan"])
            errors += [f"$.races[{i}].plan{e[1:]}" for e in perr]
    goal_ids = {g["id"] for g in L["goals"]}
    for i, gid in enumerate(L["season"].get("calendar", [])):
        if gid not in goal_ids:
            errors.append(f"$.season.calendar[{i}]: '{gid}' is not a goal id; every race on the calendar is a goal")
    race_ids = {r["id"] for r in L.get("races", [])}
    for gid in L["season"].get("calendar", []):
        if gid not in race_ids:
            warnings.append(f"$.races: no item for calendar race '{gid}'; it has no status or plan yet")
    text = json.dumps(L, ensure_ascii=False)
    if m := SECRET_RE.search(text):
        errors.append(f"$: looks like a credential ({m.group(0)[:20]}...); the Ledger never holds tokens or passwords")
    n = size(L)
    if n > CAP_BYTES:
        errors.append(f"$: {n} bytes minified, over the {CAP_BYTES} byte cap; run ledger.py compact")
    elif n > TARGET_BYTES:
        warnings.append(f"$: {n} bytes minified, over the {TARGET_BYTES} byte target; compaction will shorten it")
    return errors, warnings


# ---------- compact ----------

def compact(L, as_of):
    """Apply the compaction rules in place. Returns a list of what was done."""
    done = []
    gone = [r for r in L.get("races", []) if r["status"] in sm.DONE_STATUS and r.get("plan")]
    for r in gone:  # completed races keep their result and autopsy; the race-day plan stays in the workspace
        r["plan"] = None
    if gone:
        done.append(f"compacted {len(gone)} completed races to result and autopsy")
    A = L["activities"]
    cutoff = (as_of - dt.timedelta(days=lm.RECENT_DAYS)).isoformat()
    old = [a for a in A["recent"] if a["date"] <= cutoff]
    if old:
        A["recent"] = [a for a in A["recent"] if a["date"] > cutoff]
        weeks = {r["week_id"]: r for r in A["weekly_rollups"]}
        for a in old:
            wid = lm.iso_week(dt.date.fromisoformat(a["date"]))
            r = weeks.setdefault(wid, {"week_id": wid, "by_sport": {}, "sessions": 0, "key_session_ids": [], "best_score": None})
            r["by_sport"] = lm.add_by(r["by_sport"], lm.agg([a]))
            r["sessions"] = (r.get("sessions") or 0) + 1
            if a.get("score_1to10") is not None:
                r["best_score"] = max(r.get("best_score") or 0, a["score_1to10"])
        A["weekly_rollups"] = [weeks[k] for k in sorted(weeks)]
        done.append(f"folded {len(old)} activities older than {lm.RECENT_DAYS} days into weekly rollups")
    first_week = lm.iso_week(lm.monday(as_of) - dt.timedelta(weeks=lm.LOAD_WEEKS - 1))
    stale = [r for r in A["weekly_rollups"] if r["week_id"] < first_week]
    if stale:
        months = {r["month"]: r for r in A["monthly_rollups"]}
        for r in stale:
            y, w = r["week_id"].split("-W")
            mon = dt.date.fromisocalendar(int(y), int(w), 1).isoformat()[:7]
            m = months.setdefault(mon, {"month": mon, "by_sport": {}, "sessions": 0})
            m["by_sport"] = lm.add_by(m["by_sport"], r["by_sport"])
            m["sessions"] = (m.get("sessions") or 0) + (r.get("sessions") or 0)
        A["weekly_rollups"] = [r for r in A["weekly_rollups"] if r["week_id"] >= first_week]
        A["monthly_rollups"] = [months[k] for k in sorted(months)]
        done.append(f"folded {len(stale)} weekly rollups older than {lm.LOAD_WEEKS} weeks into monthly rollups")
    L["load"]["weekly"] = sorted(L["load"]["weekly"], key=lambda r: r["week_id"])[-lm.LOAD_WEEKS:]

    R = L["readiness"]
    keep = [r for r in R["recent"] if r["date"] > cutoff]
    if len(keep) != len(R["recent"]):
        done.append(f"dropped {len(R['recent']) - len(keep)} readiness rows older than {lm.RECENT_DAYS} days")
        R["recent"] = keep  # readiness.baselines is kept as is: a 60-day value set at onboarding or a checkpoint

    D = L["decisions"]
    D["closed_recent"].sort(key=lambda d: (d.get("date") or "", d["id"]))
    if len(D["closed_recent"]) > 20:
        gone = D["closed_recent"][:-20]
        D["closed_recent"] = D["closed_recent"][-20:]
        note = f"{len(gone)} closed decisions archived ({gone[0].get('date') or '?'} to {gone[-1].get('date') or '?'})."
        D["archive_summary"] = f"{D['archive_summary']} {note}" if D.get("archive_summary") else note
        done.append(f"archived {len(gone)} closed decisions")

    trimmed = 0
    for lin in (L.get("block_current") or {}).get("anchor_lineages", []):
        hist = sorted(lin.get("history", []), key=lambda h: h["date"])
        if len(hist) > lm.LINEAGE_HISTORY_KEEP:
            trimmed += len(hist) - lm.LINEAGE_HISTORY_KEEP
        if "history" in lin:
            lin["history"] = hist[-lm.LINEAGE_HISTORY_KEEP:]
    if trimmed:
        done.append(f"kept the last {lm.LINEAGE_HISTORY_KEEP} instances per lineage ({trimmed} older ones stay in the block file)")

    L["zones"]["reanchor_history"] = L["zones"]["reanchor_history"][-5:]
    L["progress"]["wins"] = L["progress"]["wins"][-20:]
    L["conflicts"] = L["conflicts"][-10:]

    if size(L) > TARGET_BYTES:
        blocks = L["season"]["blocks"]
        cur = next((i for i, b in enumerate(blocks) if b["id"] == L["block_current"].get("id")), None)
        if cur is not None and cur > 1:
            for b in blocks[:cur - 1]:
                b["purpose"], b["exit_criteria"], b["status"] = None, [], b.get("status")
            done.append(f"shrank {cur - 1} past blocks")
    if size(L) > TARGET_BYTES:
        n = _shorten(L, 200)
        if n:
            done.append(f"shortened {n} long text fields to 200 characters")
    if size(L) > TARGET_BYTES:
        n = _shorten(L, 100)
        if n:
            done.append(f"shortened {n} text fields to 100 characters")
    return done


PROTECTED = ("goals", "zones", "health", "week_current", "week_next", "races", "card")  # races: upcoming plans are never shortened


def _shorten(L, limit):
    count = 0

    def walk(x):
        nonlocal count
        if isinstance(x, dict):
            for k, v in x.items():
                if isinstance(v, str) and len(v) > limit and not k.startswith("_") and k not in ("id", "date", "updated_at"):
                    x[k] = v[:limit - 1].rstrip() + "…"
                    count += 1
                else:
                    walk(v)
        elif isinstance(x, list):
            for i, v in enumerate(x):
                if isinstance(v, str) and len(v) > limit:
                    x[i] = v[:limit - 1].rstrip() + "…"
                    count += 1
                else:
                    walk(v)
    for key in L:
        if key not in PROTECTED and key not in ("decisions",) and isinstance(L[key], (dict, list)):
            walk(L[key])
    walk(L["decisions"]["closed_recent"])
    for d in L["decisions"]["open"]:  # open decisions are kept, but their data notes may shorten
        if isinstance(d.get("data"), str) and len(d["data"]) > limit:
            d["data"] = d["data"][:limit - 1].rstrip() + "…"
            count += 1
    return count


# ---------- export ----------

def build(ws, as_of):
    sections = lm.read_workspace(ws, as_of)
    for w in sections.pop("_warnings", []):
        print(f"warning: {w}", file=sys.stderr)
    led = ws.config.get("ledger", {})
    created = ws.config.get("created") or as_of.isoformat()
    L = {"schema_version": SCHEMA_VERSION, "ledger_id": led.get("ledger_id") or str(uuid.uuid4()),
         "created_at": created if "T" in created else f"{created}T00:00:00+00:00",
         "rev": int(led.get("rev", 0)), "parent_rev": led.get("parent_rev"), "updated_at": now_iso(),
         "updated_by": "workspace/ledger.py"}
    L.update(sections)
    return L


def cmd_export(ws, out, as_of, sync=True):
    if sync and lm.sync_season_json(ws, lm.read_goals(ws)):
        print(f"synced: race tiers and checkpoints in {ws.path('season_json').name} rewritten from Goals", file=sys.stderr)
    L = build(ws, as_of)
    done = compact(L, as_of)
    old_rev = L["rev"]
    L["parent_rev"], L["rev"] = old_rev, old_rev + 1
    errors, warnings = validate(L)
    if errors:
        for e in errors:
            print(e, file=sys.stderr)
        print("FIX: the workspace produced an invalid Ledger; fix the records named above (nothing was written)", file=sys.stderr)
        return 1
    path = Path(out) if out else ws.root / f"athlete-ledger-{as_of.isoformat()}-r{L['rev']}.json"
    path.write_text(json.dumps(L, indent=1, ensure_ascii=False) + "\n")
    cfg = json.loads((ws.root / wsl.CONFIG).read_text())
    cfg.setdefault("ledger", {}).update({"ledger_id": L["ledger_id"], "rev": L["rev"], "parent_rev": old_rev,
                                         "last_export": L["updated_at"]})
    (ws.root / wsl.CONFIG).write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    for d in done:
        print(f"compacted: {d}", file=sys.stderr)
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    print(f"{path} (rev {L['rev']}, {size(L)} bytes minified)")
    return 0


# ---------- export-log ----------

# The Sheet log's columns. Their one home is references/storage/chat-stores.md (Sheet log); tests/test_ledger.py
# fails when the two drift.
ACTIVITY_LOG_HEADERS = ["date", "activity_id", "source", "sport", "km", "moving_time", "avg_hr", "classification",
                        "quality_score", "rpe", "lineage_id", "key_note"]
READINESS_LOG_HEADERS = ["date", "sleep_hours", "sleep_score", "hrv", "rhr", "energy", "soreness", "stress_illness",
                         "call", "note"]


def activity_log_rows(ws, as_of):
    entries = [e for e in wsl.all_entries(ws) if e["activity_id"] and e["date"] and e["date"] <= as_of.isoformat()]
    per_day = {}
    for e in entries:
        per_day[e["date"]] = per_day.get(e["date"], 0) + 1
    by_date = {}  # a lineage instance on a day with one activity names that activity's lineage
    for lid, hist in lm.read_lineage_history(lm.read(ws.path("block"))).items():
        for h in hist:
            by_date.setdefault(h["date"], set()).add(lid)
    rows = []
    for e in sorted(entries, key=lambda e: (e["date"], e["activity_id"])):
        lineage = e.get("lineage")
        if not lineage and per_day[e["date"]] == 1 and len(by_date.get(e["date"], ())) == 1:
            lineage = next(iter(by_date[e["date"]]))
        rows.append({"date": e["date"], "activity_id": e["activity_id"], "source": e["source"], "sport": e["sport"] or "other",
                     "km": lm.fmt_g(e["distance_km"]) if e["distance_km"] is not None else "",
                     "moving_time": wsl.seconds_to_clock(e["moving_s"]) if e["moving_s"] is not None else "",
                     "avg_hr": e["avg_hr"] if e["avg_hr"] is not None else "", "classification": e["classification"] or "",
                     "quality_score": lm.fmt_g(e["score"]) if e["score"] is not None else "",
                     "rpe": lm.fmt_g(e["rpe"]) if e["rpe"] is not None else "", "lineage_id": lineage or "",
                     "key_note": lm.key_note(e["analysis"]) or ""})
    return rows


def readiness_log_rows(ws, as_of):
    rows = []
    for r in lm.read_readiness(ws, as_of, days=None)["recent"]:
        ctx = r.get("context") or {}
        out = {"date": r["date"], "call": r.get("call") or "", "note": r.get("note") or ""}
        for k in ("sleep_hours", "sleep_score", "hrv", "rhr"):  # measurements: the number only, so the Sheet can filter
            out[k] = lm.fmt_num(r.get(k)) if r.get(k) is not None else ""
        for k in lm.CHECKIN_KEYS:  # check-in items keep their words ("2 (calves)")
            out[k] = lm.join_cell(r.get(k), ctx.get(k))
        rows.append(out)
    return rows


def cmd_export_log(ws, out_dir, as_of):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, headers, rows in (("activities.csv", ACTIVITY_LOG_HEADERS, activity_log_rows(ws, as_of)),
                                ("readiness.csv", READINESS_LOG_HEADERS, readiness_log_rows(ws, as_of))):
        with open(out / name, "w", newline="", encoding="utf-8") as f:
            wr = csv.DictWriter(f, fieldnames=headers)
            wr.writeheader()
            wr.writerows(rows)
        print(f"{out / name} ({len(rows)} rows)")
    return 0


# ---------- merge / import ----------

def later(a, b):
    """True when timestamp a is later than b (None is oldest)."""
    return (a or "") > (b or "")


def merge_list(base, inc, key, base_ts, inc_ts, field, conflicts, at, inc_wins_ties):
    out = {x[key]: x for x in base}
    order = [x[key] for x in base]
    for x in inc:
        k = x[key]
        if k not in out:
            out[k] = x
            order.append(k)
            continue
        if out[k] == x:
            continue
        b_ts = out[k].get("updated_at") or base_ts
        i_ts = x.get("updated_at") or inc_ts
        take_inc = later(i_ts, b_ts) or (i_ts == b_ts and inc_wins_ties)
        kept, dropped = (x, out[k]) if take_inc else (out[k], x)
        conflicts.append({"at": at, "field": f"{field}[{k}]", "kept": _brief(kept), "dropped": _brief(dropped)})
        out[k] = kept
    return [out[k] for k in order]


def _brief(v):
    s = json.dumps(v, ensure_ascii=False)
    return v if len(s) <= 160 else s[:157] + "..."


def merge(base, inc, straight):
    """Merge incoming Ledger inc into base (built from the workspace). Returns (merged, conflicts)."""
    at = now_iso()
    conflicts = []
    M = copy.deepcopy(base)
    for sec in SINGLE:
        b, i = base.get(sec), inc.get(sec)
        if i == b or i is None and sec not in ("week_current", "week_next"):
            continue
        if sec in ("load",):
            continue  # derived from the logs; recomputed on the next export
        b_ts = (b or {}).get("_updated_at")
        i_ts = (i or {}).get("_updated_at")
        if straight or later(i_ts, b_ts) or b is None:
            M[sec] = copy.deepcopy(i)
            if b is not None and not straight:
                conflicts.append({"at": at, "field": sec, "kept": "ledger copy", "dropped": "workspace copy"})
        elif i is not None:
            conflicts.append({"at": at, "field": sec, "kept": "workspace copy", "dropped": "ledger copy"})
    # health: cautious wins, whatever the timestamps
    bh, ih = base["health"], inc["health"]
    H = copy.deepcopy(bh)
    ill_b, ill_i = bh["illness_now"], ih["illness_now"]
    if ill_i["value"] or ill_b["value"]:
        dates = [d for d in (ill_b.get("date") if ill_b["value"] else None, ill_i.get("date") if ill_i["value"] else None) if d]
        H["illness_now"] = {"value": True, "date": max(dates) if dates else None}
    H["injury_flags"] = sorted(set(bh["injury_flags"]) | set(ih["injury_flags"]), key=(bh["injury_flags"] + ih["injury_flags"]).index)
    conds = {c["id"]: c for c in bh["conditions"]}
    rank = {"active": 2, "prevention": 1, "history": 0}
    for c in ih["conditions"]:
        if c["id"] not in conds or rank[c["status"]] > rank[conds[c["id"]]["status"]]:
            conds[c["id"]] = c
    H["conditions"] = list(conds.values())
    meds = {m["name_or_class"]: m for m in bh["medications_affecting_training"]}
    for m in ih["medications_affecting_training"]:
        meds.setdefault(m["name_or_class"], m)
    H["medications_affecting_training"] = list(meds.values())
    H["_updated_at"] = max(bh.get("_updated_at") or "", ih.get("_updated_at") or "") or None
    M["health"] = H
    # lists with ids
    M["goals"] = merge_list(base["goals"], inc["goals"], "id", None, None, "goals", conflicts, at, True) if not straight else \
        copy.deepcopy(inc["goals"]) + [g for g in base["goals"] if g["id"] not in {x["id"] for x in inc["goals"]}]
    if straight:
        inc_ids = {x["id"] for x in inc.get("races", [])}
        M["races"] = copy.deepcopy(inc.get("races", [])) + [r for r in base.get("races", []) if r["id"] not in inc_ids]
    else:
        M["races"] = merge_list(base.get("races", []), inc.get("races", []), "id", base["season"].get("_updated_at"),
                                inc["season"].get("_updated_at"), "races", conflicts, at, False)
    for sec, sub, key in (("activities", "recent", "id"), ("readiness", "recent", "date"), ("progress", "markers", "id")):
        M[sec][sub] = merge_list(base[sec][sub], inc[sec][sub], key, base[sec].get("_updated_at"), inc[sec].get("_updated_at"),
                                 f"{sec}.{sub}", conflicts, at, straight)
    for sub in ("weekly_rollups", "monthly_rollups"):
        key = "week_id" if sub == "weekly_rollups" else "month"
        have = {x[key] for x in base["activities"][sub]}
        M["activities"][sub] = base["activities"][sub] + [x for x in inc["activities"][sub] if x[key] not in have]
    wins = {(w.get("date"), w["text"]) for w in base["progress"]["wins"]}
    M["progress"]["wins"] = base["progress"]["wins"] + [w for w in inc["progress"]["wins"] if (w.get("date"), w["text"]) not in wins]
    if straight or later(inc["progress"].get("_updated_at"), base["progress"].get("_updated_at")):
        M["progress"]["next_test"] = inc["progress"].get("next_test")
    if inc["progress"].get("year_over_year"):
        M["progress"]["year_over_year"] = merge_list(base["progress"].get("year_over_year", []), inc["progress"]["year_over_year"],
                                                     "marker", base["progress"].get("_updated_at"), inc["progress"].get("_updated_at"),
                                                     "progress.year_over_year", conflicts, at, straight)
    # baselines: the workspace's 60-day value when its log has enough nights, else the copy's stored value
    if base["readiness"]["baselines"].get("hrv_mean") is None and inc["readiness"].get("baselines", {}).get("hrv_mean") is not None:
        M["readiness"]["baselines"] = copy.deepcopy(inc["readiness"]["baselines"])
    # decisions: union by id; a decision closed in either copy stays closed when the closing is later
    dec_b = {d["id"]: d for d in base["decisions"]["open"] + base["decisions"]["closed_recent"]}
    dec_i = {d["id"]: d for d in inc["decisions"]["open"] + inc["decisions"]["closed_recent"]}
    merged = merge_list(list(dec_b.values()), list(dec_i.values()), "id", base["decisions"].get("_updated_at"),
                        inc["decisions"].get("_updated_at"), "decisions", conflicts, at, straight)
    M["decisions"]["open"] = [d for d in merged if (d.get("status") or "").lower() in lm.OPEN_STATUS]
    M["decisions"]["closed_recent"] = [d for d in merged if (d.get("status") or "").lower() not in lm.OPEN_STATUS]
    M["decisions"]["archive_summary"] = inc["decisions"].get("archive_summary") or base["decisions"].get("archive_summary")
    M["conflicts"] = (base.get("conflicts", []) + conflicts)[-10:]
    return M, conflicts


def cmd_import(ws, file, force, as_of):
    try:
        inc = json.loads(Path(file).read_text())
    except (OSError, json.JSONDecodeError) as e:
        print(f"error: cannot read {file}: {e}", file=sys.stderr)
        return 1
    errors, _w = validate(inc)
    if errors:
        for e in errors:
            print(e, file=sys.stderr)
        print(f"refused: {file} is not a valid Ledger; nothing was changed", file=sys.stderr)
        return 1
    lm.normalize_readiness(inc["readiness"]["recent"])
    led = ws.config.get("ledger", {})
    ws_rev, ws_id = int(led.get("rev", 0)), led.get("ledger_id")
    has_history = ws_rev > 0 or any(True for _ in ws.logs())
    if ws_id and ws_id != inc["ledger_id"] and has_history and not force:
        print(f"refused: {file} belongs to another athlete record (ledger_id {inc['ledger_id']}, this workspace "
              f"{ws_id}); pass --force only if this really is the same athlete", file=sys.stderr)
        return 1
    straight = inc["parent_rev"] == ws_rev or not has_history
    if inc["rev"] <= ws_rev and inc["ledger_id"] == ws_id and has_history and not straight:
        print(f"note: the Ledger (rev {inc['rev']}) is not newer than this workspace (rev {ws_rev}); merging as a fork",
              file=sys.stderr)
    base = build(ws, as_of)
    merged, conflicts = merge(base, inc, straight)
    merged["created_at"] = min(base["created_at"], inc["created_at"]) if has_history else inc["created_at"]
    # straight: the Ledger's rev, derived from this workspace's rev; fork: max + 1, derived from the max (ledger.md, Merge)
    new_rev = inc["rev"] if straight else max(ws_rev, inc["rev"]) + 1
    parent = (inc["parent_rev"] if inc["parent_rev"] is not None else ws_rev) if straight else max(ws_rev, inc["rev"])
    changed = lm.write_workspace(ws, merged, {"ledger_id": inc["ledger_id"], "rev": new_rev, "parent_rev": parent,
                                              "last_import": now_iso()})
    # log the import as a closed decision
    dpath = ws.path("decisions")
    t = lm.base_text(ws, "decisions")
    rows = [r for r in lm.table(t, "ID") if r.get("Decision")]
    today = as_of.isoformat()
    n = 1 + sum(1 for r in rows if r.get("ID", "").startswith(f"dec_{today.replace('-', '')}_"))
    rows.append({"ID": f"dec_{today.replace('-', '')}_{n}", "Date": today,
                 "Decision": f"Imported Athlete Ledger rev {inc['rev']} from {inc['updated_by']} "
                             f"({'straight update' if straight else 'fork merge'}, {len(conflicts)} conflicts)",
                 "Data": Path(file).name, "Owner": "coach", "Would change if": "", "Revisit": "", "Status": "closed"})
    dpath.write_text(lm.put_table(t, lm.DECISION_HEADERS, rows))
    print(f"Imported {file}: {'straight update' if straight else 'fork merge'}, workspace now rev {new_rev}, "
          f"{len(changed)} files changed")
    for c in conflicts:
        print(f"conflict: {c['field']}: kept {json.dumps(c['kept'], ensure_ascii=False)}, "
              f"dropped {json.dumps(c['dropped'], ensure_ascii=False)}")
    return 0


# ---------- main ----------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 2)[2],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["export", "import", "validate", "compact", "export-log"])
    ap.add_argument("file", nargs="?", help="Ledger file (import, validate, compact)")
    ap.add_argument("--out", help="export: output file; export-log: output folder (required)")
    ap.add_argument("--as-of", help="reference date for windows (default: today in the athlete's timezone)")
    ap.add_argument("--force", action="store_true", help="import: accept a Ledger with another ledger_id")
    ap.add_argument("--no-sync", action="store_true",
                    help="export: don't rewrite the race copies in season.json from Goals first")
    ap.add_argument("--workspace")
    a = ap.parse_args(argv)
    try:
        as_of = dt.date.fromisoformat(a.as_of) if a.as_of else None
    except ValueError:
        print(f"error: --as-of {a.as_of!r} is not YYYY-MM-DD", file=sys.stderr)
        return 2
    if a.command in ("import", "validate", "compact") and not a.file:
        print(f"error: {a.command} needs a Ledger FILE", file=sys.stderr)
        return 2
    if a.command in ("validate", "compact"):
        try:
            L = json.loads(Path(a.file).read_text())
        except (OSError, json.JSONDecodeError) as e:
            print(f"error: cannot read {a.file}: {e}", file=sys.stderr)
            return 1
        if a.command == "compact":
            if not isinstance(L, dict) or "activities" not in L:
                print(f"error: {a.file} is not a Ledger", file=sys.stderr)
                return 1
            ref = as_of or dt.date.fromisoformat(str(L.get("updated_at", ""))[:10] or dt.date.today().isoformat())
            for d in compact(L, ref):
                print(f"compacted: {d}")
            Path(a.file).write_text(json.dumps(L, indent=1, ensure_ascii=False) + "\n")
        errors, warnings = validate(L)
        for w in warnings:
            print(f"warning: {w}", file=sys.stderr)
        if errors:
            for e in errors:
                print(e)
            print(f"FIX: {len(errors)} problem(s) in {a.file}", file=sys.stderr)
            return 1
        print(f"OK: {a.file} is a valid Ledger (rev {L['rev']}, {size(L)} bytes minified)")
        return 0
    try:
        ws = wsl.Workspace(wsl.find(explicit=a.workspace))
    except wsl.WorkspaceError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    as_of = as_of or ws.today()
    if a.command == "export":
        return cmd_export(ws, a.out, as_of, sync=not a.no_sync)
    if a.command == "export-log":
        if not a.out:
            print("error: export-log needs --out DIR", file=sys.stderr)
            return 2
        return cmd_export_log(ws, a.out, as_of)
    return cmd_import(ws, a.file, a.force, as_of)


if __name__ == "__main__":
    sys.exit(main())
