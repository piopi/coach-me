# Workout library

Read when: prescribing any session, choosing a block's anchor lineages, filling a development slot, or turning a session into `week.json` steps.

Sessions come from this library. Invent one only when no entry fits the purpose, say so to the athlete in one line, check it against a published protocol (`../planning.md` section 4, New formats), and add it to the athlete's workout bank once it repeats.

- Run sessions: [run.md](run.md) (easy and aerobic, long runs, marathon pace, hills, threshold, VO2 and speed, fartlek, race-specific, tests).
- Bike, swim, triathlon bricks and trail: [multisport.md](multisport.md) (bike: endurance, sweet spot, threshold, over-unders, VO2, long tempo ride, sprints, cadence; swim: technique, aerobic, CSS, open water, short; bricks; trail: climbs, power hiking, downhill, back-to-back, time on feet, race simulation).
- Strength, plyometrics and mobility sessions: [../sports/strength.md](../sports/strength.md) (its exercise-table format and minimum dose); they are not repeated here.

## Picking a session

Filter in this order; stop when one entry is left.

1. **Block phase.** The block's purpose decides the family.

   | Phase | Families that lead |
   |---|---|
   | Base | easy, long easy, strides, hill sprints, sub-threshold, cadence and technique, sweet spot, power hiking |
   | Build | threshold (continuous, cruise, sub-threshold), VO2, R reps, fartlek, long hills, MP long runs, over-unders, climb repeats, bricks |
   | Peak / specific | race-pace sessions, MP long runs, race simulations, race-pace bricks, back-to-backs |
   | Taper | short race-pace touches, strides, openers |
   | Deload | a shortened sub-threshold set, strides, the month's test (`../planning.md` section 7) |

2. **Method.** The athlete's method file names its signature sessions by library id; prefer those. The default method takes any entry that fits its intensity mix (`../methods/default-pyramidal.md`).
3. **Purpose.** Match the block's limiter: aerobic base, threshold, VO2, speed and economy, race-pace durability, climbing, descending, transitions, fuelling.
4. **Level.** Each entry's **For** line names the lowest level it suits. Beginner: under a year of consistent training or still on the first-timer path (`../methods/default-pyramidal.md`, First-timers). Intermediate: a year or more and one quality session absorbed. Advanced: two quality sessions plus a long run absorbed for a full block.
5. **Time available.** Each **Structure** line ends with the session's typical total time. On a busy or crashed day use the entry's lower ladder step or its fallback tiers, never a different stimulus (`../planning.md` section 9).

Then check the week rules (`../planning.md` section 3): one stimulus per session, hard-day spacing, the spike guard, development formats not repeated two weeks running.

## Ids and lineages

- Every entry has an id: `<sport>-<session>`, kebab case, sport one of `run`, `bike`, `swim`, `tri`, `trail`. Ids are stable; rename never, retire by deleting the entry and its pointers in the same change.
- An **anchor lineage** (`../planning.md` section 5) is named by its library id in the block file, e.g. lineage `run-cruise-intervals`, with its history as ladder steps: "4 x 2 km → 3 x 3 km". One lineage follows one id; a variant of an entry is a step on its ladder, not a new lineage.
- In `week.json` the session `id` is the day plus the library id (`tue-run-cruise-intervals`), so the lineage can be read back from any week file.
- Push / hold / regress moves one step on the entry's **Progression** ladder at a time.

## Entry format

Each entry is a `###` heading with the id in backticks, then:

- **Purpose:** what it does for the athlete, in plain words.
- **For:** lowest level; phases; methods that use it (pointers to `../methods/`).
- **Structure:** warm-up, main set with zone targets (`../science/zones-and-tests.md` names: Z1, Z2, Z3, Z4a, Z4b, Z5; bike in % FTP; swim relative to CSS) or % of goal race pace, cool-down, typical total time. Never an absolute pace.
- **Progression:** the ladder, 3-5 steps, one variable at a time.
- **Fallbacks:** tiers A (as prescribed) to F (skip) with `../planning.md` section 8's meaning, or a pointer to its table when the session belongs to one.
- **Source:** book, paper or "practitioner convention".
- A `json` block: the session's steps under `week.json`'s step format. A session that is two `week.json` sessions (a brick's bike and run legs, a back-to-back's two days) holds one steps array per part, keyed by the part.

## From entry to `week.json`

1. Copy the entry's `json` steps into the session's `steps`.
2. Set counts and durations to the lineage's current ladder step (time in seconds, distance in metres).
3. Targets: the examples carry RPE so they validate for anyone. For a pace-led or HR-led session, replace each target with the athlete's own numbers from their zone table: `pace` in `s/km` or `s/mi` (low = the faster end), `hr` in `bpm`, bike `power` in `%ftp` or `w`. Paces come from `python3 -I <skill>/scripts/paces.py` (`vdot`, `threshold`, `goal` for % of goal pace) and pass the sanity check (`../science/zones-and-tests.md`). Easy, recovery and social runs keep RPE only.
4. Copy the fallback tiers into `fallbacks` as integers (A = 1 ... F = 6), with the athlete's numbers in `do`.
5. Validate: `python3 -I <skill>/scripts/week_page.py data/plans/weeks/YYYY-Www.json --check`.
