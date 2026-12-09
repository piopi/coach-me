# Connectors: how data reaches the coach and workouts reach the watch

Read when: onboarding reaches the connector step, a pull or push fails, the athlete changes watch or surface, or you are about to send a confirmed week to a watch.

A **connector** is how activity and health data reach the coach and how a confirmed week reaches the watch: a vendor MCP server, the `intervals_icu.py` script, a file import, or manual entry. Facts here were checked on 2026-12-08 (sources in each file); plan gates and MCP tool lists move fast, so trust what the live tool list says over this page.

## 1. Pick the connector: "what's on your wrist?"

Ask that one question first, with four tappable options: COROS / Garmin / another watch (then name the brand: Apple, Polar, Suunto, Wahoo) / no watch, a phone app or nothing (`../onboarding.md` step 2). Then find the row and the column for the surface you are running on.

| On their wrist | Terminal agent | claude.ai | ChatGPT | Gemini web | Push to the watch | File |
|---|---|---|---|---|---|---|
| COROS | COROS MCP | COROS MCP (directory) | COROS app (directory) | intervals.icu MCP | COROS MCP | `coros.md` |
| Garmin | Garmin Personal API (read) + intervals.icu key (push) | intervals.icu MCP | intervals.icu MCP | intervals.icu MCP | intervals.icu | `garmin.md` |
| Suunto, Wahoo | intervals.icu key | intervals.icu MCP | intervals.icu MCP | intervals.icu MCP | intervals.icu | `other-brands.md` |
| Polar | intervals.icu key | intervals.icu MCP | intervals.icu MCP | intervals.icu MCP | none: week page + .ics | `other-brands.md` |
| Apple Watch | Health `export.zip`, or intervals.icu via a sync app | iOS Health integration where offered, else intervals.icu or export | same as claude.ai | export | none: week page + .ics | `apple-health.md` |
| Only Strava | Strava MCP | Strava MCP (directory) | not available: bulk export | Strava MCP (where offered) | none | `strava.md` |
| TrainingPeaks as data home | connect the watch brand instead | same | same | same | via the watch brand | `other-brands.md` |
| Nothing / not sure | files or manual | files or manual | files or manual | files or manual | week page + .ics | `files.md` |

- **intervals.icu** (`intervals-icu.md`) is the hub for every brand except COROS: one free account linked to the watch brand gives history, wellness and push to Garmin, COROS, Suunto and Wahoo. On terminals it runs on the free personal API key; on web chats it needs the Supporter plan (USD 4/month) for its MCP. Offer the hub; if they refuse, read through the brand's own path and push through files.
- **Surface rules.** Web chats reach only vendor-hosted remote MCP servers (COROS, Strava, intervals.icu); anything local (Garmin Personal API, `intervals_icu.py`, file parsing scripts) is terminal only. claude.ai custom connectors can't transfer files, so in chat mode FIT files don't arrive: analyse laps instead of streams. ChatGPT custom MCP servers are documented for Business/Enterprise/Edu; directory apps (COROS) work on any plan.
- Every athlete, every surface: **files** (`files.md`) are the fallback for history and for push.

Record the choice (connector, push path, surface) in `coach.json` / the Ledger's `connectors` section. Done when the test pull (section 3) succeeds or the athlete has chosen files or manual entry.

## 2. Hard rules

- **One writer per watch.** Exactly one connector pushes workouts to a given watch. COROS athletes who also link intervals.icu push through the COROS MCP and leave intervals.icu's COROS upload off, else the watch gets every session twice and workouts deleted in intervals.icu linger on COROS. Record the writer in the store and push only through it.
- **Credentials never touch the store.** API keys, tokens and passwords live in the connector's own config, an environment variable, or a file outside the workspace (`~/.config/coach-me/`). Nothing secret goes into the workspace, `coach.json`, a daily log, the Ledger, or the chat transcript; when an athlete pastes a key into chat, tell them to revoke it and make a new one.
- **Nothing reaches the watch before the athlete says yes** to the week page, and never as a duplicate (section 4).
- **Official paths only.** Recommend vendor MCPs, documented personal APIs and the athlete's own exports. Strava API code, TrainingPeaks session-cookie tools and Garmin password libraries stay out of the recommendation (the Garmin one only as the athlete's explicit opt-in, `garmin.md`).

## 3. The capability contract

Every connector file fills these sections in this order, so the coach finds the same thing in the same place for any brand. A capability the connector lacks says so and names the fallback.

1. **Connect**: a plain-language checklist a non-technical athlete follows on their own (where to tap, what to approve, what it costs), plus the agent-side setup for terminals. Ends on the test pull.
2. **Test pull**: the one read that proves it works (the newest activity with date, sport, distance), and what to say when it returns nothing.
3. **History sync**: how far back (target the last 12 months), window size and paging, rate limits and quotas, and what to compute from it (weekly volume by sport, longest sessions, consistency, best efforts, threshold estimate, gaps). Write the computed facts to the store; workspace mode also keeps the pulled activities as normalized rows in `data/history/` (`../onboarding.md` step 3), never as daily logs. Also how to re-pull one past activity by date and sport: the connector is the athlete's archive, re-read whenever the store's detail window is too short (`../storage/index.md`, History beyond the Ledger).
4. **Health metrics**: where sleep, overnight HRV and resting HR come from, so the readiness check-in (`../readiness.md`) can use them; when absent, the call rests on the check-in.
5. **List what's scheduled**: how to read the watch calendar for a date range.
6. **Push or update a confirmed workout**: the calls, the sports and window it supports, and how updates avoid duplicates.
7. **Failure modes**: what breaks, how it looks, what to do.

## 4. Pushing a confirmed week (every connector)

Only after the athlete answers "send all" or "send key sessions only" on the week page (`../rituals.md`, Week page + watch confirm).

**Three ids, one job each** ("external id" means two different things, keep them apart):
- `session.id` in `week.json`: **ours**, stable for the session's life, even when it moves day (e.g. `tue-threshold`).
- **Push key** `<week>-<session id>` (e.g. `2027-W03-tue-threshold`): what we **send** to the connector wherever it has a field for our key (intervals.icu's `external_id`, its uid). Never stored in `watch`.
- `watch.external_id` in `week.json`: **the connector's** id it returned for the entry (a COROS `idInPlan`, an intervals.icu event `id`), with `watch.date` the date it was sent for.

**Which surface can push** (details in each connector file):

| Writer | Terminal | claude.ai | ChatGPT | Gemini web |
|---|---|---|---|---|
| COROS MCP | yes | yes (directory connector) | through the COROS app when its write tools appear in the live tool list; ChatGPT asks the athlete to approve each write | not offered: intervals.icu |
| intervals.icu | `intervals_icu.py` (free API key) | MCP (Supporter plan) | custom MCP on plans that allow one (section 1, Surface rules) | MCP (Supporter plan) |
| Strava, Polar, Apple Watch | none | none | none | none |
| Files (FIT, ZWO, .ics) | `export_workouts.py` | with code execution; else a hand-written .ics (`files.md`) | with data analysis; else a hand-written .ics | `export_workouts.py` runs offline; else a hand-written .ics |

No writer on this surface: the week page plus files, said in one line.

1. **List** what is already scheduled on each day of the week through the writer (contract item 5).
2. **Match** each session to an existing entry: first by its stored `watch.external_id`, then by its push key where the connector stores one, else by date + name. A match gets **updated**; only unmatched sessions get **created**.
3. **Moved sessions:** when a sent session's date no longer equals its `watch.date` (`week_page.py --check` warns), move the entry where the connector can (intervals.icu: update the event's date), else ask the athlete to delete the old entry in the vendor app and create the new one after they confirm (COROS, `coros.md`).
4. **Record** in `week.json` each session's `watch`: `status` (`sent` / `updated`), `platform`, `external_id` (the connector's id), `date`, `sent_at`. Also note the ids in the week record.
5. **Report** in one line what went where and anything left for the athlete (a deletion only the vendor app can do, a sport the connector can't push).

Done when every sent session has `watch.status` set and the athlete knows what to check on the watch. No push-capable connector, or a push fails: `files.md` (FIT / ZWO / .ics from the same `week.json`).
