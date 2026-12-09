# Pfitzinger (Advanced Marathoning, Faster Road Racing)

Read when: this is the athlete's method (the store names it), or they name Pfitzinger / Pfitz / Advanced Marathoning, or a marathon block borrows medium-long runs, LT runs or MP long runs.

## Core idea

Volume builds the aerobic engine; quality sessions maintain and sharpen it. The long run and a midweek medium-long run are the cornerstones, with lactate-threshold work in the first half of the plan and VO2max intervals plus tune-up races in the race-preparation mesocycle. Plans are built in mesocycles: endurance, then LT plus endurance, then race preparation, then a 3-week taper and race (a post-marathon recovery mesocycle follows). Schedules come in 12- and 18-week versions at up to 55, 55-70, 70-85 and over 85 miles a week; the 4th edition writes each run as a distance range.

*Faster Road Racing* (5K to half marathon) uses the same session types plus progression long runs and tune-up races; VO2max work carries more weight for 5K-10K, LT work and endurance runs for 15K to the half.

## Intensity distribution

Pyramidal with a heavy easy base.

| Pfitzinger term | Canonical zone |
|---|---|
| Recovery run (relatively short and relaxed; the book caps HR below 76% HRmax / 70% HRR) | Z1, low Z2 at most |
| General aerobic (15-25% slower than MP) | Z2, upper end |
| Long run and medium-long (10-20% slower than MP) | Z2, can touch low Z3 (the book's HR band is about 65-78% HRR) |
| Marathon pace | Z3 |
| Lactate threshold (15K to half-marathon race pace) | Z4a-Z4b |
| VO2max intervals (current 5K pace) | Z5 |
| Speed (strides of 50-150 m, typically 10 x 100 m) | not zoned; relaxed fast |

## Weekly structure

- Long run (weekend, 16 miles / 26 km and up; peaks about 20 miles in the lower plans and longer in the higher ones) and one or two medium-long runs (11-15 miles / 18-24 km at long-run effort, usually midweek).
- One or two workouts a week: LT in the endurance and LT mesocycles, VO2max in race preparation; marathon-pace runs are long or medium-long runs with a block at MP, and count as a workout.
- General aerobic and recovery runs fill the rest; some general aerobic or recovery runs finish with strides (the "+ speed" days).
- Tune-up races (two or three in the 18-week plans) sit on weekends in the race-preparation mesocycle.
- Coach rule, not the book's: keep a medium-long run at easy effort when it sits within 48 h of a quality session.

## Signature sessions

From the workout library (`../workouts/run.md`):
- **LT runs:** `run-tempo-continuous`, at least 20 min at LT inside a longer run (the 4th edition prescribes LT by time, e.g. 35-45 min at LT inside an 11-12 mile run). LT intervals: `run-cruise-intervals`, the same LT time split into a few long reps (3rd edition: 2-3 reps of 8-18 min) with easy jogs between, not Daniels' short rest; the 4th edition gives a cruise-interval breakdown for each LT session. Coach convention: two longer reps bridge toward continuous tempo; descending reps suit days when freshness is uncertain.
- **Medium-long run:** `run-medium-long`.
- **MP run:** `run-long-mp-continuous`, a continuous MP block inside a long or medium-long run. The 18-week up-to-55 plan has four, at 8, 10, 12 and 14 miles of MP (about 13, 16, 19 and 22 km).
- **VO2max intervals:** `run-vo2-intervals` in Pfitzinger's format: reps of 600-1600 m at current 5K pace, jog 50-90% of the rep time between (e.g. 5 x 1000 m, later 4 x 1200 m or 3 x 1600 m); the 4th edition leans to shorter reps (more 600s and 1000s) at about the same volume.
- **Endurance long run:** `run-long-easy`, the weekly long run at 10-20% slower than MP when it carries no MP segment.
- **General aerobic + speed:** `run-easy` finished with `run-strides`, as about 10 x 100 m strides.
- **Recovery run:** `run-recovery` (4-7 miles in the book's schedules; the library entry starts shorter).
- **Tune-up race:** a shorter road race on a weekend in race preparation, run all-out; it takes that week's workout slot (no library entry: plan it as a race, `../racing.md`).

## Progression

- Volume rises across the mesocycles toward the plan's peak, with occasional lighter weeks (not a fixed 3:1 pattern). Recovery weeks follow the coach's deload rule (`../planning.md` section 7), not the book's.
- LT sessions lengthen in minutes at LT (about 20 → 45 min in the 18/55); MP blocks lengthen toward race simulation; VO2max reps arrive with the race-preparation mesocycle.
- Taper 3 weeks for the marathon, the last 20-miler about 3 weeks out: volume falls, intensity is kept in short sessions.
- Replace the book's fixed weekly mileage jumps with the athlete's response and the single-run spike guard (`../planning.md`).

## Who it suits / who it doesn't

- Suits: experienced marathoners and half-marathoners with time for 5-7 runs a week (the up-to-55 plans use about 5) who recover well from volume.
- Doesn't suit: low-hours athletes (the medium-long run and mileage are the method), athletes returning from injury, beginners. Athletes who dread long continuous tempos can get the same LT stimulus from reps (`norwegian.md`).

## How to blend

- With the default: the medium-long run is the main lever for moving from mid to high volume; add it before a third quality session.
- With Canova: Pfitzinger supplies the midweek endurance and MP long runs; Canova supplies the % of goal pace language and the extension logic (`canova.md`).
- Fallback tiers for LT and MP long runs: `../planning.md`. Road specifics and taper: `../sports/road-running.md`.
