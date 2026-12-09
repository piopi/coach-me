# Endurance coach on Gemini

There is no Gem. Google is replacing Gems with Gemini skills: personal accounts went read-only on 2026-11-17, and Gems are removed on 2026-12-17. Workspace business accounts follow in March 2027 ([Gems to skills transition](https://support.google.com/gemini/answer/18560919?hl=en)). Every account gets the same skill.

## Gemini web and the Mac app

1. Build the zip from the repo root:

   ```sh
   python3 -I scripts/package.py
   ```

   This writes `dist/endurance-coach-skill.zip`, with root folder `endurance-coach/`.
2. On gemini.google.com (or the Mac app; upload doesn't work on mobile), open **Customize → Skills → Create → Upload** and choose the zip or the `skills/endurance-coach` folder ([manage skills](https://support.google.com/gemini/answer/17094296?hl=en)).
3. Start a chat and say "coach me".

### Limits the packager enforces for Gemini

From [transfer skills](https://support.google.com/gemini/answer/18977944?hl=en):

- `name` is kebab-case, at most 64 characters, and matches the folder name.
- The body of `SKILL.md` is not empty.
- At most 100 files in the skill.
- No `.ts`, `.tsx`, `.jsx`, `.php` or `.sql` files, no nested archives, no `__pycache__`, and no raw images. Gemini drops these on import, so the packager fails the build if any are present, and strips `__pycache__` itself.

### How it behaves on Gemini web

- **No internet from scripts.** Gemini runs skill scripts offline. The skill's scripts are standard-library Python, and data pulls fall back to "paste or upload your export".
- **The week page is a markdown table.** Skills don't work with Canvas yet.
- **Saving.** Gemini can read Drive but can't overwrite a Drive file. Keep a Google Doc named **Athlete Ledger** and start each chat with `@Google Drive athlete ledger`. After a save, the coach gives you the new Ledger and one instruction: paste it over the Doc's old text.

## Gemini CLI and Antigravity CLI

Run `./install.sh` from the repo root. It links the skill into `~/.agents/skills/`, which Gemini CLI reads as an alias of `~/.gemini/skills/`. If `~/.gemini/config/` exists, it also links `~/.gemini/config/skills/`, which the Antigravity App and CLI share. It never links `~/.gemini/skills/` as well, because a second copy would list the skill twice.

Gemini CLI reads `GEMINI.md` by default. To make it also read an athlete workspace's `AGENTS.md`, add this to `~/.gemini/settings.json`:

```json
{ "context": { "fileName": ["AGENTS.md", "GEMINI.md"] } }
```
