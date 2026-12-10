# Maintaining coach-me

This repo ships one skill, `skills/coach-me/`. You are editing the coach, not being it. To coach someone, install the skill and open an athlete workspace instead. Why each piece exists is in HARNESS.md; the words are in GLOSSARY.md.

## Gotchas

- **The skill folder must stay portable.** Run `python3 -I scripts/package.py --check` after every change: it enforces the frontmatter keys, the description length, the SKILL.md size, the ≤100-file cap, no TypeScript, no nested zips, stdlib-only scripts, and that every link, skill path, script, flag and subcommand named in a skill markdown file exists (paths resolve relative to the file, or to the skill folder; flags against each script's `--help`). The limits come from claude.ai, ChatGPT, Gemini and Antigravity uploads (docs/wayfinder/research/01-package-format.md).
- **Tests live in repo-root `tests/`**, never inside the skill folder, because they count against the file cap. Run `python3 -m unittest discover -s tests -t tests` and `bash tests/test_install.sh`.
- **No real athlete's data, ever.** The skill was extracted from one person's private harness. Examples use invented athletes and they/them. Before committing, grep the diff for names, race names, medication names tied to a person, activity IDs and credentials.
- **One home per fact.** Zone boundaries and test protocols live only in `references/science/zones-and-tests.md`; the record map (store paths and their Ledger sections) only in `references/storage/index.md`, with Ledger field names in `storage/ledger.md` matching the schema exactly (`tests/test_ledger_doc.py` fails on drift); setup facts (connector, storage location, Sheet log, units, timezone, method) in `coach.json`, which `coach-card.md`'s Setup mirrors through `workspace_tool.py` (`tests/test_coach_card.py`); connector tool names and the push procedure in `references/connectors/`; first-timer guidance in `references/methods/default-pyramidal.md`; what counts as hard in the intensity split in `zones-and-tests.md`; the chat week template in `references/rituals.md` (Week page), which `week_page.py --markdown` must match (`tests/test_week_page.py`); the chat season template in `references/season.md` section 7, which `season_page.py --markdown` must match (`tests/test_season_page.py`); the Ledger's minimal save in `storage/ledger.md` (`tests/test_ledger_doc.py` validates it). Scripts share one "today" (`coachlib/workspace.py` `today_for`, overridable with `--today`). Elsewhere, point.
- **The Ledger round trip is lossless.** `tests/test_roundtrip.py` exports a richly filled workspace and imports it into a copy: every file must come back byte for byte. A new workspace field or cell format needs a reader and a writer in `coachlib/ledger_map.py` that invert each other (numbers keep their written form: `7.0` stays `7.0`), and a field in `schemas/athlete-ledger.schema.json` plus `storage/ledger.md`.
- **Numbers need a source.** A book prescription or physiological number in a reference must be traceable (book, paper, or official docs). Otherwise phrase it qualitatively. A wrong number in a reference poisons every athlete's plan.
- **Connector facts go stale fast** (APIs, pricing, MCP tool names, policies like Strava's 2026 ban on API data in LLM context). Date them in the research file and recheck before changing a connector reference.
- **SKILL.md is a router.** Keep it under ~150 lines: steps every branch needs, plus pointers. Branch-only material goes into a reference.

## Where knowledge lives

- Past decisions and their reasons: `docs/wayfinder/map.md` → tickets and research. Read the relevant ticket before reopening a decision.
- Week data model: `skills/coach-me/schemas/week.schema.json`; Ledger: `schemas/athlete-ledger.schema.json`.
- Scenarios a fresh coach must handle: `evals/`.

## After a change

Run the retro in HARNESS.md section "Self-improvement": file what you had to discover the hard way into the right place (this file, a reference, a script check), and prune any line it made stale.
