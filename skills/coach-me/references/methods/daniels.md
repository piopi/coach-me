# Daniels (Daniels' Running Formula, VDOT)

Read when: this is the athlete's method (the store names it), or they name Daniels or VDOT, the athlete wants precise paces per session type, or a recent race needs converting into training paces.

## Core idea

One number, VDOT, computed from a recent race, sets every training pace. Each session has a purpose (easy, marathon, threshold, interval, repetition) and the pace that serves that purpose; running faster than the purpose needs adds stress without adding the intended adaptation. A season moves through four phases: foundation and injury prevention, early quality, transition quality, final quality.

## Intensity distribution

Pyramidal in practice: mostly E, with limited T, I and R volume. Daniels caps each single quality session as a share of weekly mileage: T up to 10%, I the lesser of 8% or 10 km, R the lesser of 5% or 5 miles (8 km).

| Daniels pace | Purpose | Canonical zone |
|---|---|---|
| E (easy) | Aerobic base, recovery, long run | Z1-Z2 |
| M (marathon) | Race-specific endurance | Z3 |
| T (threshold) | Comfortably hard, about one hour race effort | Z4b (cruise intervals at T sit Z4a-Z4b) |
| I (interval) | VO2max, reps of about 3-5 min | Z5 |
| R (repetition) | Speed and economy, short fast reps with full recovery | Z5 (pace-led, HR lags) |

## Weekly structure

- Two quality days (Q1, Q2) plus a long run in most phases; a third quality day only for experienced athletes.
- Long run capped at the lesser of 25-30% of weekly mileage (30% only for runners at about 40 miles/week or less) or 150 min.
- E runs fill the rest.

## Signature sessions

From the workout library (`../workouts/run.md`), at the athlete's VDOT paces:
- Cruise intervals at T: `run-cruise-intervals`.
- Continuous T tempo, about 20 min: `run-tempo-continuous`.
- I session: `run-vo2-intervals`.
- R session: `run-r-reps`.
- M run in the marathon phase: `run-long-mp-continuous` or `run-mp-tempo`.
- Strides after E runs: `run-strides`.

## Progression

- Raise VDOT (and every pace) only after a race or time trial shows it, never by guessing. Compute VDOT with the Daniels formula, never from memory (`../science/zones-and-tests.md`).
- Within a phase, progress volume of quality before pace.
- Phase order: foundation (E + strides) → early quality (R and some T) → transition quality (I and T, the hardest phase) → final quality (race-specific T and M, sharpening).

## Who it suits / who it doesn't

- Suits: athletes with a recent, honest race result; those who like exact paces; track, 5K-HM goals; any hours band.
- Doesn't suit as the marathon target-setter for many recreational runners: race-equivalent conversions often predict faster marathons than they run (Vickers & Vertosick 2016). Use VDOT for training paces, and set marathon targets from durability and fueling data too.
- Treadmill races overstate outdoor fitness; anchor on outdoor results.

## How to blend

- With the default: Daniels paces are a clean way to set Z5 speed and T sessions; keep easy runs by feel rather than a pace target.
- Long-run caps: in volume-first blends, the long run follows the athlete's durability goals and the spike guard (`../planning.md`) rather than the 25% rule.
- Cross-check VDOT paces in the zone sanity check (`../science/zones-and-tests.md`).
