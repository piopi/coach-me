# Chat stores: saving the Ledger on claude.ai, ChatGPT and Gemini

Read when: you are in a web chat with no filesystem, setting up storage at onboarding, loading or saving the Athlete Ledger, or a save just failed.

Checked on 2026-12-08. These surfaces change monthly; when a step below fails because the product changed, fall to the next tier and tell the athlete in one line (`index.md`, When a write fails).

## Tiers

A store of record is a file the coach can both read and **overwrite**. Pick the highest tier the surface and the athlete's setup support:

| Surface | Tier 1 | Tier 2 | Tier 3 (always works) |
|---|---|---|---|
| claude.ai | Google Drive connector: `athlete-ledger.json` in the folder `Endurance Coach`, created by the coach | Notion page "Athlete Ledger" | Download and re-attach |
| ChatGPT | Google Drive app with write actions: the same file | Notion app with write actions | Download and re-attach (or keep it in the Project's files) |
| Gemini web | Google Doc "Athlete Ledger": the coach reads it, the athlete pastes the update (Gemini cannot overwrite Drive files) | none | Download and re-attach |

The same Drive file serves claude.ai and ChatGPT, so an athlete can switch providers mid-season with no export step. Record the tier and the file name (never a link with a token) in `connectors.store`.

**Download names:** `athlete-ledger-<YYYY-MM-DD>-r<rev>.json`, e.g. `athlete-ledger-2027-01-14-r37.json`. When several are attached, the highest `rev` is the one to load.

## Renderers are not memory

- **Artifacts (claude.ai) and canvas (ChatGPT, Gemini)** render the week page, readiness tracker and progress board, seeded from the Ledger each session. Their stored data is not readable by the chat model as far as the docs say, is missing from data exports, and a canvas lives inside one chat. Write state to the Ledger; render from it. Use only personal artifact storage, never shared storage, for anything about the athlete.
- **Native memory** (all three surfaces) summarises loosely and cannot be addressed field by field. It may hold portrait-level facts ("prefers reps to long tempos"); numbers come only from the Ledger. Tell the athlete once, at setup, that they can turn memory off for the coaching project because the Ledger makes it unnecessary.
- **Project files and knowledge** are read-only to the model: right for the skill's references and for an attached Ledger, never a place the coach saves to.

## claude.ai

### First-time setup (the athlete does this once)

1. Connect Google Drive: the + menu in the chat box (or Settings → Connectors) → Google Drive → sign in and allow.
2. Say "set up my coach storage". The coach then:
   1. creates the folder `Endurance Coach` if the Drive tool allows, else works at the Drive root;
   2. **creates** `athlete-ledger.json` itself with the Ledger from onboarding (`create_file`). Claude can edit only files it created, so an uploaded or copied ledger is read once and re-saved as a new file the coach creates;
   3. reads it back (`read_file_content` or `download_file_content`) and checks `ledger_id` and `rev`;
   4. tells the athlete in one line: "Your coach notes live in Drive → Endurance Coach → athlete-ledger.json."
3. Optional: the Google Sheets connector and a Sheet `Endurance Coach log` that the coach appends readiness rows and activity summaries to, as the full history the Ledger compacts away.

No Drive: offer Notion (connect it the same way; the coach creates a page "Athlete Ledger" and stores the JSON split across code blocks of at most 2,000 characters, in order). Neither: Tier 3.

### Load

1. `search_files` for `athlete-ledger.json` (Tier 2: fetch the "Athlete Ledger" page and join its code blocks in order).
2. Also check the chat and project for an attached `athlete-ledger*.json`. Both present: highest `rev`, or merge a fork (`ledger.md`, Merge).
3. Parse, check `schema_version`, then continue with `index.md`, Find the store.

### Save (after every decision, after a confirmed week, at session end)

1. Run the save sequence (`ledger.md`): changes, compact, `rev + 1`, validate (with code execution, run `ledger.py validate`).
2. Overwrite the file with `update_file` (Tier 2: rewrite the page's code blocks).
3. Read it back and confirm the new `rev`. A mismatch or error means the write failed: next tier.
4. Tier 3: write the file with code execution (or as a downloadable file) named per the rule above, and say: "Download this and attach it at the start of next session."

## ChatGPT

The skill has to be installed on ChatGPT before any of this works: skill upload on Business, Enterprise and Edu plans, the Project kit on personal plans (install guide: the `adapters/chatgpt` folder of https://github.com/piopi/endurance-coach). An athlete moving from a terminal exports the Ledger there first (`workspace.md`, Moving between modes).

### First-time setup (the athlete does this once)

1. Connect Google Drive: Settings → Apps (Connectors) → Google Drive → connect, granting write access when offered.
2. Say "set up my coach storage". The coach creates `Endurance Coach/athlete-ledger.json`, reads it back and checks `rev`. ChatGPT may ask the athlete to confirm each write: tell them to approve it.
3. **The test write decides the tier.** Write actions on personal plans are not documented; if the create or the read-back fails, try the Notion app with write actions the same way, else use Tier 3. Say which tier you landed on in one line.

### Load

1. Search Drive for `athlete-ledger.json` through the Drive app (Tier 2: the Notion page). In a Project, also check the Project's files for an `athlete-ledger*.json`.
2. Highest `rev` wins; merge a fork. Then `index.md`, Find the store.

### Save

1. Save sequence (`ledger.md`); with data analysis available, validate with `ledger.py validate`.
2. Overwrite the Drive file (Tier 2: update the Notion page) and read back the new `rev`. Failure: next tier.
3. Tier 3: produce the downloadable file named per the rule above. In a Project, the athlete can replace the old Ledger in the Project's files so every chat in the Project sees it; otherwise they attach it next session.

## Gemini web

Gemini can read Drive but cannot overwrite a Drive file from chat, and each generated file is a new file. So the athlete carries every save across one step.

### First-time setup (the athlete does this once)

1. Turn on the Google Workspace connected app in Gemini's Apps settings.
2. The coach generates the first Ledger. The athlete creates a Google Doc named **Athlete Ledger** in Drive and pastes the Ledger in as its only content.
3. Test read: in a new chat, the athlete writes `@Google Drive athlete ledger`; the coach finds the Doc, parses it and confirms `ledger_id` and `rev`. Gemini searches by keyword and needs the `@Google Drive` call in each new chat: tell the athlete to start every session that way.

### Load

1. The athlete starts with `@Google Drive athlete ledger` (or attaches an `athlete-ledger*.json`).
2. Parse the Doc's text as JSON. Highest `rev` wins across Doc and attachments; merge a fork. Then `index.md`, Find the store.

### Save (after a confirmed week and at session end; decisions in between stay in the working copy)

1. Save sequence (`ledger.md`).
2. Generate the Ledger as a file named per the rule above, and give exactly one instruction: "Open your Athlete Ledger Doc, select all, and paste this in place of the old text." Downloading the file works as the same step.
3. Next session, confirm the Doc's `rev` matches the last one you produced. A lower `rev` means the paste didn't happen: ask them to attach the newer file; if it is gone, name what was lost in one line and re-ask only what the coach can't recompute.
