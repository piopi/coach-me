# Races

One pair of files per race on the season calendar, named by the race's id in `../plans/season.json`:

- `<id>.json`: the race-day plan (the skill's `schemas/race.schema.json`): tiers with confidence and risks, course sections with pacing per tier and HR ceilings, bail rules, fuelling, kit, morning logistics, go/no-go checks. Start from `_race-plan.template.json`. Render it with `season_page.py race data/races/<id>.json`; the page lands next to it as `race-<id>.html`.
- `<id>.md`: the debrief after the race (goal, result, course and conditions, fuelling and GI, what went wrong, what changes) and a `## Autopsy` section of a few lines. The autopsy is copied to the race's entry in `../plans/season.json`.

Files starting with `_` are templates and are never read as a race.
