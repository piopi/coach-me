# Apple Watch and Apple Health

Read when: the athlete wears an Apple Watch or keeps their data in Apple Health. Contract: `index.md`.

Apple has no cloud API for Health data and no way for anything but an iOS app to put a workout on the Watch. So:

| Need | Best path | Fallback |
|---|---|---|
| Live reads (activities, sleep, HRV, resting HR) | a sync app that sends Watch workouts to **intervals.icu**, then the intervals.icu connector (`intervals-icu.md`) | the chat app's iOS Health integration, where offered |
| History | Health app **export.zip** (`files.md`) | the sync app's back-fill |
| Push to the Watch | none | week page + `.ics` calendar events (`files.md`) |

## 1. Connect

**Recommended, any surface** (athlete checklist):

1. Install a sync app from the App Store that uploads Apple Health workouts to intervals.icu (HealthFit is a common one; the athlete picks).
2. Follow `intervals-icu.md`, Connect, but skip the brand link: the sync app is the source.
3. Allow the sync app to read workouts, heart rate, HRV, resting HR and sleep in Health.

**iOS Health integration** (read-only, beta; check the athlete qualifies): the Claude iOS app offers it in the US on Pro, Max and Ultra plans, and ChatGPT has a similar mobile integration. In the app, connect Apple Health and pick the data types: workouts, heart rate, resting HR, HRV, sleep. It works only in sessions on the phone, so data pulled there must be written to the store in that session.

**Export only**: Health app → profile picture → **Export All Health Data** → share `export.zip` to the computer (terminal) or attach it (web chat, size permitting). Parse per `files.md`.

## 2. Test pull

Through whichever path: the newest workout (date, type, distance) and last night's sleep.

## 3. History sync

- intervals.icu: as in `intervals-icu.md`, from the day the sync app started; many sync apps can back-fill older workouts.
- `export.zip`: holds everything the phone has. `export.xml` is large (often hundreds of MB): stream it, never load it whole. Workouts are `Workout` elements; heart rate, HRV (`HKQuantityTypeIdentifierHeartRateVariabilitySDNN`), resting HR (`HKQuantityTypeIdentifierRestingHeartRate`) and sleep (`HKCategoryTypeIdentifierSleepAnalysis`) are `Record` elements; routes are GPX files under `workout-routes/`. Keep the last 12 months.
- Web chat: a full export usually exceeds upload limits; ask for intervals.icu or the iOS integration instead.

## 4. Health metrics

Apple stores HRV as **SDNN**, not the rMSSD most readiness baselines use: compare it only against its own baseline, never against numbers from other brands or research thresholds in rMSSD. Resting HR and sleep stages are comparable. Sleep has no score unless a third-party app writes one.

## 5. List what's scheduled

Not available. The week record is the only schedule.

## 6. Push or update a confirmed workout

Not available: only an iOS app built on Apple's WorkoutKit can schedule workouts on the Watch. Give the athlete the week page and `.ics` events (`export_workouts.py --formats ics`, `files.md`); if they already use a workout app that imports FIT or ZWO, add those files. intervals.icu can't upload to the Watch either.

## 7. Failure modes

- **iOS integration missing**: region, plan or app version; use the sync-app path.
- **Export won't attach** in a web chat: too big; ask for the sync-app path, or a terminal agent to parse it.
- **HRV looks low next to another device**: SDNN vs rMSSD (section 4), not a fitness change.
- **Duplicate workouts in intervals.icu**: two sync sources (e.g. Strava and a sync app) both feeding it; keep one.

Sources: [Claude iOS apps](https://support.claude.com/en/articles/11869619-use-claude-with-ios-apps), [Apple: share health data](https://support.apple.com/guide/iphone/share-your-health-data-iph5ede58c3d/ios), [WorkoutKit](https://developer.apple.com/documentation/workoutkit).
