---
label: wayfinder:research
title: Connectors
status: closed
assignee: claude
blocked_by: []
---

## Question

For Strava, Garmin, COROS, Polar, Suunto, Wahoo, Apple Health, intervals.icu (and FIT/GPX/CSV export fallbacks): what is the best way for a BYO-LLM skill to read activity history, health metrics (sleep, HRV, RHR) and push structured workouts, on terminal agents and on web chats? Official vs community MCP servers, personal API access rules, auth, rate limits, history depth.

## Resolution

Findings: [research/02-connectors.md](../research/02-connectors.md) (2026-12-08).

- **COROS: official MCP, read + write, free** (`https://mcp.coros.com/mcp`, regional `mcpus/mcpeu/mcpcn` fallbacks; Claude and ChatGPT directories). Reads activities, laps, FIT (50 files/24 h), sleep, HRV, RHR, load. Writes scheduled run/trail/bike workouts (today to +90 days) and schedules library swim/strength. It's the default for COROS athletes on every surface.
- **intervals.icu is the universal hub.** It syncs from Garmin, COROS, Polar, Suunto and Wahoo. It pushes planned workouts (about 1 week ahead) to **Garmin, COROS, Suunto and Wahoo only**, not Polar or Apple Watch (verified in first-party forum announcements). The official MCP (`https://mcp.intervals.icu/mcp`, OAuth, beta) needs the Supporter plan at USD 4/month and works on Claude, ChatGPT, Gemini and CLIs. Terminals can use the free personal API key (5,000 req/day) instead.
- **Garmin**: the official **Personal API** (Oct 2026) gives individuals free read access to activities, FIT, sleep, HRV and HR. It's GET-only, the key expires in 30-365 days, there's no official MCP, and it runs locally on terminals only. Push goes through intervals.icu or a FIT file over USB. The unofficial `garminconnect` library is offered only as an explicit opt-in.
- **Strava**: only the official Strava MCP may feed an LLM (subscribers, read-only, Claude and Gemini, no ChatGPT). The 2026 API Policy bans API data in context windows and third-party MCP servers, so the skill ships no Strava API code. The bulk export zip is the history fallback.
- **Polar** AccessLink is self-serve but only keeps 28-30 days of history and has no push. **Suunto** and **TrainingPeaks** refuse personal API access. **Wahoo** is approval-gated and Plans need a separate entitlement. All four go through intervals.icu or files. Community MCPs that rely on partner credentials or session cookies aren't recommended.
- **Apple Health** has no cloud API. Read it through the Claude iOS Health beta (US, Pro and up) or a Health `export.zip` parsed locally. A skill can't push to Apple Watch (that needs a WorkoutKit iOS app).
- **Web chats** can only use vendor-hosted remote MCPs: COROS, Strava, intervals.icu, or third-party hosted services. claude.ai custom connectors work on all plans (1 on Free) but can't transfer files. ChatGPT custom MCP is documented for Business/Enterprise/Edu, while directory apps like COROS are open to all.
- **Default for an athlete who doesn't know**: ask "what's on your wrist?". COROS gets the COROS MCP; every other brand gets intervals.icu (Supporter MCP on web, free key on terminal). Use **one writer per watch** to avoid duplicates.
- **Push fallback**: every week renders from `week.json` to **FIT workout files** (Garmin USB, intervals.icu), **ZWO** (bike and treadmill; intervals.icu then pushes it to the watch), and **.ics** (the universal floor for Polar and Apple athletes). The week page stays primary.
