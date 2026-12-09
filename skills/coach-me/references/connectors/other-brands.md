# Polar, Suunto, Wahoo, TrainingPeaks

Read when: the athlete wears Polar, Suunto or Wahoo, or their coaching data lives in TrainingPeaks. Contract: `index.md`.

None of these has an official MCP or a personal API that does both read and push for an individual, so each goes **through intervals.icu** (`intervals-icu.md`) or through files (`files.md`).

| Brand | Read | Push to the device | Why not direct |
|---|---|---|---|
| Suunto | intervals.icu | intervals.icu → SuuntoPlus Guides, about the next week, pace/HR/power/cadence targets | Suunto offers no API access for personal use (partners only) |
| Wahoo (ELEMNT, RIVAL, KICKR) | intervals.icu | intervals.icu → Wahoo cloud, next 7 days; ZWO for trainers | Cloud API needs Wahoo's review; plan writes need a separate entitlement |
| Polar | intervals.icu | **none automated**: week page + `.ics`; the athlete rebuilds key sessions in Polar Flow by hand | AccessLink has no workout write; intervals.icu can't upload to Polar |
| TrainingPeaks | the watch brand's connector | the watch brand's connector | no personal API; Garmin owns it since 2026 |

## 1. Connect

Athlete checklist: follow `intervals-icu.md`, Connect; at step 2 link **Polar Flow**, **Suunto** or **Wahoo**; at step 3 turn on planned-workout upload for Suunto or Wahoo (Polar has none).

**Polar AccessLink, terminal, optional.** Any Polar Flow user can create an AccessLink API client (admin.polaraccesslink.com) and get sleep, Nightly Recharge HRV and exercises directly. It's a technical one-time OAuth setup, it keeps only about 30 days of history and only from the day the client is registered, and this skill ships no script for it. Offer it only to an athlete who wants Polar's own HRV and refuses intervals.icu; community local MCPs exist (all need their own AccessLink client).

**TrainingPeaks.** Connect the watch brand instead (`index.md`). Community TrainingPeaks MCPs ride the browser session cookie against private endpoints: fragile and likely against TrainingPeaks' terms, so the coach doesn't set them up. The one exception worth knowing: Polar accepts planned workouts from TrainingPeaks, so a Polar athlete who already pays for TrainingPeaks can enter key sessions there by hand from the week page.

## 2. Test pull

Through intervals.icu (`intervals-icu.md`, Test pull).

## 3. History sync

- Through intervals.icu from the link date; older history from the brand's account export (`files.md`): Polar and Suunto via their GDPR account data download, or per-activity FIT/GPX exports.
- **Polar**: pull into the store from day one and keep it there; Polar's own API forgets after about 30 days.

## 4. Health metrics

Via intervals.icu wellness: Polar shares sleep, HRV and resting HR. For Suunto and Wahoo, check after the first week which wellness fields arrive; where they're empty, readiness leans on the check-in. Say which metrics are missing once at onboarding.

## 5. List what's scheduled

intervals.icu calendar (`intervals-icu.md`). Polar: the week record only.

## 6. Push or update a confirmed workout

- Suunto, Wahoo: intervals.icu is the one writer (`intervals-icu.md`, Push). Wahoo trainer and indoor sessions also work as ZWO (`files.md`).
- Polar: week page + `export_workouts.py --formats ics`; FIT files for athletes who import them into another app.

## 7. Failure modes

- **Wahoo workout missing on the head unit**: timezone differs between intervals.icu and the Wahoo app, or the date is beyond 7 days.
- **Suunto guide missing**: the watch hasn't synced with the Suunto app since the upload.
- **Polar history stops at 30 days**: expected; load older history from the export.
- **Athlete finds a community Suunto or Wahoo MCP**: they need partner credentials an individual can't legitimately get; stay on intervals.icu.

Sources: [Polar AccessLink](https://www.polar.com/accesslink-api/), [Suunto API Zone](https://apizone.suunto.com/), [Wahoo Cloud API](https://cloud-api.wahooligan.com/), [TrainingPeaks API](https://help.trainingpeaks.com/hc/en-us/articles/234441128-TrainingPeaks-API), intervals.icu on [Polar sync](https://forum.intervals.icu/t/polar-sync-now-supported/5149), [Polar push](https://forum.intervals.icu/t/load-the-programmed-training-in-polar-flow/6064), [Suunto](https://forum.intervals.icu/t/upload-workouts-to-suunto-watches/9560), [Wahoo](https://forum.intervals.icu/t/upload-planned-workouts-to-wahoo/65949).
