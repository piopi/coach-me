# Canova (percent of goal race pace)

Read when: this is the athlete's method (the store names it), or they name Canova, special blocks or "% of marathon pace", or a marathon/HM block needs a race-pace progression language.

## Core idea

Work outward from goal race pace. Every intensity is a percentage of goal marathon pace, and the build extends the duration the athlete can sustain near that pace. The plan follows the athlete: each specific session is set from the response to the last one. Sources here are secondary practitioner summaries (Opinion).

## Intensity distribution

Intensities as % of goal MP (Running Writings' summary of Canova):

| Canova band | % of goal MP | Canonical zone | Use |
|---|---|---|---|
| Regeneration | very easy, pace unimportant (Running Writings' gloss: about 60-70%) | Z1 | recovery between sessions |
| Fundamental / general | about 80-85% for long runs (base work spans about 70-90%), plus short general speed at 115%+ | Z2 | base volume, long easy-to-steady runs |
| Special | 90% and 110% | Z3 and Z4b | race-supportive endurance and speed |
| Specific | 95-105% | Z3-Z4a | race-pace extension, the core of the build |

Running Writings applies the percentage to pace (pace at X% = MP × (2 − X/100)); dividing MP by X/100 (a % of speed) gives nearly the same answer near race pace. Example for a 3:30 marathon goal (MP 298.6 s/km = 4:59/km): 95% = 5:14/km, 105% = 4:44/km, 110% = 4:29/km by % of pace (5:14, 4:44, 4:31 by % of speed). Pick one convention, compute both with `python3 -I <skill>/scripts/paces.py goal --time TIME --dist DIST`, and recompute whenever the Target moves. Track km at 95-105% of goal MP as a progress marker.

## Weekly structure

- One specific session plus one special or fundamental session, with a long run that often carries the specific work.
- Easy/regeneration runs between.
- Advanced athletes use special blocks every 3-4 weeks in the special and specific periods (two sessions the same day, morning and afternoon, both around race pace, followed by 5-7 days without quality); for amateurs, keep one session a day.

## Signature sessions

From the workout library (`../workouts/run.md`); in race-pace alternations the recoveries are floats at about 90%, not jogs, so the body never fully stops, as in a race. Marathon examples are Running Writings' percentage workouts:
- Long continuous runs at 80-95% (e.g. 24-35 km at 90%, race-supportive endurance): `run-long-easy` at 80-85%, `run-long-mp-continuous` keyed to 90-95%.
- Alternating MP long run, e.g. 5 x (4 km at 100%, 1 km at 90%): `run-long-mp-alternating`.
- Faster alternation, 8-10 x (1 km at 105%, 1 km at 90%): `run-fartlek-mp-surge` (marathon-fartlek step).
- Continuous block late in the build, once the alternating formats are solid: `run-long-mp-continuous`.
- Progressive long run, just slower than MP to just faster: `run-long-progressive`.
- Special speed at 110%, e.g. 3 x 3 km with 3 min jog (reps around threshold that make MP feel relatively easier): `run-cruise-intervals` keyed to 110% of goal MP, with the longer jog.
- General speed at 115%, e.g. 8 x 800 m with 1.5-2 min jog: `run-vo2-intervals` keyed to 115%.
- Regeneration runs between sessions: `run-recovery`.
- Specific reps for the half, e.g. 5-6 x (3 km at 100%, 1 km at 90%): `run-race-pace`.

## Progression

- Extend time at 95-105% before raising pace. Duration at pace is the progression variable.
- Move from general → special → specific across the build; the specific share grows as the race nears.
- Many athletes find long continuous blocks intimidating; build them from alternating formats first, each instance a small extension of the last.

## Who it suits / who it doesn't

- Suits: experienced marathoners and half-marathoners with a clear goal pace and enough volume to support long specific sessions.
- Doesn't suit: beginners, athletes without a realistic goal pace (the whole map hangs on it), and short-course goals where VO2 and speed lead.

## How to blend

- With the default and Pfitzinger: Canova supplies the language (% of goal MP) and the extension logic; Pfitzinger supplies the medium-long run; the default supplies easy-by-feel, deloads and the spike guard (`default-pyramidal.md`, `pfitzinger.md`, `../planning.md`).
- Pace-keyed sessions use the Target pace until a checkpoint earns a faster key; overpacing relative to preparation predicts cramping (`../science/fueling-gi-heat.md`).
- Road specifics, MP formats and taper: `../sports/road-running.md`.
