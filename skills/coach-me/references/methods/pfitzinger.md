# Pfitzinger (Advanced Marathoning, Faster Road Racing)

Read when: this is the athlete's method (the store names it), or they name Pfitzinger / Pfitz / Advanced Marathoning, or a marathon block borrows medium-long runs, LT runs or MP long runs.

## Core idea

Volume builds the aerobic engine; quality sessions maintain and sharpen it. The long run and a midweek medium-long run are the cornerstones, with a lactate-threshold session most weeks and marathon-pace long runs in the specific phase. Plans are built in mesocycles: endurance, then LT plus endurance, then race preparation, then taper. Schedules come in 12- and 18-week versions peaking at under 55, 55-70, 70-85 and 85+ miles a week.

## Intensity distribution

Pyramidal with a heavy easy base.

| Pfitzinger term | Canonical zone |
|---|---|
| Recovery run | Z1 |
| General aerobic, long run, medium-long | Z2 (long run main body about 10-20% slower than MP) |
| Marathon pace | Z3 |
| Lactate threshold (about 15K-HM race pace; the pace you could race for about 1 h) | Z4a-Z4b |
| VO2max intervals (about 5K pace) | Z5 |

## Weekly structure

- Long run (weekend), medium-long run (midweek, about 11-15 miles / 18-24 km in the higher-volume schedules, long-run effort).
- One LT session most weeks; VO2max intervals appear in the later mesocycles.
- Recovery and general aerobic runs fill the rest.
- Two quality sessions plus the long run; an MP long run counts as quality.
- Coach rule, not the book's: keep a medium-long run at easy effort when it sits within 48 h of a quality session.

## Signature sessions

From the workout library (`../workouts/run.md`):
- **LT runs:** `run-tempo-continuous` (the 4th edition prescribes LT by time, e.g. 35-45 min at LT inside an 11-12 mile run). The book prefers continuous tempo for marathoners but accepts LT intervals: `run-cruise-intervals`, the same LT time split into 2-3 reps with short jogs. Two longer reps bridge toward continuous tempo; descending reps suit days when freshness is uncertain.
- **Medium-long run:** `run-medium-long`.
- **MP long run:** `run-long-mp-continuous`.
- **VO2max intervals** at about 5K pace: `run-vo2-intervals`.
- **Endurance long run:** `run-long-easy`, the weekly long run at 10-20% slower than MP when it carries no MP segment.
- **General aerobic + speed:** `run-easy` finished with `run-strides`.
- **Recovery run:** `run-recovery`.

## Progression

- Volume rises across the mesocycles toward the plan's peak, with periodic recovery weeks. Recovery weeks follow the coach's deload rule (`../planning.md` section 7), not the book's.
- LT sessions lengthen in minutes at LT; MP blocks in long runs lengthen toward race simulation.
- Taper 3 weeks for the marathon, after the last long run: volume falls, intensity is kept in short sessions.
- Replace the book's fixed weekly mileage jumps with the athlete's response and the single-run spike guard (`../planning.md`).

## Who it suits / who it doesn't

- Suits: experienced marathoners and half-marathoners with time for 5-7 runs a week who recover well from volume.
- Doesn't suit: low-hours athletes (the medium-long run and mileage are the method), athletes returning from injury, beginners. Athletes who dread long continuous tempos can get the same LT stimulus from reps (`norwegian.md`).

## How to blend

- With the default: the medium-long run is the main lever for moving from mid to high volume; add it before a third quality session.
- With Canova: Pfitzinger supplies the midweek endurance and MP long runs; Canova supplies the % of goal pace language and the extension logic (`canova.md`).
- Fallback tiers for LT and MP long runs: `../planning.md`. Road specifics and taper: `../sports/road-running.md`.
