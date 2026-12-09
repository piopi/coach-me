# Road running (5k to marathon)

Read when: the road-running module is on and you are prescribing a road session, building a 5k/10k/half/marathon block, setting a race target, planning a taper or a race plan, or answering shoes and gear questions (rotation, replacement, race shoes).

All paces here are zone- or race-pace-relative. Convert to the athlete's current numbers from the store (`../storage/index.md`) and the zone table (`../science/zones-and-tests.md`) at prescription time. Fallback tiers for every hard session live in `../planning.md`.

## Sessions

Road sessions come from the workout library, `../workouts/run.md`; each entry holds its structure, zone targets, ladder, fallback tiers and steps. By job:

| Job | Library ids |
|---|---|
| VO2 and speed | `run-vo2-intervals`, `run-short-short`, `run-r-reps`, `run-hills-long` |
| Threshold | `run-cruise-intervals`, `run-tempo-continuous`, `run-subthreshold`, `run-cutdown-tempo` |
| Race-specific (5k, 10k, half) | `run-race-pace` |
| Fartlek and variety | `run-mona-fartlek`, `run-fartlek-mp-surge`, `run-ladder-fartlek` |
| Marathon pace | `run-long-mp-alternating`, `run-long-mp-continuous`, `run-long-progressive`, `run-long-mp-hotspots`, `run-mp-tempo`, `run-hansons-strength`, `run-progression` (MP finish) |
| Endurance | `run-long-easy`, `run-long-fast-finish`, `run-medium-long`, `run-easy`, `run-recovery`, `run-strides`, `run-hill-sprints` |
| Tests | `run-time-trial`, `run-submax-test` |

Design rules:
- **One stimulus per session.** A VO2 day is not also a speed day; keep 400s standalone or as strides.
- **Threshold progresses by format, not by repeating one session.** Check the last 2-3 threshold sessions and step up (3 x 10 → 3 x 12 → 3 x 14 → 2 x 20) or change packaging (cruise intervals, ladders, continuous). If continuous tempo is daunting for the athlete, get the stimulus from reps and extend them gradually.
- Rep counts, new formats and 400s progression: `../planning.md` sections 4-5. Sub-threshold and short-rep HR rules: `../science/zones-and-tests.md`, Rules for using HR.

## Marathon specifics

**Canova language: percentages of goal marathon pace (MP), as speed.**
- General: below ~90% of MP speed (easy and long aerobic running).
- Special: ~90% and ~110% (steady running just under MP; threshold and 10k-ish work just over).
- Specific: 95-105% (the race-pace band).
- The progression variable is how long the athlete can hold the specific band. MP recoveries are floats at ~90% of MP, not jogs.
- Compute the map from the athlete's Target MP and recompute it whenever the Target moves. Track km at 95-105% as a progress marker.

**MP formats** (total time at MP matters most; vary them): alternating, continuous block, progressive negative split, hotspots (library entries above), the marathon fartlek (a step of `run-fartlek-mp-surge`) and the midweek MP touch (a step of `run-progression`).

Example MP progression across a build (adapt to the athlete; record as a lineage in the block):

| Weeks out | Format | MP volume |
|---|---|---|
| 9-8 | First touch, any format | 4-8 km |
| 7 | Alternating | 12-14 km |
| 6 | Continuous | 14-16 km |
| 5 | Alternating + fast finish | ~12 km |
| 4 | Progressive negative split | ~12 km |
| 3 | Alternating, step-down | ~8 km |

Lactate-threshold work for marathoners (Pfitzinger): `run-tempo-continuous` and `run-cruise-intervals`. The medium-long run, the main lever for moving weekly volume up: `run-medium-long`. Long-run pacing: `run-long-easy`; on hilly routes go by effort and HR and put MP segments on flat ground.

## Durability

Durability (holding pace and economy late) often limits the marathon more than the engine does.
- **Train it:** fueled long runs with race-pace work placed late, heavy strength and plyometrics (`strength.md`), years of consistent volume.
- **Measure it:** HR:pace decoupling on the steady part of each long run (bands and caveat: `../science/zones-and-tests.md`, Rules for using HR), and the late-MP segment against the previous instance at the same fuel rate.
- **Every long run is a fueling rehearsal** (`../science/fueling-gi-heat.md`).

## Shoes and gear

- **Track distance per shoe.** Many platforms log it per activity; otherwise note the shoe in the activity's log. Keep the list (shoe, role, start date, km) with the athlete's gear notes in the store.
- **Rotate two or more pairs.** In a 22-week cohort of 264 recreational runners, those who used more than one pair in parallel had a lower injury hazard (HR 0.61; Malisoux et al. 2015, https://doi.org/10.1111/sms.12154). Observational, so it is a sensible habit rather than proven protection; rotation also spreads wear and lets foam recover between runs (practitioner reasoning).
- **Roles, not brands:** a daily trainer for easy volume, optionally a lighter shoe for quality, and the race shoe. Trail shoes for trail (`trail-ultra.md`).
- **Replace by feel and wear, not a fixed number.** There is no good evidence for a universal replacement distance; retire a pair when the midsole feels flat, the outsole is through, or the same niggle keeps showing up in that shoe. A new niggle after a shoe change is a confounder worth naming (`../science/injury-and-illness.md`).
- **Change shoe type gradually.** A big change in drop, stack or a first carbon-plated shoe goes into a few easy runs and strides before long runs (practitioner convention); calves and Achilles feel it first.
- **Rehearse race shoes.** Wear the exact race pair (broken in, not new) in at least two MP sessions or MP long runs and in a tune-up race, with race socks and kit; same rule as fuel: nothing new on race day (Taper, below).
- **Gear checks before the long-run block:** anti-chafe, a fuel carrier that holds the planned g/h, and kit for the forecast race-day weather.

## Race equivalents and targets

- Compute VDOT from the Daniels formula with a recent outdoor race; never from memory (`../science/zones-and-tests.md`).
- Treadmill results overstate outdoor fitness; plan from outdoor races.
- Marathons convert poorly from shorter races: Riegel-type predictions underestimate marathon time by 10+ min for half of recreational runners (Vickers & Vertosick 2016). Durability and fueling decide marathon targets as much as VDOT.
- **Tanda check** for marathon targets: time (min) ≈ 17.1 + 140·e^(−0.0053·K) + 0.55·P, with K = mean weekly km and P = mean training pace (s/km) over the 8 weeks before the race (Tanda 2011). Use it as a sanity check, not a target-setter.
- Volume and long-run length predict marathon time (Fokkema 2020; Doherty 2020).

## Taper

- Meta-analysis (Bosquet 2007): ~2 weeks, volume cut 41-60%, intensity kept.
- Marathon pattern, 3 weeks including race week:
  - Week 3 out: ~65-70% of peak volume; short quality kept; last hard session ~14 days out.
  - Week 2 out: ~50-55%; one short VO2 touch, a short threshold set, a moderate long run.
  - Race week: ~30-35%; easy running with strides, a short MP rehearsal, a rest day before the race.
- 5k-10k tapers are shorter (about 7-10 days); half marathon about 10-14 days.
- **All training drops, not only running.** An athlete who cut running but kept long rides in the taper arrived with elevated HR from the first km. Keep bike sessions short and easy in the final weeks; no heavy legs in the last 7-10 days.
- Rehearse carb-load, breakfast, fuel plan and shoes before at least two long runs.

## Race execution

- Pace from current fitness, not from the goal. Overpacing relative to preparation predicts cramping (`../science/fueling-gi-heat.md`).
- Marathon: run the first half under an HR ceiling set from current zones and the race-specific test; earn the pace later.
- Fuel from the start at the rate rehearsed in training. No new products on race day.
- Rehearse the course's hard section (hills, exposure) in training.
- Race week picks which goal tier (Dream / Target / Floor) the plan executes (`../character.md`).
