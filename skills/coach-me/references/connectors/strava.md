# Strava: official Strava MCP only (read-only, subscribers)

Read when: the athlete's data lives on Strava, or they ask to "connect Strava". Contract: `index.md`.

**Policy, binding on this skill.** Strava's API Policy (effective 2026-06-01) forbids putting Strava API data into an AI context window and forbids any MCP server over the API other than Strava's own; the **Strava MCP** is the sole authorised route, for subscribers using their own data. So the coach reads Strava only through the official Strava MCP, or from the athlete's own bulk export. The skill ships no Strava API code, and the coach recommends no community Strava server or script, whatever the athlete finds online.

Strava is also a weak home for coaching: no sleep, HRV or resting HR, and no push. When the athlete has a watch, connect the watch brand (`index.md`, section 1) and keep Strava for the social side.

## 1. Connect

Needs a Strava subscription. Available on claude.ai and on Gemini web (US and Brazil personal accounts); **not on ChatGPT**.

Athlete checklist:

1. claude.ai: Settings → Connectors → Browse → **Strava** → Connect. Gemini: Settings → Connected apps → Strava.
2. Sign in to Strava, tap **Authorize**.
3. Say "connected".

Terminal (Claude Code): `claude mcp add --transport http strava-mcp https://mcp.strava.com/mcp`, then `/mcp` to sign in.

No subscription, or on ChatGPT: the bulk export (section 3) for history, and a watch connector for everything after.

## 2. Test pull

Ask the Strava MCP for the last 14 days of activities; say back the newest (date, sport, distance).

## 3. History sync

- **MCP**: activity history, fitness trends, best efforts, gear and weather. Strava documents no page size, history depth or quota for the MCP (checked 2026-12-08), so walk the 12 months in month-sized requests, newest first, and split a month that comes back looking truncated. When a request is refused or throttled, stop: keep what came back, compute the baseline from it and say which months are missing, set the "history synced through" marker to the oldest complete month, and continue the older months next session or from the bulk export.
- **Laps and streams** aren't documented: on the first connect, request laps for one recent run and note in the store whether they come back. Without laps, analyse from summary pace and HR, say the analysis is coarser, and skip lap-based checks (lineage reps, decoupling) or ask the athlete for the lap numbers from the app.
- **Bulk export, once** (the athlete's own GDPR copy, not API data): strava.com → Settings → My Account → **Download or delete your account** → Request your archive. An email brings a zip of original activity files plus `activities.csv`. Import per `files.md`. It is a one-off history load, not a live feed.

## 4. Health metrics

None. Readiness rests on the check-in unless a watch connector or intervals.icu supplies sleep, HRV and resting HR.

## 5. List what's scheduled

Not available: Strava has no training calendar.

## 6. Push or update a confirmed workout

Not available: the MCP can't upload, edit or delete. The week goes to the athlete through the week page plus `export_workouts.py` files (`files.md`), or through a watch connector.

## 7. Failure modes

- **Activities missing in intervals.icu** that came from Strava: intervals.icu can't pass Strava data on; link the watch brand to intervals.icu directly.
- **Athlete asks for a Strava API script or a community Strava MCP**: say in one line that Strava's rules allow only its own MCP for AI coaching, then offer the MCP, the export, or a watch connector.
- **Subscription lapses**: the MCP stops; fall back to the export and a watch connector.

Sources: [Strava MCP connector](https://support.strava.com/en-us/articles/15401531-strava-mcp-connector), [API Policy](https://www.strava.com/legal/api_policy) (§3.5, §5.3, §5.16), [data export](https://support.strava.com/es/articles/15401919-exportar-tus-datos-y-exportacion-masiva).
