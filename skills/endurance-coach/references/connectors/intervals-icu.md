# intervals.icu: the hub (read + push for Garmin, COROS, Suunto, Wahoo)

Read when: the athlete wears anything but COROS (or a COROS on Gemini web), already uses intervals.icu, or wants one place for history, wellness and push. Contract and push procedure: `index.md`.

intervals.icu is a training platform that syncs activities and wellness from Garmin, COROS, Polar, Suunto and Wahoo, and uploads planned workouts to **Garmin, COROS, Suunto and Wahoo** (not Polar, not Apple Watch). The coach reaches it two ways:

| Surface | Path | Cost |
|---|---|---|
| claude.ai, ChatGPT (web), Gemini web, any MCP agent | official MCP `https://mcp.intervals.icu/mcp` (OAuth, beta since Oct 2026) | Supporter plan, USD 4/month |
| Terminal agent | `scripts/intervals_icu.py` on the personal API key | free |

Strava-sourced activities are not available through either path (Strava's rule): link the watch brand itself to intervals.icu.

## 1. Connect

**Athlete checklist, both paths** (first time):

1. Make a free account at intervals.icu.
2. Settings → link the watch brand (Garmin Connect, COROS, Polar, Suunto or Wahoo) and approve on the brand's page.
3. Garmin, COROS, Suunto, Wahoo: in the same settings, turn on **upload planned workouts** to that brand. COROS athletes who also have the COROS MCP leave this **off** (one writer per watch, `index.md`).
4. Older history: on the Garmin row, "Import All Garmin Data" with the link from Garmin's data export, or upload a zip of FIT files (`files.md`).

**Web chat (MCP)**, after taking the Supporter plan:

- claude.ai: Settings → Connectors → Add custom connector → name "Intervals MCP Connector", URL `https://mcp.intervals.icu/mcp` → Connect → sign in → approve. Allow the read tools "always".
- ChatGPT (web only): Settings → Plugins → + → Add custom MCP server → same name and URL, OAuth → create, install, sign in, approve. Mention intervals.icu in requests so ChatGPT uses it rather than the web.
- Gemini (gemini.google.com in a browser): Settings → Connected apps → add custom app with the URL, leave client ID/secret empty → sign in, approve, set tools to "always allow". Start requests with "@Intervals MCP Connector".

The MCP itself asks the athlete before deletes, changes to more than one calendar entry, and placing a plan; single workouts are written when asked. That is a second lock, not a replacement for the week-page confirm.

**Terminal (API key)**:

1. Athlete: intervals.icu → Settings → Developer Settings → create the API key, copy it.
2. Athlete puts it where the script reads it, outside the workspace, without pasting it into chat:
   - `mkdir -p ~/.config/endurance-coach && pbpaste > ~/.config/endurance-coach/intervals.key && chmod 600 ~/.config/endurance-coach/intervals.key` (macOS; on Linux paste into that file with an editor), or
   - `export INTERVALS_API_KEY=...` in their shell profile.
3. Coach runs the test pull. `intervals_icu.py --help` documents every command; it refuses a key file inside the working directory and never prints the key.

## 2. Test pull

- MCP: ask for the activities of the last 14 days.
- Terminal: `python3 -I <skill>/scripts/intervals_icu.py check` prints the athlete's name and newest activity of the last 30 days.

Empty: the brand link (checklist step 2) hasn't synced yet, or history predates the link (step 4).

## 3. History sync

- Terminal: `intervals_icu.py activities --oldest <date> --newest <date>` returns activities newest first; walk 12 months in quarterly windows. `activity <id> --intervals` adds laps; `streams <id> --types time,heartrate,velocity_smooth,altitude,distance` gives time series (`.json` endpoint). Activity ids look like `i12345`.
- Rate limits on the key: **10 requests/s per IP, 2,500 per rolling 15 minutes, 5,000 per day**; a 429 carries `Retry-After`, which the script honours. A year of activities plus detail on key sessions fits easily.
- MCP: ask for the same windows; the MCP returns laps, HR/power, running metrics, best efforts and plan vs actual.
- Brand backfill is shallow for some partners (Garmin especially): history older than the link comes from the brand's export (checklist step 4).

Raw HTTP, for agents without python: `GET https://intervals.icu/api/v1/athlete/0/activities?oldest=YYYY-MM-DD&newest=YYYY-MM-DD`, `GET /api/v1/activity/{id}?intervals=true`, `GET /api/v1/activity/{id}/streams.json?types=...`; Basic auth with user `API_KEY` and the key as password; athlete id `0` means the key's own athlete; send a non-default User-Agent (Cloudflare blocks `Python-urllib`).

## 4. Health metrics

Wellness rows per day: `intervals_icu.py wellness --oldest <date> [--newest <date>]` (`GET /api/v1/athlete/0/wellness.json`). Fields used for readiness: `sleepSecs`, `sleepScore`, `hrv` (rMSSD), `restingHR`, `avgSleepingHR`, plus `weight`, `soreness`, `fatigue`, `stress` when the athlete logs them. They are filled from whatever the linked brand shares (Garmin, COROS, Polar send sleep/HRV/resting HR); empty fields mean the brand didn't send them, so the readiness call rests on the check-in.

## 5. List what's scheduled

`intervals_icu.py events --oldest <monday> --newest <sunday> [--category WORKOUT]` (`GET /api/v1/athlete/0/events?oldest=...&newest=...`). Each event carries `id`, `start_date_local`, `name`, `category` and `external_id`. MCP: ask for the calendar of that week.

## 6. Push or update a confirmed workout

1. Build one event per session from `week.json`: `category` `WORKOUT`, `start_date_local` `YYYY-MM-DDT00:00:00`, `type` (`Run`, `Ride`, `Swim`, `WeightTraining`...), `name`, `description` holding the steps in intervals.icu's workout text (`- 15m Z2`, `- 3x` with indented reps), and `external_id` set to the push key `<week>-<session id>` (ours, sent; not what `watch.external_id` stores, `index.md` section 4). Bike and treadmill sessions may instead carry a ZWO from `export_workouts.py --formats zwo` as `filename` + `file_contents` (`files.md`).
2. Terminal: `intervals_icu.py create-event EVENT.json`. It lists that day first and **refuses** (exit 3, `DUPLICATE`) when an event with the same `external_id` exists; then run `update-event <id> EVENT.json` instead. Record the event `id` intervals.icu returns (not the push key) as `watch.external_id` and the date as `watch.date`. A session moved to another day: `update-event <stored id>` with the new date, never a new event.
3. MCP: list the week, then ask it to add or replace each workout by date and name; one session per request keeps the MCP from asking a confirm for every multi-entry change.
4. intervals.icu then uploads to the watch brand: Garmin and Suunto about the next week, Wahoo the next 7 days, COROS about a week as one plan, re-sent on each edit. Push weekly, after the week is confirmed.

Polar and Apple Watch: intervals.icu can't upload; use the week page and `.ics` (`files.md`).

## 7. Failure modes

- **401** on the key: wrong or revoked key; make a new one (Connect, terminal step 1).
- **429**: over a rate limit; the script waits `Retry-After` up to 3 times, then stops. Shrink windows.
- **403 / Cloudflare page**: a blocked User-Agent or network; the script sends its own; try off VPN.
- **Workout not on the watch**: upload toggle off for that brand, outside the brand's ~1 week window, or (Wahoo) timezone mismatch between intervals.icu and Wahoo.
- **Workout removed in intervals.icu still on a COROS watch**: COROS keeps it; the athlete deletes it in the COROS app.
- **Activities show as stubs**: they came from Strava; link the watch brand directly.
- **MCP is beta and run by a small company**: when it errors, fall back to the terminal key path or files and say so in one line.

Sources: [connector](https://www.intervals.icu/connector/), [API access guide](https://forum.intervals.icu/t/api-access-to-intervals-icu/609), [API docs (OpenAPI)](https://intervals.icu/api/v1/docs), [API terms](https://www.intervals.icu/api-terms/), uploads to [Garmin](https://forum.intervals.icu/t/upload-planned-workouts-to-garmin-connect/1521), [COROS](https://forum.intervals.icu/t/coros-support-added/37006), [Suunto](https://forum.intervals.icu/t/upload-workouts-to-suunto-watches/9560), [Wahoo](https://forum.intervals.icu/t/upload-planned-workouts-to-wahoo/65949).
