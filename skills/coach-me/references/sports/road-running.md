# Road running (5k to marathon)

Read when: the road-running module is on and you are prescribing a road session, building a 5k/10k/half/marathon block, setting a race target, planning a taper or a race plan, or answering shoes and gear questions (rotation, replacement, race shoes).

All paces here are zone- or race-pace-relative. Convert to the athlete's current numbers from the store (`../storage/index.md`) and the zone table (`../science/zones-and-tests.md`) at prescription time. Fallback tiers for every hard session live in `../planning.md`.

## Session library

Every session: warm-up (easy running + 4-6 x 100 m strides before fast work), main set, cool-down, RPE, what success means today, fallback tiers.

| Type | Example structure | Zone / pace | When | Builds |
|---|---|---|---|---|
| VO2 intervals | 5 x 1000 m, ~1:1 jog; progress to 4 x 1200 m | Z5, I-pace (Daniels) | Base/build for 5k-10k, 6-12 weeks out | VO2max |
| 5k race-pace sharpening | 6 x 800 m, 200 m jog | 5k goal pace | Last 3-4 weeks before a 5k | Race-pace patterning |
| R-pace 400s | 12-16 x 400 m, 400 m jog (or 200 m jog for 20 x 400) | R-pace, fast but controlled | Any phase; speed is cheap to keep | Economy, turnover |
| Cruise intervals | 4 x 2 km, 90 s jog; then 3 x 3 km | Z4a-Z4b, T-pace | Base and build, year-round threshold | Lactate threshold |
| Continuous tempo | 20-40 min steady | Z4a | Build/peak, once reps are comfortable | Sustained threshold |
| Cutdown tempo | 8 km: MP+10 s → MP → HMP → T, 2 km each | Z3 → Z4b | Mid-build | Pace awareness |
| 10k race-pace reps | 5 x 1 km, 2 min jog; 2 x 5 km at 10k effort | Z4b-Z5 | 3-6 weeks before a 10k | Race specificity |
| Sub-threshold reps (Norwegian-style) | 8-12 x 3-4 min or 1 km; 4-6 x 6-8 min or 2 km; 3 x 10-12 min or 3 km; 60 s rest | Z4a, keyed to 15k / HM / 30k pace respectively | Base and build; a staple when fatigue must stay low | Threshold without deep fatigue |
| Mona fartlek | 20 min: 2 x 90/90 s, 4 x 60/60, 4 x 30/30, 4 x 15/15 | ON at 5k-3k pace; OFF easy, or MP for the marathon version | Any phase; pre-race sharpener | Pace changes, lactate shuttling |
| MP surge fartlek | 8 x (3 min just faster than MP / 2 min just slower) | Z3 throughout | Marathon build, 6-12 weeks out | MP efficiency under surges |
| Descending ladder | 5-4-3-2-1 min ON at MP → HMP → T → 10k → 5k, equal easy OFF | Z3 → Z5 | Variety, opener | Multi-system |
| Long fartlek | 45-60 min alternating 5 min MP / 3 min easy | Z2-Z3 | Marathon build, 8-16 weeks out | Time near MP |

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

**MP formats** (total time at MP matters most; vary them):
1. **Alternating:** 5-7 x 2 km at MP with 1 km floats. Most MP long runs.
2. **Continuous block:** last 12-16 km of the long run at MP. Once per build, ~5-6 weeks out, as the race simulation.
3. **Progressive negative split:** MP+10 s → MP → MP-10 s → MP-20 s in 4/4/2/2 km. Peak long run, 3-4 weeks out.
4. **Hotspots:** 1 km at MP every 4-5 km of an easy long run. Early build or tired weeks.
5. **Marathon fartlek:** 8-12 x (1 km MP / 1 km easy).
6. **Midweek MP touch:** last 2-5 km of an easy run at MP. 2-3 km is a reminder; 4-5 km is a stimulus, so not the day before quality.

Example MP progression across a build (adapt to the athlete; record as a lineage in the block):

| Weeks out | Format | MP volume |
|---|---|---|
| 9-8 | First touch, any format | 4-8 km |
| 7 | Alternating | 12-14 km |
| 6 | Continuous | 14-16 km |
| 5 | Alternating + fast finish | ~12 km |
| 4 | Progressive negative split | ~12 km |
| 3 | Alternating, step-down | ~8 km |

**Pfitzinger lactate-threshold work**: prescribed by time at roughly 15K-to-half-marathon pace, building toward a 35-45 min continuous tempo; cruise intervals (the same total time split into reps with short jogs) are an accepted bridge when freshness is uncertain or after illness. See `../methods/pfitzinger.md`.

**Medium-long run** (Pfitzinger): 18-24 km midweek at easy/long-run effort; the main lever for moving weekly volume up. In the specific phase it can finish with a short MP segment. Coach's rule (not the book's): keep a steady medium-long 48 h clear of quality.

**Long-run pacing:** the main body ~10-20% slower than MP. Hilly routes go by effort and HR; put MP segments on flat ground.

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
