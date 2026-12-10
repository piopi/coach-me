# Strength and durability

Read when: programming strength, plyometrics, mobility or warm-ups; placing strength in a week; handling missed strength; or writing any exercise session for the week page.

In workspace mode the athlete's choices live in `data/strength/program.md` (the phased program and its session tables), `data/strength/exercise-library.md` (generated) and `data/strength/images/` (photos). Named sessions with fallback tiers go in `data/plans/workout-bank.md`.

## Why strength is in every endurance plan

- Heavy loads (≥80% 1RM), plyometrics, and the two combined improve running economy; submaximal and isometric work does much less. Heavy loads helped most at faster speeds and in fitter athletes (Llanos-Lagos 2024a, meta-analysis; strong).
- Heavy-load training improves time-trial and time-to-exhaustion performance; combined heavy + plyometric does best (Llanos-Lagos 2024b; strong).
- Heavy strength and plyometrics appear to improve durability, the ability to hold economy and power late in long efforts (Jones & Kirby 2025; weak-moderate).
- Concurrent training does not blunt maximal strength or hypertrophy. It blunts explosive strength mainly when both are in the same session; with ≥3 h between them there was no significant blunting (Schumann 2022, meta-analysis; strong).
- In a calorie deficit, resistance training plus protein is the standard defence of lean mass (`../science/weight-and-medication.md`). Strength stays in the plan during weight loss.

## Programming

- **Twice a week, lower body first.** Main lifts:
  - squat or split squat;
  - hinge (Romanian deadlift, deadlift, trap-bar);
  - step-up;
  - heavy single-leg calf raise (calf-dominant runners need it most);
  - hip and core accessories after the main lifts.
- **Load:** 3-5 sets of 3-6 reps at RPE 7-8 (2-3 reps in reserve).
- **Dumbbells only:** absolute load is capped, so use unilateral lifts (Bulgarian split squat, single-leg RDL), slow 3-4 s eccentrics and pauses, and stay in low rep ranges near RPE 8. Move to barbell or trap bar when available.
- **Plyometrics:** progress pogo hops and skips → bounds → hurdle hops → drop jumps. Keep contacts low (~40-80 per session) and quality high; build ground-contact tolerance gradually on any new surface.
- **Phases** (the athlete's `data/strength/program.md` has one row per phase, tied to the season's blocks):
  1. General preparation (early base): learn the patterns, moderate loads, low plyo contacts.
  2. Maximal strength (base into build): heavy loads as above, plyos progress.
  3. Maintenance (race-specific build): fewer sets, same load.
  4. Taper (below).
  5. Off-season: recover, fix weak links, variety; then phase 1 again.
- Write each phase change into `data/strength/program.md` and the decisions log at the block review.

## Placement

One rule, in this order:

1. **On a hard day**, after the run (same session) or at least 3 h later. Easy days stay easy and the next quality session is protected; with 3+ h between them, concurrent training showed no significant blunting (Schumann 2022).
2. **Never the day before the long run or a key session.**
3. **Capped weekdays** (the card's weekday cap, counted per day unless the athlete said per session, `../planning.md` section 3): when the hard day's run plus a full session won't fit, strength is the 20-25 min minimum dose (below) after that run; when even that won't fit, the minimum dose stands alone on an easy day that isn't the day before the long run or a key session.
4. **Capped training days** (they train at most N days a week, e.g. 5): strength shares a run day, after that day's hard run (rule 1, or the minimum dose by rule 3), and never takes one of their rest days.
5. **Equipment** (the card's strength preference: gym, dumbbells or kettlebells at home, bodyweight only) picks the version: gym, barbell or trap bar; dumbbells, the dumbbells-only rule (Programming); bodyweight only, unilateral lifts with slow eccentrics, pauses and plyometrics, which keeps the habit but sits below the effective dose: say so once and suggest one heavy item (a pair of adjustable dumbbells, a gym day).
6. Tie it to a fixed weekly cue (after a set run or ride) so it becomes habit; one missed day does not derail a habit (Lally 2010).

- **Recovery weeks:** cut sets, keep the load. Bodyweight-only sessions are below the effective dose.
- **Taper:** cut volume across the last 2-3 weeks; no heavy legs in the last 7-10 days before an A-race.

## Minimum dose when time collapses

One 20-25 min session: split squat, RDL, single-leg calf raise, pogos; 2-3 hard sets each at 2-3 reps in reserve, normal load. Why it holds:
- One weekly session at 1 set per exercise kept strength for 32 weeks in young adults (Bickel 2011).
- One weekly session (3 x 6 at ~10RM) kept cyclists' leg strength and muscle size through a 13-week season (Rønnestad 2010).
- Compound lifts and weekly volume matter more than frequency; supersets roughly halve session time (Iversen 2021).
- The minimum dose maintains; it does not build. Two minimum weeks in a row are fine; a third triggers the escalation below.

## Missed strength escalates

- **One week missed:** next week's strength gets a fixed minimum-dose slot, named in the plan as the week's non-negotiable.
- **Two weeks running:** strength becomes the main process goal in the weekly review, and the cause is found with the athlete (time, fatigue, appetite, access).
- Every miss is named in the weekly review in one line, with what changes.

## Markers (monthly, on the progress board)

- One key lift: estimated 1RM or 5RM.
- Single-leg calf-raise reps to failure, each side.
- Countermovement jump height if a device or app is available.
- Flag a decline of more than 5-10% while body mass drops.

## Exercise-table format (required)

Every warm-up, strength, plyometric, mobility, recovery-flow and Pilates session is written as an **ordered table** the athlete follows top to bottom without choosing anything. Columns are fixed:

`# | Exercise | Reps or hold | Rounds | Time`

- `#` is the order. Supersets share a number with a letter (2a, 2b).
- `Reps or hold` states reps per side where unilateral, tempo if it matters, and the load as RPE or reps in reserve.
- `Rounds` is sets or circuit rounds. `Time` is the block's total minutes including rest; the column sums to the session length.
- One exercise per row; no "or" options inside the table. Alternatives go on the week page's single alternative line.
- On the week page each exercise also gets a card. **The rule, everywhere:** two photos (start and end position) when the surface can fetch and show them; otherwise a **text card** with one or two form cues in `cue`. A text card is a complete card, never a blocker: the week page ships with it, and the photos are added the next session that can fetch them. The photo check is part of the week page ritual (`../rituals.md`).

## Exercise photos

Photos come from free-exercise-db (github.com/yuhonas/free-exercise-db, Unlicense, so free to copy), two per exercise: start and end position. They are stored in the athlete's workspace, never in the skill folder. In workspace mode, from the workspace root:

1. **Find the id:** `python3 -I <skill>/scripts/exercise_images.py search split squat`. Pick the closest match; name the substitute in the plan name when it is not exact ("Pogo hops (closest: rope jumping)").
2. **Download:** `python3 -I <skill>/scripts/exercise_images.py add <id> --name "Split squat"` saves both photos under `data/strength/images/<id>/` and regenerates `data/strength/exercise-library.md` (also on demand: `exercise_images.py library`).
3. **Link:** set each exercise's `ref` in `week.json` to its id, then `python3 -I <skill>/scripts/exercise_images.py check data/plans/weeks/YYYY-Www.json --fill` writes the `images` paths and lists what is still missing (exit 1). Render with `week_page.py`, which embeds the photos (above 500 KB of photos it links them instead, and says so).

When the program changes, add the new exercises' photos in the same session.

**No network** (Gemini web, the Claude API sandbox, an offline laptop): the script says so and exits 3. The exercise goes on the page as a text card (the rule above); tell the athlete photos follow next session, and add them then. Chat surfaces: the week page carries no photos; each exercise is a text card with its cue and, when it has a `ref`, a link to its hosted photo (`https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/exercises/<id>/0.jpg`, per the database's README). `week_page.py --artifact` and `--markdown` write those cards and links; without code, write them by hand (`../rituals.md`, Week page).

**Example: minimum-dose legs, 25 min**

| # | Exercise | Reps or hold | Rounds | Time |
|---|---|---|---|---|
| 1 | Pogo hops | 20 contacts | 2 | 3 min |
| 2a | Bulgarian split squat (dumbbells), 3 s down | 5 / side at RPE 8 | 3 | 8 min |
| 2b | Single-leg calf raise (weighted), 2 s pause at top | 8 / side at RPE 8 | 3 | (in 2a) |
| 3a | Single-leg Romanian deadlift (dumbbell) | 6 / side at RPE 7-8 | 3 | 8 min |
| 3b | Side plank | 30 s / side | 3 | (in 3a) |
| 4 | Calf and hip-flexor stretch | 45 s / side | 1 | 3 min |
| | | | | **25 min** (incl. 3 min ramp-up sets before 2a) |

**Example: plyometric block, early progression (before strength, after a warm-up)**

| # | Exercise | Reps or hold | Rounds | Time |
|---|---|---|---|---|
| 1 | Ankle skips | 20 m | 2 | 2 min |
| 2 | Pogo hops, stiff ankles | 15 contacts | 3 | 3 min |
| 3 | Low bounds, stick the landing | 6 / leg | 2 | 3 min |
| 4 | Lateral line hops | 10 contacts | 2 | 2 min |
| | | **~74 contacts** | | **10 min** |

Progress the plyo block by swapping row 3 for hurdle hops, then drop jumps from a low box, keeping total contacts within the band.
