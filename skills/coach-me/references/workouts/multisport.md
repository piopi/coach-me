# Bike, swim, triathlon and trail sessions

Read when: prescribing a ride, swim, brick or trail session, or a sport file points here by id. How to pick and convert an entry: [index.md](index.md). The bike's and swim's job in the block (maintenance or primary), dose and placement stay in `../sports/cycling.md`, `../sports/swimming.md`, `../sports/triathlon.md` and `../sports/trail-ultra.md`.

Bike targets are % FTP from `../science/zones-and-tests.md` (endurance 55-75%, sweet spot 88-93%, threshold 95-105%, VO2 above 105%); without a power meter, bike HR zones and RPE. Swim targets are relative to CSS. Trail sessions go by effort and HR, never pace; analyse them with GAP (`../sports/trail-ultra.md`).

Sections: Bike · Swim · Triathlon bricks · Trail and ultra.

## Bike

### `bike-endurance` Endurance ride
- **Purpose:** aerobic volume and recovery without impact; the bike's default job in a run-priority block.
- **For:** beginner up; every phase; every method; the long ride of a tri base.
- **Structure:** 30-90 min conversational (recovery rides under 55% FTP), or a 2-4 h long ride at 55-75% FTP with fuel every 20-30 min. 30-240 min.
- **Progression:** 60 → 90 → 120 → 150 → 180 min long ride, then raise the fuel rate.
- **Fallbacks:** A as prescribed · B a quarter shorter · C half the time · D 30 min spin · E walk or mobility · F skip.
- **Source:** power zones per `../science/zones-and-tests.md`; durations practitioner convention.

```json
[{"type": "active", "label": "Endurance, chatty", "intensity": "easy", "duration": {"type": "time", "value": 5400}, "target": {"type": "power", "low": 55, "high": 75, "unit": "%ftp"}}]
```

### `bike-sweet-spot` Sweet spot intervals
- **Purpose:** aerobic power and the FTP foundation at a cost the legs can absorb beside running.
- **For:** intermediate up; base and build, year-round staple.
- **Structure:** 15 min easy with 3 x 1 min high cadence; 3 x 15 min at 88-93% FTP with 5 min easy spin; 10 min easy. About 75 min.
- **Progression:** 3 x 15 → 2 x 20 → 2 x 25 → 2 x 30 → 1 x 45 min over about 6-8 weeks, in the upper half of the zone.
- **Fallbacks:** A as prescribed · B hold the bottom of the zone · C 3 x 10 min · D 2 x 10 min · E endurance ride · F skip.
- **Source:** practitioner convention (sweet-spot band per `../science/zones-and-tests.md`).

```json
[{"type": "warmup", "label": "Easy spin", "duration": {"type": "time", "value": 900}}, {"type": "repeat", "count": 3, "steps": [{"type": "interval", "label": "Sweet spot", "intensity": "tempo", "duration": {"type": "time", "value": 900}, "target": {"type": "power", "low": 88, "high": 93, "unit": "%ftp"}}, {"type": "recovery", "label": "Easy spin", "duration": {"type": "time", "value": 300}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

### `bike-threshold` FTP intervals
- **Purpose:** raise FTP directly.
- **For:** intermediate up after a sweet-spot base; bike or tri build and peak.
- **Structure:** warm-up; reps at 98-102% FTP with 5 min easy; cool-down. 60-80 min.
- **Progression:** 3 x 10 → 3 x 12 → 2 x 15 → 2 x 20 min.
- **Fallbacks:** A as prescribed · B 95% FTP · C 3 x 8 min · D sweet spot 2 x 15 min · E endurance ride · F skip.
- **Source:** practitioner convention.

```json
[{"type": "warmup", "label": "Easy + 3 x 1 min build", "duration": {"type": "time", "value": 900}}, {"type": "repeat", "count": 3, "steps": [{"type": "interval", "label": "Threshold", "intensity": "threshold", "duration": {"type": "time", "value": 600}, "target": {"type": "power", "low": 98, "high": 102, "unit": "%ftp"}}, {"type": "recovery", "label": "Easy spin", "duration": {"type": "time", "value": 300}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

### `bike-over-unders` Over-unders
- **Purpose:** threshold buffering: clear lactate while still working, as surges in a race demand.
- **For:** intermediate up after a sweet-spot base; build.
- **Structure:** warm-up; 3 x 12 min of (2 min at 95% / 2 min at 105% FTP) x 3, 5 min easy between; cool-down. About 70 min.
- **Progression:** 3 x 8 min → 3 x 12 min → 2 x 16 min → 3 x 12 min with 1-min overs at 110%.
- **Fallbacks:** A as prescribed · B overs at 102% · C 2 sets · D steady 3 x 10 min at 95% · E endurance ride · F skip.
- **Source:** practitioner convention.

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "time", "value": 900}}, {"type": "repeat", "count": 3, "steps": [{"type": "interval", "label": "Under", "intensity": "threshold", "duration": {"type": "time", "value": 120}, "target": {"type": "power", "low": 94, "high": 96, "unit": "%ftp"}}, {"type": "interval", "label": "Over", "intensity": "vo2", "duration": {"type": "time", "value": 120}, "target": {"type": "power", "low": 104, "high": 106, "unit": "%ftp"}}]}, {"type": "recovery", "label": "Easy spin", "duration": {"type": "time", "value": 300}}, {"type": "repeat", "count": 3, "steps": [{"type": "interval", "label": "Under", "intensity": "threshold", "duration": {"type": "time", "value": 120}, "target": {"type": "power", "low": 94, "high": 96, "unit": "%ftp"}}, {"type": "interval", "label": "Over", "intensity": "vo2", "duration": {"type": "time", "value": 120}, "target": {"type": "power", "low": 104, "high": 106, "unit": "%ftp"}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

### `bike-vo2` Bike VO2 intervals
- **Purpose:** raise VO2max on the bike; the hard session of a polarized bike week.
- **For:** intermediate up; build; at most once a week and not in the same week as run VO2 work; 80/20 (`../methods/80-20.md`).
- **Structure:** warm-up; either 5 x 5 min at 110-120% FTP with 5 min easy, or short-shorts: 3 sets of 13 x (30 s hard / 15 s easy) with 3 min between sets; cool-down. 60-75 min.
- **Progression:** 4 x 4 min → 5 x 5 min → 4 x 8 min at 106-110% with 4 min easy; or 2 x 13 → 3 x 13 x 30/15.
- **Fallbacks:** A as prescribed · B one rep or set fewer · C 3-min reps · D 30/30 s for 10 min · E endurance ride · F skip.
- **Source:** Rønnestad et al. 2020, *Scand J Med Sci Sports* (3 x 13 x 30/15 s beat effort-matched 4 x 5 min in elite cyclists); Solli 2025 (`../methods/80-20.md`); long-rep format practitioner convention.

```json
[{"type": "warmup", "label": "Easy + 2 x 1 min build", "duration": {"type": "time", "value": 900}}, {"type": "repeat", "count": 5, "steps": [{"type": "interval", "label": "VO2", "intensity": "vo2", "duration": {"type": "time", "value": 300}, "target": {"type": "power", "low": 110, "high": 120, "unit": "%ftp"}}, {"type": "recovery", "label": "Easy spin", "duration": {"type": "time", "value": 300}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

### `bike-long-tempo` Long ride with tempo
- **Purpose:** endurance plus sustained near-race power and a fuelling rehearsal; the weekly long ride of a 70.3 or Ironman build.
- **For:** intermediate up; bike or tri build.
- **Structure:** 60 min endurance; 3 x 20 min tempo (upper endurance to low sweet spot) with 5 min easy; endurance to finish; race fuel rate throughout. 2.5-3.5 h.
- **Progression:** 2 x 20 → 3 x 20 → 2 x 30 → 2 x 45 min at race power.
- **Fallbacks:** A as prescribed · B tempo at the bottom of the band · C 2 x 15 min tempo · D endurance only, same time · E 90 min endurance · F skip.
- **Source:** practitioner convention.

```json
[{"type": "active", "label": "Endurance", "intensity": "easy", "duration": {"type": "time", "value": 3600}, "target": {"type": "power", "low": 55, "high": 75, "unit": "%ftp"}}, {"type": "repeat", "count": 3, "steps": [{"type": "interval", "label": "Tempo", "intensity": "tempo", "duration": {"type": "time", "value": 1200}, "target": {"type": "power", "low": 76, "high": 88, "unit": "%ftp"}}, {"type": "recovery", "label": "Easy", "duration": {"type": "time", "value": 300}}]}, {"type": "cooldown", "label": "Endurance to finish", "duration": {"type": "time", "value": 2400}}]
```

### `bike-sprints` Sprints
- **Purpose:** peak power and neuromuscular recruitment.
- **For:** intermediate up; base and early build; can sit inside an endurance ride.
- **Structure:** endurance ride with 8 x 30 s all-out from a rolling start, about 4:30 easy between. 60-90 min.
- **Progression:** 4 x 15 s → 6 x 20 s → 8 x 30 s.
- **Fallbacks:** A as prescribed · B 6 sprints · C 15 s sprints · D 4 x 1 min high cadence · E endurance ride · F skip.
- **Source:** practitioner convention.

```json
[{"type": "warmup", "label": "Endurance", "duration": {"type": "time", "value": 1200}}, {"type": "repeat", "count": 8, "steps": [{"type": "interval", "label": "Sprint, rolling start", "intensity": "vo2", "duration": {"type": "time", "value": 30}, "target": {"type": "rpe", "low": 10, "high": 10, "unit": "rpe"}}, {"type": "recovery", "label": "Easy spin", "duration": {"type": "time", "value": 270}}]}, {"type": "cooldown", "label": "Endurance", "duration": {"type": "time", "value": 900}}]
```

### `bike-cadence` Cadence and skills ride
- **Purpose:** pedalling efficiency and bike handling at endurance power; protects running legs early in a tri build.
- **For:** beginner up; base and early tri build.
- **Structure:** endurance ride with 6 x 3 min at 100+ rpm at endurance power, 3 min normal cadence between; add single-leg drills or cornering practice as skills. 50-75 min.
- **Progression:** 4 x 2 min → 6 x 3 min → 4 x 5 min at 100+ rpm → 3 x 5 min at 110 rpm.
- **Fallbacks:** A as prescribed · B 95 rpm · C 4 reps · D easy spin with 4 x 1 min high cadence · E 30 min spin · F skip.
- **Source:** practitioner convention.

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "time", "value": 600}}, {"type": "repeat", "count": 6, "steps": [{"type": "interval", "label": "100+ rpm, endurance power", "intensity": "easy", "duration": {"type": "time", "value": 180}, "target": {"type": "power", "low": 55, "high": 75, "unit": "%ftp"}}, {"type": "recovery", "label": "Normal cadence", "duration": {"type": "time", "value": 180}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

## Swim

Every swim carries one technique focus (catch, rotation, body position, stroke count). The CSS test protocol is in `../science/zones-and-tests.md`.

### `swim-technique` Technique foundation
- **Purpose:** better stroke mechanics, the swim's main lever outside a tri build.
- **For:** beginner up; every phase; the weekly fixture for technique-building athletes.
- **Structure:** 300 m easy; 12 x 50 m drills (single-arm, catch-up, closed-fist), 15 s rest; 8 x 100 m moderate counting strokes, 20 s rest; 4 x 50 m pull; easy cool-down. About 2000 m.
- **Progression:** 8 x 50 drills → 12 x 50 → 12 x 50 + 8 x 100 → stroke count per length down by 1-2 at the same effort.
- **Fallbacks:** A as prescribed · B drop the pull set · C drills + 4 x 100 · D 20 min easy with one drill · E easy swim 15 min · F skip.
- **Source:** practitioner convention (Swim Smooth style).

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "distance", "value": 300}}, {"type": "repeat", "count": 12, "steps": [{"type": "interval", "label": "Drill 50", "intensity": "easy", "duration": {"type": "distance", "value": 50}}, {"type": "rest", "duration": {"type": "time", "value": 15}}]}, {"type": "repeat", "count": 8, "steps": [{"type": "interval", "label": "Moderate, count strokes", "intensity": "steady", "duration": {"type": "distance", "value": 100}, "target": {"type": "rpe", "low": 5, "high": 6, "unit": "rpe"}}, {"type": "rest", "duration": {"type": "time", "value": 20}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "distance", "value": 200}}]
```

### `swim-aerobic` Aerobic endurance swim
- **Purpose:** aerobic swim fitness and pacing; rehearses Olympic swim distance.
- **For:** intermediate up; build.
- **Structure:** warm-up; 4 x 400 m descending easy → strong (RPE 5-6 rising), 30 s rest; 8 x 50 m drill/swim; cool-down. About 2500 m.
- **Progression:** 3 x 400 → 4 x 400 → 3 x 600 → 2 x 800 → 1500 m continuous.
- **Fallbacks:** A as prescribed · B no descend, all moderate · C 3 x 400 · D 2 x 400 + drills · E easy 20 min · F skip.
- **Source:** practitioner convention.

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "distance", "value": 400}}, {"type": "repeat", "count": 4, "steps": [{"type": "interval", "label": "400 descending", "intensity": "steady", "duration": {"type": "distance", "value": 400}, "target": {"type": "rpe", "low": 5, "high": 6, "unit": "rpe"}}, {"type": "rest", "duration": {"type": "time", "value": 30}}]}, {"type": "cooldown", "label": "Drill/swim + easy", "duration": {"type": "distance", "value": 500}}]
```

### `swim-css` CSS intervals
- **Purpose:** raise swim threshold: hold race pace longer, swimming just hard enough.
- **For:** intermediate up; the quality swim, weekly in a tri build, 1-2 times a month at one swim a week.
- **Structure:** warm-up; 10 x 100 m at CSS pace with 10-15 s rest, every 100 the same pace (RPE 7-8); or the Red Mist variant 6 x 400 m at CSS + 3-4 s/100 m with 30 s rest; easy pull and cool-down. 2000-3000 m.
- **Progression:** 8 x 100 → 10 x 100 → 6 x 200 → 4 x 400 at CSS + 3-4 s → 6 x 400 (Red Mist).
- **Fallbacks:** A as prescribed · B 15-20 s rest · C 6 x 100 · D 10 x 50 at CSS · E technique swim · F skip.
- **Source:** Swim Smooth (CSS sets of 10 x 100 with 10-15 s rest; Red Mist sets at CSS + 3-4 s/100 m).

```json
[{"type": "warmup", "label": "Easy + drills", "duration": {"type": "distance", "value": 600}}, {"type": "repeat", "count": 10, "steps": [{"type": "interval", "label": "CSS pace", "intensity": "threshold", "duration": {"type": "distance", "value": 100}, "target": {"type": "rpe", "low": 7, "high": 8, "unit": "rpe"}}, {"type": "rest", "duration": {"type": "time", "value": 12}}]}, {"type": "cooldown", "label": "Pull + easy", "duration": {"type": "distance", "value": 400}}]
```

### `swim-open-water` Open-water prep
- **Purpose:** race skills: continuous swimming without walls, sighting, fast starts.
- **For:** intermediate up; 4-6 weeks before an open-water race.
- **Structure:** 800 m continuous at race effort without push-offs; 4 x 100 m at race-start pace; 4 x 100 m with head-up sighting every 6 strokes. About 2000 m; in open water when safe, with a buddy.
- **Progression:** 400 m continuous → 800 → 1200 → race distance in open water with wetsuit.
- **Fallbacks:** A as prescribed · B pool version, no push-offs · C 400 continuous + sighting set · D sighting drills in a technique swim · E easy swim · F skip.
- **Source:** practitioner convention.

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "distance", "value": 300}}, {"type": "interval", "label": "Continuous, race effort, no walls", "intensity": "tempo", "duration": {"type": "distance", "value": 800}, "target": {"type": "rpe", "low": 6, "high": 7, "unit": "rpe"}}, {"type": "repeat", "count": 4, "steps": [{"type": "interval", "label": "Race-start pace", "intensity": "vo2", "duration": {"type": "distance", "value": 100}}, {"type": "rest", "duration": {"type": "time", "value": 20}}]}, {"type": "repeat", "count": 4, "steps": [{"type": "interval", "label": "Sight every 6 strokes", "intensity": "steady", "duration": {"type": "distance", "value": 100}}, {"type": "rest", "duration": {"type": "time", "value": 15}}]}]
```

### `swim-time-crunched` Short and sharp swim
- **Purpose:** keep feel and fitness when swim is once a week or time is short.
- **For:** beginner up; maintenance blocks, busy weeks.
- **Structure:** 10 x 100 m moderate-hard, 15 s rest, odd lengths catch focus, even lengths rotation; pull cool-down. About 1500 m, 30-35 min.
- **Progression:** 8 x 100 → 10 x 100 → 12 x 100 → 10 x 100 on a tighter send-off.
- **Fallbacks:** A as prescribed · B 8 x 100 · C 6 x 100 · D 15 min easy with drills · E mobility · F skip.
- **Source:** practitioner convention.

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "distance", "value": 200}}, {"type": "repeat", "count": 10, "steps": [{"type": "interval", "label": "Moderate-hard, technique focus", "intensity": "tempo", "duration": {"type": "distance", "value": 100}, "target": {"type": "rpe", "low": 6, "high": 7, "unit": "rpe"}}, {"type": "rest", "duration": {"type": "time", "value": 15}}]}, {"type": "cooldown", "label": "Pull, easy", "duration": {"type": "distance", "value": 200}}]
```

## Triathlon bricks

A brick is two sessions on the same day (a bike session, then a run session); its `json` holds one steps array per leg. It counts as one key session; practise T2 every time (`../sports/triathlon.md`).

### `tri-brick-short` Transition brick
- **Purpose:** cheap transition adaptation: running well on bike legs.
- **For:** beginner triathlete up; weekly in a tri build; the cadence variant early in the build to protect running legs.
- **Structure:** 45 min bike (easy → 20 min sweet spot → build to threshold), then immediately 15-20 min run: 5 min finding the legs, then build to MP effort. Cadence variant: 50 min bike with 6 x 3 min at 100+ rpm at endurance power, then 15 min easy run with strides. 60-70 min.
- **Progression:** cadence variant → 10 min run off the bike → 15 → 20 min with the last 10 at race effort.
- **Fallbacks:** A as prescribed · B bike all endurance · C run 10 min easy only · D bike only, practise T2 · E 30 min easy spin · F skip.
- **Source:** practitioner convention.

```json
{"bike": [{"type": "warmup", "label": "Easy", "duration": {"type": "time", "value": 900}}, {"type": "interval", "label": "Sweet spot", "intensity": "tempo", "duration": {"type": "time", "value": 1200}, "target": {"type": "power", "low": 88, "high": 93, "unit": "%ftp"}}, {"type": "active", "label": "Build to threshold", "intensity": "threshold", "duration": {"type": "time", "value": 600}}],
 "run": [{"type": "active", "label": "Find your legs", "intensity": "easy", "duration": {"type": "time", "value": 300}}, {"type": "active", "label": "Build to MP effort", "intensity": "steady", "duration": {"type": "time", "value": 900}, "target": {"type": "rpe", "low": 5, "high": 6, "unit": "rpe"}}]}
```

### `tri-brick-race-pace` Race-pace brick
- **Purpose:** rehearse race power, race fuelling and the race run off the bike; the key session of a tri-specific block.
- **For:** intermediate up; Olympic version 8-4 weeks out; 70.3 version 3-4 times in the build, peak about 4-5 weeks out.
- **Structure:** Olympic: 60 min bike with 2 x 12 min at race power; 20 min run, the first half at race pace. 70.3: 2.5-3 h bike with 90-120 min at race power and race fuelling; 45-60 min run, most at race pace.
- **Progression:** Olympic 2 x 8 → 2 x 12 → 2 x 15 min; 70.3 60 → 90 → 120 min at race power, run 30 → 45 → 60 min.
- **Fallbacks:** A as prescribed · B race power at the bottom of the band · C shorter run (15 / 30 min) · D bike only at race power · E endurance ride · F skip.
- **Source:** practitioner convention.

```json
{"bike": [{"type": "warmup", "label": "Easy", "duration": {"type": "time", "value": 900}}, {"type": "repeat", "count": 2, "steps": [{"type": "interval", "label": "Race power", "intensity": "race", "duration": {"type": "time", "value": 720}, "target": {"type": "rpe", "low": 7, "high": 8, "unit": "rpe"}}, {"type": "recovery", "label": "Easy", "duration": {"type": "time", "value": 300}}]}, {"type": "cooldown", "label": "Easy, into T2", "duration": {"type": "time", "value": 600}}],
 "run": [{"type": "interval", "label": "Race pace", "intensity": "race", "duration": {"type": "time", "value": 600}, "target": {"type": "rpe", "low": 7, "high": 8, "unit": "rpe"}}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]}
```

### `tri-race-week-opener` Race-week opener
- **Purpose:** wake the legs and rehearse transitions without fatigue.
- **For:** every triathlete; 1-2 days before the race.
- **Structure:** 30 min easy bike with 3 x 1 min at race power; full T2 practice; 15 min easy run with short strides. About 50 min.
- **Progression:** none; it is the same every race.
- **Fallbacks:** A as prescribed · B bike only with the race-power touches · C 15 min spin + T2 walk-through · D 15 min easy run · E rest with a kit check · F skip.
- **Source:** practitioner convention.

```json
{"bike": [{"type": "active", "label": "Easy", "intensity": "easy", "duration": {"type": "time", "value": 1200}}, {"type": "repeat", "count": 3, "steps": [{"type": "interval", "label": "Race power", "intensity": "race", "duration": {"type": "time", "value": 60}}, {"type": "recovery", "label": "Easy", "duration": {"type": "time", "value": 120}}]}],
 "run": [{"type": "active", "label": "Easy", "intensity": "easy", "duration": {"type": "time", "value": 720}}, {"type": "repeat", "count": 4, "steps": [{"type": "interval", "label": "Short stride", "intensity": "vo2", "duration": {"type": "time", "value": 15}}, {"type": "recovery", "label": "Walk", "duration": {"type": "time", "value": 45}}]}]}
```

## Trail and ultra

The single-run spike guard applies to every long trail day (`../planning.md` section 6). Race facts (vertical, terrain, poles) come from the store.

### `trail-climb-repeats` Climb repeats
- **Purpose:** climbing strength and threshold on the hill; VK-style vertical work.
- **For:** intermediate up; build for mountain races; Lydiard hill phase blends (`../methods/lydiard.md`).
- **Structure:** warm-up; repeats of 3-6 min on an 8-15% grade, run or hiked at Z4a effort, walk or jog down; cool-down. Vert-accumulation variant: 8-12 laps of a 50-100 m loop, running under about 15% and hiking above, under an HR cap, controlled descents. 60-90 min.
- **Progression:** 5 x 3 min → 6 x 4 min → 5 x 6 min → vert-accumulation laps toward the race's gain per hour.
- **Fallbacks:** A as prescribed · B hike every rep · C 4 reps · D continuous climb at Z2-Z3 · E easy trail run · F skip.
- **Source:** practitioner convention.

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "time", "value": 900}}, {"type": "repeat", "count": 6, "steps": [{"type": "interval", "label": "Climb, Z4a effort", "intensity": "threshold", "duration": {"type": "time", "value": 240}, "target": {"type": "rpe", "low": 6, "high": 7, "unit": "rpe"}}, {"type": "recovery", "label": "Walk or jog down", "duration": {"type": "open"}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

### `trail-power-hike` Power-hike intervals
- **Purpose:** efficient fast hiking for grades above about 15%, where hiking beats running in an ultra.
- **For:** beginner trail runner up; ultra build, weekly for big-vert races, building to twice a week.
- **Structure:** warm-up; 6-8 x 5 min steep hike (15-25% grade) at Z2-Z3, jog down; or treadmill 4 x 10 min at 15% incline with 3 min flat; with poles if the race allows them. 50-75 min.
- **Progression:** 4 x 5 → 6 x 5 → 8 x 5 → 4 x 10 min → 3 x 15 min with poles and race vest.
- **Fallbacks:** A as prescribed · B lower grade · C 4 reps · D 30 min continuous uphill walk · E easy walk · F skip.
- **Source:** practitioner convention.

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "time", "value": 600}}, {"type": "repeat", "count": 6, "steps": [{"type": "interval", "label": "Steep power hike", "intensity": "steady", "duration": {"type": "time", "value": 300}, "target": {"type": "rpe", "low": 5, "high": 6, "unit": "rpe"}}, {"type": "recovery", "label": "Jog down", "duration": {"type": "open"}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

### `trail-downhill` Downhill repeats
- **Purpose:** eccentric conditioning, so the race's descents damage the quads less (repeated-bout effect).
- **For:** intermediate up; about 12-8 weeks before a hilly race, every 1-2 weeks, reduced near the race.
- **Structure:** warm-up; 6-8 x 3 min controlled downhill at 8-12% grade, short quick strides, walk back up; cool-down. 50-60 min.
- **Progression:** 4 x 2 min → 6 x 3 min → 8 x 3 min → 6 x 4 min on a steeper or more technical descent.
- **Fallbacks:** A as prescribed · B gentler grade · C 4 reps · D descents of an easy hilly run · E flat easy run · F skip.
- **Source:** repeated-bout effect and Martinez-Navarro 2026 (`../sports/trail-ultra.md`); format practitioner convention.

```json
[{"type": "warmup", "label": "Easy", "duration": {"type": "time", "value": 900}}, {"type": "repeat", "count": 6, "steps": [{"type": "interval", "label": "Controlled downhill", "intensity": "steady", "duration": {"type": "time", "value": 180}, "target": {"type": "rpe", "low": 5, "high": 6, "unit": "rpe"}}, {"type": "recovery", "label": "Walk back up", "duration": {"type": "open"}}]}, {"type": "cooldown", "label": "Easy", "duration": {"type": "time", "value": 600}}]
```

### `trail-back-to-back` Back-to-back weekend
- **Purpose:** ultra durability: day 2 is time on tired legs without one huge run.
- **For:** intermediate up; ultra build.
- **Structure:** day 1 the harder day (more vertical, more time), day 2 easy time on feet; both at Z1-Z2 by effort, fuelled at race rates; the two days after are light. Rules: `../sports/trail-ultra.md` (Back-to-back weekends).
- **Progression:** combined 4-5 h → 5-6 h → 6-8 h at the peak weekend, about 4-5 weeks out.
- **Fallbacks:** A as prescribed · B day 2 shortened by half · C day 1 only · D day 1 shortened, day 2 easy hour · E one easy long run · F skip.
- **Source:** practitioner convention.

```json
{"day1": [{"type": "active", "label": "Long trail, vert, fuel race rate", "intensity": "easy", "duration": {"type": "time", "value": 12600}, "target": {"type": "rpe", "low": 3, "high": 4, "unit": "rpe"}}],
 "day2": [{"type": "active", "label": "Easy time on tired legs", "intensity": "easy", "duration": {"type": "time", "value": 7200}, "target": {"type": "rpe", "low": 3, "high": 4, "unit": "rpe"}}]}
```

### `trail-time-on-feet` Time-on-feet walk/run
- **Purpose:** durability and logistics for very long days without a hard session's cost.
- **For:** intermediate up; ultra build, 2-3 per build, peaking 5-6 weeks out.
- **Structure:** 3-6 h easy on gentle terrain, walk the hills, short walk breaks, full race fuelling, Z1-Z2. 3-6 h.
- **Progression:** 3 h → 4 h → 5 h → 6 h (each under the spike guard).
- **Fallbacks:** A as prescribed · B more walking, same time · C cut by a quarter · D cut by half · E easy long run · F skip.
- **Source:** practitioner convention.

```json
[{"type": "active", "label": "Walk/run Z1-Z2, full fuelling", "intensity": "easy", "duration": {"type": "time", "value": 14400}, "target": {"type": "rpe", "low": 2, "high": 4, "unit": "rpe"}}]
```

### `trail-race-sim` Race simulation
- **Purpose:** rehearse the race: terrain, gear, fuelling, aid stops; with an extended gut rehearsal, the last session to cut before an A-ultra.
- **For:** intermediate up; 2-3 per build, the peak one 4-5 weeks out.
- **Structure:** race-like terrain and vertical, race vest and poles, race fuelling, simulated aid stops; race effort for the distance (mostly Z2, climbs to Z3). 3-6 h.
- **Progression:** 3 h → 4 h → 5 h with night or heat elements as the race demands.
- **Fallbacks:** A as prescribed · B same gear and fuel, shorter by a quarter · C half the time, full fuel plan · D easy long run with race fuel · E gut rehearsal on a normal long run · F skip.
- **Source:** practitioner convention.

```json
[{"type": "active", "label": "Race terrain, race gear and fuel", "intensity": "steady", "duration": {"type": "time", "value": 14400}, "target": {"type": "rpe", "low": 4, "high": 6, "unit": "rpe"}}]
```
