# Web-chat storage for the Athlete Ledger (research, 2026-12-08)

Question: on claude.ai, ChatGPT and Gemini web (no writable filesystem), where can the coach keep an athlete's state between sessions, and what should that state look like? Ticket: [03-web-storage](../tickets/03-web-storage.md). Sources are official help centres and developer docs unless marked *(secondary)*. Things change monthly on all three surfaces, so `references/storage/chat-stores.md` should carry a "checked on" date.

## Summary

- Only a **connector-backed file the model can both read and overwrite** works as a store of record: a Google Drive file on claude.ai, a Google Drive/Notion item on ChatGPT where write actions are enabled. Native memory and project knowledge are either write-only-by-feel (memory) or read-only to the model (knowledge).
- **Gemini web cannot overwrite a Drive file from chat**: its Workspace app only reads, and file generation makes a *new* file each time. On Gemini the store is a Google Doc the athlete keeps, read through the Workspace app or Gem knowledge, plus a new ledger the coach generates at the end of each session.
- The universal fallback, which works on every surface and every plan, is **one downloadable `athlete-ledger.json` that the athlete re-attaches** at the start of each session.
- Keep the ledger **under about 40 KB (target) and 60 KB (hard cap)** with rolling summaries, so it fits in context, in a Sheets cell (50,000 characters) as a last resort, and in a chat paste.

## Options by surface

Legend for "R/W": whether the model can read and write it from chat with no human copy-paste.

### claude.ai

| Store | R/W | Size | Reliability | Privacy | Athlete setup | Portability |
|---|---|---|---|---|---|---|
| **Google Drive connector, a file Claude created** (`create_file`, `read_file_content`, `update_file`) | R and W | Drive file limits; the reader extracts text only | Good. Claude can share, move or trash only files it created, so **Claude must create the ledger file itself**; that restriction does not stop it from editing that file | The file sits in the athlete's own Drive | Low: connect Google once from the + menu | High: a plain JSON file, readable by any surface with Drive access |
| Google Docs/Sheets connectors (beta, live editing beside chat) | R and W | Doc ~1.02M chars; Sheets 50k chars/cell, 20M cells | Good on web (Chrome) and Desktop; beta | Athlete's Drive | Low; on Team/Enterprise an Owner must enable it | High (a Sheet is also human-friendly for readiness/activity rows) |
| Notion connector (Notion MCP: `notion-create-pages`, `notion-update-page`, `notion-fetch`) | R and W | Notion API: 2,000 chars per rich-text object, 500 KB payload, so JSON must be split into chunks | Good, but chunked JSON is fragile | Athlete's Notion workspace | Medium: needs a Notion account | Medium |
| Artifact persistent storage (`window.storage`, personal or shared) | The artifact's JS reads and writes it; the help page does not say the chat model can read it | 100 MB / 25,000 records per artifact (legacy artifacts: 20 MB, text only) | Good for a UI (week page, readiness tracker); not a model memory. No documented export of stored data | Personal storage is private; shared storage is visible to every user of the artifact | Low (Pro and higher plans) | None: tied to claude.ai |
| Memory (topics Claude saves itself; per-project memory) | The model writes it implicitly; you cannot address a field | Not specified | Low for numbers: summarised and not exact. Fine for the portrait ("hates treadmills") | Account-level; can be turned off per project | None | None |
| Project knowledge (uploaded files, RAG above context size) | R only: the athlete uploads | 30 MB/file; RAG lifts capacity "up to 10x" on paid plans | Good for the skill's reference files | Account | Medium: the athlete re-uploads by hand | Low |
| Code-execution file creation | W (a downloadable file); the sandbox does not persist | n/a | Good for producing the fallback ledger download | Local download | None | High |

### ChatGPT

| Store | R/W | Size | Reliability | Privacy | Athlete setup | Portability |
|---|---|---|---|---|---|---|
| **Google Drive app (unified Docs/Sheets/Slides since 2026-03-25)** | R; W where write actions are enabled (create, update, move, share, delete; needs the full `drive` scope). ChatGPT may ask for confirmation | Drive limits | Write actions launched 2026-03-13. On Business they are on by default; on Enterprise/Edu an admin must enable them. **Personal-plan defaults are not stated** in the help page, so verify at onboarding with a test write | Athlete's Drive | Low to medium | High |
| Notion app (write actions added 2026-03-27 "where supported") | R and W (per plan/admin) | Notion API limits as above | Medium | Athlete's Notion | Medium | Medium |
| Developer-mode MCP app (custom server with write tools) | R and W | Server-defined | Good, but needs a hosted server: out of scope (no backend) | Depends on host | High; OpenAI labels it elevated risk | n/a |
| Custom GPT Actions (OpenAPI) | R and W against an API you host | Schema file ≤1 MB *(secondary)* | Needs a backend: out of scope. A GPT can use apps or actions, not both | Depends on host | High | n/a |
| Saved memories / reference chat history | Model writes on request; history is implicit | No separate limit for history; no documented export | Low for structured state | Account; Temporary Chat skips it | None | None |
| Project files | R only (the athlete uploads; "save response as source" is manual). 5 / 25 / 40 files on Free / Plus / Pro | n/a | Good for reference | Account | Medium | Low |
| Custom GPT knowledge | R only, set by the GPT's builder: 20 files, 512 MB each, 2M tokens per text file | n/a | Good for the skill's references, not athlete state | Builder's | n/a | Low |
| Canvas | W inside one chat; not a cross-chat store | n/a | Rendering surface for the week page only | Account | None | None |

### Gemini (gemini.google.com)

| Store | R/W | Size | Reliability | Privacy | Athlete setup | Portability |
|---|---|---|---|---|---|---|
| Google Workspace connected app (`@Google Drive`, `@Docs`) | **R only.** It "can't create, draft, or delete spreadsheets, PDFs, documents" and can't manage Drive. It finds files by keywords, not URL, and must be invoked explicitly in each new chat | Context-bound | Medium (keyword retrieval) | Athlete's Drive; memory/personalisation features need a personal account | Low | High |
| File generation in chat (Docs, Sheets, .csv, .md, .txt and more; preview/edit since 2026-10-29) | W: a **new** file each prompt (one file per prompt), then "open in Sheets", "upload to Drive" or download. Editing other formats is web only | n/a | Good for producing the ledger each session; no in-place update of the stored file | Athlete's Drive/device | None | High |
| Gem knowledge (up to 10 files; Google Docs/Sheets linked from Drive **stay synced**) | R only | 10 files, 100 MB each *(secondary, citing Google)* | Good: a Doc the athlete edits shows up in the Gem automatically | Athlete's Drive | Medium: create a Gem once | High |
| Memory / "Instructions for Gemini" | Model writes implicitly or on request | Not specified | Low for numbers | Personal accounts only | None | None |

## Conclusions

1. **The store of record is one JSON document**, the Athlete Ledger, never a surface's memory. Memory keeps only portrait-level facts as a convenience and is never trusted for numbers (consistent with hard rule 3).
2. **A file the model can rewrite exists only on claude.ai (Drive or Docs connectors) and on ChatGPT where Drive/Notion write actions are on.** Gemini web needs a human hop to save.
3. **Prefer Drive over Notion** as the connected store: the same file serves both providers, is plain JSON (Notion's 2,000-character chunking breaks JSON), and Gemini Gems can sync it as knowledge if it is a Google Doc.
4. **Artifact storage and canvas are renderers, not memory.** They drive the week page and the readiness tracker, which are seeded from the Ledger each session.
5. **Readiness rows and activity summaries can additionally go to a Google Sheet** (append-only, human-readable) when the Sheets connector or app is available. The Ledger keeps only the rolling window, and the Sheet holds the full history.

## Tiered default per surface

| Surface | Tier 1 (connected) | Tier 2 | Tier 3 (always works) |
|---|---|---|---|
| claude.ai | Google Drive connector: `Endurance Coach/athlete-ledger.json` created by Claude, then read and overwritten via `update_file`; optional Sheet `Endurance Coach log` for readiness/activities | Notion page "Athlete Ledger" (JSON split across code blocks of ≤2,000 chars) | Download `athlete-ledger.json` at session end; re-attach it (or keep it in the Project's files) next session |
| ChatGPT | Google Drive app with write actions: same file. Verify with a test write at onboarding | Notion app with write actions | Download the ledger file; re-attach it, or add it to the Project's files (≤25 on Plus) |
| Gemini | Read: Google Doc "Athlete Ledger" linked as Gem knowledge (auto-synced) or fetched with `@Google Drive`. Write: the coach generates the updated ledger as a file and the athlete replaces the Doc's content (one paste) or uploads the new file to Drive | n/a | Download and re-attach |
| Terminal (workspace mode) | Workspace markdown is the source of truth; `ledger.py export` writes the Ledger for chat use and `import` merges it back | n/a | n/a |

Same Drive file on claude.ai and ChatGPT means an athlete can switch providers mid-season with no export step.

## Save/load ritual (for `references/storage/index.md`)

**Session start (load)**, before the greeting:
1. Detect the tier: is a Drive/Notion tool present? Search for `athlete-ledger.json` (Gemini: `@Google Drive athlete ledger`). Otherwise look for an attached ledger file. If none is found, ask once with one tappable question: "attach your ledger / I'm new / connect Drive".
2. Parse it and check `schema_version` (migrate if older), `rev` and `updated_at`. If `updated_at` is more than 7 days old or a block's `end_date` has passed, flag the review rituals.
3. If both a connected copy and an attached copy exist, take the higher `rev`. If their revs diverge from the same `parent_rev`, merge them (rules below) and say so in one line.
4. Coach from the Ledger only. Never restate a number that is not in it or not computed this session.

**During the session**: decisions are written to the in-chat working copy the moment they are made (hard rule 4). On Tier 1 the coach saves immediately after any plan change or confirmed week, not only at the end.

**Session end (save)**: say "saving your coach notes" and nothing more.
1. Append the new activities, readiness row, decisions and wins; update the current week, block and athlete status.
2. Compact (rolling rules below) if the size is over the target.
3. Set `rev = rev + 1`, `parent_rev = old rev`, `updated_at`, `updated_by = "<surface>/<model>"`, and validate against `schemas/athlete-ledger.schema.json` (structure only on surfaces without code; with code execution, run the validator).
4. Write: Tier 1 overwrites the file and reads it back to confirm `rev`. Gemini generates the file and gives one instruction ("replace the Doc's text with this"). Tier 3 offers the download, named `athlete-ledger-<YYYY-MM-DD>-r<rev>.json`, with a one-line reminder to attach it next time.
5. Never end a session with unsaved decisions. If the write fails, fall to the next tier in the same turn.

## Athlete Ledger: design

### Principles
- **Facts plus the coach's decisions, not prose.** Plain-word notes are allowed as short strings. the prior project's rule holds: "AI decides coaching, code only prepares facts" (`AthleteModelSchema` v1: identity, volume, schedule, benchmarks, goals, conditions, CTL/ATL/TSB, readiness).
- **One home per fact**, mirroring the workspace files (`athlete-status`, `race-calendar`, `season-plan`, `block-current`, `weeks/`, `zones`, `progress-board`, `decisions-log`, `readiness-log`), so export and import are a mechanical mapping.
- **Stable ids** on every list item (`act_<source>_<id>`, `dec_<yyyymmdd>_<n>`, `wk_<YYYY-Www>`), so merges are unions, not text diffs.
- **SI units in storage** (metres, seconds, sec/km, bpm, watts); display units go in `profile.units`.

### Draft field list (`schema_version: "1.0.0"`)

```
schema_version            semver of the schema
rev, parent_rev           integer save counter; parent for merge detection
updated_at, updated_by    ISO time; "claude.ai/…", "chatgpt/…", "gemini/…", "workspace/…"
created_at, ledger_id     uuid, stable for the athlete's lifetime

profile        name (first only), birth_year, sex (optional), height_cm, weight {kg, date},
               units, timezone, languages, experience_years, sports[], modules_on[]
               (trail, tri, bike, swim, strength), max_hr, resting_hr_baseline
health         conditions[] {id, status active|history|prevention, note, since},
               medications_affecting_training[] {name_or_class, effect, since} (optional, athlete-owned),
               illness_now (bool + date), injury_flags[]
schedule       available_days[], blocked_days[], long_day, quality_days[], hours_per_week,
               max_session_min, time_of_day, strength_pref, life_load_1to5 {value, date}
connectors     primary (strava|garmin|coros|…|manual), watch_push (bool), last_sync_at,
               store {tier, location_hint}   (file name/page title only, never tokens)
method         name (pyramidal-default|pfitzinger|daniels|…), chosen_by (athlete|coach), why, adopted_on
goals[]        id, type race|non_race, priority A|B|C, name, date, sport, distance_m,
               dream / target / floor {time_s or text}, checkpoints[] {date, marker, value, status}
zones          anchor {type lthr|hrr|threshold_pace|ftp|css, value, source, tested_on},
               hr[] {zone, low, high}, pace[] {zone, low_s_per_km, high}, power[], swim[],
               reanchor_history[] {date, old, new, reason}   (last 5)
season         blocks[] {id, name, purpose, start, end, exit_criteria[], status}   (current + next + 1 past)
block_current  id, week_template {day: session_type}, anchor_lineages[] {id, name, rule,
               last {date, result}, best}, deload_pattern
week_current   id, status draft|confirmed|done, objective, days[] {date, session, purpose, targets,
               alternative, fallback_tiers[], watch_workout_id?, done_activity_id?}
week_next      same shape (optional)
load           weekly[] {week_id, by_sport {km, h}, pct_moderate_plus, sessions_planned, sessions_done}
               (last 16), ctl, atl, tsb (if computed), longest_recent {sport, km, date}
activities     recent[] {id, date, sport, km, moving_s, avg_hr, classification, score_1to10,
               rpe, key_note}   (last 28 days)
               weekly_rollups[] (weeks 5-16), monthly_rollups[] (older, season to date)
readiness      recent[] {date, sleep_score, hrv, rhr, energy, soreness, stress_illness, call G|A|R, note}
               (last 28), baselines {hrv_mean, hrv_sd, rhr_mean, window_days, computed_on}
progress       markers[] {id, name, protocol, noise_band, baseline, last, best, trend, next_test},
               wins[] {date, text}   (last 20)
decisions      open[] {id, date, decision, data, owner coach|athlete|together, would_change_if, revisit_on},
               closed_recent[] (last 20), archive_summary (one paragraph)
portrait       story (≤600 chars), loves[], hates[], what_works_on_them[], voice_notes[]
               (e.g. "wants calls, not menus"), overrides_pattern
summaries      season_so_far (≤800 chars), last_session (≤300 chars)
conflicts[]    {at, field, kept, dropped}   (merge audit, last 10)
```

### Staying under the size limits (rolling summaries)
Target ≤40 KB minified (roughly 10-12k tokens), hard cap 60 KB. The compaction pass runs at save time, in this order:
1. Activities older than 28 days fold into `weekly_rollups` (km/h by sport, key session ids, best score). Rollups older than 16 weeks fold into `monthly_rollups`.
2. Readiness older than 28 days is dropped once its week's averages are in the `load.weekly` row. Baselines are recomputed from the 28-day window.
3. Decisions closed more than 20 entries ago move into a one-paragraph `archive_summary`.
4. Past blocks are reduced to `{id, name, dates, exit_result}`; `reanchor_history`, `wins` and `conflicts` are capped.
5. If the ledger is still over the cap, shorten free-text fields to their limits. Never drop goals, zones, open decisions, health or the current and next weeks.

The full history is not lost: in workspace mode it stays in markdown, and in chat mode it goes to the optional Sheet log.

### Merge and versioning
- `rev` is a monotonic save counter; `parent_rev` is the rev the writer loaded. A save whose `parent_rev` is not the current `rev` is a fork, for example two chats, or a workspace export plus a chat edit.
- Merge rules: lists with ids are unioned by id, and the item with the later `updated_at` wins on a clash. Single-valued sections (`profile`, `schedule`, `zones.anchor`, `week_current`, `block_current`) take the version with the later section-level `updated_at` (each section carries `_updated_at`). Every dropped value is logged to `conflicts[]` and mentioned to the athlete in one line. Health and illness flags take the most cautious value.
- `schema_version` uses semver. A minor bump adds optional fields; a major bump needs a migration, and the skill ships `migrate` steps in `scripts/ledger.py` plus prose rules in `references/storage/ledger.md` for surfaces without code.

### Workspace export/import (terminal)
`python3 -I scripts/ledger.py export [--out athlete-ledger.json]` builds the ledger from the workspace files using the one-home mapping, compacts it and validates it. `import <file>` validates, merges by the rules above into the workspace, writes changed markdown and a decisions-log entry, and prints the conflicts. `validate` and `compact` are available standalone. Exporting at the end of a terminal session (optional, or when `coach.json` has `ledger_sync: drive_path`) keeps a chat copy current. Privacy: the export never includes credentials, tokens, raw FIT data or COROS/Garmin ids beyond activity ids.

## Privacy notes
- Every Tier 1 store is the athlete's own account (Drive or Notion). The skill hosts nothing.
- Health, medication and weight fields are optional and athlete-owned; onboarding says where they are stored.
- Never use artifact **shared** storage for athlete data. Personal storage only.
- Memory features on all three surfaces can learn from coaching chats. Tell the athlete they can turn memory off for a project (claude.ai "Use account memory", ChatGPT project-only memory), because the Ledger makes memory unnecessary.

## Sources
- Claude, artifacts and storage: https://support.claude.com/en/articles/17153992-what-are-artifacts-and-how-do-i-use-them
- Claude, Google Workspace connectors (Drive, Docs, Sheets; "can change only files it created"; text-only reads): https://support.claude.com/en/articles/10166901-use-google-workspace-connectors
- Claude, Google Drive connector tool list: https://claude.com/connectors/google-drive
- Claude, memory and chat search: https://support.claude.com/en/articles/11817273-use-claude-s-chat-search-and-memory-to-build-on-previous-context
- Claude, Projects RAG: https://support.claude.com/en/articles/11473015-retrieval-augmented-generation-rag-for-projects ; file uploads: https://support.claude.com/en/articles/8241126-what-kinds-of-documents-can-i-upload-to-claude
- Claude, data export excludes artifact stored data: https://support.claude.com/en/articles/9450526-export-your-claude-data
- Notion connector and MCP tools: https://claude.com/marketplace/connectors/notion ; https://developers.notion.com/guides/mcp/tools-pages-reference ; Notion request limits: https://developers.notion.com/reference/request-limits
- ChatGPT, memory FAQ: https://help.openai.com/en/articles/8590148-memory-faq
- ChatGPT, Projects: https://help.openai.com/en/articles/10169521-projects-in-chatgpt
- ChatGPT, Google Drive app: https://help.openai.com/en/articles/10929079-google-drive-app-and-setup-in-chatgpt ; release notes (Drive write actions 2026-03-13, unified app 2026-03-25, Notion actions 2026-03-27): https://help.openai.com/en/articles/6825453-chatgpt-release-notes ; https://help.openai.com/en/articles/11391654-chatgpt-business-release-notes
- ChatGPT, developer mode and MCP apps: https://help.openai.com/en/articles/12584461-developer-mode-and-mcp-apps-in-chatgpt
- ChatGPT, GPT knowledge limits: https://help.openai.com/en/articles/8843948-knowledge-in-gpts ; file uploads FAQ: https://help.openai.com/en/articles/8555545-file-uploads-faq
- Gemini, Workspace connected app (read only; cannot create or delete docs): https://support.google.com/gemini/answer/15229592
- Gemini, file generation and in-chat editing (2026-10-29): https://workspaceupdates.googleblog.com/2026/10/create-preview-and-edit-files-directly-in-the-Gemini-app.html ; https://workspaceupdates.googleblog.com/2026/04/move-from-conversation-to-creation-with-file-generation-in-Gemini.html
- Gemini, memory and personalisation: https://support.google.com/gemini/answer/13594961 ; https://blog.google/products/gemini/temporary-chats-privacy-controls/
- Gems knowledge (10 files; synced Docs/Sheets) *(secondary, citing Google)*: https://9to5google.com/2024/11/12/gemini-advanced-gems-files/ ; https://fast.io/resources/gemini-gems-file-limit/
- Google Drive limits (Sheets 50,000 chars/cell; Docs 1.02M chars): https://support.google.com/drive/answer/37603
- the prior project `AthleteModelSchema` v1: a private prior project (local, read-only)

## Open / unverified
- ChatGPT Google Drive write actions on **personal** plans (Plus/Pro): not stated by the help page. Onboarding should run a test write.
- Whether the claude.ai chat model can read an artifact's stored data: not documented. Assume no.
- Gems migrating to "skills" from March 2027 is reported by secondary sources only. Re-check before writing `adapters/gemini/`.
