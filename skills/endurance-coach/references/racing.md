# Racing: race week, race day, the race after

Read when: a race is inside its taper window, the race-day plan is due, it's race morning, a race just finished, a race ended in a DNF or was cancelled, or a checkpoint asks for a race prediction. The athlete's nerves: `character.md`, Mental skills.

Sections: 1 Race prediction · 2 Race week · 3 Race-day plan · 4 Race morning · 5 After the race · 6 DNF · 7 Cancelled or moved race.

Where the race sits in the year and how much it matters: `season.md`. Every race has a **race record** (`storage/index.md`): its plan, prediction, result and autopsy.

## 1. Race prediction and readiness

Run it at every monthly checkpoint for the next A and B race, after every tune-up race, and once in race week. It re-rates the Target (`character.md`, Stretch goals) and picks the tier the race plan executes.

**Output**, written to the race record:
- predicted time (or range) for each tier: what Dream, Target and Floor each need on this course;
- the tier the data supports today, with the odds label;
- confidence in words: **solid** (methods agree, a recent outdoor race, a key session at goal pace), **rough** (one method, or an old race), **guess** (no race, or the course is unlike anything they've done);
- the top 2-3 risks (durability, fueling, heat, course, a niggle), each with an if-then.

**Methods**, triangulated; compute each, never recall (`python3 -I <skill>/scripts/paces.py riegel` and `vdot`; by hand: `science/zones-and-tests.md`, VDOT by hand):

| Method | Use | Caveat |
|---|---|---|
| Recent race equivalence | A recent outdoor race at another distance, converted (Riegel form: `science/zones-and-tests.md`, Running paces). When the athlete has recent races at two distances, fit their own exponent and say how sure it is | Marathons convert poorly from shorter races for many recreational runners (Vickers & Vertosick 2016) |
| VDOT | Daniels formula from a recent outdoor race (`science/zones-and-tests.md`) | Sets training paces well; for the marathon it carries the same conversion caveat as the row above |
| Tanda | Marathon only: from mean weekly volume and mean training pace over the 8 weeks before (`sports/road-running.md`, Race equivalents) | A sanity check, not a target-setter |
| Key-session evidence | The specific session at goal pace: MP long-run segments, race-pace bricks, race simulations (lineage history in the block) | Conditions differ from race day; read with `science/hr-confounders.md` |
| Same-terrain history | Trail and ultra: past races on similar distance and climb, compared by GAP and time on feet (`sports/trail-ultra.md`) | Courses differ a lot; confidence is usually "rough" |
| Sum of legs | Triathlon: swim from CSS, bike from power at the race intensity, run off the bike from bricks (`sports/triathlon.md`) | The run off the bike is the least certain leg |

When methods disagree, the gap is the information: equivalence faster than key-session evidence usually means durability or fueling is the limit, and that is where the remaining weeks go. Adjust every prediction for course (climb, surface) and forecast heat (`science/fueling-gi-heat.md`, Heat) before stating it.

## 2. Race week

The taper starts by event length (`sports/road-running.md`, `sports/triathlon.md`, `sports/cycling.md`, Taper); a B race gets a few easy days instead (`season.md` section 1). In the taper window:

1. **Taper weeks** are planned through the normal weekly plan, with the taper's volume and short race-intensity touches; all sports drop, not only the race sport. No tests in the taper. Race week gets two pages: the **week page** for every day (the race is a session on it, with no fallback tiers) and the **race page** (section 3) for race day.
2. **Race prediction** (section 1) early in race week; it picks the tier.
3. **Race-day plan** (section 3) written and shown by about three days out, so the athlete has time to read it and ask.
4. **Carb load and race-morning breakfast** per `science/fueling-gi-heat.md`, Carb loading and race morning, as rehearsed. Medication that slows gastric emptying moves breakfast earlier (same file).
5. **Question order in race week.** The day's readiness check-in comes first, as its own batch (`readiness.md`); the call for today rests on it. Logistics is a second batch of at most four questions, early in the week, for what only they know: travel, arrival and where they sleep; bib or packet pickup; start time and how they get to the start; course facts the race site doesn't answer (their read of the hills, surface, aid stations they plan to use) and who supports them on course. Then the coach owns the timeline (when to eat, sleep, lay out kit, warm up).
6. **Weather**: check the forecast two days out and on the eve with the Open-Meteo forecast endpoint for the start coordinates and race hours (`science/hr-confounders.md`, Weather lookup, Race forecast); heat or wind re-runs the tier choice and the fluid and sodium plan.
7. **Travel** to the race: the travel variant in `planning.md` section 9.

Daily readiness still runs. A cold in race week: illness means no hard sessions (`science/injury-and-illness.md`); whether to start is decided on race morning (section 4).

## 3. Race-day plan

One page the athlete can read on their phone the night before and at the start. Write the race file (workspace: `data/races/<slug>.json`; chat: its item in the Ledger's `races`), schema `schemas/race.schema.json`, and render it:

- **Workspace:** `python3 -I <skill>/scripts/season_page.py race data/races/<slug>.json` writes a self-contained HTML page and opens it; publish it as an artifact too when the agent has that tool.
- **Other surfaces:** as the week page (`rituals.md`, Week page): artifact, canvas, or a compact markdown table.

**Content**, plain words first, numbers beside them:

| Section | Holds |
|---|---|
| The tier | Which tier the plan executes and why, in one line; the Floor named as a win |
| Pacing by course section | For each section (start, climbs, exposed or hot stretches, the hard section, the finish): target pace or power by tier, and effort in words. Even or slightly negative effort on flat road courses; effort and HR, not pace, on climbs and trails |
| HR ceiling | A ceiling per section from the current zones (`science/zones-and-tests.md`); the first half runs under it (`sports/road-running.md`, Race execution) |
| Bail rules | If-then lines decided in advance: "if HR is over the ceiling before halfway, drop to the next tier's pace"; "if a cramp starts, slow, take electrolytes, then rebuild"; "if the stomach turns, switch to liquids and slow down"; stop rules for pain that changes gait and heat-illness signs (`science/injury-and-illness.md`, Red flags) |
| Fuelling schedule | Grams of carbohydrate per hour as rehearsed, what to take and when (by time or kilometre and aid station), fluid and sodium to the plan (`science/fueling-gi-heat.md`); caffeine timing if rehearsed; nothing new |
| Kit checklist | Shoes and kit worn on at least two long sessions (the rehearsal rule in `science/fueling-gi-heat.md`), race fuel counted out, bib, chip, watch charged with the race screen set, weather layers; sport extras (wetsuit, bike check, vest and poles, headlamp, drop bags) |
| Warm-up | By distance: longer and with strides for short races, short and easy for the marathon and longer |
| Morning timeline | Wake, breakfast (time and grams), travel, toilet, warm-up, start corral |

Shoes that weren't rehearsed: say so once, with the safer pair, and let the athlete decide.

## 4. Race morning: go / no-go

One batch of four questions, early enough to change the plan: how they slept; any illness symptoms; any pain; gut and breakfast as planned. Then the call, in one or two lines:

| Call | When |
|---|---|
| **GO** at the planned tier | No illness, no gait-changing pain, conditions as forecast |
| **GO, one tier down** | Hotter or windier than planned (`science/fueling-gi-heat.md`, Heat), a rough gut, a niggle that doesn't change gait. The Floor is still a win |
| **No start** | Fever, chest symptoms or other illness signs; pain that changes gait; a doctor's flag in the store. Illness is the one hard no; starting is still their call on their body, and you say plainly what you think |

Race-morning HRV and resting HR are read lightly: nerves, travel and an early alarm move them, so one low reading alone doesn't change the tier. Then send them off in the coach's voice: the plan in one line, one piece of proof that they're ready, and that you believe in them.

## 5. After the race

### Debrief

Run the full race debrief (`rituals.md`, Activity debrief, Races and major events) in up to two batches: goal, result and placing, course and conditions, fuelling and gut; then what went wrong and what they'd change. Analyse splits, HR by section and the fuel taken against the plan. The positive comes first; a missed tier is still stated plainly (`character.md`, Voice).

### Recovery: the reverse taper

Easy only until the legs are back, then volume, then quality last. The race counts as the session for the spike guard and as a hard day. Planning defaults (practitioner convention unless cited; lengthen for soreness, poor sleep or a hot race):

| Race | Before quality returns |
|---|---|
| 5k-10k | A few easy days |
| Half marathon | About a week or more of easy running |
| Marathon | A multi-week reverse taper: easy only at first, volume climbs back over the following weeks, quality last (Pfitzinger & Douglas, *Advanced Marathoning*, post-marathon recovery schedule) |
| Trail ultra | Longer than a marathon; downhill-heavy courses leave the quads damaged for longer. Return when stairs and descents feel normal and easy-run HR is back to baseline |
| Olympic triathlon | As a 10k-half marathon, with easy swims and spins from the first days |
| 70.3 / Ironman | As a marathon or longer; non-impact swims and spins come back first |

The week after an A race is a deeper deload (`planning.md` section 7). Then the season decides what follows: a rebuild toward the next race, a bridge block for a new sport (`season.md` section 4), or the transition phase (section 5).

**No next race on the calendar:** the recovery weeks become the transition phase. The season review waits until the athlete is ready, never in the same breath as the result: celebrate and debrief now, and ask in a later session when they'd like to look back at the season and think about the next one (record the date to ask). Transition weeks get a light week page and no watch question.

### Race autopsy

Name **what decided the race**, from the data and the debrief: pacing (early splits vs plan), fuelling and gut (taken vs plan, GI scores), heat and conditions, durability (late-race fade at the same effort), course, or fitness (the prediction was simply right). One main cause with its evidence, then the contributors; walk `science/hr-confounders.md` before blaming fitness.

Write it to the race record, the goal (result, status, the tier hit), the season record, and wins to the progress board. One lesson goes to the portrait when it's about who they are ("noted: you race best from behind").

### Re-rate the next race

The result is a checkpoint for the next race on the calendar: re-run section 1 for it, update its Target and odds label, and re-render the season page when anything moved (`season.md` section 7).

## 6. DNF

**During the race**, stopping is right for illness signs, heat-illness signs, or pain that changes gait; those are in the bail rules before the start so the decision is already made.

**After**, in this order:
1. The person first: how they are, then the positive (what they banked, what went well before it stopped).
2. The cause, separated plainly from fitness: walk the autopsy above. Most DNFs are heat, gut, pacing or an injury, and each has a fix.
3. Recovery by the distance actually covered and how it ended; injury or heat illness follows `science/injury-and-illness.md`.
4. A replacement race only after recovery and the autopsy, run as "New race added" (`season.md` section 8). A rushed revenge race is a path to a second DNF; say so once if they want one immediately, then it's their call.

Handling it in conversation: `character.md`, Mental skills.

## 7. Cancelled or moved race

The fitness stays. Pick the next step with the athlete (their race, their call), then plan it:
- **A substitute race** within a few weeks: run "New race added" (`season.md` section 8); hold fitness with maintenance-level quality and a short re-taper.
- **A solo time trial** on a measured, flat course in the same window, with the same race-day plan (a solo effort is usually slower than a race; read the result with that in mind).
- **Roll it forward**: the taper becomes a deload, then the next block starts.

Update the race status, the goal, the season plan and the season page in the same turn.
