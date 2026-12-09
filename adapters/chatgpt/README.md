# Endurance coach on ChatGPT

How you install depends on your ChatGPT plan. (Custom GPTs aren't an option: OpenAI is [retiring them](https://help.openai.com/en/articles/8554407-gpts-in-chatgpt) on December 11, 2026.)

Build the files first, from the repo root:

```sh
python3 -I scripts/package.py
```

That writes `dist/coach-me-skill.zip` and `dist/chatgpt-project-kit/`.

## Business, Enterprise, Healthcare, Edu: upload the skill

1. Open **Plugins → Skills → Upload from your computer** ([Skills in ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)). Your admin may need to allow uploads.
2. Upload `dist/coach-me-skill.zip`. Its root folder is `coach-me/`, with `SKILL.md` inside.
3. Start a chat and say "coach me". The skill runs onboarding the first time.

Or install the whole repo as a plugin. The repo root has `plugin.json`, and the skills in `skills/` are found automatically. The ChatGPT desktop app also reads `.claude-plugin/marketplace.json`.

## Free, Go, Plus, Pro: the Project kit

Use this route when your plan has no skill upload. On 2026-12-08 OpenAI documented skill upload only for Business, Enterprise, Healthcare and Edu. Check **Plugins → Skills** first: if you have it, use the route above.

1. Create a Project named **Coach**.
2. Open the Project's **Instructions** and paste in the whole of `dist/chatgpt-project-kit/project-instructions.md`.
3. Upload the knowledge files into the Project's files. ChatGPT takes 10 files per upload batch.
   - Go, Plus or Pro: everything in `knowledge/` (up to 20 files, which leaves room for your Ledger).
   - Free: everything in `knowledge-free/` (4 files). Free Projects hold 5 files, so one slot stays free for your Ledger.

   `knowledge-files.txt` lists the upload order. `00-SKILL.md` must be among the files: the instructions point to it.
4. Optional, recommended: connect **Google Drive** (Settings → Apps), so the coach can save your Athlete Ledger there. Without it, the coach gives you a file to download and re-attach, or to keep in the Project's files.
5. Start a chat in the Project and say "coach me".

Run `python3 -I adapters/chatgpt/build_knowledge.py --skill skills/coach-me --out <dir>` to rebuild only the bundles.

### Limits the kit is built to

| Limit | Value | Source |
|---|---|---|
| Files per Project | Free 5, Go/Plus 25, Pro/Business/Enterprise/Edu 40 | [Projects in ChatGPT](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) |
| Files per upload batch | 10 | same page |
| Project instructions | 8,000 characters | Not stated on OpenAI's Projects page. Third-party reports agree on 8,000, the same cap ChatGPT enforces for GPT instructions. The packager fails the build above 8,000. |

## Moving from a terminal workspace

Already coaching in Claude Code, Codex or another terminal agent? Your data comes with you as the Athlete Ledger:

1. Install the skill on ChatGPT by the route for your plan (above).
2. In the terminal, ask the coach to export your Ledger (`ledger.py export`). It writes `athlete-ledger-<date>-r<rev>.json` in your workspace.
3. Attach that file to the first chat (or add it to the Coach Project's files).
4. Say "coach me". The coach loads the Ledger, writes your coaching folder into a connected store (Google Drive, OneDrive, Dropbox, Box or Notion, whichever passes a test write), and carries on from your current week.

Back on the terminal later, the coach imports the newer Ledger from the chat (`ledger.py import`) before coaching.

## How it behaves on ChatGPT

- **State** lives in a `coach-me/` folder in your connected file store, the same tree as on a computer; with nothing connected, a zip (data analysis on) or the Athlete Ledger file to re-attach. Native memory is not the record; `coach-card.md` is what you paste into custom instructions so a new chat knows you.
- **The week page** renders in canvas. Canvas shows the week; it never stores it.
- **Scripts** run only where data analysis is available, and only after the coach saves a script's text to a file. Otherwise the coach follows the prose rules the scripts implement.
- **Watch push.** A COROS watch gets workouts through the COROS app only when ChatGPT lists its write tools, and ChatGPT asks you to approve each write. intervals.icu needs a custom MCP server, which depends on your plan. Otherwise the coach gives you a calendar file (.ics) and FIT files for the week.
- **Questions** come as one batch, as tappable options or as numbered choices you answer in one line ("1b 2a").
