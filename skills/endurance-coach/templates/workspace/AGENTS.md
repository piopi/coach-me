# Coaching workspace

Use the **endurance-coach** skill for everything here: who the coach is, the rituals, the hard rules and the training knowledge all live in the skill. This file only holds what is personal to this athlete.

- Config: `coach.json` (its `onboarding.status` says whether onboarding is complete; resume at the step after `last_step`); units, timezone, connector, method, modules, storage and file paths.
- Session start: run `python3 -I <skill>/scripts/session_brief.py` (or wire it as a session-start hook) and work from what it prints.
- Week plans are `data/plans/weeks/YYYY-Www.json` (schema: `<skill>/schemas/week.schema.json`); render them with `week_page.py`.

## Personal rules

Rules this athlete asked for go here, each with the date they asked. They sit on top of the skill and win when they conflict with its defaults (never with its hard rules).

-
