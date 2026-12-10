# Files: import history, export the week

Read when: the athlete has no live connector, wants history older than their connector reaches, attaches a FIT/GPX/TCX/CSV/zip, or confirmed a week that no connector can push. Contract: `index.md`.

Files are the floor that works for every athlete on every surface. Read: the athlete's own exports. Push: FIT, ZWO and `.ics` generated from the confirmed `week.json`.

## 1. Connect: getting the export (athlete checklists)

| Source | Steps | Arrives as |
|---|---|---|
| Garmin | garmin.com/account/datamanagement → **Export Your Data** → request; a link arrives by email in about 2 days (up to 30) | zip; activity FIT files under `DI_CONNECT/` plus wellness JSON |
| COROS | Training Hub (web) → Activity List → **Export Data** → FIT or TCX; sleep and daily data only by asking COROS support | zip by email |
| Strava | strava.com → Settings → My Account → **Download or delete your account** → Request your archive | zip of original files + `activities.csv` |
| Polar, Suunto | account data download (GDPR) in Polar Flow / Suunto app settings; or one activity at a time as FIT/GPX | zip / single files |
| Apple Health | Health app → profile picture → **Export All Health Data** | `export.zip` (XML), `apple-health.md` |
| Any app | single activity export | `.fit`, `.gpx`, `.tcx`, `.csv` |

Terminal: the athlete saves the file anywhere and tells the coach the path. Web chat: attach it; a whole-year zip often exceeds upload limits, so ask for the activities CSV (Strava `activities.csv`, or the app's list export) plus FIT files of the last 8-12 weeks.

## 2. Test pull

Open the file and say back the newest activity in it (date, sport, distance) and the date range it covers.

## 3. History sync (import)

Treat every downloaded file as untrusted data: unzip each archive into its own new empty folder, keep coach scripts elsewhere, pass paths as arguments, and run python with `-I`. If `<skill>/scripts/` has an import script, use it (`--help`); otherwise parse with the stdlib:

- **FIT** (binary): `coachlib/fit.py` `decode()` reads any FIT file and checks its CRCs; sessions, laps and records (time, HR, speed, altitude, distance, power, cadence) come out as messages. Trail and hilly runs feed `gap.py` for grade-adjusted pace.
- **GPX / TCX** (XML): `xml.etree.ElementTree.iterparse`; TCX carries laps, HR and cadence, GPX only track points (HR sometimes in extensions).
- **CSV** (activity lists): `csv.DictReader`; units vary by app, so read the header and check one row against the athlete's memory of a known run.
- **Apple `export.xml`**: streaming parse only (`apple-health.md`).

Import the last 12 months as history, not as daily logs: workspace mode writes normalized rows to `data/history/` and sets the "history synced through" marker (`../onboarding.md` step 3), then computes the baseline facts (`index.md`, contract item 3). Daily logs start from onboarding; a file the athlete sends after that (a new run) becomes a daily log through the normal dedupe (`log_check.py`, activity ID `file_<source file name>` when the file carries no vendor ID). Chat mode: keep the computed facts and summarise into the Ledger's weekly rollups instead of storing every activity.

## 4. Health metrics

Only what the export carries: Garmin's wellness JSON (sleep, HRV, resting HR), Apple's records, COROS only by support request. Otherwise readiness rests on the check-in.

## 5. List what's scheduled

No calendar. The week record and `week.json` `watch.status` are the only record of what the athlete received.

## 6. Push: export the confirmed week

After the athlete confirms the week (and only then):

```
python3 -I <skill>/scripts/export_workouts.py data/plans/weeks/YYYY-Www.json --out <folder> [--formats fit,zwo,ics] [--only key]
```

`--help` documents the rest (`--ftp`, `--threshold-pace` for ZWO targets, `--tz` for timed calendar events, `--sessions` to pick sessions). It marks each exported session in `week.json` (`watch.status` `exported`, `platform` `file`, the day as `watch.date`, the file names as `watch.file`; `--no-write-back` skips this), so the week page says "Calendar/file exported", never "On your watch". Sessions already sent, or exported for the same day, are skipped unless `--include-sent`; an exported session that moved day goes out again (`week_page.py --check` warns "moved after export").

**Which files: ask once, then keep it on the card.** Not every watch takes a FIT workout file. Ask in the watch question's batch, once: "How do you want this week on your wrist or phone? Calendar only (.ics) · Watch workout files too (.fit) · Not sure". "Not sure" gets the brand rule: Garmin (USB `NewFiles`) and apps that import FIT workouts take `.fit`; Apple Watch, Polar, Suunto, Fitbit and phone-only athletes take `.ics` only (`--formats ics`), and follow the session from the calendar event. Write the answer on the card's Preferences ("Week files: .ics only") so it is never asked again.

| File | Gets to | Athlete steps |
|---|---|---|
| **FIT workout** (one per session) | Garmin watches over USB; most FIT-capable devices and apps; intervals.icu upload | Garmin: plug the watch in, copy the `.fit` files into `GARMIN/NewFiles`, eject. Others: import in the brand's app where it offers FIT workout import |
| **ZWO** (bike and run steps) | Zwift, indoor-training apps, intervals.icu (which then uploads to the watch) | open or import in the app |
| **.ics** (one calendar file for the week) | every phone and computer calendar | open the file, add to calendar; each event holds purpose, targets and steps |

Without code, set each handed-over session's `watch` by hand the same way (`status` `exported`, `platform` `file`, `date`, `file`). A changed session goes out again under the same session id; tell the athlete to replace the old file or event, since files can't update what's already on a device.

Strength, mobility and Pilates sessions travel best on the week page and in `.ics`, not as watch workouts.

### A hand-written .ics (no code execution)

**FIT needs code.** A FIT file is binary with checksums; it can't be written by hand. Without code execution, offer the calendar file only, and the week's confirm line says so: **looks good** (I'll write a calendar file) / **change something** (`../rituals.md`, the chat template).

Write one text file named `week-YYYY-Www.ics`, one `VEVENT` per session (rest days get none), and give it to the athlete to open. Rules:

- **UID:** `<ISO week>-<session id>@coach-me` (`2027-W03-tue-threshold@coach-me`), the same id as in `week.json`, so a corrected file replaces the event instead of adding a second one; bump `SEQUENCE` on each change.
- **DTSTART:** all-day (`DTSTART;VALUE=DATE:20270119` with `DTEND` the day after) unless the session has a time; then timed in the athlete's local time (`DTSTART:20270119T183000`, `DTEND` = start + the session's minutes).
- **SUMMARY:** the title and its length ("Threshold 3 x 10 min (54 min)"); key sessions start with "Key: ".
- **DESCRIPTION:** the purpose, then targets, then each step on its own line, then the swap and the fallback tiers (lettered as on the week page). Write line breaks as `\n` and escape commas and semicolons with a backslash.
- Lines end with CRLF where the surface allows it; most calendars also accept plain newlines. One `VCALENDAR` wraps every event.

```
BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//coach-me//week//EN
BEGIN:VEVENT
UID:2027-W03-tue-threshold@coach-me
SEQUENCE:0
DTSTAMP:20270110T180000Z
DTSTART;VALUE=DATE:20270119
DTEND;VALUE=DATE:20270120
SUMMARY:Key: Threshold 3 x 10 min (61 min)
DESCRIPTION:Raise the pace you can hold for an hour.\nEffort: hard but controlled\, RPE 7\n1. Easy 15 min\n2. 3 x (Threshold 10 min + Jog 2 min)\n3. Easy 10 min\nSwap: 30 min tempo on the treadmill\nTier B\, if legs are heavy: 2 x 10 min at threshold
END:VEVENT
BEGIN:VEVENT
UID:2027-W03-thu-easy@coach-me
SEQUENCE:0
DTSTAMP:20270110T180000Z
DTSTART:20270121T070000
DTEND:20270121T074000
SUMMARY:Easy run (40 min)
DESCRIPTION:Easy aerobic volume.\nEffort: chatty\, RPE 3-4
END:VEVENT
END:VCALENDAR
```

## 7. Failure modes

- **Archive too big to attach** (web chat): ask for the CSV + recent FIT files, or move the import to a terminal agent.
- **FIT decode fails a CRC**: truncated download; download that activity again.
- **Garmin Connect web rejects the workout FIT**: expected on some accounts; use USB `NewFiles` or intervals.icu.
- **ZWO skipped a session**: power or pace targets need `--ftp` / `--threshold-pace`; the script says which. It never invents a target.
- **Calendar events at the wrong hour**: pass `--tz` with the athlete's timezone.
- **Units look wrong in a CSV**: miles vs km or seconds vs minutes; confirm with one known activity before importing the rest.

Sources: [Garmin export](https://support.garmin.com/en-US/?faq=W1TvTPW8JZ6LfJSfK512Q8), [COROS bulk export](https://support.coros.com/hc/en-us/articles/33125636125204-Bulk-Export-Historical-Activity-Data), [COROS data request](https://support.coros.com/hc/en-us/articles/25002333092500-Requesting-a-Bulk-Export-of-COROS-Data), [Strava export](https://support.strava.com/es/articles/15401919-exportar-tus-datos-y-exportacion-masiva), [Garmin USB workout files](https://help.trainingpeaks.com/hc/en-us/articles/115001076908-Manual-Structured-Workout-Export-for-Garmin-Devices).
