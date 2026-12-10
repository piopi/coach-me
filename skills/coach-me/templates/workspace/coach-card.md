# Coach card: {{athlete_name}}

Who this athlete is and where their coaching folder lives, in under 60 lines. Paste it into any agent's standing instructions (Claude Project instructions, ChatGPT custom instructions, an `AGENTS.md`) so a fresh chat knows them. The coach updates it when they state a preference and says "noted: ..." in one line.

## Bio

- Who they are:
- Sports:
- Short history:

## Preferences

- Coaching style:
- Workouts they enjoy (and when allowed):
- Training days:
- Weekday cap (per day unless it says per session):
- Strength equipment:
- Dislikes:

## Setup

- **Watch connector:** {{connector}}
- **Storage:** {{storage_location}}
- **Sheet log:** none
- **Units:** {{units}}
- **Timezone:** {{timezone}}
- **Method:** {{method}}

## Personal rules

Rules this athlete asked for, each with the date they asked. They sit on top of the skill and win over its defaults, never over its hard rules.

## What works for me

What this athlete's own data says works, from `trends.py compliance` and `trends.py response` at block reviews and monthly checkpoints. One short bullet each, ending with its evidence date, e.g. "- Misses Wednesday sessions: keep Wednesday easy (compliance, 2027-03-01)". The coach plans with these.
