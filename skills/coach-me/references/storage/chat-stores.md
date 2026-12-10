# Chat stores: the coaching folder on claude.ai, ChatGPT and Gemini

Read when: you are in a web chat with no filesystem, setting up storage at onboarding (step 8), the memory check finds the storage location unreachable, loading or saving the athlete's state from a chat, or a save just failed.

A chat keeps the same coaching folder a terminal does (`workspace.md`, Layout), in whatever file store the athlete has connected. Pick the first option the chat supports:

1. **Folder in a connected store**: any tool that can read a file, write a file and list a folder (Google Drive, OneDrive, Dropbox, Box, Notion, GitHub, or another). The coach creates `coach-me/` there itself.
2. **Zip**: nothing connected, but code execution: the folder travels as `coach-me-<YYYY-MM-DD>.zip` the athlete re-attaches (Zip, below).
3. **Ledger**: neither: one JSON file, the single-file fallback (Ledger fallback, below; shape in `ledger.md`).

## Storage connectors by surface

Checked on 2026-12-09 against each vendor's help pages and release notes. These change monthly: the test write at setup is what decides, never this table. When a step fails because the product changed, fall to the next option and tell the athlete in one line (`index.md`, When a write fails).

| Store | claude.ai | ChatGPT | Gemini web |
|---|---|---|---|
| Google Drive | Yes: create files and folders, read; changes only files Claude created (verified, Claude Help Center "Use Google Workspace connectors") | Yes where authorized: "ChatGPT can update the source file directly" (verified, release notes 2026-08-13, Plus, Pro and work plans); shared drives not included | Read only through the Google Workspace app; files it generates are new files, never an edit of an existing one (verified, Workspace Updates 2026-10). Use the Ledger fallback |
| OneDrive | Through the Microsoft 365 connector: read and search (unverified for writes) | Microsoft write actions exist on work plans, off until an admin turns them on (verified); personal plans unverified | No |
| Dropbox | Directory connector (unverified for writing files) | App with write scopes (`files.content.write`) where supported (OpenAI community announcement; unverified per plan) | No |
| Box | Connector can upload new files and versions (unverified, third-party summaries) | App with read-write scopes where supported (OpenAI community announcement; unverified per plan) | No |
| Notion | Connector creates and updates pages (unverified, third-party summaries) | App with write actions where supported (unverified per plan) | No |
| GitHub | A GitHub MCP connector with file write tools, where the athlete adds one (unverified on personal plans) | Not documented for writing files | No |

The same folder serves claude.ai and ChatGPT when both can write to the store, so an athlete can switch providers mid-season with no export step.

**Google Drive on claude.ai edits only files Claude created.** Say so when you set it up: the athlete should let the coach create `coach-me/` and its files, and not upload or copy files into it by hand. A file Claude didn't create (an upload, a desktop-synced file, a copy) is read once and re-saved as a new file the coach creates, and you say so in one line.

## Setting up the folder (onboarding step 8)

1. **Detect** the store tools loaded in this chat by their names (Drive, OneDrive or Microsoft 365, Dropbox, Box, Notion, GitHub, anything with read, write and list). None: offer the one most likely to work on this surface from the table, as a one-line how-to ("+ menu → Connectors → Google Drive"), and offer the zip or Ledger fallback in the same line.
2. **Propose** where to keep the folder in one line ("I'll keep your coaching folder in Google Drive → coach-me, so any chat can pick it up."). The athlete owns this choice.
3. **Create** `coach-me/`, then write exactly these files, each with what onboarding filled (shapes: `index.md`, Record map; every path is the terminal path):

   | When | Files |
   |---|---|
   | Setup (step 8) | `coach-card.md`, `coach.json`, `data/athlete/profile.md`, `data/athlete/status.md`, `data/athlete/goals.md`, `data/athlete/portrait.md`, `data/plans/zones.md` |
   | Season and week 1 (step 9) | `data/plans/season.json`, `data/plans/season.md`, `data/plans/block-current.md`, `data/plans/weeks/YYYY-Www.json` and `.md` (and the bridge week's pair when there is one), `data/progress-board.md`, `data/races/<slug>.json` for a race with a plan |
   | The first decision (usually the method, step 6) | `data/decisions-log.md`; after that, decisions go into the day's log file (`workspace.md`, Day rows) |
   | Their first use | `data/training-log/YYYY/MM/YYYY-MM-DD.md` (first activity or check-in), `data/readiness-log.md` (first fold), `data/strength/` (first strength program) |

   Skipped as empty templates: the READMEs, `data/plans/workout-bank.md`, `data/plans/blocks/`, `data/races/_race-plan.template.json`, the strength files until strength is programmed. A missing file reads as empty.
4. **Test write and read back**: read back the first line of each file you created and check it is what you wrote (`# Coach card: <name>`, `{` for JSON, the file's `#` title), then check `coach-card.md`'s Setup. A failed create or read-back falls to the next store, then to the zip or Ledger, said in one line.
5. **Write the card's Setup**: watch connector, storage location (`google-drive:coach-me/`, `onedrive:coach-me/`, `dropbox:coach-me/`, `box:coach-me/`, `notion:coach-me`, `github:<repo>/coach-me/`), Sheet log or `none`, units, timezone, method; the same values in `coach.json` (`storage.location`, `storage.sheet`).
6. **Tell them** in two lines where their folder lives, and that they can paste the card into this app's standing instructions (Claude Project instructions; ChatGPT custom instructions or a Project's instructions) so every new chat knows them and where to look (`index.md`, Coach card).

## Each session on the folder

**Read only what the session needs**, never the whole tree: `coach-card.md`, `data/athlete/status.md`, `data/plans/block-current.md`, this week's `data/plans/weeks/YYYY-Www.md` and `.json`, and the recent day files the session needs (latest log, the last instance of a lineage, the last few days' readiness rows). Open goals, zones, the season or the progress board when the ritual calls for them.

**Write small files, one at a time, and read each back once:**

- A new activity: write that day's log file (`data/training-log/YYYY/MM/YYYY-MM-DD.md`); a second activity the same day rewrites that one small file.
- The readiness row and any decision: into the day's log file (`workspace.md`, Day rows), never into the readiness or decisions log.
- The week record, status and card: rewritten whole; they are small.
- Big files (the logs, a long block history) are rewritten only at the weekly review, read once, written once, read back.

With code execution, validate a week before writing it (`week_page.py` on the JSON) and lint each day file (`log_lint.py`), on a copy in the sandbox.

## Zip (nothing connected, code execution)

1. At the first save, build the folder in the sandbox with `python3 -I <skill>/scripts/coach_init.py <dir> --storage-location zip:coach-me/` (`<dir>` a new `coach-me` folder) and write onboarding's records into it.
2. Hand it over as `coach-me-<YYYY-MM-DD>.zip` after a confirmed week and at session end, with one line: "Download this and attach it at the start of next session."
3. Next session: unzip the attached file into the sandbox, run `python3 -I <skill>/scripts/session_brief.py --workspace coach-me`, and coach from it like a terminal workspace. Several zips attached: the newest date wins; tell the athlete which you took.

## Ledger fallback (no store, no code)

The Ledger is one JSON file the athlete carries (`ledger.md`). It holds the card verbatim (`card.text`), 28 days of detail and rollups beyond.

**Download names:** `athlete-ledger-<YYYY-MM-DD>-r<rev>.json`, e.g. `athlete-ledger-2027-01-14-r37.json`. When several are attached, the highest `rev` is the one to load.

- **Load:** the athlete attaches the newest file (or, in a Project, keeps it in the Project's files). Parse, check `schema_version`, highest `rev` wins; merge a fork (`ledger.md`, Merge).
- **Save:** run the save sequence (`ledger.md`), then produce the file named per the rule above after a confirmed week and at session end: "Download this and attach it next time." Decisions in between stay in the chat's working copy.
- **Gemini web** can read Drive but not overwrite a file. Keep the Ledger in a Google Doc named **Athlete Ledger**: the athlete pastes the Ledger in as its only content, starts each chat with `@Google Drive athlete ledger`, and at each save gets one instruction: "Open your Athlete Ledger Doc, select all, and paste this in place of the old text." Next session, check the Doc's `rev` matches the last one you produced; a lower `rev` means the paste didn't happen: ask for the newer file, and if it is gone, name what was lost in one line and re-ask only what you can't recompute.
- **Moving to a folder later:** with a store connected, write the folder from the Ledger (with code: `coach_init.py`, then `ledger.py import`), check it reads back, then tell the athlete the Ledger file is now a backup.

The Ledger is also the export of any folder (`workspace.md`, Moving between modes): a backup the athlete can keep, and the bridge when a store can't be shared between two places.

## Sheet log (optional)

The daily log files are the history. A Google Sheet log is an extra the athlete can keep for filtering history from a chat, and the only history beyond 28 days on the Ledger fallback. Set it up only when the athlete wants it and a Sheets tool can append; record it in the card's Setup and `storage.sheet` (`google-sheets:Coach Me log`).

| Surface | Sheet log | Checked |
|---|---|---|
| claude.ai | Yes: the Google Sheets connector reads and writes, and edits only files Claude created, so the coach creates the Sheet. On Team and Enterprise an Owner has to enable the connector | 2026-12-08 |
| ChatGPT | Unverified: the Google Drive app covers Sheets and has write actions; appending rows on personal plans is not documented. Try it with a test append; failure means no Sheet log | not verified |
| Gemini web | No: the Workspace app only reads, and each generated Sheet is a new file | 2026-12-08 |

**Setup:** create a Google Sheet named `Coach Me log` (in `coach-me/` where the tool allows) with two tabs, each with the header row below exactly, then append one test row and read it back. A failed test is said in one line ("No history sheet here; your day files keep the full record") and setup goes on.

`activities` tab, one row per activity:

```
date,activity_id,source,sport,km,moving_time,avg_hr,classification,quality_score,rpe,lineage_id,key_note
```

`readiness` tab, one row per day:

```
date,sleep_hours,sleep_score,hrv,rhr,energy,soreness,stress_illness,call,note
```

Values follow the Ledger (`ledger.md`): `activity_id` is `<source>_<id>` (the Ledger id without `act_`), `moving_time` is `H:MM:SS`, `quality_score` is the execution score 1-10, `lineage_id` names the anchor lineage for key sessions and is empty otherwise, `key_note` is one line; `call` is `G` / `A` / `R`, check-in items keep their words ("2 (calves)").

- **Append** the activity row once its log is final (debrief folded in, or at session end), and the readiness row right after the call. Skip a row whose `activity_id` (or `date`, on `readiness`) is already there; never edit or delete rows.
- **Read** filtered rows for a lineage's past instances (`lineage_id`), a month for a review, the same weeks a year ago. Raw splits and laps still come from the connector (`index.md`, History beyond the Ledger).
- **From a terminal:** `python3 -I <skill>/scripts/ledger.py export-log --out DIR` writes the workspace's whole history as `activities.csv` and `readiness.csv` with these headers; the athlete imports each into its tab (File → Import → Append to current sheet).

## Renderers are not memory

- **Artifacts (claude.ai) and canvas (ChatGPT, Gemini)** render the week page, readiness tracker and progress board, seeded from the folder each session. Their stored data is not readable by the chat model as far as the docs say, is missing from data exports, and a canvas lives inside one chat. Write state to the folder; render from it. Use only personal artifact storage, never shared storage, for anything about the athlete.
- **The week and season pages in a chat:** save the week's `YYYY-Www.json` and `YYYY-Www.md` (or the Ledger's week) first, then render from them by the surface's row in `../rituals.md`, Week page: claude.ai with code execution runs `week_page.py --artifact` (and `season_page.py ... --artifact`) in the sandbox and outputs the HTML as an artifact; a chat without code writes the chat template into a canvas or the reply. The rendered page is never saved to the store.
- **Native memory** (all three surfaces) summarises loosely and cannot be addressed field by field. The card is what makes a fresh chat know the athlete; native memory may hold the pointer ("my coaching folder is Google Drive → coach-me"), never numbers. Tell the athlete once, at setup, that they can turn memory off for coaching because the folder and card replace it.
- **Project files and knowledge** are read-only to the model: right for the skill's references, the card and an attached Ledger or zip, never a place the coach saves to.

## Per surface

- **claude.ai.** Connectors: the + menu in the chat box, or Settings → Connectors. Drive is the best-documented store; Claude creates `coach-me/` and every file in it. In a Project, the card pasted into the Project instructions makes every chat in it start from the athlete.
- **ChatGPT.** The skill has to be installed first: skill upload on Business, Enterprise and Edu plans, the Project kit on personal plans (the `adapters/chatgpt` folder of https://github.com/piopi/coach-me). Apps: Settings → Apps → connect, granting write access when offered. ChatGPT may ask the athlete to confirm each write: tell them to approve it. The test write decides the store; failing every app means the zip (with data analysis on) or the Ledger. The card goes into custom instructions or the Project's instructions.
- **Gemini web.** No store can be overwritten from chat: Ledger fallback in a Google Doc (above). Gemini can still read a `coach-me/` folder a terminal keeps in Drive (`@Google Drive coach-me`); new records then travel as the Ledger until the terminal imports them.
