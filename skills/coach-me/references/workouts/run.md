# Run sessions

Read when: prescribing a road or track run, choosing a run anchor lineage, or a method or sport file points here by id. How to pick and convert an entry: [index.md](index.md).

Targets are zones (`../science/zones-and-tests.md`) or % of goal race pace (`python3 -I <skill>/scripts/paces.py goal --time TIME --dist DIST`); the athlete's numbers come from their zone table at prescription time. Every quality session opens with 10-20 min easy plus 4-6 strides and closes with 10 min easy unless the structure says otherwise. RPE in the examples follows the skill's usage: easy 3-4, sub-threshold 6-7, threshold 7-8; VO2 and speed 8-9 (practitioner convention).

Sections: Easy and aerobic · Long runs · Marathon pace · Hills · Threshold · VO2 and speed · Fartlek · Race-specific · Tests.

## Easy and aerobic

### `run-recovery` Recovery run
- **Purpose:** blood flow and easy volume the day after a hard session, without adding fatigue.
- **For:** beginner up; every phase; Pfitzinger's recovery run (4-7 miles in his schedules, HR under 76% HRmax / 70% HRR; `../methods/pfitzinger.md`), regeneration in `../methods/canova.md`.
- **Structure:** 20-45 min continuous at Z1, RPE 2-3, flat route; HR read afterwards, not chased. 20-45 min.
- **Progression:** 20 → 30 → 40 → 45 min; it grows only as the week's easy volume grows.
- **Fallbacks:** A as prescribed · B shorter by a third · C 20 min · D walk-run 20 min · E 30 min walk or easy spin · F skip.
- **Source:** Pfitzinger & Douglas, *Advanced Marathoning* (recovery runs: relatively short, relaxed, below 76% HRmax / 70% HRR); durations practitioner convention.

```json
[{"type": "active", "label": "Recovery Z1", "intensity": "recovery", "duration": {"type": "time", "value": 1800}, "target": {"type": "rpe", "low": 2, "high": 3, "unit": "rpe"}}]
```

### `run-easy` Easy run
- **Purpose:** the bulk of aerobic volume; capillaries, mitochondria, tendons, habit.
- **For:** beginner up; every phase; every method (Daniels E, `../methods/daniels.md`; MAF easy run, `../methods/maffetone.md`).
- **Structure:** 30-75 min continuous at Z2 by feel, RPE 3-4, talk test; HR is analysis afterwards (MAF athletes: under their ceiling). 30-75 min.
- **Progression:** 30 → 40 → 50 → 60 → 75 min, under the spike guard (`../planning.md` section 6).
- **Fallbacks:** A as prescribed · B 15 min shorter · C 30 min · D 20 min easy plus mobility · E cross-train easy 30 min · F skip.
- **Source:** Daniels, *Daniels' Running Formula* (E running); practitioner convention.

```json
[{"type": "active", "label": "Easy Z2, chatty", "intensity": "easy", "duration": {"type": "time", "value": 2700}, "target": {"type": "rpe", "low": 3, "high": 4, "unit": "rpe"}}]
```

### `run-strides` Easy run with strides
- **Purpose:** keep speed and running form year-round at almost no fatigue cost.
- **For:** beginner up once they run 20 min continuously; every phase incl. taper; every method (Pfitzinger's general aerobic + speed day, about 10 x 100 m strides, `../methods/pfitzinger.md`).
- **Structure:** easy run at Z2, then 6-8 strides of about 20 s, smooth and fast but relaxed (not a sprint), about 1 min walk or jog between. 35-60 min.
- **Progression:** 4 x 15 s → 6 x 20 s → 8 x 20 s → 6 x 20 s on a gentle uphill (hill strides).
- **Fallbacks:** A as prescribed · B 4 strides · C strides on flat only · D 2 strides · E easy run without strides · F skip.
- **Source:** Daniels, *Daniels' Running Formula* (strides of about 20 s with about 1 min rest, 6-8 after E runs); Pfitzinger & Douglas, *Advanced Marathoning* (speed: 50-150 m strides, e.g. 10 x 100 m).

```json
[{"type": "active", "label": "Easy Z2", "intensity": "easy", "duration": {"type": "time", "value": 2400}, "target": {"type": "rpe", "low": 3, "high": 4, "unit": "rpe"}}, {"type": "repeat", "count": 6, "steps": [{"type": "interval", "label": "Stride, relaxed fast", "intensity": "vo2", "duration": {"type": "time", "value": 20}}, {"type": "recovery", "label": "Walk or jog", "duration": {"type": "time", "value": 60}}]}]
```

### `run-walk-beginner` Run-walk
- **Purpose:** build to 30 min of continuous running without injury.
- **For:** first-timers only, Stage 1 of `../methods/default-pyramidal.md` (First-timers), which holds the week-by-week pattern.
- **Structure:** 5 min brisk walk; run and walk segments repeated for about 20 min at talk-test effort; 5 min walk. Targets in time and feel only. About 30 min.
- **Progression:** run 60 s / walk 90 s → run 3 min / walk 90 s → run 5-10 min / walk 3 min → 20 → 25 → 30 min continuous (the NHS sequence).
- **Fallbacks:** A as prescribed · B repeat last week's pattern · C longer walks, same total time · D 20 min run-walk · E 30 min brisk walk · F skip.
- **Source:** NHS *Couch to 5K* plan (link in `../methods/default-pyramidal.md`).

```json
[{"type": "warmup", "label": "Brisk walk", "duration": {"type": "time", "value": 300}}, {"type": "repeat", "count": 8, "steps": [{"type": "interval", "label": "Run, easy", "intensity": "easy", "duration": {"type": "time", "value": 60}, "target": {"type": "rpe", "low": 3, "high": 4, "unit": "rpe"}}, {"type": "recovery", "label": "Walk", "duration": {"type": "time", "value": 90}}]}, {"type": "cooldown", "label": "Walk", "duration": {"type": "time", "value": 300}}]
```

### `run-progression` Progression run
- **Purpose:** practise finishing strong on tired legs; a moderate dose that does not take a quality slot.
- **For:** intermediate up; base and build; the default method's steady share (`../methods/default-pyramidal.md`).
- **Structure:** easy run at Z2 with the last 10-20 min stepping up to Z3 (marathon effort); in a marathon block the last 2-5 km at goal MP (a "midweek MP touch"). Counts as moderate time, not a quality session, while the steady part is short (`../planning.md` section 3). 45-70 min.
- **Progression:** last 10 min Z3 → last 15 min → last 20 min → last 4-5 km at goal MP (now a stimulus: not the day before quality).
- **Fallbacks:** A as prescribed · B last 10 min only · C last 5 min · D finish with 4 strides instead · E easy run · F skip.
- **Source:** practitioner convention.

```json
[{"type": "active", "label": "Easy Z2", "intensity": "easy", "duration": {"type": "time", "value": 2400}, "target": {"type": "rpe", "low": 3, "high": 4, "unit": "rpe"}}, {"type": "active", "label": "Steady Z3 finish", "intensity": "steady", "duration": {"type": "time", "value": 900}, "target": {"type": "rpe", "low": 5, "high": 6, "unit": "rpe"}}]
```

## Long runs

### `run-long-easy` Long run
- **Purpose:** aerobic endurance, durability and a fuelling rehearsal; the week's first-placed anchor.
- **For:** beginner up (from Stage 2 of the first-timer path); every phase except taper week; every method (MAF long run, `../methods/maffetone.md`; Lydiard long aerobic run, `../methods/lydiard.md`; Pfitzinger endurance run, `../methods/pfitzinger.md`).
- **Structure:** continuous at Z2, the main body about 10-20% slower than goal MP for marathoners; fuel on runs over about 75 min at the athlete's practice rate (`../science/fueling-gi-heat.md`); judge by decoupling (`../science/zones-and-tests.md`, Rules for using HR). 60-180 min.
- **Progression:** add 10-15 min a step, never past 110% of the longest run in the last 30 days (`../planning.md` section 6) → hold at the target length → raise the fuel rate.
- **Fallbacks:** A as prescribed · B same time, slower, walk the hills · C cut by a quarter · D cut by half · E easy run of normal length · F skip; the next long run does not make it up.
- **Source:** Pfitzinger & Douglas, *Advanced Marathoning* (long run 10-20% slower than MP); spike guard Frandsen 2025 (`../planning.md`).

```json
[{"type": "active", "label": "Long run Z2, fuel every 30 min", "intensity": "easy", "duration": {"type": "time", "value": 6000}, "target": {"type": "rpe", "low": 3, "high": 4, "unit": "rpe"}}]
```

### `run-medium-long` Medium-long run
- **Purpose:** a second endurance stimulus midweek; the main lever for moving from mid to high volume.
- **For:** intermediate up with 5+ runs a week; base through peak; Pfitzinger (`../methods/pfitzinger.md`), the default at high hours.
- **Structure:** about 18-24 km at long-run effort (Z2, 10-20% slower than MP); in the specific phase it may finish with 3-5 km at goal MP. Keep it 48 h clear of quality when it carries MP. 90-130 min.
- **Progression:** 15 km → 18 km → 21 km → 24 km → 21 km with the last 5 km at MP.
- **Fallbacks:** A as prescribed · B drop the MP finish · C cut to 15 km · D easy run of normal length · E 40 min easy · F skip.
- **Source:** Pfitzinger & Douglas, *Advanced Marathoning* (medium-long runs of 11-15 miles at 10-20% slower than MP).

```json
[{"type": "active", "label": "Medium-long Z2", "intensity": "easy", "duration": {"type": "distance", "value": 18000}, "target": {"type": "rpe", "low": 3, "high": 4, "unit": "rpe"}}, {"type": "active", "label": "Goal MP finish", "intensity": "steady", "duration": {"type": "distance", "value": 3000}, "target": {"type": "rpe", "low": 5, "high": 6, "unit": "rpe"}}]
```

### `run-long-fast-finish` Fast-finish long run
- **Purpose:** durability: hold a stronger effort late, on fatigued and fuelled legs.
- **For:** intermediate up; late base and build; the default method's long run with late work (`../methods/default-pyramidal.md`).
- **Structure:** long run at Z2, the last 15-30 min at Z3 (steady, short sentences), fuelled throughout. Counts as a quality session once the fast part is 20 min or more. 75-150 min.
- **Progression:** last 10 min Z3 → 15 → 20 → 30 min → last 30 min stepping Z3 to goal MP.
- **Fallbacks:** A as prescribed · B finish at the bottom of Z3 · C last 10 min only · D 4 x 1 min pickups in the last 20 min · E easy long run · F skip.
- **Source:** practitioner convention.

```json
[{"type": "active", "label": "Long run Z2, fuelled", "intensity": "easy", "duration": {"type": "time", "value": 5400}, "target": {"type": "rpe", "low": 3, "high": 4, "unit": "rpe"}}, {"type": "active", "label": "Fast finish Z3", "intensity": "steady", "duration": {"type": "time", "value": 1200}, "target": {"type": "rpe", "low": 5, "high": 6, "unit": "rpe"}}]
```

## Marathon pace

Total time at MP matters most across a build; the MP progression across a build is in `../sports/road-running.md` (Marathon specifics). Recoveries in MP sessions are floats at about 90% of MP, not jogs (`../methods/canova.md`).

### `run-long-mp-alternating` Alternating MP long run
- **Purpose:** accumulate race-pace volume inside a long run with floats so the body never fully stops, as in the race.
- **For:** intermediate up with a realistic goal MP; build and specific phase, the most common MP long run; Canova (`../methods/canova.md`). Pfitzinger's MP runs are continuous: `run-long-mp-continuous`.
- **Structure:** 3-5 km easy; 5-7 x 2 km at goal MP (95-105% band) with 1 km floats at about 90% of MP; 2-3 km easy. Fuel at race rate. 100-150 min.
- **Progression:** 4 x 2 km → 6 x 2 km → 7 x 2 km → 4 x 3 km / 1 km float → 5 x (4 km at 100%, 1 km at 90%).
- **Fallbacks:** the Long run with race-pace table in `../planning.md` section 8.
- **Source:** Canova alternating long run via Running Writings' summary (`../methods/canova.md`); 2 km reps with 1 km floats practitioner convention.

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "distance", "value": 4000}, "target": {"type": "rpe", "low": 3, "high": 4, "unit": "rpe"}}, {"type": "repeat", "count": 6, "steps": [{"type": "interval", "label": "Goal MP", "intensity": "steady", "duration": {"type": "distance", "value": 2000}, "target": {"type": "rpe", "low": 5, "high": 6, "unit": "rpe"}}, {"type": "recovery", "label": "Float ~90% MP", "intensity": "easy", "duration": {"type": "distance", "value": 1000}, "target": {"type": "rpe", "low": 4, "high": 5, "unit": "rpe"}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "distance", "value": 2000}}]
```

### `run-long-mp-continuous` Continuous MP long run
- **Purpose:** the race simulation: a long unbroken block at goal MP with race fuel, shoes and breakfast.
- **For:** intermediate up, after the alternating format is solid; once per build about 5-6 weeks out as the race simulation, or as Pfitzinger's MP run about four times per 18-week build (`../methods/pfitzinger.md`); Canova continuous block.
- **Structure:** 3-5 km easy; 12-16 km continuous at goal MP; 1-2 km easy. Race-day routine rehearsed. 120-160 min.
- **Progression:** 8 km → 10 km → 12 km → 14-16 km (one step per instance, never two weeks running). Pfitzinger's 18/55 runs 8 → 10 → 12 → 14 miles at MP (about 13-22 km) for athletes with that volume.
- **Fallbacks:** the Long run with race-pace table in `../planning.md` section 8.
- **Source:** Pfitzinger & Douglas, *Advanced Marathoning* (marathon-pace runs: medium-long or long runs with an MP block, e.g. 15 miles with 12 at MP and 17 with 14 at MP in the 18-week up-to-55-mile plan); Canova continuous block (`../methods/canova.md`).

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "distance", "value": 4000}, "target": {"type": "rpe", "low": 3, "high": 4, "unit": "rpe"}}, {"type": "interval", "label": "Goal MP, race fuel", "intensity": "steady", "duration": {"type": "distance", "value": 14000}, "target": {"type": "rpe", "low": 5, "high": 7, "unit": "rpe"}}, {"type": "cooldown", "label": "Easy", "duration": {"type": "distance", "value": 2000}}]
```

### `run-long-progressive` Progressive MP long run
- **Purpose:** negative-split rehearsal: start just slower than MP, finish just faster, on long-run legs.
- **For:** advanced (intermediate with a solid MP history); peak long run about 3-4 weeks out; Canova progressive long run.
- **Structure:** easy start, then segments at MP+10 s/km → MP → MP-10 s → MP-20 s in 4/4/2/2 km; easy to finish. 110-150 min.
- **Progression:** 3/3/2/0 km → 4/4/2/0 → 4/4/2/2 → 5/5/2/2.
- **Fallbacks:** the Long run with race-pace table in `../planning.md` section 8.
- **Source:** Canova progressive long run via Running Writings (`../methods/canova.md`); segment lengths practitioner convention.

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "distance", "value": 6000}, "target": {"type": "rpe", "low": 3, "high": 4, "unit": "rpe"}}, {"type": "active", "label": "MP + 10 s/km", "intensity": "steady", "duration": {"type": "distance", "value": 4000}}, {"type": "active", "label": "Goal MP", "intensity": "steady", "duration": {"type": "distance", "value": 4000}}, {"type": "active", "label": "MP - 10 s/km", "intensity": "tempo", "duration": {"type": "distance", "value": 2000}}, {"type": "active", "label": "MP - 20 s/km", "intensity": "tempo", "duration": {"type": "distance", "value": 2000}}, {"type": "cooldown", "label": "Easy", "duration": {"type": "distance", "value": 2000}}]
```

### `run-long-mp-hotspots` MP hotspots long run
- **Purpose:** first contact with MP, or MP reminders in a tired week, inside aerobic volume.
- **For:** intermediate up; early build or a busy week; also tier E of an MP long run; 80/20 long run with speed play (bursts at Zone 3, `../methods/80-20.md`).
- **Structure:** easy long run at Z2 with 1 km at goal MP every 4-5 km. 90-140 min.
- **Progression:** 3 hotspots → 4 → 5 → switch to `run-long-mp-alternating`.
- **Fallbacks:** A as prescribed · B 2 hotspots · C hotspots of 500 m · D 4 strides at the end instead · E easy long run · F skip.
- **Source:** practitioner convention.

```json
[{"type": "repeat", "count": 4, "steps": [{"type": "active", "label": "Easy Z2", "intensity": "easy", "duration": {"type": "distance", "value": 4000}, "target": {"type": "rpe", "low": 3, "high": 4, "unit": "rpe"}}, {"type": "interval", "label": "Goal MP", "intensity": "steady", "duration": {"type": "distance", "value": 1000}, "target": {"type": "rpe", "low": 5, "high": 6, "unit": "rpe"}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "distance", "value": 3000}}]
```

### `run-mp-tempo` Goal-MP tempo
- **Purpose:** make goal MP automatic and economical in a midweek continuous run.
- **For:** intermediate up with a firm goal MP; marathon build; Hansons tempo (`../methods/hansons.md`).
- **Structure:** 2-3 km easy; 8-16 km continuous at goal MP (Z3); 2 km easy. 60-100 min.
- **Progression:** 8 km → 10 km → 12 km → 14 km → 16 km at the same pace (Hansons lengthens it from 5-6 to 10 miles).
- **Fallbacks:** A as prescribed · B same distance, pace by HR at the top of Z3 · C split into 2 halves with 3 min float · D 3 x 3 km at MP, 1 km float · E easy run with the last 3 km at MP · F skip.
- **Source:** Humphrey, Hanson & Hanson, *Hansons Marathon Method* (tempo at goal MP).

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "distance", "value": 2000}}, {"type": "interval", "label": "Goal MP, continuous", "intensity": "steady", "duration": {"type": "distance", "value": 10000}, "target": {"type": "rpe", "low": 5, "high": 6, "unit": "rpe"}}, {"type": "cooldown", "label": "Easy", "duration": {"type": "distance", "value": 2000}}]
```

## Hills

### `run-hill-sprints` Hill sprints
- **Purpose:** maximal muscle recruitment, leg power and stiffness with little injury risk; prepares the body for faster work.
- **For:** beginner up after Stage 1 of the first-timer path; base phase into build, year-round as a touch; default and Lydiard blends.
- **Structure:** after an easy run: 8-12 s all-out up a hill of 6-8% grade or steeper, walk back down, at least 90 s between. Not a standalone session; it does not use a quality slot. Adds 10-15 min.
- **Progression:** 1-2 sprints → 4 → 6 → 8-10, twice a week at most.
- **Fallbacks:** A as prescribed · B half the reps · C 8 s only · D flat strides instead · E easy run · F skip.
- **Source:** Hudson & Fitzgerald, *Run Faster from the 5K to the Marathon* (8-12 s at max on 6-8%+ grade, 90 s+ recovery, start with 1 and build to 8-10).

```json
[{"type": "active", "label": "Easy Z2", "intensity": "easy", "duration": {"type": "time", "value": 2400}, "target": {"type": "rpe", "low": 3, "high": 4, "unit": "rpe"}}, {"type": "repeat", "count": 6, "steps": [{"type": "interval", "label": "Hill sprint, all-out", "intensity": "vo2", "duration": {"type": "time", "value": 10}, "target": {"type": "rpe", "low": 9, "high": 10, "unit": "rpe"}}, {"type": "recovery", "label": "Walk down", "duration": {"type": "time", "value": 120}}]}]
```

### `run-hills-long` Long hill repeats
- **Purpose:** strength-endurance and VO2 stimulus with less impact than flat speed; the hill phase of a base-to-build block.
- **For:** intermediate up; late base and early build; 80/20 hill repetitions (`../methods/80-20.md`), the Norwegian elite weekly hard session (200 m variant, `../methods/norwegian.md`). Lydiard's hill phase uses the circuit instead: `run-hill-circuit`.
- **Structure:** 6-10 x 60-90 s uphill at hard effort (Z5 by feel, pace-free) on a 4-8% grade, strong arms and tall posture, jog back down as recovery. Norwegian variant: 20 x 200 m uphill (about 35-50 s) at Z4b-Z5, jog back down. 50-65 min.
- **Progression:** 6 x 60 s → 8 x 60 s → 6 x 90 s → 8 x 90 s → 10 x 90 s.
- **Fallbacks:** the VO2max / speed table in `../planning.md` section 8.
- **Source:** Fitzgerald, *80/20 Running* (hill repetitions, parts in Zone 5); Casado, Foster, Bakken & Tjelta 2023, *IJERPH* 20:3782 (20 x 200 m uphill, jog back); rep lengths and grade practitioner convention.

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "time", "value": 900}}, {"type": "repeat", "count": 8, "steps": [{"type": "interval", "label": "Uphill hard", "intensity": "vo2", "duration": {"type": "time", "value": 75}, "target": {"type": "rpe", "low": 8, "high": 9, "unit": "rpe"}}, {"type": "recovery", "label": "Jog down", "duration": {"type": "open"}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

### `run-hill-circuit` Lydiard hill circuit
- **Purpose:** leg power, ankle strength and flexibility, knee lift and a first, controlled dose of anaerobic running; the core of Lydiard's hill-resistance phase.
- **For:** intermediate up with a solid aerobic base; the hill phase after base, 4-6 weeks, three days a week alternating with leg-speed days; Lydiard (`../methods/lydiard.md`), trail strength-endurance blocks.
- **Structure:** 15 min warm-up; a circuit: spring up a steep hill (Lydiard used about 1 in 3, 200-300 m) with a bouncing action and slow forward progress, lifting the body, not just the knees; jog about 3 min at the top; stride down fast and relaxed; at the bottom, windsprints of 50-400 m on the flat (on a short circuit, only every 15 min). Repeat for up to about an hour; 15 min cool-down. Pace-free; amateurs start with a shorter, gentler hill. 45-90 min.
- **Progression:** 20 min of circuits → 30 → 45 → 60 min (Lydiard's full session), the hill phase running 4 → 6 weeks.
- **Fallbacks:** VO2max / speed table, `../planning.md` section 8.
- **Source:** Lydiard, *Arthur Lydiard's Athletic Training* (1999 Brooks / American Track & Field lecture-tour guide: hill circuit training and leg-speed); progression steps practitioner convention.

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "time", "value": 900}}, {"type": "repeat", "count": 4, "steps": [{"type": "interval", "label": "Spring uphill, bouncing", "intensity": "threshold", "duration": {"type": "distance", "value": 250}, "target": {"type": "rpe", "low": 7, "high": 8, "unit": "rpe"}}, {"type": "recovery", "label": "Jog at the top", "duration": {"type": "time", "value": 180}}, {"type": "active", "label": "Stride down, fast and relaxed", "intensity": "steady", "duration": {"type": "distance", "value": 250}}, {"type": "interval", "label": "Windsprint on the flat", "intensity": "vo2", "duration": {"type": "distance", "value": 100}, "target": {"type": "rpe", "low": 8, "high": 9, "unit": "rpe"}}, {"type": "recovery", "label": "Jog to the hill", "duration": {"type": "time", "value": 120}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 900}}]
```

## Threshold

Fallbacks for every session in this section: the Threshold / sub-threshold table in `../planning.md` section 8. Threshold progresses by format and length, not by repeating one session (`../sports/road-running.md`).

### `run-tempo-continuous` Continuous tempo
- **Purpose:** hold threshold effort unbroken; mental and physical rehearsal for HM and 10k.
- **For:** intermediate up once cruise intervals are comfortable; build and peak; Daniels T tempo, Pfitzinger LT run (`../methods/daniels.md`, `../methods/pfitzinger.md`).
- **Structure:** warm-up; 20-40 min continuous at Z4a-Z4b (T pace, "comfortably hard"); Daniels' tempo is a steady 20 min at T, and past 20 min he slows it (about 6-12 s/km slower for 40 min); cool-down; single-session T volume cap: `../methods/daniels.md`. 50-75 min.
- **Progression:** 20 min → 25 → 30 → 35 → 40 min at the same pace (Pfitzinger builds toward 35-45 min at LT).
- **Fallbacks:** Threshold table, `../planning.md` section 8.
- **Source:** Daniels, *Daniels' Running Formula* and VDOT O2 ("Get the most out of your threshold training": steady 20 min at T, slower for longer tempos); Pfitzinger & Douglas, *Advanced Marathoning* 4th ed. (LT by time).

```json
[{"type": "warmup", "label": "Easy + strides", "duration": {"type": "time", "value": 900}}, {"type": "interval", "label": "Tempo Z4a-Z4b", "intensity": "threshold", "duration": {"type": "time", "value": 1500}, "target": {"type": "rpe", "low": 7, "high": 8, "unit": "rpe"}}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

### `run-cruise-intervals` Cruise intervals
- **Purpose:** more total time at threshold than a tempo allows, with lactate kept steady by short rests.
- **For:** intermediate up; base and build, the year-round threshold anchor; Daniels, Pfitzinger LT intervals (a few long reps with easy jogs, `../methods/pfitzinger.md`).
- **Structure:** warm-up; reps of about 5-15 min (or 1.6-3.2 km) at T pace, Z4a-Z4b, with about 1 min rest per 5 min of running (1 mile reps: 1 min; 2 mile reps: 2 min); cool-down. 50-75 min.
- **Progression:** 4 x 1.6 km → 5 x 1.6 km → 4 x 2 km → 3 x 3 km → 2 x 20 min bridge to `run-tempo-continuous`.
- **Fallbacks:** Threshold table, `../planning.md` section 8.
- **Source:** Daniels, *Daniels' Running Formula* (cruise intervals: 1 min rest per 5 min at T); Pfitzinger & Douglas, *Advanced Marathoning* (LT intervals at 15K-HM pace with easy jogs; 3rd ed. 2-3 x 8-18 min).

```json
[{"type": "warmup", "label": "Easy + strides", "duration": {"type": "time", "value": 900}}, {"type": "repeat", "count": 4, "steps": [{"type": "interval", "label": "T pace", "intensity": "threshold", "duration": {"type": "distance", "value": 2000}, "target": {"type": "rpe", "low": 7, "high": 8, "unit": "rpe"}}, {"type": "recovery", "label": "Easy jog", "duration": {"type": "time", "value": 90}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

### `run-subthreshold` Sub-threshold reps (Norwegian singles)
- **Purpose:** a lot of controlled work just under threshold at low fatigue cost, so it can repeat 2-3 times a week.
- **For:** intermediate up with enough easy volume underneath; base and build; Norwegian singles (`../methods/norwegian.md`, which holds intensity control), default quality 1 (`../methods/default-pyramidal.md`).
- **Structure:** warm-up; one format at Z4a, RPE 6-7, HR ceiling on each rep's second half, finishing with one or two reps in the tank; cool-down. 55-80 min.

  | Format | Time-based | Distance-based | Anchor pace |
  |---|---|---|---|
  | Short | 8-12 x 3 min, 60 s rest | 8-12 x 1 km, 60 s rest | 15K (10-mile) pace |
  | Medium | 4-6 x 6 min, 60-90 s rest | 4-6 x 2 km, 60-90 s rest | HM pace |
  | Long | 3-4 x 10 min, 60-120 s rest | 3-4 x 3 km, 60-120 s rest | 30K to marathon pace |

  Rest can be standing, walking or jogging; keep it short. sirpoc's own rotation: 10 x 3 min, 5 x 6 min, 3 x 10 min, all with 60 s rest. Marathon block: lengthen the long format (e.g. 3 x 16 min) once the easy long run has grown.
- **Progression:** add reps or lengthen reps at the same anchor pace before changing pace: 8 x 1 km → 10 x 1 km → 5 x 2 km → 6 x 2 km → 3 x 3 km. Rotate formats across weeks.
- **Fallbacks:** Threshold table, `../planning.md` section 8.
- **Source:** Norwegian singles as popularised online by James Copeland (sirpoc, LetsRun thread "Modifying the Norwegian approach to lower mileage"); formats and rests as summarised in Polar's sub-threshold training guide; no amateur RCT, Opinion (`../methods/norwegian.md`).

```json
[{"type": "warmup", "label": "Easy + strides", "duration": {"type": "time", "value": 900}}, {"type": "repeat", "count": 10, "steps": [{"type": "interval", "label": "Z4a, 15K pace", "intensity": "threshold", "duration": {"type": "distance", "value": 1000}, "target": {"type": "rpe", "low": 6, "high": 7, "unit": "rpe"}}, {"type": "rest", "label": "Stand or walk", "duration": {"type": "time", "value": 60}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

### `run-cutdown-tempo` Cutdown tempo
- **Purpose:** pace awareness: feel each gear from MP to threshold in one controlled run.
- **For:** intermediate up; mid-build; default and Canova blends.
- **Structure:** warm-up; 8 km continuous as 2 km each at MP+10 s/km → MP → HM pace → T pace (Z3 to Z4b); cool-down. 60-75 min.
- **Progression:** 4 x 1.5 km → 4 x 2 km → 4 x 2.5 km → 5 x 2 km ending at 10k pace.
- **Fallbacks:** Threshold table, `../planning.md` section 8.
- **Source:** practitioner convention.

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "time", "value": 900}}, {"type": "active", "label": "MP + 10 s/km", "intensity": "steady", "duration": {"type": "distance", "value": 2000}}, {"type": "active", "label": "Goal MP", "intensity": "steady", "duration": {"type": "distance", "value": 2000}}, {"type": "active", "label": "HM pace", "intensity": "tempo", "duration": {"type": "distance", "value": 2000}}, {"type": "active", "label": "T pace", "intensity": "threshold", "duration": {"type": "distance", "value": 2000}, "target": {"type": "rpe", "low": 7, "high": 8, "unit": "rpe"}}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

### `run-hansons-strength` Hansons strength reps
- **Purpose:** long reps just faster than goal MP to make MP feel controlled late in a marathon build.
- **For:** intermediate up; the later half of a marathon build; Hansons strength (`../methods/hansons.md`).
- **Structure:** warm-up; about 10 km of work at goal MP minus 6 s/km (10 s/mile), Z3-Z4a, as 6 x 1.6 km, 4 x 2.4 km, 3 x 3.2 km or 2 x 4.8 km with jog recoveries of 400 m after 1.6 km reps, 800 m after 2.4 and 3.2 km reps, 1.6 km after 4.8 km reps; cool-down. 70-90 min.
- **Progression:** 6 x 1.6 km → 4 x 2.4 km → 3 x 3.2 km → 2 x 4.8 km (same pace, longer reps).
- **Fallbacks:** Threshold table, `../planning.md` section 8.
- **Source:** Humphrey, Hanson & Hanson, *Hansons Marathon Method* (strength workouts: about 6 miles at MP minus 10 s/mile); reps and recovery jogs per Luke Humphrey, "Workout Variables: Strength Recovery Jogs" (lukehumphreyrunning.com).

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "time", "value": 900}}, {"type": "repeat", "count": 6, "steps": [{"type": "interval", "label": "MP - 6 s/km", "intensity": "tempo", "duration": {"type": "distance", "value": 1600}, "target": {"type": "rpe", "low": 6, "high": 7, "unit": "rpe"}}, {"type": "recovery", "label": "Easy jog", "duration": {"type": "distance", "value": 400}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

## VO2 and speed

Fallbacks for every session in this section: the VO2max / speed table in `../planning.md` section 8. Speed reps progress by more reps or shorter recovery, never by running them faster (`../planning.md` section 5).

### `run-vo2-intervals` VO2 intervals
- **Purpose:** raise VO2max: reps long enough to reach it, recoveries short enough to stay near it.
- **For:** intermediate up; build for 5k-10k (about 6-12 weeks out), sparingly in marathon builds; Daniels I, 80/20 long intervals, Pfitzinger VO2max (600-1600 m at 5K pace, jog 50-90% of rep time; `../methods/daniels.md`, `../methods/80-20.md`, `../methods/pfitzinger.md`).
- **Structure:** warm-up with strides; reps of 3-5 min at I pace, Z5, with jog recovery equal to or slightly shorter than the rep; cool-down; single-session I volume cap: `../methods/daniels.md`. 55-70 min.
- **Progression:** 5 x 1000 m → 6 x 1000 m → 4 x 1200 m → 5 x 1200 m → 4-6 x 4-5 min by time.
- **Fallbacks:** VO2max / speed table, `../planning.md` section 8.
- **Source:** Daniels, *Daniels' Running Formula* (I work: 3-5 min reps, recovery up to equal; session caps); Pfitzinger & Douglas, *Advanced Marathoning* and Pfitzinger & Latter, *Faster Road Racing* (VO2max intervals: 600-1600 m at 5K pace, jog 50-90% of rep time).

```json
[{"type": "warmup", "label": "Easy + strides", "duration": {"type": "time", "value": 1200}}, {"type": "repeat", "count": 5, "steps": [{"type": "interval", "label": "I pace, Z5", "intensity": "vo2", "duration": {"type": "distance", "value": 1000}, "target": {"type": "rpe", "low": 8, "high": 9, "unit": "rpe"}}, {"type": "recovery", "label": "Jog", "duration": {"type": "time", "value": 180}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

### `run-short-short` 30/30 short intervals
- **Purpose:** long time near VO2max with less strain per rep; a friendly first VO2 session.
- **For:** intermediate (a gentle VO2 entry for late beginners); base to build; polarized (`../methods/80-20.md`).
- **Structure:** warm-up; sets of 30 s fast (about vVO2max, roughly 3k-5k effort) / 30 s easy float, 8-12 per set, 3 min easy between sets; cool-down. 45-60 min.
- **Progression:** 1 x 10 → 2 x 8 → 2 x 10 → 3 x 10 → 3 x 12.
- **Fallbacks:** VO2max / speed table, `../planning.md` section 8.
- **Source:** Billat et al. 2000, *Eur J Appl Physiol* (30 s at vVO2max / 30 s at 50% held VO2max longer than continuous severe running); set structure practitioner convention.

```json
[{"type": "warmup", "label": "Easy + strides", "duration": {"type": "time", "value": 900}}, {"type": "repeat", "count": 10, "steps": [{"type": "interval", "label": "Fast, 3k-5k effort", "intensity": "vo2", "duration": {"type": "time", "value": 30}, "target": {"type": "rpe", "low": 8, "high": 9, "unit": "rpe"}}, {"type": "recovery", "label": "Easy float", "duration": {"type": "time", "value": 30}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

### `run-r-reps` Repetition (R) reps
- **Purpose:** speed and economy: fast, relaxed form with full recovery, so every rep is quality.
- **For:** intermediate up; any phase (cheap to keep), early quality in Daniels' phases; Daniels R, default speed (`../methods/daniels.md`, `../methods/default-pyramidal.md`).
- **Structure:** warm-up with strides; 200-400 m reps at R pace (about mile race pace, fast but controlled; pace-led, HR lags) with full recovery, e.g. a jog of the same distance; cool-down; single-session R volume cap: `../methods/daniels.md`. 45-60 min.
- **Progression:** 8 x 200 m → 12 x 200 m → 8 x 400 m → 12 x 400 m → 16 x 400 m (or 20 x 400 m with 200 m jog: shorter recovery, not faster reps).
- **Fallbacks:** VO2max / speed table, `../planning.md` section 8.
- **Source:** Daniels, *Daniels' Running Formula* (R work and caps).

```json
[{"type": "warmup", "label": "Easy + strides", "duration": {"type": "time", "value": 1200}}, {"type": "repeat", "count": 8, "steps": [{"type": "interval", "label": "R pace, relaxed", "intensity": "vo2", "duration": {"type": "distance", "value": 400}, "target": {"type": "rpe", "low": 8, "high": 9, "unit": "rpe"}}, {"type": "recovery", "label": "Jog 400 m", "duration": {"type": "distance", "value": 400}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

### `run-windsprints` Windsprints (sharpening)
- **Purpose:** keep anaerobic capacity sharp with little volume: tired muscles without a deep acid load; Lydiard's sharpener.
- **For:** intermediate up after an anaerobic block; the coordination phase and freshening up, about once a week; Lydiard (`../methods/lydiard.md`), pre-race sharpening in blends.
- **Structure:** warm-up with drills; 50 m sprint every 100 m (50 m float) or 100 m every 200 m, 10-20 times, about 2-4 km in all; cool-down. Freshening weeks: 10-20 x 50 m. 40-55 min.
- **Progression:** 10 x 50/50 → 20 x 50/50 → 10 x 100/100 → 20 x 100/100.
- **Fallbacks:** VO2max / speed table, `../planning.md` section 8.
- **Source:** Lydiard, *Arthur Lydiard's Athletic Training* (1999 lecture-tour guide: sharpening, wind-sprints of 2000-4000 m as 50 m every 100 m or 100 m every 200 m, once a week).

```json
[{"type": "warmup", "label": "Easy + drills", "duration": {"type": "time", "value": 1200}}, {"type": "repeat", "count": 20, "steps": [{"type": "interval", "label": "Sprint 50 m", "intensity": "vo2", "duration": {"type": "distance", "value": 50}, "target": {"type": "rpe", "low": 8, "high": 9, "unit": "rpe"}}, {"type": "recovery", "label": "Float 50 m", "intensity": "easy", "duration": {"type": "distance", "value": 50}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 900}}]
```

## Fartlek

Fartlek reps scale with recovery: 1:1 work:recovery allows about 6-8 reps; 2:1 at most 5-6 (`../planning.md` section 4).

### `run-mona-fartlek` Mona fartlek
- **Purpose:** pace changes and lactate shuttling in 20 min; a sharpener and a tier-D substitute for VO2 work.
- **For:** intermediate up; any phase, pre-race sharpener; default and 80/20.
- **Structure:** warm-up; 20 min: 2 x 90/90 s, 4 x 60/60 s, 4 x 30/30 s, 4 x 15/15 s; ON at 5k-3k effort, OFF a steady float (not a jog), or at MP in the marathon version; cool-down. 50 min.
- **Progression:** half Mona (10 min) → full Mona → full Mona with OFF at MP → 2 x Mona with 5 min easy (advanced).
- **Fallbacks:** VO2max / speed table, `../planning.md` section 8.
- **Source:** attributed to Steve Moneghetti; practitioner convention.

```json
[{"type": "warmup", "label": "Easy + strides", "duration": {"type": "time", "value": 900}}, {"type": "repeat", "count": 2, "steps": [{"type": "interval", "label": "ON 5k-3k effort", "intensity": "vo2", "duration": {"type": "time", "value": 90}}, {"type": "recovery", "label": "OFF float", "intensity": "steady", "duration": {"type": "time", "value": 90}}]}, {"type": "repeat", "count": 4, "steps": [{"type": "interval", "label": "ON", "intensity": "vo2", "duration": {"type": "time", "value": 60}}, {"type": "recovery", "label": "OFF float", "intensity": "steady", "duration": {"type": "time", "value": 60}}]}, {"type": "repeat", "count": 4, "steps": [{"type": "interval", "label": "ON", "intensity": "vo2", "duration": {"type": "time", "value": 30}}, {"type": "recovery", "label": "OFF float", "intensity": "steady", "duration": {"type": "time", "value": 30}}]}, {"type": "repeat", "count": 4, "steps": [{"type": "interval", "label": "ON", "intensity": "vo2", "duration": {"type": "time", "value": 15}}, {"type": "recovery", "label": "OFF float", "intensity": "steady", "duration": {"type": "time", "value": 15}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

### `run-fartlek-mp-surge` MP surge fartlek
- **Purpose:** MP efficiency under surges; the body learns to recover while still at race effort.
- **For:** intermediate up; marathon build about 6-12 weeks out; default and Canova blends (Canova's 105% alternation, 8-10 x (1 km at 105%, 1 km at 90% of goal MP), is the marathon-fartlek step, `../methods/canova.md`).
- **Structure:** warm-up; 8 x (3 min just faster than MP / 2 min just slower than MP), Z3 throughout; cool-down. 60-70 min.
- **Progression:** 6 x (3/2) → 8 x (3/2) → 6 x (4/2) → 8-12 x (1 km at MP / 1 km easy) as the marathon fartlek → long fartlek: 45-60 min alternating 5 min MP / 3 min easy (8-16 weeks out).
- **Fallbacks:** Threshold table, `../planning.md` section 8.
- **Source:** practitioner convention.

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "time", "value": 900}}, {"type": "repeat", "count": 8, "steps": [{"type": "interval", "label": "Just faster than MP", "intensity": "tempo", "duration": {"type": "time", "value": 180}, "target": {"type": "rpe", "low": 6, "high": 7, "unit": "rpe"}}, {"type": "recovery", "label": "Just slower than MP", "intensity": "steady", "duration": {"type": "time", "value": 120}, "target": {"type": "rpe", "low": 5, "high": 6, "unit": "rpe"}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

### `run-ladder-fartlek` Descending ladder
- **Purpose:** multi-gear variety session; touches every system without a long block at any one.
- **For:** intermediate up; development slot or opener in any phase.
- **Structure:** warm-up; 5-4-3-2-1 min ON at MP → HM pace → T → 10k → 5k effort, each followed by equal easy OFF; cool-down. 50-55 min.
- **Progression:** 4-3-2-1 → 5-4-3-2-1 → 5-4-3-2-1 with OFF at 2 min fixed → 2 x (3-2-1).
- **Fallbacks:** Threshold table, `../planning.md` section 8.
- **Source:** practitioner convention.

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "time", "value": 900}}, {"type": "interval", "label": "MP", "intensity": "steady", "duration": {"type": "time", "value": 300}}, {"type": "recovery", "duration": {"type": "time", "value": 300}}, {"type": "interval", "label": "HM pace", "intensity": "tempo", "duration": {"type": "time", "value": 240}}, {"type": "recovery", "duration": {"type": "time", "value": 240}}, {"type": "interval", "label": "T pace", "intensity": "threshold", "duration": {"type": "time", "value": 180}}, {"type": "recovery", "duration": {"type": "time", "value": 180}}, {"type": "interval", "label": "10k pace", "intensity": "vo2", "duration": {"type": "time", "value": 120}}, {"type": "recovery", "duration": {"type": "time", "value": 120}}, {"type": "interval", "label": "5k pace", "intensity": "vo2", "duration": {"type": "time", "value": 60}}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

## Race-specific

### `run-race-pace` Goal race-pace reps
- **Purpose:** pattern the goal pace and test whether the Target holds; the core of the specific phase.
- **For:** intermediate up with a realistic goal; the last 3-6 weeks before a 5k, 10k or half; Canova specific band (`../methods/canova.md`), Daniels final quality.
- **Structure:** warm-up with strides; reps at 100% of goal race pace (the 95-105% band as speed; `paces.py goal`), cool-down. 50-75 min.

  | Race | Example | Recovery |
  |---|---|---|
  | 5k | 6 x 800 m | 200 m jog |
  | 10k | 5 x 1 km, later 2 x 5 km | 2 min jog |
  | Half | 3 x 3 km, later 2 x 6 km | 1 km float at about 90% |

- **Progression:** total race-pace volume first, then rep length: 5k 5 x 800 → 6 x 800 → 4 x 1200; 10k 5 x 1 km → 4 x 2 km → 2 x 5 km; half 3 x 3 km → 3 x 4 km → 2 x 6 km.
- **Fallbacks:** 5k and 10k: VO2max / speed table; half: Threshold table (`../planning.md` section 8).
- **Source:** Canova specific work via Running Writings (`../methods/canova.md`); rep formats practitioner convention.

```json
[{"type": "warmup", "label": "Easy + strides", "duration": {"type": "time", "value": 1200}}, {"type": "repeat", "count": 5, "steps": [{"type": "interval", "label": "Goal 10k pace", "intensity": "race", "duration": {"type": "distance", "value": 1000}, "target": {"type": "rpe", "low": 7, "high": 8, "unit": "rpe"}}, {"type": "recovery", "label": "Jog", "duration": {"type": "time", "value": 120}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

## Tests

Protocols, noise bands and cadence live in `../science/zones-and-tests.md`; a test replaces a quality session, sits in a deload week and never in a taper.

### `run-time-trial` Time trial
- **Purpose:** an honest race-like result that anchors VDOT, paces and LTHR.
- **For:** beginner (first 5 km, Stage 2 of the first-timer path) up; deload week of each cycle; every method (Daniels raises VDOT only from a race or trial; Lydiard's coordination phase runs time trials at or near race distance, `../methods/lydiard.md`).
- **Structure:** 15-20 min easy with strides; all-out solo effort: 5 km, or 30 min for LTHR (average HR of the last 20 min); 10 min easy. A race replaces it. 45-60 min.
- **Progression:** none in effort; rotate 5 km → 30 min → 10 km across months.
- **Fallbacks:** A as prescribed · B run it as a tempo (Z4b) and take no test result · C postpone a week · D swap to `run-submax-test` · E easy run · F skip.
- **Source:** Friel 30-min test (`../science/zones-and-tests.md`); Daniels, *Daniels' Running Formula*; Lydiard, *Athletic Training* (1999 lecture-tour guide: time trials coordinate the training and expose weaknesses).

```json
[{"type": "warmup", "label": "Easy + strides", "duration": {"type": "time", "value": 1200}}, {"type": "interval", "label": "5 km all-out", "intensity": "race", "duration": {"type": "distance", "value": 5000}, "target": {"type": "rpe", "low": 9, "high": 10, "unit": "rpe"}}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

### `run-submax-test` Submax aerobic test
- **Purpose:** the aerobic marker: same pace, lower HR (or same HR, faster pace) means fitness; also the re-anchor test.
- **For:** beginner up with an HR strap or reliable wrist HR; every 2-4 weeks; MAF test (`../methods/maffetone.md`).
- **Structure:** 10-15 min easy; fixed pace steps on the same route or treadmill, same time of day, similar temperature; record HR and RPE per step; easy to finish. MAF version: a thorough warm-up, then about 3-5 miles (5-8 km) on a track at MAF HR, timing each mile; each mile slower than the last is normal, and the trend in mile 1 across months is the marker. 35-50 min.
- **Progression:** none; conditions stay fixed so results compare.
- **Fallbacks:** A as prescribed · B shorter steps, same paces · C postpone a few days · D any easy run, no test · E rest · F skip.
- **Source:** `../science/zones-and-tests.md` (aerobic marker, re-anchoring); Maffetone, "What is the MAF Test?" (philmaffetone.com/maf-test).

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "time", "value": 900}}, {"type": "active", "label": "Fixed pace step 1", "intensity": "easy", "duration": {"type": "distance", "value": 2000}}, {"type": "active", "label": "Fixed pace step 2", "intensity": "steady", "duration": {"type": "distance", "value": 2000}}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```
