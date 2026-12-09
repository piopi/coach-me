# The coaching folder (workspace mode on a terminal)

Read when: you are on a terminal agent with a filesystem and `coach.json` exists, you are writing into a coaching folder in a cloud store from a chat, onboarding is creating a workspace, you are writing a daily log, the athlete wants their data in a web chat (or back from one), or one person coaches more than one athlete.

The athlete workspace is a folder of markdown plus one JSON config and the coach card. The same tree is the coaching folder on every surface: a chat app keeps it in the athlete's file store (`chat-stores.md`) or as a zip, with these paths unchanged. Markdown is the source of truth; the Athlete Ledger is an export of it (`ledger.md`). Scripts live in the skill's `scripts/` folder; below, `<skill>` is the path to the skill folder. Run every script with `python3 -I`, from the workspace root.

## Layout

`python3 -I <skill>/scripts/coach_init.py <dir>` creates it from `<skill>/templates/workspace/` at onboarding's first save, with whatever is known so far (every option is optional; `--last-step N` records progress). After that, `coach.json` changes only through `python3 -I <skill>/scripts/workspace_tool.py set KEY=VALUE` (onboarding status and last step, storage mode and location, Sheet log, Ledger path, method, the history marker; `status` prints what is set; a key the card mirrors rewrites its Setup line too, and `card-sync` rebuilds the card's Setup from `coach.json` or creates a missing card), never by hand (`../onboarding.md`, They stop mid-way):

```
<workspace>/
  coach-card.md                  the coach card: bio, preferences, setup (mirrors coach.json), personal rules (index.md, Coach card)
  coach.json                     store config: onboarding status, connector, method, modules, storage mode and location, Sheet log, ledger rev, paths
  AGENTS.md                      points the agent at the skill; CLAUDE.md (@AGENTS.md) only where needed
  data/
    athlete/
      profile.md                 first name, sports, experience, HR anchors, schedule
      status.md                  health now, weight, fatigue, current context
      goals.md                   races and goals: Dream / Target / Floor, checkpoints
      portrait.md                who they are, what works on them
    plans/
      season.json                the season's home: blocks (phase, dates, exit criteria, status) and races; season page data
      season.md                  human view of season.json (a table kept in step, never the source)
      block-current.md           weekly template, anchor lineages, development slots
      blocks/                    past blocks, moved here at each block review
      zones.md                   the only zone table
      weeks/
        YYYY-Www.md              week record: status, planned vs done, watch IDs, weekly review
        YYYY-Www.json            week data in the week.json shape (schemas/week.schema.json)
        week-YYYY-Www.html       rendered week page (scripts/week_page.py)
    races/<slug>.md + .json      one race record each: prediction, race-day plan, result, autopsy
    strength/                    program.md, exercise-library.md (generated), images/<id>/
    training-log/YYYY/MM/YYYY-MM-DD.md
    history/*.jsonl              synced history as normalized rows (onboarding step 3); never backfilled into daily logs
    readiness-log.md             one row per day
    decisions-log.md             one entry per decision
    progress-board.md            markers, wins, regression rule
```

Which record holds which fact, and its Ledger twin: `index.md`, Record map. Read `coach.json` at session start; change it only through the scripts or when the athlete changes their connector or sync choice. It holds no credentials: connector tokens stay in the connector's own config.

## More than one athlete

One workspace per athlete, always. A person coaching a partner, a friend or a club keeps a separate folder for each (`coaching/alex/`, `coaching/sam/`), each with its own `coach.json`, connector and Ledger. Rules:
- **Start each session in that athlete's folder.** The scripts use `--workspace`, then `$COACH_WORKSPACE`, then the nearest `coach.json` in the current folder or its parents. A session opened in a folder that only holds several workspaces finds none: ask which athlete, then work in that folder or pass `--workspace <dir>`.
- **Nothing crosses folders.** Zones, goals, readiness rows, decisions, logs and connector tokens belong to one athlete. A shared session (a run together) is logged in each workspace from that athlete's own data.
- **The Ledger is per athlete:** one export per workspace, and an import only into the workspace whose athlete it names. Check `profile.name` in the Ledger against the workspace's athlete before importing.
- Each athlete gets their own onboarding; the coach never copies one athlete's plan or overlay into another's.

## Week record

Each week has two files with one job each. `YYYY-Www.json` is the plan (objective, days, sessions, targets, alternative, fallback tiers, exercise tables) and drives the week page: `python3 -I <skill>/scripts/week_page.py data/plans/weeks/YYYY-Www.json` validates it, writes `week-YYYY-Www.html` beside it and opens it. `YYYY-Www.md` is the record: status `draft` until the athlete confirms, then `confirmed`, then `done`; watch workout IDs; planned vs done; overrides and how they turned out; the weekly review. A material mid-week change updates both files and re-renders the page. `--today YYYY-MM-DD` renders the page as of another day (the today marker); `--allow-incomplete` renders a confirmed week whose untouched sessions still have gaps, printing them as warnings instead of refusing.

## Daily log

One file per day, one `## Workout:` section per activity, written from the data before any debrief (`../rituals.md`, After every activity).

1. **Dedupe first.** `python3 -I <skill>/scripts/log_check.py <YYYY-MM-DD> <activity_id> <distance_km>` prints the path to write to, or `DUPLICATE` when that activity is already logged (same ID, or the same session synced through a second platform). On `DUPLICATE`, skip writing; update the existing entry only to fold in debrief answers.
2. **Write the entry** in the shape of `<skill>/templates/daily-log.md`: the `## Workout:` heading naming the sport, the Distance / Moving Time / Avg HR lines (`Avg HR: n/a` when the activity has no heart rate), splits or laps (GAP column on trail), `### Coach Analysis` (`../rituals.md`, After every activity), and the footer `*Activity ID: <source>_<id>*` that `log_check.py` dedupes on. A key session adds `- **Lineage:** <lineage id>` under the header lines and gets its row in the block's Lineage history table; a session run at a fallback tier below A adds `- **Fallback tier:** <B-F>` (`trends.py compliance` counts it as downgraded). `log_lint.py --help` is the exact contract: which sports need which lines.
3. **Lint before any summary.** `python3 -I <skill>/scripts/log_lint.py <every log you wrote>` and fix every problem it prints. Only then write the weekly review or run `ledger.py export`: summaries and the Ledger are built from the logs, so a malformed log silently drops a session from both.

## Day rows (a folder in a cloud store)

A chat writing into the folder through a file-store connector never rewrites the readiness log or the decisions log: each grows all season, and rewriting a big file through a connector risks losing rows. It writes that day's rows into the day's log file instead, under the `# Training Log:` header and above the first `## Workout:` section, with the logs' own headers:

```
## Readiness

| Date | Sleep (h, score) | HRV | RHR | Energy | Soreness | Stress/illness | Call | Note |
|---|---|---|---|---|---|---|---|---|
| 2027-01-22 | 7.5 h, 84 | 63 | 51 | 4 | 4 | 4 | GREEN | |

## Decisions

| ID | Date | Decision | Data | Owner | Would change if | Revisit | Status |
|---|---|---|---|---|---|---|---|
```

A day with no activity still gets its file for these rows. Reading back, a chat takes the readiness rows from the recent day files and the logs together. On a terminal, `python3 -I <skill>/scripts/workspace_tool.py fold` moves every day row into its log (a day-file row wins over a log row with the same date or ID) and removes the sections; the session brief's FOLD line says when it is due. Without a terminal, fold by hand at the weekly review: read the log once, add the week's rows, write it once, read it back.

## Moving between modes

`<skill>/scripts/ledger.py` maps each workspace file to its Ledger section (`index.md`, Record map):

| Command | Does |
|---|---|
| `python3 -I <skill>/scripts/ledger.py export [--out FILE] [--no-sync]` | Builds the Ledger from the workspace, compacts it, validates it, bumps `rev`, writes `athlete-ledger-<YYYY-MM-DD>-r<rev>.json` (or `FILE`). First it syncs the race copies in `data/plans/season.json` from Goals, their home: tiers, odds and checkpoints only (the race keeps its own name, date and priority), and says so; `--no-sync` leaves it alone |
| `python3 -I <skill>/scripts/ledger.py import FILE` | Validates `FILE`, merges it into the workspace by the Ledger merge rules, rewrites the changed markdown, logs the import to `data/decisions-log.md`, prints every conflict |
| `python3 -I <skill>/scripts/ledger.py validate FILE` | Checks `FILE` against `schemas/athlete-ledger.schema.json` and the size cap; prints each problem with its JSON path |
| `python3 -I <skill>/scripts/ledger.py compact FILE` | Runs the compaction pass (`ledger.md`) in place |
| `python3 -I <skill>/scripts/ledger.py export-log --out DIR` | Writes every logged activity and readiness row as `activities.csv` and `readiness.csv` with the Sheet log's headers (`chat-stores.md`, Sheet log), for an athlete moving to chat to import into their Sheet |

- **Terminal to chat, same folder:** the simplest move is no move. A folder synced by the Google Drive, OneDrive or Dropbox desktop app is the same folder the chat reads through its connector: set `storage.location` to the store's place (`workspace_tool.py set storage.location=google-drive:coach-me/`) and both sides coach from it. Claude's Drive connector edits only files Claude created, so files the terminal wrote are read-only to claude.ai: there the chat writes new day files and leaves the rest to the terminal, or the athlete lets the chat recreate the folder.
- **Terminal to chat, by Ledger:** when they'll use a Sheet log, run `export-log` once and have them import both files into its tabs. `export` at session end when `storage.mode` is `workspace+ledger` (`workspace_tool.py set storage.mode=workspace+ledger`), when the brief says an export is due, or when the athlete asks; then give them the file or put it where their chat store reads it (`chat-stores.md`). Moving to a chat surface the skill isn't installed on yet: tell them to install it there first: the surface's guide in the `adapters/` folder of https://github.com/piopi/coach-me (ChatGPT: skill upload on Business, Enterprise and Edu plans, the Project kit on Free, Go, Plus and Pro), then set up Tier 1 storage and attach the file at the first chat.
- **The brief's LEDGER line** (workspace+ledger mode) says a newer Ledger sits at `storage.ledger_path` (run `import` on it), or that an export is due.
- **Chat to terminal:** `import` the newest Ledger, tell the athlete each conflict in one line, then coach from the markdown.
- `export` reads `rev` from `coach.json` and `import` records the merged `rev` there, so the workspace and the chat copy can tell a fork from a straight update.
- The export never contains credentials, tokens, raw FIT data or device IDs; activity IDs only.
- **Round trip.** Export then import into an unchanged workspace rewrites every record byte for byte. What can change, by design: the `ledger` block of `coach.json` (rev, parent_rev, last export or import), one closed row in the decisions log for the import itself, JSON files re-indented (key order and indentation are not data), and these normalizations of hand-written cells: empty table cells become one space, open-ended zones are written `<= 131` / `>= 173`, a block's `exit_criteria` string becomes an array. Portrait text outside the template's sections, or not written as `- ` bullets, travels verbatim in `portrait.notes` and comes back above the sections; export warns about it. Prose outside the records (status `Fatigue`, week notes, debriefs) stays in the workspace and is not in the Ledger.
