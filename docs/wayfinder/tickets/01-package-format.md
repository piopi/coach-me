---
label: wayfinder:research
title: Package and surface format
status: closed
assignee: claude
blocked_by: []
---

## Question

How should one skill package serve Claude Code, Codex CLI, Gemini CLI, Cursor, claude.ai (skills/Projects), ChatGPT (Custom GPT/Projects) and Gemini (Gems)? What is the current state (Dec 2026) of the Agent Skills open standard (SKILL.md) across providers, AGENTS.md support, install locations, size limits for instructions/knowledge files, and script execution per surface?

## Resolution

Findings with sources: [research/01-package-format.md](../research/01-package-format.md).

- **One portable `SKILL.md` folder works on every surface in scope.** Claude Code, Codex, Gemini CLI, Antigravity and Cursor load it natively. claude.ai, ChatGPT (Business/Enterprise/Edu) and Gemini web accept it as an uploaded folder or zip. `skills/endurance-coach/` stays the single source.
- **Drop the Custom GPT and Gem adapters.** Custom GPTs retire on 2026-12-11, and personal plans can no longer create them. Gems are removed on 2026-12-17 and replaced by Gemini skills. The web adapters become packaging scripts plus a README per surface. ChatGPT also gets a Projects kit as the fallback for personal plans (instructions ≤8,000 chars, ≤25 knowledge files, with a 5-file bundle for Free).
- **Portable limits the skill must meet:**
  - Frontmatter keys: only `name`, `description`, `license`, `compatibility`, `metadata` (claude.ai hard-errors on any other key).
  - `name: endurance-coach`, matching the folder name.
  - `description` ≤200 chars, because the claude.ai help center says 200 while the spec says 1,024.
  - SKILL.md under 500 lines and under 24 KB (Antigravity truncates beyond that).
  - At most 100 files in the whole folder, none of them `.ts`/`.tsx` or nested zips (Gemini).
  - Scripts are python3 stdlib only and must work offline (Gemini web and the Claude API have no network).
- **install.sh** symlinks the folder (with a `--copy` fallback) into:
  - `~/.agents/skills/` (Codex, Gemini CLI, Cursor, generic agents)
  - `~/.claude/skills/` (Claude Code, which doesn't read `.agents/`)
  - `~/.gemini/config/skills/` (Antigravity, only if that dir exists)
  
  `--project DIR` links `DIR/.agents/skills` and `DIR/.claude/skills`. It never also links `~/.gemini/skills`, `~/.cursor/skills` or `~/.codex/skills`, to avoid duplicate listings. It also has `--check` and `--uninstall`.
- **Plugin distribution:** add a root `plugin.json` (OpenAI Agent Plugins) and `.claude-plugin/marketplace.json`. Users can then run `codex plugin marketplace add` or `/plugin marketplace add` instead of cloning. The ChatGPT desktop app reads the Claude marketplace file too.
- **Athlete workspace instructions:** the workspace carries an `AGENTS.md`, which Codex, Cursor, Antigravity and Claude Code read (Claude Code only when there is no CLAUDE.md). Gemini CLI needs the `context.fileName` setting; `coach_init.py` prints it.
- **Questions:** the skill uses the native question tool when one exists: AskUserQuestion, Gemini `ask_user`, Codex `request_user_input` (Plan mode only by default), Cursor AskQuestion, claude.ai interactive inputs. Otherwise it falls back to numbered choices.
- **Week page:** terminal → HTML file; claude.ai → artifact; ChatGPT → canvas; Gemini web → markdown table, because Gemini skills don't support Canvas yet.
- **Not verified:**
  - The GPT and ChatGPT Project instruction char limits.
  - Whether Plus/Pro can upload skills.
  - Whether skill scripts can run in the ChatGPT UI.
  - Whether ChatGPT and Gemini web have a question UI.
  - The claude.ai zip size cap.
  
  Re-check these at build time.
