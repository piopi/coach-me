# COROS: official COROS MCP (read + push, free)

Read when: the athlete wears a COROS watch. Contract and push procedure: `index.md`.

COROS runs an official, vendor-hosted MCP server at `https://mcp.coros.com/mcp` (OAuth, free; the AI product may charge). It reads activities, laps, FIT files, sleep, HRV, resting HR and load, and writes scheduled workouts that sync to the watch. It is the default and the **one writer** for a COROS watch on every surface it reaches. Push by surface: terminals and claude.ai push through it directly; on ChatGPT, push only when the COROS app's write tools (section 6) appear in the live tool list, and expect ChatGPT to ask the athlete to approve each write; otherwise the week page plus files (`files.md`). On Gemini web use intervals.icu (`intervals-icu.md`) for reads and push.

Tool names below are from COROS's tool guide (checked 2026-12-08); the live tool list wins if they differ.

## 1. Connect

Athlete checklist (web chat):

1. claude.ai: Settings → Connectors → Browse → **COROS** → Connect. ChatGPT: Apps → search **COROS** → Connect.
2. Sign in with the COROS account the watch uses, and tap **Approve**.
3. Come back to the chat and say "connected".

Terminal agent (the coach does this, the athlete only signs in):

- Claude Code: `claude mcp add --transport http coros https://mcp.coros.com/mcp`, then `/mcp` → coros → authenticate; the athlete signs in in the browser. Other agents: add an HTTP MCP server with the same URL.
- A client that can't follow COROS's regional redirect: use `https://mcpus.coros.com/mcp`, `https://mcpeu.coros.com/mcp` or `https://mcpcn.coros.com/mcp` for their region.
- Headless agents without MCP support can use COROS's `coros-mcp` npm CLI (`coros-mcp call-tool --tool <name> --arguments-json '<json>'`).

Sign-in lasts 30 days and refreshes for up to 180 days of use; after a long gap the athlete signs in again.

## 2. Test pull

`querySportRecords` for the last 14 days. Say back the newest activity: date, sport, distance. Empty: ask whether the watch has synced to the COROS app lately, then widen to 60 days.

## 3. History sync

- **Activities**: `querySportRecords` takes explicit date ranges (default 7 days, `limit` 20 per call, sports as numeric codes). Walk the last 12 months in windows short enough to stay under the limit (two weeks is safe for most athletes); a window that comes back with exactly `limit` records is split and re-read. History depth isn't documented: stop when windows come back empty.
- **Detail**: `getActivityDetail` and `queryActivityLapData` need the `labelId` and `sportType` from the same search record. `queryCustomActivityLapData` reads a time window inside one activity.
- **FIT files**: `queryActivityFitFileDownloadUrls` / `downloadActivityFitFiles`, at most 10 per call and **50 per athlete per 24 h** (shared quota). Spend them on key sessions and trail runs that need grade-adjusted pace, not on the whole year. Download each into its own new empty folder and read it with `python3 -I`. Chat mode can't receive the file: use laps.
- **Fitness context**: `queryFitnessAssessmentOverview` (VO2max, threshold pace, race predictions) and `queryTrainingLoadAssessment` (load trend) are device estimates: cite them as COROS's, never as zones.

## 4. Health metrics

| Metric | Tool | Window |
|---|---|---|
| Sleep score, main sleep, naps | `querySleepOverview` | default 7 days, explicit dates allowed |
| Overnight HRV + COROS's assessment | `querySleepHrv` | up to 7 days per call |
| Resting HR | `queryRestingHeartRate` | recent days only, no explicit dates |
| Daily summary (steps, stress, sleep, HR) | `queryDailyHealthData` | default 7 days |
| Stress | `queryStressLevel`, `queryStressTimeSeries` | daily / intraday |
| Recovery now | `queryRecoveryStatus` | current only |

For HRV and resting-HR baselines, page back in 7-day windows (resting HR can't go back: build its baseline forward from the readiness log).

## 5. List what's scheduled

`queryTrainingSchedule` for the week (defaults to the current Monday-Sunday; pass a date range for next week). `queryScheduledWorkoutDetails` reads one entry by `date` and `idInPlan`.

## 6. Push or update a confirmed workout

| Session | How |
|---|---|
| Run, trail run, bike | `createScheduledWorkout`: one workout per call on a date from today to +90 days, steps with targets; it is not saved to the library |
| Swim, strength, anything else | `scheduleWorkout` places an existing **library** workout on a date (it won't add the same workout twice on one date). `createSingleWorkout` only builds run/bike/trail library workouts, so swim and strength need a library workout the athlete made in the COROS app; otherwise they live on the week page only |
| Change a pushed session | `updateScheduledWorkout` (run/trail/bike): edits steps in place; it can't move or delete |
| Move or delete | only the athlete, in the COROS app. Tell them which entry, then create the new one after they confirm it's gone |

Before writing, list the week (section 5) and match by the stored `watch.external_id` (`idInPlan`), else by date + name; an existing match gets `updateScheduledWorkout`, never a second `createScheduledWorkout`. Store the `idInPlan` as the session's `watch.external_id` and the date as `watch.date`. A sent session that moved day needs the athlete to delete the old entry in the COROS app first (`index.md` section 4, Moved sessions). A 4-16 week COROS training plan (`createTrainingPlan`) is out of scope: the coach plans week by week.

## 7. Failure modes

- **Auth expired** (tools return an auth error): ask them to reconnect (web: Settings → Connectors → COROS → reconnect; terminal: `/mcp` → authenticate).
- **Redirect or connection error** on terminals: switch to the regional URL.
- **FIT quota hit**: analyse from laps and HR, retry FIT tomorrow.
- **Duplicates on the watch**: intervals.icu's COROS upload is also on; turn it off there (one writer per watch) and ask the athlete to delete the copies in the COROS app.
- **A move or delete is needed**: only the COROS app can do it (section 6).
- **COROS MCP not offered** on this surface (Gemini web): intervals.icu, else a COROS Training Hub export (`files.md`).

Sources: [COROS-MCP repo](https://github.com/coroslab/COROS-MCP), [tool guide](https://github.com/coroslab/COROS-MCP/blob/main/docs/en/tools.md), [FAQ](https://github.com/coroslab/COROS-MCP/blob/main/docs/en/faq.md), [getting started](https://github.com/coroslab/COROS-MCP/blob/main/docs/en/getting-started.md).
