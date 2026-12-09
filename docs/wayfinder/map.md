---
label: wayfinder:map
title: Shareable AI endurance coach skill
created: 2026-12-08
status: built
---

# Shareable AI endurance coach skill

## Destination

A spec, then a built v1 of an open, provider-agnostic **endurance coach skill** in this repo (`~/Projects/endurance-coach`, later `piopi/endurance-coach`): first run onboards a new athlete (connector choice, history sync, history questions, methodology), then coaches them day to day on terminal agents (markdown storage) and web chats (non-markdown storage).

## Notes

- Tracker: local markdown only (owner asked 2026-12-08: "plan all this locally dont use any ticket system"). Tickets in `docs/wayfinder/tickets/`, research in `docs/wayfinder/research/`, resolution appended under `## Resolution`.
- Execution is in scope (destination includes the v1 build). Owner went **full auto** (2026-12-08: "dont come back to me until it is done use sub agents"); the one-ticket-per-session limit is waived and the agent decides open questions, logging each here.
- Inspiration: `piopi/mobile-app-harness` HARNESS.md: one AGENTS.md, skills in `.agents/skills/`, enforce before you explain (scripts refuse mistakes), config file + drift check, PROJECT slots, retro + cold-start eval, incident log, one checklist for human manual steps.
- Sources to port: `~/coaching` (the owner's personal harness: endurance-coach skill, references, scripts, AGENTS.md rituals) and a private prior project (onboarding interview, methodology configs, zone math, workout schema, AthleteModel schema). the prior project inventory summary is in `(private notes)`.
- **Privacy hard rule:** nothing personal from `~/coaching` (names, medications, races, logs, IDs, credentials) enters this repo. Personal lessons are generalised into traits and examples.

## Decisions so far

- Destination: spec then build v1, in a new local repo; GitHub (public, under piopi) only when the owner says.
- Surfaces: terminal agents (Claude Code, Codex, Gemini CLI, Cursor) **and** web chats (claude.ai, ChatGPT, Gemini). Terminal stores markdown; web needs another store.
- the prior project: this skill **replaces** the prior project; its reusable coaching logic moves here.
- The owner's `~/coaching` becomes **instance #1**: generic skill + a personal overlay; personal data never leaves `~/coaching`.
- No method known → the coach picks an evidence-based default (volume-first pyramidal) from goal, history and hours and says why; named methods (Pfitzinger, Daniels, Hansons, 80/20, Norwegian, Canova, Lydiard, Maffetone) are adopted when the athlete names one.
- Sports: road/trail running core; triathlon, bike, swim and strength as modules onboarding switches on.
- [Web-chat storage](tickets/03-web-storage.md): one versioned JSON Athlete Ledger (≤40 KB target, 60 KB cap, compaction at save, merge by id + per-section timestamps, cautious-wins for health); claude.ai and ChatGPT save it as a Drive file the coach created, Notion second, download/re-attach last; Gemini can't overwrite so the athlete re-uploads; artifacts/canvas render, never store.
- [Package and surface format](tickets/01-package-format.md): one `skills/endurance-coach/` folder (Agent Skills standard) loads natively on terminal agents and uploads to claude.ai/ChatGPT/Gemini; Custom GPTs and Gems are retiring so web adapters become packaging scripts + READMEs (ChatGPT Projects kit for personal plans); portable limits: frontmatter keys name/description/license/compatibility/metadata only, description ≤200 chars, SKILL.md <500 lines/24 KB, ≤100 files, python stdlib offline; install.sh links into ~/.agents/skills and ~/.claude/skills; plugin.json + .claude-plugin/marketplace.json.
- [Connectors](tickets/02-connectors.md): ask "what's on your wrist?"; COROS → official COROS MCP (read + push); every other brand → intervals.icu hub (Supporter MCP on web, free API key on terminal; pushes to Garmin/COROS/Suunto/Wahoo); Garmin Personal API read-only on terminal; Strava only via its official MCP (policy bans API data in LLM context); Apple Health via export.zip; one writer per watch; push fallback FIT/ZWO/.ics from week.json.
- Season planning (owner asked 2026-12-08: "does the coach also ask about race season and create an overarching plan?"): onboarding asks for the full race calendar with A/B/C priority and sport; `references/season.md` owns multi-peak periodisation, post-race recovery, sport-emphasis switches and off-season; `season.json` rendered by `season_page.py` as a timeline shown before week 1 and on every season change; rituals for new race, post-race debrief + recovery block, end-of-season review.
- [Parity audit](research/04-parity-audit.md): 24 gaps vs the source harness, the prior project and a full coaching year (race week/day plan, post-race, exercise photos, load/trends, return-to-run, athlete factors, off-season, travel, gear...); owner ruled build all of them.
- [Cold-start eval](../../evals/results/2026-12-08-cold-start.md): 15 blind scenarios, 13 passed first run; fixes for ~40 findings (readiness data loss, race-week trigger, pace calculator, workspace_tool, question rules); re-run of 1/5/10/12 led to a lossless Ledger round trip enforced by tests/test_roundtrip.py. 181 tests, 55 install tests, package check green.

## Not yet specified

- Switching ~/coaching to run on the generic skill + personal overlay (instance #1): decided, not yet done.
- Publishing to github.com/piopi/endurance-coach: waits for the owner's go.

## Out of scope

- the prior project's web app, GraphQL, auth, webhooks/queues, billing: a skill has no server.
- Hosting any backend or OAuth app on the owner's behalf.
