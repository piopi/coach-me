# Storage: where the athlete's state lives

Read when: a session starts (the memory check), you are about to write any record (log, week, decision, readiness row, zones, portrait, card), a save fails, the athlete asks to see their card, or they move between a terminal and a web chat.

The **store** is wherever this athlete's state lives right now. The next session knows only what is in the store, so every record has exactly one home, and you write to it the moment a decision is made.

**One folder, any place.** Every surface keeps the same **coaching folder**: `coach-card.md`, `coach.json` and the `data/` tree laid out in `workspace.md`. Only its location changes:

| Where you run | Where the folder lives | Details |
|---|---|---|
| Terminal agent (Claude Code, Codex, Gemini CLI, Cursor) | Local markdown on the computer: **workspace mode**, scripts run on it | `workspace.md` |
| Chat app (claude.ai, ChatGPT, Gemini) with a file store connected (Google Drive, OneDrive, Dropbox, Box, Notion, GitHub, or any tool that can read a file, write a file and list a folder) | A `coach-me/` folder the coach creates in that store | `chat-stores.md` |
| Chat app with nothing connected but code execution | The folder as a zip the athlete re-attaches each session | `chat-stores.md`, Zip |
| Chat app with neither | The Athlete Ledger: one JSON file, the single-file fallback | `ledger.md`, `chat-stores.md` |

The Ledger is no longer the chat store of record: it is the export and backup of a folder, the bridge between two places, and the store only when nothing else works.

## 1. Find the store (session start, first)

Stop at the first step that finds something. The memory check comes right after, on what this finds.

1. **Workspace.** A `coach.json` in the working directory (or a parent up to the home folder) means workspace mode. Read it, then load the records the session-start ritual needs (`../rituals.md`). If an `athlete-ledger*.json` is also attached or newer than the workspace's last import, merge it in with `ledger.py import` (`workspace.md`).
2. **Coaching folder in a connected store.** A coach card pasted into this agent's instructions names a location in its Setup line, or a file-store tool is loaded: list `coach-me/` there (search for `coach-card.md` when the folder isn't where the card says). Found means chat mode on the folder (`chat-stores.md`).
3. **Attached folder or Ledger.** A `coach-me*.zip` (unzip it where code runs) or an `athlete-ledger*.json` (or a pasted Ledger) is in the chat or the project files. Several Ledger copies: take the highest `rev`; copies that forked from the same `parent_rev` get merged (`ledger.md`, Merge) and you say so in one line.
4. **Nothing found.** Detect silently; don't open with a store question. A new athlete, or one asking something direct, gets their answer and onboarding (`../onboarding.md`); the store is set up at onboarding step 8. Only when they sound returning ("my plan", "last week's run", "my coach file") ask one question: "connect your storage, attach your coach file, or start fresh".

**Store found, onboarding incomplete.** `onboarding.status` is `in_progress` (in `coach.json` or the Ledger): resume onboarding at the first step whose done-when line is not yet true (`../onboarding.md`, They stop mid-way). Coach nothing else until it completes.

After loading: check `schema_version`, then flag the review rituals when the store's last update is more than 7 days old or the current block's end date has passed. Coach from the store only; any number not in it is computed this session or not said.

## Memory check

The coach card's Setup says where everything should be. Check it right after finding the store (section 1) and before the first coaching reply; the session brief's MEMORY line does the file half in workspace mode.

1. **Read the card** (`coach-card.md`): Bio, Preferences, Setup, Personal rules, What works for me. No card (an older folder, or a Ledger without one): build it from the portrait, profile and `coach.json` this session (`python3 -I <skill>/scripts/workspace_tool.py card-sync` in workspace mode) and show it to the athlete.
2. **Verify each Setup item is reachable in this chat or agent**, by tool names, without asking:
   - the **watch connector** (its tools are loaded and a cheap read works);
   - the **storage location** (`local:` = the folder is here; `google-drive:coach-me/` and the like = that store's tool can list the folder);
   - the **Sheet log**, when one is set.
3. **For each missing one, one line** telling the athlete how to connect it here ("Your Drive isn't connected in this chat: + menu → Connectors → Google Drive, then say go."). Then either wait for them, or coach with what's available while saying what you can't see ("I can't see your watch here, so today's call rests on how you feel."). Never coach from stale or missing data silently.

## Coach card

`coach-card.md` at the folder's root, under about 60 lines, plain words the athlete can read:

- **Bio**: who they are, their sports, a short history.
- **Preferences**: coaching style, workouts they enjoy and when they're allowed, training days, dislikes ("hates track sessions").
- **Setup**: watch connector, storage location (`<place>:<path>`, e.g. `google-drive:coach-me/`, `local:/Users/sam/coach-me/`), Sheet log (or `none`), units, timezone, method.
- **Personal rules**: rules they asked for, each dated. They win over the skill's defaults, never over its hard rules.
- **What works for me**: what their own data says works, one short bullet each ending with its evidence date ("Misses Wednesday sessions: keep Wednesday easy (compliance, 2027-03-01)"). Written at block reviews and monthly checkpoints from `trends.py compliance` and `response` (`../rituals.md`); a bullet the new data contradicts is rewritten or dropped. Training response lives here; what motivates them (the portrait's "what works on them") stays in the portrait.

Rules for the card:

- **"Show my card"**: show it whole, then offer edits in one line. Their edits are written the same turn.
- **A new stated preference** ("I hate track sessions", "no runs before 6") goes in the card the moment they say it, and you say "noted: ..." in one line. A preference that changes the plan also gets its decision row.
- **The monthly checkpoint asks** whether anything on the card changed (`../rituals.md`, Monthly checkpoint).
- **Portable.** The athlete can paste the card into any agent's standing instructions (Claude Project instructions, ChatGPT custom instructions or memory, Gemini Gems instructions, a workspace `AGENTS.md`) so a fresh chat knows who they are and where their folder lives. Offer this once, at onboarding step 8, and whenever they open the coach somewhere new. The card holds no credentials and no health details beyond what they chose to put there.
- **Setup mirrors `coach.json`.** `coach.json` is the home of the setup facts (scripts read it); the card's Setup lines are their portable copy. In workspace mode `workspace_tool.py set` rewrites both; a chat with no code writes both in the same turn. Training days on the card are a sentence pointing at the profile's schedule, rewritten when the schedule changes.

## 2. Record map (one home per fact)

Paths are relative to the coaching folder's root, the same on every surface. Ledger sections are top-level keys of `athlete-ledger.json`.

| Record | Holds | Workspace path | Ledger section |
|---|---|---|---|
| Coach card | Bio, preferences (coaching style, workouts they enjoy and when, training days in words, dislikes), Setup (a mirror of `coach.json`), personal rules, what works for me (Coach card, above) | `coach-card.md` | `card` (the file verbatim) |
| Athlete profile | First name, sports, experience, max HR, resting HR baseline, schedule and time budget | `data/athlete/profile.md` | `profile`, `schedule` |
| Athlete status | Health now (illness, injury flags, conditions, medication that affects training if shared), weight, fatigue, current context | `data/athlete/status.md` | `health`, `profile.weight` |
| Goals | Races and non-race goals: Dream / Target / Floor, dates, checkpoints, odds label | `data/athlete/goals.md` | `goals[]` |
| Portrait | Who they are in their words, loves, hates, what works on them, voice notes, override pattern. Training preferences that change what you prescribe live on the card | `data/athlete/portrait.md` | `portrait` |
| Season | Blocks in order (purpose, dates, phase, exit criteria, status, exit result) and every race this season in date order (goal id, priority, sport, date, status, role), transitions, off-season, season review: the data the season page renders (`../season.md`). Its race tiers are copied from Goals, which stays the home: change Goals first, then rewrite this file in the same turn. `data/plans/season.md` is only the human view: a pointer and a table regenerated from the JSON, never edited on its own | `data/plans/season.json` (view: `data/plans/season.md`) | `season` |
| Race record | One per race: course sections, logistics, prediction per tier with confidence and risks, race-day plan (the race page's data), go/no-go call, result, debrief, autopsy (`../racing.md`) | `data/races/<slug>.md` + `data/races/<slug>.json` | `races` (one item per race, keyed by its goal id) |
| Current block | Weekly template, anchor lineages with progression rules, lineage history (every instance: date, summary, score, push / hold / regress), development slots, deload pattern | `data/plans/block-current.md` | `block_current` (history: last 6 per lineage) |
| Week record | The week as confirmed: status, sessions by day, variant, life load, watch workout IDs, planned vs done, weekly review | `data/plans/weeks/YYYY-Www.md` + `YYYY-Www.json` | `week_current`, `week_next`; finished weeks become `load.weekly[]` rows |
| Zones | The only zone table: anchor, HR/pace/power/swim zones, derivation, re-anchor history | `data/plans/zones.md` | `zones` |
| Daily log | One file per day: each activity's data, splits, Coach Analysis, debrief answers; key sessions also name their lineage (`- **Lineage:** <id>`) | `data/training-log/YYYY/MM/YYYY-MM-DD.md` | `activities.recent[]` (28 days), then `activities.weekly_rollups[]` and `activities.monthly_rollups[]`; every activity also as a row in the Sheet log's `activities` tab when one is set (optional: the daily log files are the history) |
| Synced history | Activities pulled at onboarding or a later connection, as normalized rows for baselines and trends; never turned into daily logs. The "history synced through" date in `coach.json` marks where session-start pulls begin (`../onboarding.md` step 3) | `data/history/*.jsonl` | none: only the computed baseline facts |
| Readiness log | One row per day: sleep, HRV, resting HR, check-in, call, session as executed. On a cloud folder the day's row is written into that day's log file first (`workspace.md`, Day rows) | `data/readiness-log.md` | `readiness.recent[]` (28 days), `readiness.baselines`; every row also in the Sheet log's `readiness` tab when connected |
| Decisions log | Every coaching decision: data, owner, would change if, revisit date, status. On a cloud folder, written into the day's log file first (`workspace.md`, Day rows) | `data/decisions-log.md` | `decisions.open[]`, `decisions.closed_recent[]`, `decisions.archive_summary` |
| Progress board | Tracked markers (protocol, noise band, baseline, last, best, trend, next test), wins, year over year | `data/progress-board.md` | `progress.markers[]`, `progress.wins[]`, `progress.year_over_year[]` |
| Strength program | Phased strength, plyometric, mobility and warm-up program with session tables; exercise library and photos (`../sports/strength.md`) | `data/strength/program.md`, `data/strength/exercise-library.md`, `data/strength/images/` | none: chat mode keeps the exercise tables in the week (`week_current.week`) |
| Store config | First name, units, timezone, onboarding status and last step, surface, connector and watch push, method, modules on, storage mode, storage location (`storage.location`) and Sheet log (`storage.sheet`), Ledger id and `rev`, file paths (never credentials). The home of every setup fact the card's Setup mirrors | `coach.json` | `onboarding`, `connectors`, `method`, `profile.name`, `profile.units`, `profile.timezone`, `profile.modules_on` |

Restate a fact elsewhere only as a pointer to its home ("zones: see the zone table"). Zone numbers in particular appear in one place.

### Decisions log

Columns, in this order: `ID | Date | Decision | Data | Owner | Would change if | Revisit | Status`. IDs are `dec_YYYYMMDD_n`; Owner is coach, athlete or together; Status is active, closed or superseded.

**Supersede, never edit.** When a decision changes, add a new row with its own data, and set the old row's Status to `superseded by dec_…`. The old row's text stays as written, so the log shows what was believed and when. Ledger: the old item moves to `decisions.closed_recent` with that status.

## 3. History beyond the Ledger

The daily log files are the history on every surface where the folder lives (local, cloud store, zip): read the ones you need, never the whole tree. The Ledger keeps only 28 days of activity detail, then weekly and monthly rollups, and 6 instances per lineage. Beyond the logs:

- **The connector is the archive.** Raw workouts live in the athlete's watch account. Whenever you need an activity older than the Ledger's detail window (a lineage comparison, a block review, a race autopsy, year over year), re-pull it through the connector by date and sport (`../connectors/index.md`, contract item 3) instead of guessing from a rollup. Workspace mode reads the daily logs first and pulls only what they lack.
- **The Sheet log** (optional, when a Sheets tool can append): one row per activity and per readiness check-in, append-only (`chat-stores.md`, Sheet log). Handy for filtering history from a chat; the daily logs stay the record, and on the Ledger fallback it is the only history beyond 28 days.
- **No connector** (file imports, feel-only): say that the comparison comes from summaries only ("from your weekly totals, not the session itself"), and ask for a file export when the session matters.

## 4. When to save

- **Right after every decision** (a call, a block change, a zone re-anchor, a goal the athlete raised) and **right after a week is confirmed**. A decision the athlete heard but the store does not hold is lost.
- **At session end**: new activities, the readiness row, decisions and wins appended; week, block and status updated. Say "saving your coach notes" and nothing more.
- **With a Sheet log**: append the activity row once its log is final (debrief folded in, or at session end), and the readiness row right after the call.
- **Workspace mode** writes the file directly.
- **Folder in a connected store**: write small files whole and read each back once. A new activity is a new day file (or that day's file rewritten); the readiness row and any decision go into the day file too (`workspace.md`, Day rows). Never rewrite a big file (readiness log, decisions log, a long block) from a chat.
- **Zip**: keep the working folder in the sandbox and hand over a fresh zip after a confirmed week and at session end (`chat-stores.md`, Zip).
- **Ledger fallback**: every save bumps `rev`, compacts and validates (`ledger.md`), then reads back (or hands over the file) to confirm the new `rev` landed.

## 5. When a write fails

Fall to the next option in the same turn and tell the athlete in one line, then carry on coaching. Next session, the memory check finds the folder again and you write the missed files back into it.

| Failed | Next | One line to the athlete |
|---|---|---|
| Workspace file write | `ledger.py export` to a file they can keep; else print the Ledger as a download or a code block | "Couldn't write your workspace, so here's your coach file to keep." |
| Folder in a connected store | The changed files as a zip where code runs; else the Ledger as a download | "Your Drive didn't save, so here are today's notes as a file: attach it next time." |
| Zip | The Ledger as a download | "Couldn't build the zip, so here's your coach file instead." |
| Ledger download | The Ledger as a JSON code block to copy | "Copy this block into a file and attach it next time." |

A session ends only after a save that read back, or after the athlete has the file in hand.
