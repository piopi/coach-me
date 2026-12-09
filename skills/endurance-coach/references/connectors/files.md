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

`--help` documents the rest (`--ftp`, `--threshold-pace` for ZWO targets, `--tz` for timed calendar events, `--sessions` to pick sessions). Sessions already marked sent are skipped unless `--include-sent`.

| File | Gets to | Athlete steps |
|---|---|---|
| **FIT workout** (one per session) | Garmin watches over USB; most FIT-capable devices and apps; intervals.icu upload | Garmin: plug the watch in, copy the `.fit` files into `GARMIN/NewFiles`, eject. Others: import in the brand's app where it offers FIT workout import |
| **ZWO** (bike and run steps) | Zwift, indoor-training apps, intervals.icu (which then uploads to the watch) | open or import in the app |
| **.ics** (one calendar file for the week) | every phone and computer calendar | open the file, add to calendar; each event holds purpose, targets and steps |

Then set each exported session's `watch` in `week.json` (`status` `sent`, `platform` `file`, `sent_at`) so a re-export after a change sends only what changed. A changed session goes out again under the same session id; tell the athlete to replace the old file or event, since files can't update what's already on a device.

Strength, mobility and Pilates sessions travel best on the week page and in `.ics`, not as watch workouts.

### A hand-written .ics (no code execution)

Write one text file named `week-YYYY-Www.ics` with one `VEVENT` per session, all-day events, and give it to the athlete to open. Lines end with CRLF where the surface allows it; most calendars also accept plain newlines. Keep `UID` stable (`<week>-<session id>@endurance-coach`) so a corrected file replaces the event instead of adding a second one; bump `SEQUENCE` on each change. In `DESCRIPTION`, write line breaks as `\n` and escape commas and semicolons with a backslash.

```
BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//endurance-coach//week//EN
BEGIN:VEVENT
UID:2027-W03-tue-threshold@endurance-coach
SEQUENCE:0
DTSTAMP:20270110T180000Z
DTSTART;VALUE=DATE:20270119
DTEND;VALUE=DATE:20270120
SUMMARY:Threshold 3 x 10 min
DESCRIPTION:Purpose: raise the pace you can hold for an hour.\n15 min easy\, 3 x 10 min at threshold effort with 2 min jog\, 10 min easy.\nFallback: tier B\, hold threshold HR and let pace drift.
END:VEVENT
END:VCALENDAR
```

`DTEND` is the day after `DTSTART` for an all-day event. Repeat the `VEVENT` block per session; one `VCALENDAR` wraps them all.

## 7. Failure modes

- **Archive too big to attach** (web chat): ask for the CSV + recent FIT files, or move the import to a terminal agent.
- **FIT decode fails a CRC**: truncated download; download that activity again.
- **Garmin Connect web rejects the workout FIT**: expected on some accounts; use USB `NewFiles` or intervals.icu.
- **ZWO skipped a session**: power or pace targets need `--ftp` / `--threshold-pace`; the script says which. It never invents a target.
- **Calendar events at the wrong hour**: pass `--tz` with the athlete's timezone.
- **Units look wrong in a CSV**: miles vs km or seconds vs minutes; confirm with one known activity before importing the rest.

Sources: [Garmin export](https://support.garmin.com/en-US/?faq=W1TvTPW8JZ6LfJSfK512Q8), [COROS bulk export](https://support.coros.com/hc/en-us/articles/33125636125204-Bulk-Export-Historical-Activity-Data), [COROS data request](https://support.coros.com/hc/en-us/articles/25002333092500-Requesting-a-Bulk-Export-of-COROS-Data), [Strava export](https://support.strava.com/es/articles/15401919-exportar-tus-datos-y-exportacion-masiva), [Garmin USB workout files](https://help.trainingpeaks.com/hc/en-us/articles/115001076908-Manual-Structured-Workout-Export-for-Garmin-Devices).
