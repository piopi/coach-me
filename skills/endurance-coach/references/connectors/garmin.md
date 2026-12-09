# Garmin: Personal API (read, terminal) + intervals.icu (push)

Read when: the athlete wears a Garmin. Contract and push procedure: `index.md`.

Garmin has no official MCP and no official way for an individual to push workouts. The plan:

| Surface | Read | Push (the one writer) |
|---|---|---|
| Terminal | Garmin **Personal API** (official, free, read-only) over HTTP; or intervals.icu | intervals.icu (`intervals-icu.md`) |
| Web chats | intervals.icu MCP | intervals.icu MCP |
| Neither wanted | Garmin data export (`files.md`) | FIT workout files over USB (`files.md`) |

intervals.icu alone covers read and push on every surface, so it is the default; the Personal API adds direct, full-history reads on terminals for athletes who want Garmin's own numbers or no hub. Third-party hosted "Garmin MCP" services exist for web chats; they mean handing a startup the athlete's data, so mention them only if asked.

## 1. Connect

**Default (intervals.icu)**: follow `intervals-icu.md`, Connect, linking Garmin Connect and turning on "upload planned workouts".

**Personal API, athlete checklist** (terminal only):

1. Sign in at connect.garmin.com on a computer, open Settings → **Personal API key** (`https://connect.garmin.com/app/settings/personalApiToken`).
2. **Create Key**, accept the terms, pick an expiry (365 days means fewest repeats), and copy the key: it is shown once.
3. Save it outside the workspace without pasting it into the chat: `mkdir -p ~/.config/endurance-coach && pbpaste > ~/.config/endurance-coach/garmin.key && chmod 600 ~/.config/endurance-coach/garmin.key` (macOS), or set `GARMIN_PERSONAL_API_KEY` in their shell profile.
4. Put a reminder in their calendar for the expiry date: the key can't be refreshed, only re-created.

**Agent side**: exchange the key for a 24-hour access token, then call the GET endpoints with it:

```
POST https://personal.connectapi.garmin.com/personalapitoken-service/personal-api/personal-api-key/token
Authorization: ApiKey <key>
```

Hold the token in memory for the session only; never write it to a file in the workspace. Garmin's own Python client ([garmin/connect-personal-api-python](https://github.com/garmin/connect-personal-api-python)) documents the endpoint paths; a community local MCP on this API ([indaco/garmin-personal-mcp](https://github.com/indaco/garmin-personal-mcp), Node 22+, read-only) is an option for agents that prefer MCP tools. This skill ships no Garmin script yet: read the endpoint paths from Garmin's client before the first call rather than guessing them.

## 2. Test pull

Activity search for the last 14 days; say back the newest activity (date, sport, distance). Empty: the watch hasn't synced to Garmin Connect lately.

## 3. History sync

- Endpoints (all GET): activity search, activity detail, activity FIT download (zip), daily sleep and sleep summaries, HRV daily and range, daily heart rate, weight, SpO2, HR zones.
- Garmin publishes neither rate limits nor history depth. A secondary guide reports full activity history and per-call windows of about 180 days for HRV/daily data and 28 days for sleep (unverified): page in windows that size and slow down on any 429.
- Pull 12 months of activity summaries, FIT only for key sessions and trail runs (grade-adjusted pace).
- Via intervals.icu instead: its Garmin backfill is shallow, so older history comes from "Import All Garmin Data" (`intervals-icu.md`).

## 4. Health metrics

Personal API: sleep (duration, stages, score), HRV (overnight), daily heart rate including resting HR, weight. Via intervals.icu: the wellness fields Garmin shares (`intervals-icu.md`, Health metrics).

## 5. List what's scheduled

Through the writer, intervals.icu (`intervals-icu.md`). The Personal API can't read the Garmin training calendar.

## 6. Push or update a confirmed workout

- **intervals.icu** is the writer: it uploads the next week of planned workouts to Garmin Connect, which syncs them to the watch. Push weekly after the confirm.
- **No hub**: `export_workouts.py` FIT workout files, copied over USB into the watch's `GARMIN/NewFiles` folder (`files.md`). Don't promise that Garmin Connect's web import accepts workout FIT files.
- **Unofficial library, explicit opt-in only**: `python-garminconnect` can create and schedule workouts but signs in with the Garmin password (and MFA), uses private endpoints and breaks when Garmin changes login. Offer it only when the athlete asks for direct Garmin push without intervals.icu, say those risks in one line, and keep the password out of the workspace. The skill ships no code for it.

## 7. Failure modes

- **Token endpoint returns HTTP 500 with an empty body**: a live issue since 2026-12-04 for some IPs (datacenter or VPN suspected). Retry from the athlete's home network, off VPN; else read via intervals.icu.
- **401 after months of working**: the key expired; re-create it (Connect step 2).
- **Workout not on the watch**: intervals.icu's Garmin upload toggle is off, the session is beyond its ~1 week window, or the watch hasn't synced.
- **Old scraping tools** (`garth` and servers built on it) are deprecated since Garmin changed its login; don't install them.

Sources: [Personal API](https://developer.garmin.com/gc-developer-program/personal/personal-api), [Personal FAQ](https://developer.garmin.com/gc-developer-program/personal/personal-faq/), [program tiers](https://developer.garmin.com/gc-developer-program/overview/), [token 500 thread](https://forums.garmin.com/apps-software/mobile-apps-web/f/garmin-connect-web/449469/personal-api-token-endpoint-returns-http-500-empty-body-depending-on-the-client-ip-address-since-dec-4-2026), [Garmin data export](https://support.garmin.com/en-US/?faq=W1TvTPW8JZ6LfJSfK512Q8), [python-garminconnect](https://github.com/cyberjunky/python-garminconnect).
