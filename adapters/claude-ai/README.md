# Endurance coach on claude.ai

The skill itself is the adapter: the same `skills/coach-me/` folder that terminal agents read, uploaded as a zip. Claude desktop works the same way.

## Install

1. Build the zip from the repo root:

   ```sh
   python3 -I scripts/package.py
   ```

   This writes `dist/coach-me-skill.zip`. The zip's root folder is `coach-me/`, with `SKILL.md` inside. The packager first checks every limit claude.ai enforces (below) and stops with a precise message if one fails.
2. In claude.ai, turn on **Settings → Capabilities → Code execution and file creation**. Skills need it.
3. Open **Customize → Skills → + → Upload a skill** and choose the zip ([Using skills in Claude](https://support.claude.com/en/articles/12512180-using-skills-in-claude)).
4. Start any chat and say "coach me". The first run onboards you.

Skills work in any chat, including inside Projects. A skill uploaded to claude.ai is not synced with Claude Code or the API: install it in each place you use.

## Where your data lives

The coach keeps the same coaching folder it keeps on a computer, in a file store you connect:

1. A connected store (best): Google Drive, or another connector that can read, write and list files. The coach creates a `coach-me/` folder and writes small files into it. On Drive, Claude can edit only files it created, so let it create the folder and don't copy files in by hand.
2. Nothing connected, with code execution on: the coach hands you the folder as a zip to attach next time.
3. Otherwise: one JSON file (the Athlete Ledger) to download and attach next time.

The folder holds `coach-card.md`, a short card with who you are, your preferences and where your data lives. Paste it into a Project's instructions so every chat there knows you.

Coming from a terminal workspace: export your Ledger there (`ledger.py export`) and attach it to your first chat here; the coach writes your folder from it.

An optional Project named "Coach" keeps your coaching chats together. Artifacts render the week page, but they never store your data.

## Limits the packager enforces

| Rule | Why |
|---|---|
| Frontmatter keys only `name`, `description`, `license`, `compatibility`, `metadata` | claude.ai rejects an upload with any other key ([Claude Code skills](https://code.claude.com/docs/en/skills)) |
| `name` equals the folder name, lowercase with hyphens, no "claude" or "anthropic" | upload rule |
| `description` at most 200 characters | the [help center](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills) says 200; the platform docs say 1,024; we meet the stricter one |
| No XML tags in the description | upload rule |
| Under 30 MB uncompressed | API upload cap ([skills guide](https://platform.claude.com/docs/en/build-with-claude/skills-guide)); claude.ai doesn't state its own |

Scripts run in claude.ai's code-execution sandbox, whose network access depends on your admin settings. So the skill's scripts are Python standard library only, and anything that needs the network has a paste-or-upload path.
