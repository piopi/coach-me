# The Athlete Ledger

Read when: you load, save, compact, validate or merge a Ledger; two copies disagree; or a Ledger is over its size target.

The Athlete Ledger is one versioned JSON document, `athlete-ledger.json`, holding everything the coach must remember about one athlete. It is the export and backup of a coaching folder, the bridge between two places (`workspace.md`, Moving between modes), and the store only when a chat has no file store and no code execution (`chat-stores.md`, Ledger fallback). A workspace exports and imports it. The machine contract is `../../schemas/athlete-ledger.schema.json`; this file is the prose rules, for surfaces with no code as much as for scripts. With code execution, `ledger.py validate` and `ledger.py compact` enforce them.

## Principles

- **Facts and the coach's decisions, not prose.** Plain-word notes are short strings.
- **One home per fact.** Each section mirrors one workspace record (`index.md`, Record map), so export and import are a mechanical mapping.
- **Stable ids** on every list item, so merges are unions, never text diffs: `act_<source>_<id>`, `dec_<yyyymmdd>_<n>`, `wk_<YYYY-Www>`; readiness rows are keyed by date; goals and markers by a short slug.
- **SI units in storage**: metres, seconds, seconds per km, bpm, watts. Display units live in `profile.units`.
- **Every section carries `_updated_at`** (ISO time), set whenever anything in the section changes. Merges depend on it.

## Envelope

| Field | Rule |
|---|---|
| `schema_version` | Semver of the schema the document follows |
| `ledger_id` | Stable for the athlete's lifetime; set once at creation |
| `created_at` | Set once |
| `rev` | Integer save counter, +1 on every save |
| `parent_rev` | The `rev` this copy was loaded from |
| `updated_at`, `updated_by` | ISO time; `"<surface>/<model>"`, e.g. `claude.ai/…`, `chatgpt/…`, `gemini/…`, `workspace/…` |

## Sections

Field names are exact (the schema rejects any other key). Every section also carries `_updated_at`.

| Section | Fields | Cap |
|---|---|---|
| `onboarding` | `status` (`in_progress` / `complete`), `last_step` (0-9), `updated_at` | |
| `profile` | `name` (first name only), `birth_year`, `sex`, `height_cm`, `weight` {`kg`, `date`}, `units` (`metric` / `imperial`), `timezone`, `languages`, `experience_years`, `experience_level`, `sports`, `modules_on`, `max_hr`, `resting_hr_baseline` | |
| `health` | `conditions[]` {`id`, `status` (`active` / `history` / `prevention`), `note`, `since`, `updated_at`}, `medications_affecting_training[]` {`name_or_class`, `effect`, `since`} (optional, athlete-owned), `illness_now` {`value`, `date`}, `injury_flags` | |
| `schedule` | `available_days`, `blocked_days`, `long_day`, `quality_days`, `hours_per_week`, `max_session_min`, `max_weekday_minutes`, `time_of_day`, `strength_pref`, `fixed_sessions[]` {`day`, `time`, `what`}, `life_load` {`value` 1-5, `date`} | |
| `connectors` | `primary`, `watch_push`, `last_sync_at`, `store` {`tier`, `location_hint`} | |
| `method` | `name`, `chosen_by` (`athlete` / `coach`), `why`, `adopted_on`, `variant` (e.g. `strict-polarized`) | |
| `goals[]` | `id`, `type` (`race` / `non_race`), `priority` (A/B/C), `name`, `date`, `sport`, `distance_m`, `dream` / `target` / `floor` {`time_s`, `text`}, `odds_label`, `checkpoints[]` {`date`, `marker`, `value`, `status`}, `updated_at` | |
| `zones` | `anchor` {`type`, `value`, `source`, `tested_on`}, `hr[]` {`zone`, `words`, `low`, `high`, `hr_na`, `rpe`}, `pace[]` {`zone`, `low_s_per_km`, `high_s_per_km`}, `power[]` {`zone`, `low`, `high`}, `swim[]` {`zone`, `low_s_per_100m`, `high_s_per_100m`}, `reanchor_history[]` {`date`, `old`, `new`, `reason`} | history: last 5 |
| `season` | `id`, `year`, `objective`, `calendar[]` (goal ids of the season's races, in date order), `blocks[]` {`id`, `name`, `purpose`, `start`, `end`, `exit_criteria`, `status` (`planned` / `active` / `done` / `extended` / `cut`), `exit_result`, `phase` (`base` / `build` / `peak` / `taper` / `recovery` / `bridge` / `transition`), `emphasis` (`run` / `trail` / `bike` / `swim` / `triathlon` / `strength` / `mixed`)} | blocks: current, next, one past in full; older reduced |
| `races[]` | `id` (the goal id), `slug`, `role`, `format`, `status` (`planned` / `done` / `dnf` / `cancelled`), `result` {`time`, `placing`, `tier_reached` (`dream` / `target` / `floor` / `below floor`), `note`}, `autopsy` (≤400 chars), `plan` (the race.json shape), `updated_at` | finished: result + autopsy |
| `block_current` | `id`, `name`, `start`, `end`, `purpose`, `weekly_template[]` {`day`, `session`}, `anchor_lineages[]` {`id`, `name`, `rule`, `last`, `best`, `history[]` {`date`, `summary` (what was done, e.g. "3x8 @ 4:58, last-rep HR 168"), `score` (execution 1-10), `decision` (`push` / `hold` / `regress`)}}, `deload_pattern` | history: last 6 per lineage, oldest first |
| `week_current`, `week_next` | `id` (`wk_<YYYY-Www>`), `status` (`draft` / `confirmed` / `done`), `week` (the week.json shape, watch ids inside), `done_activity_ids` | |
| `load` | `weekly[]` {`week_id`, `by_sport`, `pct_moderate_plus`, `sessions_planned`, `sessions_done`}, `ctl` / `atl` / `tsb` if computed, `longest_recent` {`sport`, `km`, `moving_s`, `date`} | weekly: last 16 |
| `activities` | `recent[]` {`id`, `date`, `sport`, `km`, `moving_s`, `avg_hr`, `classification`, `score_1to10`, `rpe`, `key_note`, `updated_at`}; `weekly_rollups[]` {`week_id`, `by_sport`, `sessions`, `key_session_ids`, `best_score`}; `monthly_rollups[]` {`month`, `by_sport`, `sessions`} | recent: 28 days; weekly: weeks 5-16; monthly: older |
| `readiness` | `recent[]` {`date`, `sleep_hours`, `sleep_score`, `hrv`, `rhr`, `energy`, `soreness`, `stress_illness`, `call` (G/A/R), `note`, `context` {`sleep_score`, `hrv`, `rhr`, `energy`, `soreness`, `stress_illness`}}; check-in items are integers 1-5 (5 = best), or a string only when the cell holds no score (e.g. `"none"`), sleep is two numbers (hours, e.g. 7.2, and the device's score, e.g. 80; either may be left out), HRV and RHR are last night's numbers, and context keeps the text after a workspace cell's leading number (for HRV: "(7d 61, band 60-66)") so a round trip loses nothing (the Sleep cell's trailing text goes under the `sleep_score` key); `baselines` {`hrv_mean`, `hrv_sd`, `rhr_mean`, `window_days` (≤60), `computed_on`}, each left out (never null) until there are enough nights for it | recent: 28 days; baselines: a stored value |
| `progress` | `next_test`, `markers[]` {`id`, `name`, `protocol`, `noise_band`, `baseline`, `last`, `best`, `trend`, `next_test`}, `wins[]` {`date`, `text`}, `year_over_year[]` {`marker`, `year_ago`, `now`, `change`} | wins: last 20; year_over_year: 20 |
| `decisions` | `open[]` and `closed_recent[]` of {`id`, `date`, `decision`, `data`, `owner` (coach / athlete / together), `would_change_if`, `revisit_on`, `status`, `updated_at`}; `archive_summary` (one paragraph). A superseded item moves to closed_recent with the status "superseded by" plus the new id (index.md, Decisions log) | closed_recent: last 20 |
| `portrait` | `story` (≤600 chars), `loves`, `hates`, `dislikes`, `what_works_on_them`, `voice_notes` (each an array of short strings), `overrides_pattern`, `notes` (≤2,000 chars: portrait text the other fields don't hold, kept verbatim) | |
| `card` | `text` (the coach card, `coach-card.md`, verbatim, ≤6,000 chars). Optional: Ledgers before 1.2 have none, and a section left out leaves the workspace's card alone | |
| `summaries` | `season_so_far` (≤800 chars), `last_session` (≤300 chars) | |
| `conflicts[]` | {`at`, `field`, `kept`, `dropped`}: the merge audit | last 10 |

**Never in the Ledger:** passwords, API keys, OAuth tokens or codes, cookies, session links with secrets, raw FIT/GPX data, device serials. `connectors.store.location_hint` is a file name, page title or storage location, nothing more. Health, medication and weight fields are optional and filled only with what the athlete chose to share.

## Writing a Ledger by hand

Types and values the schema accepts, for a surface writing the JSON itself (anything else is refused):

- **Envelope:** `schema_version` `"1.2.0"` (a `1.1.0` Ledger is read as it is); `ledger_id` a UUID string, kept forever; `created_at`, `updated_at` ISO times with a zone (`"2027-01-20T07:00:00+00:00"`); `rev` an integer from 0; `parent_rev` an integer, or null on the very first save; `updated_by` `"<surface>/<model>"`.
- **Shapes:** dates `YYYY-MM-DD`, clock times `HH:MM`, ISO weeks `YYYY-Www`. Numbers are JSON numbers in SI units (`58`, not `"58 bpm"`); a value not known is `null` or left out; lists are arrays, never one `;`-joined string.
- **Every section is present** (except `card`, written once the athlete has a card), even empty: `{}` for an object section with nothing known, `[]` for `goals`, `races` and `conflicts`, `null` for `week_current` and `week_next` when there is no plan.
- `onboarding.status`: `in_progress` / `complete`; `last_step` an integer 0-9.
- `profile`: `units` `metric` / `imperial` (required); `experience_level` `new` / `returning` / `regular` / `experienced` / `competitive` / null; `birth_year`, `max_hr`, `resting_hr_baseline` integers; `languages`, `sports`, `modules_on` arrays of strings.
- `schedule`: day lists are arrays of day names (`["Tue", "Thu"]`); `fixed_sessions[]` {`day`, `time` (`"18:30"` or null), `what`}; free text that isn't a session, such as "none", is one item with `day` `""` and the text in `what`; `life_load.value` an integer 1-5.
- `connectors`: `primary` the connector (`strava`, `garmin`, `coros`, `polar`, `suunto`, `wahoo`, `apple-health`, `intervals-icu`, `files`, `manual`, `none`); `watch_push` true only when that connector can put workouts on the watch; `store.tier` where this copy lives: `workspace` / `workspace+ledger` when it was exported from a coaching folder (local, cloud store or zip), `download` on the Ledger fallback, `drive` / `notion` for a Ledger file kept in a store (setups from before the folder); `store.location_hint` a file name, a page title or a storage location like `google-drive:coach-me/`.
- `method.chosen_by`: `athlete` / `coach` / null; `method.variant` a slug such as `strict-polarized`, or null.
- `goals[]`: `type` `race` / `non_race`; `priority` `A` / `B` / `C` / null; `distance_m` metres; `dream`, `target`, `floor` each {`time_s` seconds or null, `text` as the athlete says it}; `odds_label` `stretch bet` / `on the edge` / `on track` / `in the bag` / null; checkpoint `status` `pending` / `met` / `partial` / `missed`.
- `zones`: bpm, s/km, watts, s/100m. An open-ended zone leaves one end null: Z1 {`low`: null, `high`: 131} is the workspace cell `<= 131`, Z5 {`low`: 173, `high`: null} is `>= 173`. A pace-only athlete's zone (no HR) carries `hr_na`: true for the cell `n/a` and `rpe` for the RPE column (`../science/zones-and-tests.md`, Pace-only athletes); both are omitted otherwise.
- `season`: the race calendar is `calendar` (goal ids in date order), never `races`; the races themselves are the top-level `races[]`. `blocks[].exit_criteria` is an array of strings, one per criterion; `phase` and `emphasis` take the values in the Sections table; `status` `planned` / `active` / `done` / `extended` / `cut`; `exit_result` `hit`, `partial`, `missed` or `cut`, optionally followed by `: ` and a note.
- `races[]`: `status` `planned` / `done` / `dnf` / `cancelled`; `result.tier_reached` `dream` / `target` / `floor` / `below floor`.
- `readiness.recent[]`: `call` `G` / `A` / `R`; `energy`, `soreness`, `stress_illness` integers 1-5 (a string only for a cell with no score); `sleep_hours` and `sleep_score` numbers. The workspace writes them in one Sleep cell, hours with an `h` then the score: `7.2 h, 80`, `6.5 h`, or `80`.
- `block_current.anchor_lineages[].history[]`: one item per instance of the anchor session, `date` and `summary` required, `score` a number or null, `decision` `push` / `hold` / `regress` / null. Append the instance after its post-session debrief (`../rituals.md`, After every activity).
- `decisions`: `owner` `coach` / `athlete` / `together`; `status` `active`, `closed` or `superseded by <id>`.
- `conflicts[]`: {`at` ISO time, `field`, `kept`, `dropped`}.

## Minimal valid Ledger

A new athlete in chat, before anything is known beyond a first name and a goal. `ledger.py validate` accepts it as written (`tests/test_ledger_doc.py` checks), and `ledger.py import` loads it into a workspace.

```json
{
 "schema_version": "1.2.0", "ledger_id": "4f6c2b1e-8d7a-4c3e-9b2f-1a2b3c4d5e6f",
 "created_at": "2027-01-20T07:00:00+00:00", "rev": 1, "parent_rev": 0,
 "updated_at": "2027-01-20T07:30:00+00:00", "updated_by": "claude.ai/opus",
 "onboarding": {"status": "in_progress", "last_step": 3},
 "profile": {"name": "Sam", "units": "metric", "experience_level": "new", "sports": ["run"]},
 "health": {"conditions": [], "medications_affecting_training": [], "illness_now": {"value": false, "date": null}, "injury_flags": []},
 "schedule": {"available_days": ["Tue", "Thu", "Sun"], "fixed_sessions": [{"day": "", "time": null, "what": "none"}]},
 "connectors": {"primary": "none", "watch_push": false, "store": {"tier": "download", "location_hint": "athlete-ledger.json"}},
 "method": {"name": "default-pyramidal", "chosen_by": "coach"},
 "goals": [{"id": "first-5k", "type": "race", "priority": "A", "name": "First 5k", "date": "2027-04-18", "sport": "run",
            "distance_m": 5000, "dream": {"time_s": 1740, "text": "29:00"}, "target": {"time_s": 1860, "text": "31:00"},
            "floor": {"time_s": null, "text": "finish running"}, "odds_label": "on track", "checkpoints": []}],
 "zones": {"hr": [], "pace": [], "power": [], "swim": [], "reanchor_history": []},
 "season": {"id": "season-2027", "year": 2027, "calendar": ["first-5k"],
            "blocks": [{"id": "b1", "name": "Base", "phase": "base", "start": "2027-01-25", "end": "2027-03-21",
                        "exit_criteria": ["three runs a week for 6 weeks", "30 min continuous"], "status": "planned"}]},
 "races": [{"id": "first-5k", "status": "planned"}],
 "block_current": {},
 "week_current": null, "week_next": null,
 "load": {"weekly": []},
 "activities": {"recent": [], "weekly_rollups": [], "monthly_rollups": []},
 "readiness": {"recent": [{"date": "2027-01-20", "sleep_hours": 7.5, "energy": 4, "soreness": 5, "stress_illness": 4, "call": "G"}],
               "baselines": {}},
 "progress": {"markers": [], "wins": []},
 "decisions": {"open": [{"id": "dec_20270120_1", "date": "2027-01-20", "decision": "Default pyramidal method",
                         "owner": "coach", "status": "active"}], "closed_recent": []},
 "portrait": {"loves": ["running with a friend"], "hates": []},
 "summaries": {},
 "conflicts": []
}
```

## Minimal save (chat without code)

Writing every section in full by hand is slow and error-prone. Without code, save the **minimal save** instead:

- **Envelope** bumped per the save sequence (`rev`, `parent_rev`, `updated_at`, `updated_by`).
- **Sections changed this session**, written in full, with their `_updated_at`.
- **Every other section** copied unchanged from the Ledger you loaded; on a first save, its empty form from the minimal valid Ledger above (`{}`, `[]`, `null`).
- **`week_current`** always holds this week's `week.json` (the week the athlete is training from), as in the snippet below, even when nothing else changed.

Skip compaction unless the size check fails. The result validates like any Ledger: the minimal valid Ledger above with this `week_current` passes `ledger.py validate` (`tests/test_ledger_doc.py` checks).

```json
{"week_current": {"id": "wk_2027-W03", "status": "confirmed", "week": {
  "schema_version": "1.0", "week": "2027-W03", "start_date": "2027-01-18", "units": "metric", "status": "confirmed",
  "objective": "Three easy runs to start the habit.",
  "if_then": ["If Thursday is taken, the run moves to Friday."],
  "days": [
    {"date": "2027-01-18", "sessions": []}, {"date": "2027-01-19", "sessions": []}, {"date": "2027-01-20", "sessions": []},
    {"date": "2027-01-21", "sessions": [{"id": "thu-easy", "sport": "run", "title": "Easy run", "purpose": "Start the habit at a chatty pace", "intensity": "easy", "duration_min": 25}]},
    {"date": "2027-01-22", "sessions": []},
    {"date": "2027-01-23", "sessions": [{"id": "sat-easy", "sport": "run", "title": "Easy run", "purpose": "Easy aerobic time", "intensity": "easy", "duration_min": 25}]},
    {"date": "2027-01-24", "sessions": [{"id": "sun-long", "sport": "run", "title": "Longer easy run", "purpose": "A little more time on feet", "intensity": "easy", "duration_min": 35}]}
  ]}}}
```

## Size budget

Measured on the minified JSON: **target ≤40 KB, cap 60 KB**. It has to fit in context, in a chat paste, and in one spreadsheet cell as a last resort.

## Compaction (every save, before validation)

Run in order and stop as soon as the Ledger is under the target:

1. Activities older than 28 days fold into `activities.weekly_rollups` (`by_sport`, `key_session_ids`, `best_score`). Weekly rollups older than 16 weeks fold into `monthly_rollups`.
2. Readiness rows older than 28 days drop once their week is in `load.weekly`. `readiness.baselines` is not recomputed by compaction: it holds the last 60-day baseline (`window_days` ≤ 60) computed at onboarding or a monthly checkpoint, from the workspace readiness log, else the connector's history, else the rows kept (`../readiness.md`, The baseline).
3. Closed decisions beyond the last 20 fold into `decisions.archive_summary`.
4. Each anchor lineage keeps its last 6 `history` instances (the workspace block keeps them all). Past `season.blocks` beyond the last one shrink to {`id`, `name`, `start`, `end`, `exit_result`}. Finished `races` (`done`, `dnf`, `cancelled`) drop `plan` and keep `result` and `autopsy`; upcoming races are never dropped (the full race file stays in the workspace, `data/races/`). Cap `zones.reanchor_history`, `progress.wins` and `conflicts`.
5. Still over the cap: shorten free-text fields to their limits.

**Never dropped or shortened:** `card`, `goals`, `zones` (anchor and tables), `readiness.baselines`, upcoming `races`, `decisions.open`, `health`, `onboarding`, `week_current` and `week_next`, and the envelope. The full history is kept elsewhere: the workspace markdown in workspace mode, the Sheet log in chat mode when connected (`chat-stores.md`, Sheet log), and the raw workouts in the athlete's watch account (`index.md`, The connector is the archive).

## Save sequence

1. Apply the session's changes; set `_updated_at` on each touched section.
2. Compact.
3. `parent_rev = rev`, `rev = rev + 1`, `updated_at`, `updated_by`.
4. Validate: with code, `python3 -I <skill>/scripts/ledger.py validate FILE`. Without code, walk this checklist and fix anything that fails before saving:
   - it parses as JSON (matched braces and quotes, no trailing commas, no comments);
   - `schema_version`, `ledger_id`, `rev` and `parent_rev` are set, and `rev` = `parent_rev` + 1;
   - every section in the table above is present, with no keys outside its field list;
   - every list item has its id, and no id repeats in a list;
   - enums use the exact values above (`G` / `A` / `R`, `draft` / `confirmed` / `done`, phase and status words);
   - dates are `YYYY-MM-DD`, times ISO, numbers are numbers (not "58 bpm");
   - no credential, token or link with a secret anywhere;
   - the minified size is under the cap.
5. Write to the store's tier and read back to confirm the new `rev` (`chat-stores.md`).

## Merge (two copies disagree)

1. **Same `rev`, same content:** nothing to do.
2. **Straight line:** one copy's `parent_rev` equals the other's `rev`: take that newer copy whole.
3. **Fork:** both copies moved on from the same ancestor (for example two chats, or a workspace export plus a chat edit). Merge section by section:
   - **Lists with ids** are unioned by id (`races` by goal id, `progress.year_over_year` by `marker`). When the same id differs, the item with the later `updated_at` wins, falling back to its section's `_updated_at`. A decision closed in one copy and open in the other stays closed when the closing is later.
   - **Single-valued sections** (`onboarding`, `profile`, `schedule`, `connectors`, `method`, `zones.anchor`, `block_current`, `week_current`, `week_next`, `portrait`, `card`, `summaries`) are last-writer-wins on the section's `_updated_at`.
   - **Health is cautious-wins**, whatever the timestamps: `illness_now.value` true beats false, `injury_flags` are unioned, an `active` condition beats `history`, the later `illness_now.date` stands. Clearing a flag needs the athlete to say so this session.
4. Record every dropped value in `conflicts[]` {at, field, kept, dropped} and tell the athlete each one in one line ("Two versions of Thursday's session: I kept the 8×400 from Tuesday's chat.").
5. Set `rev = max(revs) + 1`, `parent_rev = max(revs)`, then run the save sequence (the union can bring back items compaction had folded).

## Versions

`schema_version` is semver (`1.x.y`). A minor bump adds optional fields: read older minor versions as they are. A major bump needs a migration; `ledger.py import` and `validate` apply it where code runs, and its steps are written here for surfaces without code. Major version 1 has no migrations yet. 1.2 added the optional `card`; on import its text is written to `coach-card.md` byte for byte, then the card's Setup lines follow the receiving workspace's `coach.json` (its storage location is where the files now live).
