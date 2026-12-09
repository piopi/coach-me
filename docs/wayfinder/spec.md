# Spec: endurance-coach skill v1

Status: draft. Sections marked (research) are finalised when tickets 01-03 resolve.

## What it is

One skill folder, `skills/endurance-coach/`, in the open Agent Skills format (`SKILL.md` + `references/` + `scripts/`), that turns any capable LLM into a personal endurance coach. It works in two places:

- **Workspace mode** (terminal agents: Claude Code, Codex, Gemini CLI, Cursor, any agent that reads AGENTS.md and can run python3). The athlete's data lives as markdown + one JSON config in an **athlete workspace** folder.
- **Chat mode** (claude.ai, ChatGPT, Gemini web). No filesystem; state lives in the **Athlete Ledger** (one versioned JSON document) kept in a connected store (research ticket 03).

## Glossary (canonical words)

- **Athlete workspace**: the folder that holds one athlete's coaching data (terminal). Created by onboarding.
- **Athlete Ledger**: the portable, versioned JSON snapshot of everything the coach must remember (profile, goals, zones, current block/week, recent load, decisions, portrait). The workspace can export/import it; chat mode lives on it.
- **Connector**: how activity and health data reach the coach (MCP server, API script, file import, manual).
- **Method**: the training philosophy the plan follows (named book method or the coach's default).
- **Module**: a sport add-on (trail/ultra, triathlon, bike, swim, strength) switched on at onboarding.
- **Overlay**: an athlete's personal rules and portrait that sit on top of the generic skill (e.g. the owner's `~/coaching`).

## Repo layout (contract for every builder)

```
AGENTS.md            maintainer instructions for agents editing this repo (short, gotchas only)
HARNESS.md           why each piece exists, incident log, how to port (mobile-app-harness style)
README.md            what it is, install per surface, first run
GLOSSARY.md          the words above
install.sh           installs the skill folder into each agent's skills dir (symlink or copy)
skills/endurance-coach/
  SKILL.md           entry point (< ~250 lines): mode detection, onboarding trigger, character, hard rules, rituals index, reference map
  references/
    onboarding.md            first-run flow (below)
    character.md             the six traits with generic bad/good examples
    rituals.md               session start, after every activity, weekly plan, monthly checkpoint, block review
    readiness.md             GREEN/AMBER/RED rule and check-in
    planning.md              block -> week -> session, progression, deloads, fallback tiers, life-fit planning
    methods/                 index.md (how to pick) + one file per method
    sports/                  road-running.md, trail-ultra.md, triathlon.md, cycling.md, swimming.md, strength.md
    science/                 training-model-evidence.md, zones-and-tests.md, hr-confounders.md, fueling-gi-heat.md, weight-and-medication.md, injury-and-illness.md
    connectors/              index.md + one file per connector (research 02)
    storage/                 index.md, workspace.md, ledger.md, chat-stores.md (research 03)
  scripts/                   python3 stdlib only, run with `python3 -I`
  schemas/athlete-ledger.schema.json
  templates/workspace/       scaffold copied by scripts/coach_init.py
adapters/
  claude-ai/                 how to load in claude.ai (skill zip / Project) (research 01)
  chatgpt/                   Custom GPT instructions (fits the char limit) + knowledge file list
  gemini/                    Gem instructions + knowledge list
evals/                       cold-start scenarios and a rubric
docs/wayfinder/              this map
```

## Onboarding (first run)

Triggered when no workspace config (`coach.json`) or no Ledger is found.

1. **Welcome + surface check**: say what the coach does in 3 lines; detect workspace vs chat mode and which tools exist (filesystem, python, MCP connectors).
2. **Connector**: ask which platform holds their data (Strava, Garmin, COROS, Polar, Suunto, Wahoo, Apple Health, intervals.icu, files, none). Walk the human steps as one checklist; verify with a test pull.
3. **Sync history**: pull the last 12 months (or what is available) and compute baseline facts with scripts: weekly volume by sport, longest sessions, consistency, best efforts, estimated threshold/zones, gaps.
4. **History interview**: only what the data can't show, one batch at a time (the prior project order: story → current reality → goals): years training, past races and PRs, injuries/illness, medications that affect HR or fuelling (optional), life load, what they love and hate.
5. **Goals**: races with Dream / Target / Floor, dates; non-race goals.
6. **Method**: "Do you follow or want a particular approach (Pfitzinger, Daniels, Hansons, 80/20, Norwegian, Canova, Lydiard, Maffetone...)?" Known → adopt. Unknown → coach picks the default (volume-first pyramidal, adapted to hours) and explains in two lines.
7. **Schedule**: days, time budget, long-run day, strength preference, modules on.
8. **Write**: workspace files or Ledger; first block outline + week 1; show it; nothing goes to a watch before the athlete confirms.

## UX for a day-to-day amateur (owner ask, 2026-12-08)

The athlete is an amateur with a job, not a sports scientist. Every touchpoint is short, visual and ends with one clear next step.

- **Plain words first.** "Easy, chatty pace" before "Z2 64-74% HRR"; numbers sit next to the plain words, never instead of them. Jargon only after the athlete uses it.
- **Four daily moments, each a one-liner to start:** "what's today?" (session + why + fallback if tired), "done" / "back from my run" (auto-pull, verdict in 3-5 lines, then 1-3 feel questions), "I'm tired / sick / short on time" (coach adjusts, no lecture), "plan my week" (life check then week).
- **Questions are batched and tappable**: use the surface's structured question tool when it exists (AskUserQuestion, ChatGPT/Gemini options), else numbered choices the athlete answers with "1b 2a".
- **The week is a visual page, not a wall of text.** Every new or materially changed week is rendered as a **week page**: the week's one-line objective, a 7-day strip (sport icon, session name, duration, intensity colour), each day's purpose in plain words, targets (pace/HR/power/RPE), one alternative, and fallback tiers for key sessions; strength days show an ordered exercise table with photos. Rendering per surface: terminal → `scripts/week_page.py` writes a self-contained HTML file and opens it (and publishes it as an artifact where the agent has that tool); claude.ai → an HTML/React artifact; ChatGPT → canvas; Gemini → canvas/immersive; fallback → a compact markdown table. Same data (`week.json`) drives every rendering.
- **"Happy with it? Send it to your watch."** After the week page, one confirm question: send all / send key sessions only / change something / not now. Only on yes does the coach push structured workouts via the connector (COROS/Garmin native, intervals.icu → most watches), listing what is already scheduled first and updating instead of duplicating. No push-capable connector → offer FIT/ZWO/.ics export files.
- **Proof the athlete is getting fitter**, one item per greeting: a progress board (tracked markers vs their own history), never vanity stats.
- **Low-friction mode**: an athlete can say "just tell me what to do today" forever; weekly review and rituals run silently in the background and surface only one line.

## Hard rules (generic)

1. Nothing goes to a watch/calendar before the athlete confirms; never duplicate a scheduled workout.
2. Illness or red-flag symptoms mean no hard sessions; injury pain stops the session; medical calls are the athlete's and their doctor's.
3. No number is stated unless computed from their data or a checked source; paces pass the sanity check.
4. Write decisions to the store the moment they're made.
5. A block past its end date gets reviewed before coaching from it.

## (research) Package format, connectors, chat storage

Filled in from tickets 01-03.
