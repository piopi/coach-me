---
label: wayfinder:research
ticket: tickets/01-package-format.md
date: 2026-12-08
---

# Research 01: one skill package across terminal agents and web chats

Question: how should ONE skill folder (`SKILL.md` + `references/` + `scripts/`) ship so it works in Claude Code, Codex CLI, Gemini CLI (and its successor Antigravity CLI), Cursor, other AGENTS.md readers, claude.ai, ChatGPT and Gemini web?

Sources are official docs fetched on 2026-12-08. "Unverified" means no first-party page confirmed it that day.

## Headline findings (what changed in late 2026)

1. **The Agent Skills format is now the common denominator on every surface in scope, web chats included.** Terminal agents read `SKILL.md` folders natively. claude.ai, ChatGPT (Business/Enterprise/Edu) and Gemini Apps all accept a `SKILL.md` folder or zip upload.
2. **Custom GPTs are being retired.** Standard retirement is **2026-12-11**. Personal accounts (Free, Go, Plus, Pro) can no longer create or publish GPTs, and OpenAI points creators to Plugin Creator / plugins ([GPTs in ChatGPT](https://help.openai.com/en/articles/8554407-gpts-in-chatgpt), [Creating a GPT](https://help.openai.com/en/articles/8554397-creating-a-custom-gpt)). **Do not build a Custom GPT adapter.**
3. **Gemini Gems are being replaced by Gemini "skills".** Personal accounts became read-only on 2026-11-17, and Gems are removed on **2026-12-17**. Workspace business accounts follow in March 2027 and education in June 2027 ([Gems to skills transition](https://support.google.com/gemini/answer/18560919?hl=en)). **Do not build a Gem adapter.** Ship the same `SKILL.md` folder.
4. **`.agents/skills/` is the de-facto cross-vendor skills path.** Codex, Gemini CLI, Antigravity and Cursor all read it. Claude Code does not (it reads only `.claude/skills/`).
5. **Gemini CLI was replaced by Antigravity CLI** on 2026-06-18 for unpaid-tier and Google One users ([Gemini CLI skills](https://geminicli.com/docs/cli/skills/)). Paid users still run Gemini CLI, so support both.

## Agent Skills standard (agentskills.io)

Source: [agentskills.io/specification](https://agentskills.io/specification).

- **Folder layout:** `skill-name/SKILL.md` (required), plus optional `scripts/`, `references/`, `assets/` and any other files.
- **Frontmatter:**
  - `name` (required): 1-64 characters, lowercase `a-z0-9-`, no leading, trailing or double hyphen, and it **must match the folder name**.
  - `description` (required): 1-1024 characters, saying what the skill does and when to use it.
  - Optional: `license`, `compatibility` (≤500 chars), `metadata` (string→string map), and `allowed-tools` (experimental).
- **Progressive disclosure:**
  - Metadata costs about 100 tokens.
  - The `SKILL.md` body should be under 5,000 tokens and **under 500 lines**.
  - Resources load on demand. Keep file references one level deep from `SKILL.md`, using relative paths.
- **Validation:** `skills-ref validate ./my-skill` ([skills-ref](https://github.com/agentskills/agentskills/tree/main/skills-ref)).

## AGENTS.md

Source: [agents.md](https://agents.md/).

- An open plain-markdown file stewarded by the Agentic AI Foundation (Linux Foundation). It has no required fields. The nearest file in the directory tree wins.
- Listed readers include Codex, Jules, Cursor, Gemini CLI, VS Code, Copilot coding agent, Zed, Warp, Aider, goose, opencode, Devin, Junie, Amp, Windsurf, RooCode and Kilo Code.
- For this project, AGENTS.md belongs in the **athlete workspace** (session-start ritual and pointers to the skill) and in the repo for maintainers. It is not a substitute for the skill, because web chats do not read it.

## Per-surface matrix

### Terminal / IDE agents

| Surface | Native SKILL.md | User install | Project install | AGENTS.md | Frontmatter / size notes | Scripts | Structured question UI | Rich output |
|---|---|---|---|---|---|---|---|---|
| **Claude Code** | Yes | `~/.claude/skills/<name>/` | `.claude/skills/<name>/`; plugins `<plugin>/skills/<name>/` | Reads `AGENTS.md` when no `CLAUDE.md` exists; CLAUDE.md wins if both ([memory](https://code.claude.com/docs/en/memory)) | Many extra keys (`when_to_use`, `allowed-tools`, `paths`...); unknown keys ignored; description + `when_to_use` truncated at 1,536 chars in listing; keep body < 500 lines; after compaction each skill keeps its first 5,000 tokens ([skills](https://code.claude.com/docs/en/skills)) | Yes, full network ([overview](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)) | `AskUserQuestion`, 2-4 options per question, multiSelect ([user input](https://code.claude.com/docs/en/agent-sdk/user-input)) | Writes HTML and opens it; no native canvas |
| **Codex CLI / IDE / ChatGPT desktop** | Yes | `$HOME/.agents/skills` (admin `/etc/codex/skills`) | `$CWD/.agents/skills` and parents up to repo root | `~/.codex/AGENTS.md` (or `AGENTS.override.md`), then root→cwd, one per dir; **32 KiB combined cap** (`project_doc_max_bytes`) ([AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md)) | `name` + `description` required; optional `agents/openai.yaml` (UI metadata, `policy.allow_implicit_invocation`, `dependencies.tools`); initial skill list capped at 2% of context or 8,000 chars; **symlinked skill folders supported** ([build skills](https://learn.chatgpt.com/docs/build-skills)) | Yes (shell) | `request_user_input` (1-3 questions, 2-3 options), **Plan mode only** unless `features.default_mode_request_user_input=true` (source: GitHub issues [#10384](https://github.com/openai/codex/issues/10384), [#38305](https://github.com/openai/codex/issues/38305), not product docs) | HTML file; no canvas in CLI |
| **Gemini CLI** (paid tiers) | Yes | `~/.gemini/skills/` or alias `~/.agents/skills/` | `.gemini/skills/` or alias `.agents/skills/` (alias wins in same tier) | `GEMINI.md` by default; add `"context": {"fileName": ["AGENTS.md","GEMINI.md"]}` in settings.json ([GEMINI.md](https://geminicli.com/docs/cli/gemini-md/)) | Name + description injected at start; `activate_skill` asks the user for consent ([skills](https://geminicli.com/docs/cli/skills/)) | Yes (shell tool); execution policy not detailed on skills page | `ask_user`: 1-4 questions, choice/text/yesno, header ≤16 chars ([ask_user](https://geminicli.com/docs/tools/ask-user/)) | HTML file |
| **Antigravity CLI / App** (replaces Gemini CLI for free tier) | Yes | `~/.gemini/config/skills/` (shared App+CLI); CLI-only `~/.gemini/antigravity-cli/skills/`, `~/.gemini/skills/` | `<workspace>/.agents/skills/` and parents to repo root (`.agent/skills` legacy); `.gemini/skills` must be moved | Reads `AGENTS.md` and `GEMINI.md` up to repo root; global `~/.gemini/AGENTS.md` | Body truncated at **24,000 bytes** when preloaded; all skills share a 20,000-token budget ([Antigravity skills](https://antigravity.google/docs/skills/), [migration](https://antigravity.google/docs/cli/gcli-migration/)) | Yes | Unverified | HTML file |
| **Cursor** (docs now branded "Grok Build", see note) | Yes | `~/.agents/skills/`, `~/.cursor/skills/`; compat `~/.claude/skills/`, `~/.codex/skills/` | `.agents/skills/`, `.cursor/skills/`; compat `.claude/skills/`, `.codex/skills/` | Root and nested `AGENTS.md` read as rules ([rules](https://cursor.com/docs/context/rules)) | `name` must match folder; extra keys `paths`, `disable-model-invocation`, `icon`, `color`, `metadata` ([skills](https://docs.grok.com/build/agents-window/skills)) | Yes, via agent tools | `AskQuestion`, reliable in Plan mode, model-dependent (forum only, [example](https://forum.cursor.com/t/grok-4-5-cannot-use-askquestion-tool-falls-back-to-inline-questions-composer-2-5-works/165280)) | HTML file |
| **Other AGENTS.md readers** (Copilot agent, Zed, Warp, opencode, goose...) | Varies | `~/.agents/skills` where supported | `.agents/skills` | Yes | Spec limits | Usually | Varies | HTML file |

Note on Cursor: on 2026-12-08, `cursor.com/docs/context/skills` redirected (308) to `docs.grok.com/build/agents-window/skills`, which is branded "Grok Build" but still uses `.cursor/` paths. I could not verify the corporate or product status behind this. The path list above comes from that page.

### Web chats

| Surface | Native SKILL.md | How to install | Frontmatter / size limits | Scripts | Structured question UI | Rich output |
|---|---|---|---|---|---|---|
| **claude.ai** (incl. Projects, desktop) | Yes, custom skills | Zip whose root is the skill folder; Customize → Skills → + → Upload a skill. Needs "Code execution and file creation" on. Free, Pro, Max, Ultra, Team and Enterprise per [help center](https://support.claude.com/en/articles/12512180-using-skills-in-claude); the [platform overview](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview) omits Free (conflict). Skills work in any chat, including inside Projects ([projects vs skills](https://support.claude.com/en/articles/12580051-teach-claude-your-way-of-working-using-skills)). Not synced with Claude Code or the API. | Upload accepts only `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`, and **any other key is a hard error** ([Claude Code skills](https://code.claude.com/docs/en/skills)). `name` ≤64 chars, no "claude"/"anthropic", no XML. `description`: 1,024 in the platform docs vs **200** in the [help article](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills) (conflict). API upload < 30 MB uncompressed ([skills guide](https://platform.claude.com/docs/en/build-with-claude/skills-guide)); claude.ai zip cap not stated. | Yes, in the code-execution VM; network full, partial or none per admin setting | Yes: interactive inputs (multiple-choice, multi-select, ranking), but the model decides when ([visual & interactive](https://support.claude.com/en/articles/13641943-visual-and-interactive-content)) | Artifacts (HTML/React), custom visuals (web/desktop) |
| **ChatGPT** | Yes, for **Business, Enterprise, Healthcare, Edu** (Plugins → Skills tab → Upload from your computer; admins can gate uploads; uploads are scanned) ([Skills in ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)). Skills inside plugins work in Chat and Work on web, desktop and mobile ([build skills](https://learn.chatgpt.com/docs/build-skills)). Plus/Pro: Plugin Creator is the stated GPT replacement, but plan availability for skill upload is **unverified**. | Plugin = `plugin.json` at root + `skills/<name>/SKILL.md` (+ `mcp.json`, `assets/`); also accepts Claude-compatible manifests and `.claude-plugin/marketplace.json` ([package your plugin](https://developers.openai.com/plugins/build/plugins)) | Spec rules; API: zip ≤50 MB, ≤500 files, ≤25 MB per file, exactly one SKILL.md ([API skills](https://developers.openai.com/api/docs/guides/tools-skills)). Consumer UI limits not stated. | API hosted shell: yes. ChatGPT UI: skills "can include scripts", but execution and network are **not documented** | **Unverified** (no first-party doc found) | Canvas (in chats and Projects) |
| **ChatGPT Projects** (fallback for personal plans) | No | Project instructions + uploaded files | Files per project: Free 5, Go/Plus 25, Pro/Business/Enterprise/Edu 40; 10 per upload batch; 512 MB per file and 2M tokens per text file. Instruction length limit **unverified** ([Projects](https://help.openai.com/en/articles/10169521-projects-in-chatgpt)) | Data analysis can run Python on uploaded files; running a bundled `.py` from project files is unverified | Unverified | Canvas |
| **Custom GPTs** | n/a, **retiring 2026-12-11**; no new GPTs on personal plans | – | 20 knowledge files, 512 MB each ([Knowledge in GPTs](https://help.openai.com/en/articles/8843948-knowledge-in-gpts)); 8,000-char instruction limit widely cited but **unverified** | Code Interpreter | – | Canvas |
| **Gemini web / app** (skills replace Gems) | Yes | Customize → Skills → Create → Upload a `SKILL.md`, folder or zip (one skill at a time); upload works only on web (gemini.google.com) and the Mac app; up to 100 active skills ([manage skills](https://support.google.com/gemini/answer/17094296?hl=en)) | `name` kebab-case ≤64 and must match folder; `description` ≤1,024; body non-empty; **≤100 files, ≤100 MB total, SKILL.md <10 MB**. Dropped on import: `.ts`/`.tsx`/`.jsx`/`.php`/`.sql`/etc, `__pycache__`, nested archives, raw images ([transfer skills](https://support.google.com/gemini/answer/18977944?hl=en)). `.py`, `.sh`, `.js`, `.json`, `.yaml`, `.md` supported. | Scripts allowed, but **no internet or external API calls** | Unverified | Canvas exists, but **skills don't yet work with Canvas** ([transition](https://support.google.com/gemini/answer/18560919?hl=en)) |
| **Gemini Gems** | n/a, removed 2026-12-17 (personal) | – | – | – | – | – |

## Constraints this imposes on our package

- **Frontmatter:** use only `name: endurance-coach`, `description`, `license`, `compatibility` and `metadata`. claude.ai hard-errors on any other key. Surface-specific extras go in sidecar files (`agents/openai.yaml`) or are omitted.
- **Description:** must be ≤1,024 chars by spec. Aim for **≤200 chars** so the conflicting claude.ai help-center rule cannot bite. Put the trigger words ("training plan", "run", "COROS/Garmin/Strava", "race") in the first 200 characters.
- **SKILL.md body:** < 500 lines and < 5,000 tokens. It must also stay **< 24,000 bytes** (Antigravity truncation). The spec's ~250-line target satisfies all three.
- **File count:** the whole skill folder must hold **≤100 files** (Gemini). Use only `.md`, `.py`, `.json`, `.yaml`, `.sh` and `.html` templates; no `.ts`/`.tsx`, no nested zips, no `__pycache__`. Exercise photos (if ever bundled) would blow the count and are stripped by Gemini, so they stay out of the skill folder.
- **Scripts:** python3 stdlib only, offline-safe. Gemini web and the Claude API have no network. Connector scripts that need the network must degrade to "paste/upload your export" in chat mode.
- **Questions:** the skill names the native tool when present (AskUserQuestion, `ask_user`, `request_user_input`, AskQuestion, claude.ai interactive inputs). Otherwise it uses numbered choices ("1b 2a").
- **Week page:**
  - Terminal: HTML file opened locally.
  - claude.ai: artifact.
  - ChatGPT: canvas.
  - Gemini web: **markdown table**, since skills don't work with Canvas yet.

## Recommendation

### Repo layout (amends the spec)

```
skills/endurance-coach/          canonical skill, the only copy of instructions
  SKILL.md                       portable frontmatter only; < 24 KB, < 500 lines
  references/ scripts/ schemas/ templates/
  agents/openai.yaml             optional Codex/ChatGPT UI metadata (ignored elsewhere)
plugin.json                      Agent Plugins manifest (OpenAI); discovers skills/ automatically
.claude-plugin/marketplace.json  Claude Code marketplace; also read by the ChatGPT desktop app
install.sh
scripts/package.py               builds dist/*.zip per web surface and validates limits
adapters/claude-ai/ adapters/chatgpt/ adapters/gemini/
```

### install.sh behaviour

- Create **one symlink per agent family**, pointing at `skills/endurance-coach`. Fall back to a copy with `--copy` (Windows or no-symlink filesystems). Never duplicate the content.
- **User level (default):**
  - `~/.agents/skills/endurance-coach`: Codex, Gemini CLI (alias), Cursor, Antigravity CLI workspace parents, generic agents.
  - `~/.claude/skills/endurance-coach`: Claude Code, which does not read `.agents`.
  - `~/.gemini/config/skills/endurance-coach`, only if `~/.gemini/config` exists (Antigravity App + CLI).
  - Do **not** also link `~/.gemini/skills`, `~/.cursor/skills` or `~/.codex/skills`. Those surfaces already read `~/.agents/skills`, and a second copy risks duplicate listings.
- **Project level (`--project DIR`):** link `DIR/.agents/skills/endurance-coach` and `DIR/.claude/skills/endurance-coach`.
- **Detection:** only create links for agents whose home dir exists. Print what was linked.
- **`--uninstall`:** removes only links that point at this repo.
- **`--check`:** verifies the frontmatter, file count ≤100 and SKILL.md bytes <24,000.
- **Workspace init:** `install.sh` does not touch athlete data. `scripts/coach_init.py` writes the workspace's `AGENTS.md`, plus `CLAUDE.md` containing `@AGENTS.md` only if needed (Claude Code reads AGENTS.md when no CLAUDE.md exists). For Gemini CLI, it prints the one-line `context.fileName` setting.
- **Codex/ChatGPT plugin route:** document `codex plugin marketplace add piopi/endurance-coach` as the alternative to symlinks. For Claude Code, document `/plugin marketplace add piopi/endurance-coach`.

### adapters/claude-ai

- `README.md`:
  - Turn on code execution in Settings → Capabilities.
  - Upload `dist/endurance-coach-claude.zip` (zip root = `endurance-coach/`) via Customize → Skills.
  - Optionally create a Project named "Coach" to hold the Athlete Ledger (storage choice deferred to ticket 03).
- No separate instructions file: the skill itself is the adapter.
- The packager strips non-portable keys and asserts description ≤200 chars.

### adapters/chatgpt

- **Business/Enterprise/Edu:** upload the same zip via Plugins → Skills → Upload. Or install the repo as a plugin (`plugin.json` + `skills/`).
- **Personal plans (Plus/Pro/Go/Free), fallback only:** a **Project** kit.
  - `project-instructions.md`: a compact core of mode detection, character, hard rules and rituals index, kept ≤8,000 chars as a conservative cap because the real limit is unverified.
  - `knowledge-files.txt`: an ordered list of ≤25 files (Plus). A `--bundle 5` option concatenates the references into ≤5 files for Free.
- **No Custom GPT** (retiring 2026-12-11). Re-check Plus/Pro skill upload availability at build time.

### adapters/gemini

- `README.md`: upload the skill folder or `dist/endurance-coach-gemini.zip` via gemini.google.com → Customize → Skills (web or Mac app).
- The packager drops anything Gemini strips and asserts ≤100 files and no network-dependent scripts on the chat path.
- The skill renders the week page as a markdown table on Gemini, since skills don't work with Canvas yet.
- **No Gem** (removed 2026-12-17 for personal accounts). Workspace accounts keep Gems until March 2027 but get the same skill.

## Could not verify

- Custom GPT instruction character limit (8,000 is widely cited) and ChatGPT Project instruction limit.
- Whether ChatGPT Plus/Pro can upload skills (the help article lists only Business, Enterprise, Healthcare and Edu) and whether ChatGPT-UI skills execute scripts, and with what network.
- Structured question UI in ChatGPT and Gemini web.
- claude.ai zip size cap, and the description cap conflict (200 in the help center vs 1,024 in the platform docs).
- claude.ai plan list conflict: the help center includes Free, the platform overview does not.
- Codex `request_user_input` and Cursor `AskQuestion` details come from GitHub issues and the forum, not product docs.
- Whether Claude Code follows symlinked skill dirs (Codex documents symlink support; Claude Code's page does not mention it). The `--copy` fallback covers this.
- The Cursor → "Grok Build" docs redirect: product status unclear.
