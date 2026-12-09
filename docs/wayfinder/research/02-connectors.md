# Research 02: Connectors (read history + health, push workouts)

Date: 2026-12-08. Answers [ticket 02](../tickets/02-connectors.md). Primary sources first (vendor developer docs, vendor-run repos, vendor help centres); secondary sources are marked as such. Things that move fast (plan gates, MCP tool lists) are dated; re-check them when building `references/connectors/`.

## TL;DR

- 2026 changed the landscape: **COROS** (May), **Strava** (June), **intervals.icu** (Oct, beta) all run **official, vendor-hosted remote MCP servers** with OAuth, and **Garmin** opened a **Personal API** (Oct) for individuals. Three of those work in web chats with zero install.
- Only **COROS MCP** (free) and **intervals.icu MCP** (Supporter plan, USD 4/month) can **write workouts to a calendar that reaches the watch**. intervals.icu then pushes to **Garmin, COROS, Suunto and Wahoo**, not Polar or Apple Watch.
- **Strava**: data may reach an LLM only through Strava's own MCP (subscribers, read-only). Its 2026 API Policy forbids putting Strava API data into an LLM context and forbids third-party MCP servers. **Do not build a Strava API connector.**
- **Garmin**: reading is official and free with the Personal API (local MCP/script, terminal only). Pushing is not available on the Personal API; use intervals.icu (or the unofficial `garminconnect` library, opt-in, with a warning).
- **Polar, Suunto, Wahoo, TrainingPeaks, Apple Health**: no official MCP. Polar AccessLink is self-serve but has only 28-30 days of history. Suunto and TrainingPeaks refuse personal API access. Wahoo is approval-gated. Apple has no cloud API: read via the Claude/ChatGPT mobile Health integration or an `export.zip`.
- **Universal fallback**: the vendor's bulk export (FIT/TCX/GPX zip) for history, plus generated **FIT workout files / ZWO / .ics** for the week.

## Surface constraints that shape every choice

| Surface | Remote MCP (vendor-hosted, OAuth) | Local MCP / python scripts | Files |
|---|---|---|---|
| Claude Code, Codex, Gemini CLI, Cursor | yes (`claude mcp add --transport http ...`) | yes | yes |
| claude.ai web/desktop | yes: custom connectors on **all plans incl. Free (Free = 1 custom connector)**; must be public HTTPS on 443; **custom connectors don't support file transfers** ([Claude help](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp)). Directory connectors (COROS, Strava) are one click | no | upload only |
| ChatGPT | listed directory apps (e.g. COROS) are one click; **custom** MCP servers are documented for Business/Enterprise/Edu, web only, no geo limit ([OpenAI help](https://help.openai.com/en/articles/12584461-developer-mode-and-mcp-apps-in-chatgpt)); Pro is read/fetch-only per the FAQ; Plus is not documented | no | upload only |
| Gemini web | Strava (US/BR, personal accounts) and intervals.icu documented | no | upload only |

So for web chats, **only vendor-hosted remote MCPs count** (COROS, Strava, intervals.icu, plus third-party hosted services). Local MCPs (Garmin Personal API, Polar, Suunto) are terminal-only.

## Per platform

### COROS: official MCP, read + write (best in class)

- **Official MCP**: [coroslab/COROS-MCP](https://github.com/coroslab/COROS-MCP) (vendor-run, last push 2026-11-17, changelog active). URL `https://mcp.coros.com/mcp`; regional fallbacks `mcpeu` / `mcpus` / `mcpcn.coros.com/mcp` when a client can't follow the redirect ([FAQ](https://github.com/coroslab/COROS-MCP/blob/main/docs/en/faq.md)). Listed in the [Claude directory](https://claude.ai/directory/coros) and the ChatGPT plugin directory; a `coros-mcp` npm skill exists for headless clients ([getting started](https://github.com/coroslab/COROS-MCP/blob/main/docs/en/getting-started.md)). Free; the AI platform may charge.
- **(a) Read**: activity search by date/sport, detail, laps, custom segments, **FIT files** (50 files per 24 h per user, 10 per call), sleep, sleep HRV (7-day windows), resting HR, stress, daily health, recovery, training load, fitness assessment ([tool guide](https://github.com/coroslab/COROS-MCP/blob/main/docs/en/tools.md), [changelog](https://github.com/coroslab/COROS-MCP/blob/main/changelog/CHANGELOG.md)). History depth isn't stated; queries take explicit date ranges (default 7 days), so pull 12 months in windows.
- **(b) Push**: since 2026-09-21, `createScheduledWorkout` (running, trail running, cycling; today to +90 days), `scheduleWorkout` (any existing library workout incl. swim/strength; it won't add the same workout twice on a date), `updateScheduledWorkout`, `queryTrainingSchedule` (list before writing), training plans of 4-16 weeks; deletion only in the COROS app ([tool guide](https://github.com/coroslab/COROS-MCP/blob/main/docs/en/tools.md)). Works as a plain `type: http` MCP entry in Claude Code (`.mcp.json`).
- **(c) Web chats**: yes (Claude, ChatGPT, Doubao, Workbuddy).
- **(d) Auth**: OAuth sign-in to the COROS account. Access token 30 days, refresh 180 days and rolling ([FAQ](https://github.com/coroslab/COROS-MCP/blob/main/docs/en/faq.md)). Athlete steps: add from directory, sign in, approve.
- **(e) Risks**: none on ToS. Web chats can't receive the FIT file itself (Claude custom connectors don't do file transfer), so in chat mode analyse laps rather than FIT/GAP. Unofficial Training Hub exporters (xballoy/coros-api, corosexport) use non-public APIs and aren't needed.
- **Export fallback**: Training Hub, Activity List, Export Data, FIT or TCX zip by email ([COROS support](https://support.coros.com/hc/en-us/articles/33125636125204-Bulk-Export-Historical-Activity-Data)); sleep/daily data only via a support request ([COROS support](https://support.coros.com/hc/en-us/articles/25002333092500-Requesting-a-Bulk-Export-of-COROS-Data)).

### Garmin Connect: official Personal API (read), no official push

- **(a) Read**: the **Personal API** (opened Oct 2026) is for "individual Garmin users who want programmatic access to their own data", not multi-user commercial apps ([Personal FAQ](https://developer.garmin.com/gc-developer-program/personal/personal-faq/), [tiers](https://developer.garmin.com/gc-developer-program/overview/)). Personal tier: Activity (JSON + FIT), Health, Women's Health; pull only. Garmin's own client [garmin/connect-personal-api-python](https://github.com/garmin/connect-personal-api-python) (Apache-2.0, pushed 2026-11-30) lists **GET-only** endpoints: activity search, activity detail, activity FIT zip download, daily sleep, sleep summaries, HRV (daily + range), daily heart rate, weight, SpO2, fitness age, HR zones. Rate limits and history depth aren't published. A secondary guide reports full activity history and per-call windows of 180 days (HRV/daily) and 28 days (sleep) ([shapecalendar](https://shapecalendar.com/guides/garmin-personal-api), unverified).
- **(b) Push**: **not on the Personal API.** The Training API is Starter/Enterprise (business) only ([tiers](https://developer.garmin.com/gc-developer-program/overview/)). Routes for an individual: **intervals.icu** (official Garmin partner, pushes the next ~week, below); **FIT workout file** copied over USB to `GARMIN/NewFiles` (well-established; Garmin Connect web import of workout FIT is disputed, so don't promise it) ([TrainingPeaks help](https://help.trainingpeaks.com/hc/en-us/articles/115001076908-Manual-Structured-Workout-Export-for-Garmin-Devices), [Garmin forum](https://forums.garmin.com/developer/fit-sdk/f/discussion/397031/how-to-open-a-fit-file-a-structured-workout-not-a-course-on-my-garmin-connect-app)); or **unofficial** [cyberjunky/python-garminconnect](https://github.com/cyberjunky/python-garminconnect) (3.3k stars, release 2026-12-06), whose README lists typed workout upload (run/bike/swim/strength), scheduling and push to device via password login.
- **(c) MCP**: **no official Garmin MCP.** Community local servers on the Personal API: [indaco/garmin-personal-mcp](https://github.com/indaco/garmin-personal-mcp) (npm, Node 22+, read-only, stdio) and [tomkp/garmin-mcp](https://github.com/tomkp/garmin-mcp). Older password-scraping servers are obsolete: [matin/garth](https://github.com/matin/garth) is deprecated ("Garmin changed their auth flow"). Web chats work only through third-party hosted services built on Garmin's business program (freddy.coach, athletedata.health and others, per [freddy.coach's survey](https://freddy.coach/articles/garmin-mcp-servers)), which means trusting a startup with your data. Terminal only for the official route.
- **(d) Auth**: in Garmin Connect web, open [Personal API key settings](https://connect.garmin.com/app/settings/personalApiToken), Create Key, accept terms, choose an expiry (30/90/180/365 days), copy it once. Exchange the key for a 24 h token at `POST https://personal.connectapi.garmin.com/personalapitoken-service/personal-api/personal-api-key/token` (`Authorization: ApiKey <key>`); there are no refresh tokens and the key must be re-created at expiry ([Personal API](https://developer.garmin.com/gc-developer-program/personal/personal-api)). Live issue: since 2026-12-04 the token endpoint returns HTTP 500 from some IPs (datacenter/VPN suspected) ([Garmin forum](https://forums.garmin.com/apps-software/mobile-apps-web/f/garmin-connect-web/449469/personal-api-token-endpoint-returns-http-500-empty-body-depending-on-the-client-ip-address-since-dec-4-2026)).
- **(e) Risks**: the Personal API's AI terms aren't stated in the FAQ. Unofficial libraries need the password and MFA, break when Garmin changes login, and use private endpoints. Offer them only as an explicit opt-in for push.
- **Export fallback**: [Garmin Account Data Management](https://www.garmin.com/account/datamanagement/), Export Your Data; a link arrives in ~48 h (up to 30 days); FIT files sit under `DI_CONNECT/` ([Garmin support](https://support.garmin.com/en-US/?faq=W1TvTPW8JZ6LfJSfK512Q8)).

### Strava: official MCP only (read-only, subscribers); API path forbidden for LLMs

- **Official MCP**: `https://mcp.strava.com/mcp`, launched 2026-06-01, **subscribers only**, read-only ("can't upload, edit, or delete"), for Claude (directory) and Gemini (since Oct 2026, US/BR personal accounts); **no ChatGPT** ([Strava support](https://support.strava.com/en-us/articles/15401531-strava-mcp-connector)). Claude Code: `claude mcp add --transport http strava-mcp https://mcp.strava.com/mcp`. Exposes activity history, fitness trends, best efforts, gear, weather; **laps/streams aren't documented**, so verify on first connect. Strava has no sleep/HRV.
- **API Policy (effective 2026-06-01)** ([strava.com/legal/api_policy](https://www.strava.com/legal/api_policy)): §5.3 bans using API data in AI applications including "ingestion into a context window", carving out only the Strava MCP; §3.5 lets subscribers use the Strava MCP for personal use of their own data; §5.16 says the Strava MCP is "the sole authorized first-party agent-mediated interface" and bans operating any other MCP server over the API; §6.2 caps caching at 7 days. The API itself: single-player apps (capacity 1, self-raise to 10), 200 req/15 min and 2,000/day overall ([rate limits](https://developers.strava.com/docs/rate-limits/), [getting started](https://developers.strava.com/docs/getting-started/)).
- **(b) Push**: none.
- **Consequence**: the skill must **not** ship a Strava API script or recommend community Strava MCPs. Strava data also can't flow through intervals.icu's API: it returns stubs (["data from Strava is not available from the API"](https://forum.intervals.icu/t/api-access-to-intervals-icu/609)).
- **Export fallback**: strava.com, Settings, My Account, Download your account, Request download; an emailed zip of original files ([Strava support](https://support.strava.com/es/articles/15401919-exportar-tus-datos-y-exportacion-masiva)). This is the athlete's own GDPR export rather than API Materials. Best used once for history, not as a live feed. Better still: connect the watch brand directly.

### intervals.icu: the universal hub (read + write + push)

- **Official MCP** (beta since late Oct 2026): `https://mcp.intervals.icu/mcp`, OAuth only (no API key), **requires the Supporter plan (USD 4/month)**. Documented for Claude (custom connector), ChatGPT (custom MCP), Gemini web and Grok; Claude Code, Codex and Cursor also work ([intervals.icu/connector](https://www.intervals.icu/connector/)). **Reads**: activities with laps, HR/power, running metrics, wellness (sleep, HRV, nutrition), fitness/fatigue, plan vs actual, best efforts. **Writes**: calendar add/move/replace/delete of planned workouts, library, plans, season, settings/zones. It asks for explicit yes before deletes, multi-entry calendar changes and plan placement, which matches our hard rule 1.
- **Free path**: personal API key (Settings, Developer Settings), HTTP Basic `API_KEY:<key>`; **5,000 req/day, 2,500 per rolling 15 min, 10 req/s per IP** for key callers; Swagger at `intervals.icu/api/v1/docs/swagger-ui/index.html`; planned workouts accept **.zwo/.mrc/.erg** files ([API guide](https://forum.intervals.icu/t/api-access-to-intervals-icu/609)). New [API terms](https://www.intervals.icu/api-terms/) effective 2026-12-31 allow personal-key use for your own data and permit AI processing. Multi-user apps must use OAuth. Strava-derived data is excluded. Community MCPs on the key: [eddmann/intervals-icu-mcp](https://github.com/eddmann/intervals-icu-mcp); [hhopke/intervals-icu-mcp](https://github.com/hhopke/intervals-icu-mcp) is **archived** and points to the official connector.
- **Where it pulls from**: Garmin, COROS (activities + sleep, resting HR, HRV) ([COROS announcement](https://forum.intervals.icu/t/coros-support-added/37006)), Polar ([Polar sync](https://forum.intervals.icu/t/polar-sync-now-supported/5149)), Suunto, Wahoo, plus file upload (single FIT/zip). History: partner backfill is limited by Garmin, so use "Import All Garmin Data" (paste Garmin's archive link) or zip upload ([FAQ](https://forum.intervals.icu/t/intervals-icu-faq/123707), [import all Garmin data](https://forum.intervals.icu/t/import-all-garmin-data/4174)).
- **Which watches it pushes to (verified from first-party announcements)**:

| Target | Push? | How / window | Source |
|---|---|---|---|
| Garmin | yes | "Upload planned workouts" in settings; next week of workouts; one-way | [forum announcement](https://forum.intervals.icu/t/upload-planned-workouts-to-garmin-connect/1521) |
| COROS | yes | ~1 week sent as one "plan"; re-sent on each edit; **workouts removed from intervals.icu can stay on COROS** | [COROS support added](https://forum.intervals.icu/t/coros-support-added/37006) |
| Suunto | yes | SuuntoPlus Guides, ~next week; pace/HR/power/cadence targets | [Suunto upload](https://forum.intervals.icu/t/upload-workouts-to-suunto-watches/9560) |
| Wahoo | yes | next 7 days to Wahoo Cloud (ELEMNT/RIVAL); timezone must match | [Wahoo upload](https://forum.intervals.icu/t/upload-planned-workouts-to-wahoo/65949) |
| Polar | **no** | the developer says Polar's API doesn't allow it; manual rebuild only | [forum](https://forum.intervals.icu/t/load-the-programmed-training-in-polar-flow/6064) |
| Apple Watch | **no** | no Apple cloud API | (secondary: [jscyclingtraining](https://jscyclingtraining.com/en/complete-guide-intervals-icu-cyclists/)) |
| Zwift and others | yes (Zwift) | not core to this skill | secondary |

- **(e) Risks**: one-person company; connector in beta. The COROS duplication quirk means that if COROS MCP is also connected, **pick one writer per watch** or the athlete gets duplicates. Garmin push window is about 1 week, so push weekly.

### Polar: self-serve API (AccessLink), shallow history, no push

- **(a) Read**: "Any registered Polar Flow user can create API client" at admin.polaraccesslink.com; OAuth2; tokens don't expire. Data: exercises (+ FIT/TCX/GPX, samples, zones), sleep, **Nightly Recharge (HRV avg, samples, overnight HR)**, continuous HR, cardio load. **History is shallow**: exercises only from the last 30 days and only after the user registered with the client; sleep/Nightly Recharge lists cover 28 days. Rate limit 500 + 20×users per 15 min ([AccessLink docs](https://www.polar.com/accesslink-api/)).
- **(b) Push**: no write endpoints for workouts ([AccessLink docs](https://www.polar.com/accesslink-api/)); intervals.icu can't push to Polar (above). Polar accepts planned sessions from **TrainingPeaks** (since 2025, secondary: [DC Rainmaker](https://www.dcrainmaker.com/2025/03/polars-trainingpeaks-structured-workout-integration-goes-live-heres-how-it-works.html)); otherwise the athlete builds them by hand in Polar Flow from our week page.
- **(c) MCP**: no official one. Community local servers, all needing your own AccessLink client: [kayaman/polar-mcp](https://pypi.org/project/polar-mcp/) (PyPI, `uvx polar-mcp`), [davidmosiah/polar-mcp](https://github.com/davidmosiah/polar-mcp) (v4), [pekka1398/polar-mcp-v4](https://github.com/pekka1398/polar-mcp-v4). Terminal only, unless self-hosted on Cloudflare (NelsonNew/jarkkoSky). For web chats, Polar's route is intervals.icu (Polar to intervals sync).
- **(d) Auth**: create client, set redirect `http://localhost...`, run the OAuth once, `POST /v3/users` to register. That's technical, but it is a one-time scripted step.
- **History fallback**: Polar account data download (GDPR) or bulk upload to intervals.icu. **Pull Polar into a workspace store from day one**, because the API forgets after 28-30 days.

### Suunto: no personal API, no official MCP

- **(a)/(b)**: Suunto API Zone: "We currently don't offer the API access for personal use"; partners only, reviewed applications ([apizone.suunto.com](https://apizone.suunto.com/)). Community MCPs ([googlarz/suunto-mcp](https://github.com/googlarz/suunto-mcp) with a SuuntoPlus Guide push tool, [jb381/suunto-mcp](https://github.com/jb381/suunto-mcp)) need partner credentials an individual can't legitimately get.
- **Route**: **intervals.icu** for both read (Suunto sync) and push (SuuntoPlus Guides). Fallback: per-activity FIT export from the Suunto app or a GDPR request, plus Strava/intervals.icu for history.

### Wahoo: approval-gated Cloud API

- **(a)/(b)**: Wahoo Cloud API, OAuth2; sandbox apps are immediate but limited to **25 req/5 min, 100/h, 250/day**; production requires Wahoo review. Scopes `workouts_read/write`, `plans_read/write`. Plans show on ELEMNT/RIVAL only when attached to a workout dated today to +6 days, and **Plans access is a separate entitlement requiring contact with Wahoo**. `GET /v1/workouts` excludes workouts from third-party apps ([cloud-api.wahooligan.com](https://cloud-api.wahooligan.com/)). Community MCPs (ClemensHar/wahoo-mcp, armonge/wahoo-mcp) need your own app.
- **Route**: **intervals.icu** (read + 7-day push). Wahoo devices also load ZWO/FIT workouts through partner apps. Wahoo is mostly a bike-computer case, so ZWO export is the natural fallback.

### Apple Health / Apple Watch

- **(a) Read**: Apple has no cloud HealthKit API. Options: (1) **Claude iOS app Health integration**, beta, **US only, Pro/Max/Ultra**, read-only, user picks data types ([Claude help](https://support.claude.com/en/articles/11869619-use-claude-with-ios-apps)); ChatGPT Health has an equivalent mobile integration (secondary: [MacRumors](https://www.macrumors.com/2026/01/22/claude-ai-adds-apple-health-connectivity/)). (2) **Health app export**: profile, Export All Health Data, XML zip ([Apple support](https://support.apple.com/guide/iphone/share-your-health-data-iph5ede58c3d/ios)); parse locally with a stdlib script (it's large XML, so stream it). (3) third-party iPhone-app bridges (hkmcp.io, freddy, MetricBridge), which are startups (secondary).
- **(b) Push**: only an iOS app using **WorkoutKit** can schedule custom workouts to the Watch Workout app ([Apple WorkoutKit](https://developer.apple.com/documentation/workoutkit)). A skill can't do this. Fallback is the week page plus `.ics`, or a third-party app the athlete already uses.
- Many Apple Watch runners also sync to Strava/intervals.icu via HealthFit-type apps, so recommend intervals.icu as the hub for them.

### TrainingPeaks

- **Official API**: "access to the API is not available for personal use"; commercial partners only ([TrainingPeaks help](https://help.trainingpeaks.com/hc/en-us/articles/234441128-TrainingPeaks-API), [PartnersAPI wiki FAQ](https://github-wiki-see.page/m/TrainingPeaks/PartnersAPI/wiki/Frequently-Asked-Questions)). Garmin acquired TrainingPeaks in 2026 (secondary).
- **Community MCPs** ([JamsusMaximus/trainingpeaks-mcp](https://github.com/JamsusMaximus/trainingpeaks-mcp) and forks) use the **browser session cookie** against the private web API. They can create structured workouts, but it's unofficial and fragile, with likely ToS exposure. Don't recommend it; at most document it as "at your own risk" for athletes whose coach lives in TrainingPeaks.
- TrainingPeaks is relevant as Polar's only automated push source. Importing a planned workout file into TrainingPeaks by hand is the athlete's call.

### File fallbacks (read)

| Source | Format | Path |
|---|---|---|
| Garmin | zip, FIT under `DI_CONNECT/` (+ wellness JSON) | [Garmin export](https://support.garmin.com/en-US/?faq=W1TvTPW8JZ6LfJSfK512Q8) |
| COROS | FIT/TCX zip by email (activities); support ticket for sleep/daily | [COROS](https://support.coros.com/hc/en-us/articles/33125636125204-Bulk-Export-Historical-Activity-Data) |
| Strava | zip of originals + `activities.csv` | [Strava](https://support.strava.com/es/articles/15401919-exportar-tus-datos-y-exportacion-masiva) |
| Polar / Suunto | GDPR account export; per-activity FIT/GPX | vendor account pages |
| Apple | `export.zip` (XML) | [Apple](https://support.apple.com/guide/iphone/share-your-health-data-iph5ede58c3d/ios) |
| Any | single FIT/GPX/TCX/CSV upload | skill parses with stdlib (FIT binary decode script needed; GPX/TCX are XML) |

Web chats: the athlete uploads files; claude.ai/ChatGPT code tools can parse them, but a 12-month zip may exceed upload limits, so ask for the activities CSV plus the last 8-12 weeks of FIT.

### File fallbacks (push)

| Format | Reaches | Notes |
|---|---|---|
| **FIT workout file** (`file_id.type = workout`, workout + workout_step messages per the FIT SDK) | Garmin via USB `GARMIN/NewFiles`; most FIT-capable head units; intervals.icu upload | the most universal device format; the prior project's `workoutStructure.ts` is already FIT-aligned. Write with a small stdlib FIT encoder |
| **ZWO** (Zwift XML) | Zwift, intervals.icu (then pushes to Garmin/COROS/Suunto/Wahoo), TrainerRoad-style apps, Wahoo via partners | text XML, trivial to generate; best for bike and treadmill; intervals.icu accepts it via API ([API guide](https://forum.intervals.icu/t/api-access-to-intervals-icu/609)) |
| **.ics** calendar | every phone calendar (all athletes incl. Polar/Apple) | one VEVENT per session with steps and targets in DESCRIPTION; not on the watch, but always works; the prior project already had iCal export |
| intervals.icu text / API event | intervals.icu, then watch | best "file" path when the athlete has a free intervals.icu account: script POSTs events with a personal key (terminal) |

## Ranked recommendation

**Connector tiers per platform (what onboarding offers, in order):**

| Athlete's watch / data home | Tier 1 (default) | Tier 2 | Tier 3 (fallback) | Push to watch |
|---|---|---|---|---|
| **COROS** | COROS official MCP (directory, any surface, free) | intervals.icu | Training Hub FIT export | COROS MCP `createScheduledWorkout` (run/trail/bike); swim/strength as library + `scheduleWorkout` or week page |
| **Garmin** | **Terminal**: Garmin Personal API (local script/MCP) for read + intervals.icu for push. **Web chat**: intervals.icu official MCP | Garmin Personal API alone (read-only) | Garmin data export zip | intervals.icu (free key in terminal, Supporter MCP in web); FIT file via USB; `garminconnect` only as explicit opt-in |
| **Suunto / Wahoo** | intervals.icu (official MCP web, API key terminal) | none legitimate | vendor export / Strava export | intervals.icu push; FIT/ZWO files |
| **Polar** | intervals.icu (read) | Polar AccessLink local script (terminal, 28-30 day window, so store it) | Polar GDPR export | none automated: week page + .ics; TrainingPeaks only if already used |
| **Apple Watch** | Claude/ChatGPT mobile Health integration (where available) or intervals.icu via a sync app | `export.zip` parser | manual | none: week page + .ics |
| **Strava only** | Strava official MCP (subscribers, Claude/Gemini, read-only) | Strava bulk export (one-off history) | manual log | none: recommend connecting the watch brand or intervals.icu |
| **TrainingPeaks** | connect the watch brand directly instead | intervals.icu | export | not via TrainingPeaks (no personal API) |
| **None / don't know** | manual + RPE log; files when they have them | | | .ics + week page |

**Default for an athlete who doesn't know**: ask one question, "what's on your wrist?". If it's COROS, use the COROS MCP. Anything else gets **intervals.icu**: one free account connected to the watch brand gives history (via "Import All" or zip), wellness and push to Garmin/COROS/Suunto/Wahoo. On web chats, intervals.icu means the Supporter MCP (USD 4/month), the single connector that reads and writes on Claude, ChatGPT and Gemini. On terminals it's the free API key. If they refuse a hub: read via the brand's own official path (Garmin Personal API / Strava MCP) and push via files.

**Export-file fallback for pushing workouts**: always generate all three from the same `week.json`: **FIT workout files** (device-native; Garmin USB, intervals.icu upload), **ZWO** (bike/treadmill sessions; also the cleanest way to feed intervals.icu, which then pushes to the watch), and **.ics** (one calendar event per session, the universal floor for Polar/Apple/everyone). The week page stays the primary human artifact.

**Build implications**

- `references/connectors/`: `index.md` (the table above + "one writer per watch" rule), `coros.md`, `intervals-icu.md`, `garmin.md`, `strava.md` (MCP only, with a policy warning), `polar.md`, `suunto-wahoo.md`, `apple-health.md`, `files.md`.
- `scripts/`: `fit_decode.py` (activity FIT to laps/streams, stdlib), `fit_workout.py` (week.json to FIT workout), `zwo_export.py`, `ics_export.py`, `garmin_personal.py` (stdlib urllib client: token + GET endpoints), `intervals_api.py` (key auth; GET activities/wellness, POST events), `polar_accesslink.py` (optional), `apple_health_parse.py` (streaming XML).
- Before pushing on any connector: list the calendar, match by date + name/external id, update instead of create. intervals.icu-to-COROS can leave orphans, so warn.
- No Strava API code, no TrainingPeaks cookie code, no Garmin password code in the repo.
