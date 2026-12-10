# Hansons (Hansons Marathon Method)

Read when: this is the athlete's method (the store names it), or they name Hansons, or a marathoner can run often but has no time for very long runs.

## Core idea

Cumulative fatigue: train on legs that are never fully fresh, so the race's last miles are rehearsed without a single huge long run. Six running days a week, three "something of substance" (SOS) sessions, and a long run capped at 16 miles (about 26 km) in most plans, which keeps it within the book's rule of no more than 25-30% of weekly mileage and inside the 2-3 hour window the authors treat as the useful long-run duration. The long run simulates the last part of the marathon, not the first.

## Intensity distribution

Pyramidal with a large goal-pace share. Easy running is genuinely easy; a big weekly block sits at goal marathon pace.

| Hansons term | Canonical zone |
|---|---|
| Easy (1-2 min/mile slower than goal MP; nearer 1 min the day after a tempo) | Z1-Z2 |
| Long run (about 30-45 s/mile slower than goal MP) | Z2, upper end |
| Tempo (goal marathon pace) | Z3 |
| Strength (goal MP minus 10 s/mile, about 6 s/km) | Z3-Z4a |
| Speed (5K-10K pace; the authors steer most runners to 10K pace) | Z4b-Z5 |

## Weekly structure

- Six days running; one rest day.
- SOS sessions: speed or strength (midweek), tempo at goal MP (midweek), long run (weekend).
- Easy runs between SOS days; two short easy days precede the long run, so it starts on tired legs. Easy-day volume, not the long run, is what grows the week.
- Long run held to about 26 km and a modest share of weekly volume; weekly volume is spread across the six days.

## Signature sessions

From the workout library (`../workouts/run.md`):
- Speed (early block, roughly the first half of the plan), 12 x 400 m → 8 x 600 → 6 x 800 → 5 x 1 km → 4 x 1200 → 3 x 1600 m at 5K-10K pace (the Hansons tell most runners 10K pace), about 5 km (3 miles) of fast running, jog recoveries of 50-100% of rep time (400 m jog after the 400s): `run-vo2-intervals`, keyed to 10K pace.
- Strength (later block, replacing speed), about 10 km (6 miles) of work at MP minus 10 s/mile: 6 x 1 mile (400 m jog), 4 x 1.5 mile and 3 x 2 mile (800 m jog), 2 x 3 mile (1 mile jog): `run-hansons-strength`.
- Tempo at goal MP, lengthening from 5-6 to 10 miles (8-16 km): `run-mp-tempo`.
- Long run up to about 26 km at easy-to-moderate effort on pre-fatigued legs: `run-long-easy`, capped at the Hansons length.

## Progression

- Speed phase gives way to strength phase partway through the block.
- Tempo lengthens progressively at the same goal pace.
- Weekly volume builds through added days and length of easy runs, not a longer long run.
- Use the single-run spike guard and deloads from `../planning.md`; the book's structure has fewer formal cutback weeks, so watch readiness closely.

## Who it suits / who it doesn't

- Suits: marathoners with a firm goal pace, who can run six days a week in shorter slots; athletes who dislike 30+ km long runs.
- Doesn't suit: athletes who can run only 3-4 days, athletes with injury history that flares on frequency, trail/ultra athletes who need long time on feet, and athletes whose limiter is late-race durability that needs long fueled runs.

## How to blend

- With the default: borrow the goal-pace tempo as quality session 2 and keep the default's fueled long run when durability or gut training is the limiter; that replaces the 26 km cap.
- Cumulative fatigue is a planning idea, not a licence to override readiness: AMBER/RED still moves sessions (`../readiness.md`).
- Road specifics and taper: `../sports/road-running.md`.
