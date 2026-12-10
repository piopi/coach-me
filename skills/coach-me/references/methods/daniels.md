# Daniels (Daniels' Running Formula, VDOT)

Read when: this is the athlete's method (the store names it), or they name Daniels or VDOT, the athlete wants precise paces per session type, or a recent race needs converting into training paces.

## Core idea

One number, VDOT, computed from a recent race, sets every training pace. Each session has a purpose (easy, marathon, threshold, interval, repetition) and the pace that serves that purpose; running faster than the purpose needs adds stress without adding the intended adaptation. A season moves through four phases, ideally six weeks each: foundation and injury prevention, early quality, transition quality, final quality.

## Intensity distribution

Pyramidal in practice: mostly E, with limited T, I and R volume. Daniels caps each single quality session as a share of weekly mileage: T up to 10%, I the lesser of 8% or 10 km, R the lesser of 5% or 5 miles (8 km; 3rd edition, earlier editions 5 km); a single M run stays under about 110 min or 29 km. Rep rules: cruise-interval reps of about 5-15 min at T (e.g. 1 mile with 1 min rest, 2 miles with 2 min) with about 1 min rest per 5 min of running; I reps of 3-5 min with recovery equal to or a little less than the rep; R reps of 2 min or less with recovery 2-3 times the rep (or a jog of the same distance).

| Daniels pace | Purpose | Canonical zone |
|---|---|---|
| E (easy) | Aerobic base, recovery, long run | Z1-Z2 |
| M (marathon) | Race-specific endurance | Z3 |
| T (threshold) | Comfortably hard, about one hour race effort | Z4b (cruise intervals at T sit Z4a-Z4b) |
| I (interval) | VO2max, reps of about 3-5 min | Z5 |
| R (repetition) | Speed and economy, short fast reps with full recovery | Z5 (pace-led, HR lags) |

## Weekly structure

- Two quality days a week (Q1, Q2), with 2-3 easy days between them. In the marathon "2Q" programme Q1 is usually the long run with M (or T) work inside it and Q2 is a threshold or interval session, so the long run is not a third hard day.
- Long run capped at the lesser of 25-30% of weekly mileage (30% only for runners at about 40 miles/week or less) or 150 min.
- E runs fill the rest.

## Signature sessions

From the workout library (`../workouts/run.md`), at the athlete's VDOT paces:
- Cruise intervals at T: `run-cruise-intervals`.
- Continuous T tempo, about 20 min steady (longer T volume goes in as cruise intervals; a longer continuous tempo is run a little slower than T): `run-tempo-continuous`.
- I session: `run-vo2-intervals`.
- R session, full recovery so every rep is fast and relaxed: `run-r-reps`.
- M run in the marathon phase, within the single-session M cap above: `run-long-mp-continuous` or `run-mp-tempo`.
- Strides after E runs: `run-strides`.

## Progression

- Raise VDOT (and every pace) only after a race or time trial shows it, never by guessing. Compute VDOT with the Daniels formula, never from memory (`../science/zones-and-tests.md`).
- Within a phase, progress volume of quality before pace.
- Phase order: foundation (E + strides) → early quality (R, mechanics and economy) → transition quality (I and T, the hardest phase) → final quality (race-specific T and M, sharpening). Daniels' ideal season is 24 weeks, four phases of 6; with fewer weeks his priority order gives foundation its weeks first, then final quality, and the two middle phases shrink (6 weeks: 3 foundation + 3 final quality).

## Who it suits / who it doesn't

- Suits: athletes with a recent, honest race result; those who like exact paces; track, 5K-HM goals; any hours band.
- Doesn't suit as the marathon target-setter for many recreational runners: race-equivalent conversions often predict faster marathons than they run (Vickers & Vertosick 2016). Use VDOT for training paces, and set marathon targets from durability and fueling data too.
- Treadmill races overstate outdoor fitness; anchor on outdoor results.

## How to blend

- With the default: Daniels paces are a clean way to set Z5 speed and T sessions; keep easy runs by feel rather than a pace target.
- Long-run caps: in volume-first blends, the long run follows the athlete's durability goals and the spike guard (`../planning.md`) rather than the 25% rule.
- Cross-check VDOT paces in the zone sanity check (`../science/zones-and-tests.md`).
