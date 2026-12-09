# Coaching workspace

Use the **coach-me** skill for everything here: who the coach is, the rituals, the hard rules and the training knowledge all live in the skill. This file only holds what is personal to this athlete.

- Card: `coach-card.md` (who they are, preferences, setup, personal rules).
- Config: `coach.json` (its `onboarding.status` says whether onboarding is complete; resume at the step after `last_step`); units, timezone, connector, method, modules, storage and file paths.
- Session start: run `python3 -I <skill>/scripts/session_brief.py` (or wire it as a session-start hook) and work from what it prints.
- Week plans are `data/plans/weeks/YYYY-Www.json` (schema: `<skill>/schemas/week.schema.json`); render them with `week_page.py`.

## Who they are and their rules

`coach-card.md` holds their bio, preferences, setup, personal rules and what works for them. Read it first every session (the memory check: `<skill>/references/storage/index.md`, Memory check). Personal rules go in its Personal rules section, not here.
