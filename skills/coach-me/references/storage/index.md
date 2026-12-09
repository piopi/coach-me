# Storage: where the athlete's state lives

Read when: a session starts, you are about to write any record (log, week, decision, readiness row, zones, portrait), a save fails, or the athlete moves between a terminal and a web chat.

The **store** is wherever this athlete's state lives right now. The next session knows only what is in the store, so every record has exactly one home, and you write to it the moment a decision is made.

- Workspace mode (terminal agent with a filesystem): markdown files in the athlete workspace. Layout and scripts: `workspace.md`.
- Chat mode (claude.ai, ChatGPT, Gemini web): one JSON document, the Athlete Ledger. Shape and rules: `ledger.md`. Per-surface save and load: `chat-stores.md`.

## 1. Find the store (session start, before the greeting)

Stop at the first step that finds something.

1. **Workspace.** A `coach.json` in the working directory (or a parent up to the home folder) means workspace mode. Read it, then load the records the session-start ritual needs (`../rituals.md`). If an `athlete-ledger*.json` is also attached or newer than the workspace's last import, merge it in with `ledger.py import` (`workspace.md`).
2. **Ledger in a connected store.** A Drive or Notion tool is available: search it for the Ledger (file names and queries per surface: `chat-stores.md`). Found means chat mode, Tier 1 or 2.
3. **Attached Ledger.** An `athlete-ledger*.json` (or a pasted Ledger) is in the chat or the project files. Several copies: take the highest `rev`; copies that forked from the same `parent_rev` get merged (`ledger.md`, Merge) and you say so in one line.
4. **Nothing found.** Detect silently; don't open with a store question. A new athlete, or one asking something direct, gets their answer and onboarding (`../onboarding.md`); the store is set up at onboarding step 8. Only when they sound returning ("my plan", "last week's run", "my coach file") ask one question: "attach your coach file / start fresh".

**Store found, onboarding incomplete.** `onboarding.status` is `in_progress` (in `coach.json` or the Ledger): resume onboarding at the first step whose done-when line is not yet true (`../onboarding.md`, They stop mid-way). Coach nothing else until it completes.

After loading: check `schema_version`, then flag the review rituals when the store's last update is more than 7 days old or the current block's end date has passed. Coach from the store only; any number not in it is computed this session or not said.

## 2. Record map (one home per fact)

Workspace paths are relative to the workspace root. Ledger sections are top-level keys of `athlete-ledger.json`.

| Record | Holds | Workspace path | Ledger section |
|---|---|---|---|
| Athlete profile | First name, sports, experience, max HR, resting HR baseline, schedule and time budget | `data/athlete/profile.md` | `profile`, `schedule` |
| Athlete status | Health now (illness, injury flags, conditions, medication that affects training if shared), weight, fatigue, current context | `data/athlete/status.md` | `health`, `profile.weight` |
| Goals | Races and non-race goals: Dream / Target / Floor, dates, checkpoints, odds label | `data/athlete/goals.md` | `goals[]` |
| Portrait | Who they are in their words, loves, hates, what works on them, voice notes, override pattern | `data/athlete/portrait.md` | `portrait` |
| Season | Blocks in order (purpose, dates, phase, exit criteria, status, exit result) and every race this season in date order (goal id, priority, sport, date, status, role), transitions, off-season, season review: the data the season page renders (`../season.md`). Its race tiers are copied from Goals, which stays the home: change Goals first, then rewrite this file in the same turn. `data/plans/season.md` is only the human view: a pointer and a table regenerated from the JSON, never edited on its own | `data/plans/season.json` (view: `data/plans/season.md`) | `season` |
| Race record | One per race: course sections, logistics, prediction per tier with confidence and risks, race-day plan (the race page's data), go/no-go call, result, debrief, autopsy (`../racing.md`) | `data/races/<slug>.md` + `data/races/<slug>.json` | `races` (one item per race, keyed by its goal id) |
| Current block | Weekly template, anchor lineages with progression rules, lineage history (every instance: date, summary, score, push / hold / regress), development slots, deload pattern | `data/plans/block-current.md` | `block_current` (history: last 6 per lineage) |
| Week record | The week as confirmed: status, sessions by day, variant, life load, watch workout IDs, planned vs done, weekly review | `data/plans/weeks/YYYY-Www.md` + `YYYY-Www.json` | `week_current`, `week_next`; finished weeks become `load.weekly[]` rows |
| Zones | The only zone table: anchor, HR/pace/power/swim zones, derivation, re-anchor history | `data/plans/zones.md` | `zones` |
| Daily log | One file per day: each activity's data, splits, Coach Analysis, debrief answers; key sessions also name their lineage (`- **Lineage:** <id>`) | `data/training-log/YYYY/MM/YYYY-MM-DD.md` | `activities.recent[]` (28 days), then `activities.weekly_rollups[]` and `activities.monthly_rollups[]`; every activity also as a row in the Sheet log's `activities` tab when connected |
| Synced history | Activities pulled at onboarding or a later connection, as normalized rows for baselines and trends; never turned into daily logs. The "history synced through" date in `coach.json` marks where session-start pulls begin (`../onboarding.md` step 3) | `data/history/*.jsonl` | none: only the computed baseline facts |
| Readiness log | One row per day: sleep, HRV, resting HR, check-in, call, session as executed | `data/readiness-log.md` | `readiness.recent[]` (28 days), `readiness.baselines`; every row also in the Sheet log's `readiness` tab when connected |
| Decisions log | Every coaching decision: data, owner, would change if, revisit date, status | `data/decisions-log.md` | `decisions.open[]`, `decisions.closed_recent[]`, `decisions.archive_summary` |
| Progress board | Tracked markers (protocol, noise band, baseline, last, best, trend, next test), wins, year over year | `data/progress-board.md` | `progress.markers[]`, `progress.wins[]`, `progress.year_over_year[]` |
| Strength program | Phased strength, plyometric, mobility and warm-up program with session tables; exercise library and photos (`../sports/strength.md`) | `data/strength/program.md`, `data/strength/exercise-library.md`, `data/strength/images/` | none: chat mode keeps the exercise tables in the week (`week_current.week`) |
| Store config | First name, units, timezone, onboarding status and last step, surface, connector and watch push, method, modules on, storage mode, Ledger id and `rev`, file paths (never credentials) | `coach.json` | `onboarding`, `connectors`, `method`, `profile.name`, `profile.units`, `profile.timezone`, `profile.modules_on` |

Restate a fact elsewhere only as a pointer to its home ("zones: see the zone table"). Zone numbers in particular appear in one place.

### Decisions log

Columns, in this order: `ID | Date | Decision | Data | Owner | Would change if | Revisit | Status`. IDs are `dec_YYYYMMDD_n`; Owner is coach, athlete or together; Status is active, closed or superseded.

**Supersede, never edit.** When a decision changes, add a new row with its own data, and set the old row's Status to `superseded by dec_…`. The old row's text stays as written, so the log shows what was believed and when. Ledger: the old item moves to `decisions.closed_recent` with that status.

## 3. History beyond the Ledger

The Ledger keeps 28 days of activity detail, then weekly and monthly rollups, and 6 instances per lineage. Workout-level history lives in two places outside it:

- **The connector is the archive.** Raw workouts live in the athlete's watch account. Whenever you need an activity older than the Ledger's detail window (a lineage comparison, a block review, a race autopsy, year over year), re-pull it through the connector by date and sport (`../connectors/index.md`, contract item 3) instead of guessing from a rollup. Workspace mode reads the daily logs first and pulls only what they lack.
- **The Sheet log** (chat mode, when a Sheets tool can append): one row per activity and per readiness check-in, append-only (`chat-stores.md`, Sheet log). Read its filtered rows for history; the Ledger stays the state of record.
- **No connector** (file imports, feel-only): say that the comparison comes from summaries only ("from your weekly totals, not the session itself"), and ask for a file export when the session matters.

## 4. When to save

- **Right after every decision** (a call, a block change, a zone re-anchor, a goal the athlete raised) and **right after a week is confirmed**. A decision the athlete heard but the store does not hold is lost.
- **At session end**: new activities, the readiness row, decisions and wins appended; week, block and status updated. Say "saving your coach notes" and nothing more.
- **Chat mode with a Sheet log**: append the activity row once its log is final (debrief folded in, or at session end), and the readiness row right after the call.
- Workspace mode writes the file directly. Chat mode writes the Ledger per tier: Tier 1 saves silently each time; tiers that need the athlete's hand (download, Gemini paste) keep the working copy in the chat and hand over the file after a confirmed week and at session end (`chat-stores.md`).
- Every chat-mode save bumps `rev`, compacts and validates (`ledger.md`), then **reads back** to confirm the new `rev` landed.

## 5. When a write fails

Fall to the next tier in the same turn and tell the athlete in one line, then carry on coaching.

| Failed | Next tier | One line to the athlete |
|---|---|---|
| Workspace file write | `ledger.py export` to a file they can keep; else print the Ledger as a download or a code block | "Couldn't write your workspace, so here's your coach file to keep." |
| Drive (Tier 1) | Notion where connected; else download | "Drive didn't save, so I've put your notes in Notion." |
| Notion (Tier 2) | Download | "Couldn't save online: download this file and attach it next time." |
| Download (Tier 3) | The Ledger as a JSON code block to copy | "Copy this block into a file and attach it next time." |

A session ends only after a save that read back, or after the athlete has the file in hand.
