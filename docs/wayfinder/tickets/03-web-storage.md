---
label: wayfinder:research
title: Web-chat storage
status: closed
assignee: claude
blocked_by: []
---

## Question

On web chats (claude.ai, ChatGPT, Gemini) with no writable filesystem, where can the coach persist the athlete's state between sessions in something other than markdown files? Compare connector-backed stores (Google Sheets/Drive, Notion, claude.ai docs/artifact storage), native memory, project knowledge, and a re-uploaded JSON ledger; pick a tiered default.

## Resolution

Findings: [research/03-web-storage.md](../research/03-web-storage.md).

- **The store of record is one versioned JSON Athlete Ledger** (`athlete-ledger.json`, `schema_version` semver, `rev`/`parent_rev`, `updated_at`/`updated_by`). Native memory on every surface holds portrait-level facts at most and is never trusted for numbers.
- **claude.ai Tier 1: a Google Drive connector file that Claude creates itself.** It can then read it and overwrite it with `update_file`; Drive lets Claude change only files it created. An optional Google Sheet holds the full readiness/activity log. Tier 2 is Notion (JSON split into ≤2,000-character blocks). Tier 3 is a downloaded ledger re-attached each session.
- **ChatGPT Tier 1: the same Drive file via the Google Drive app with write actions**, which launched 2026-03 and are on by default for Business. Personal-plan availability is undocumented, so onboarding runs a test write. Tier 2 is the Notion app; Tier 3 is download and re-attach (or Project files). Actions and developer-mode MCP need a hosted backend, so they are out of scope.
- **Gemini web cannot overwrite Drive files from chat.** The Workspace app is read-only, and file generation creates a new file per prompt. The ledger lives in a Google Doc that a Gem syncs as knowledge or that `@Google Drive` reads. At session end the coach generates the updated ledger and the athlete pastes or uploads it (one step). Download and re-attach is the fallback.
- **Artifact storage and canvas are renderers, not memory.** Artifact storage is up to 100 MB, but it is the artifact's own data: the help page does not say the chat model can read it, and it is not in the data export. They render the week page and trackers seeded from the Ledger. Never use shared artifact storage. Project and GPT knowledge is read-only and reserved for the skill's references.
- **Ledger fields:** profile, health, schedule, connectors/store hint, method, goals (Dream/Target/Floor plus checkpoints), zones (anchor, tables, re-anchor history), season blocks, block_current (template, lineages), week_current/next, load (16 weekly rows), activities (28 days, then weekly and monthly rollups), readiness (28 days plus baselines), progress (markers and wins), decisions (open, last 20 closed, archive summary), portrait, summaries, and a conflicts audit.
- **Size budget:** target ≤40 KB minified, hard cap 60 KB, enforced by a compaction pass at save time (rollups, capped lists, archive summary). Goals, zones, open decisions, health and the current and next weeks are never dropped. Full history stays in workspace markdown or the optional Sheet.
- **Merge:** lists are unioned by stable id; single-valued sections are last-writer-wins on a per-section `_updated_at`; health and illness take the most cautious value. Every dropped value is logged in `conflicts[]` and told to the athlete in one line.
- **Ritual:** at start, find the ledger (connected, then attached, then ask once), take the highest `rev` or merge forks, and check staleness and block end dates. Save right after every decision or confirmed week. At end: append, compact, bump `rev`, validate, write, read back, and fall to the next tier if the write fails. Fallback downloads are named `athlete-ledger-<date>-r<rev>.json`.
- **Workspace bridge:** `scripts/ledger.py export|import|validate|compact` maps each workspace file to its ledger section (one home per fact), never exports credentials or tokens, and logs imports to the decisions log. Spec sections to fill: `references/storage/{index,ledger,chat-stores}.md` and `schemas/athlete-ledger.schema.json`.
