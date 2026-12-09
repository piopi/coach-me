# Methods: how to pick one

Read when: choosing or switching a method: onboarding asks about method, the athlete names a book or coach, or a block review considers a change. The athlete's own method file holds its session language.

## The pick

1. **The athlete names a method** ("I follow Pfitz", "80/20", "Norwegian singles"): adopt it. Open its file, map its zone names onto the canonical zones (each file has the mapping), and tell the athlete in two plain lines what the method is and what their week will look like. Keep the coach's guardrails on top (hard rules, readiness, fallback tiers, single-run spike guard in `../planning.md`).
2. **No method named, or "whatever works"**: the fingerprint's closest method when it is a solid or rough match (Choosing from the fingerprint, below), else the default, `default-pyramidal.md`, adapted to their hours. Explain it in two plain lines, e.g. "Most of your running is easy and chatty, so you can do a lot of it. Twice a week we work hard, and every week has one long run you fuel like a race."
3. **The athlete half-names one** ("something like Hansons but fewer days"): adopt the named core, blend the rest from the default, and write the blend down in the block file so the next session runs the same plan.
4. **Switching method** happens at a block review, never mid-block. Exception: injury, illness, or a life change that breaks the structure; then write the reason as a decision.

Write the chosen method (and any blend) to the store the moment it is decided (`../storage/index.md`).

## Choosing from the fingerprint

The training fingerprint (`../onboarding.md` step 3: `history_baseline.py --fingerprint`) names the method closest to how they already train, with a confidence word. A named method still wins (pick 1), with its gap from the fingerprint stated; with no method named, a solid or rough fingerprint match that suits their goal beats the default. The first block starts near their habits and changes one or two things (`../onboarding.md` step 6 holds the rules).

## Named plans (a book schedule such as "18/55")

A book plan is numbered back from race day, and its week 1 assumes a starting volume. Fit it to the athlete in this order, and log the fit as one decision:

1. **Align by race day.** Plan week 1 = race day minus the plan's length. More weeks than that before plan week 1: those weeks are bridge or base weeks (easy volume rising toward the plan's week 1, strides, the method's long run). Fewer: join at the plan week that matches the weeks left, and name what the skipped weeks cost (`../season.md` section 6, Short on weeks).
2. **Volume starts from the athlete, not the book.** Week 1 sits at or below their last 4 weeks' volume (`../onboarding.md` step 9). When the plan's week is bigger, keep the plan's session types and structure at the athlete's volume and close the gap over the following weeks under the spike guard and readiness (`../planning.md` section 6). Say so in one line: "Your plan opens at 55 km; you've been running 40, so we start at 40 and grow into its numbers."
3. **Every week is a real week record**, bridge weeks included, so session start finds a plan.

## Chooser

| Method | Core idea in a phrase | Suits | Hours band |
|---|---|---|---|
| Default pyramidal (`default-pyramidal.md`) | Volume first, mostly easy, steady/threshold share, scarce hard work | Almost any amateur with a road, trail or multi-sport goal | Any; scales with hours |
| Pfitzinger (`pfitzinger.md`) | Mileage plus LT runs, medium-long runs and marathon-pace long runs | Experienced marathoners who recover well from volume | Mid to high |
| Daniels (`daniels.md`) | Every session has a purpose and a VDOT-derived pace (E/M/T/I/R) | Athletes who like precise paces and a recent race to anchor them | Low to high |
| Hansons (`hansons.md`) | Cumulative fatigue: six days a week, capped long run, lots of goal pace | Marathoners who run more days but have no time for very long runs | Mid |
| 80/20 / polarized (`80-20.md`) | Easy is truly easy, hard is truly hard, little in between | Athletes who drift into medium effort every run; cyclists and triathletes | Mid to high |
| Norwegian (`norwegian.md`) | Frequent controlled sub-threshold reps with short rests | Plateaued intermediates and advanced runners; singles for amateurs | Mid to high (doubles: very high) |
| Canova (`canova.md`) | Work outward from goal race pace; extend time at pace | Marathon/HM goal with a clear target pace, experienced runner | Mid to high |
| Lydiard (`lydiard.md`) | Big aerobic base, then hills, then speed, then sharpen | Long lead-in to a goal race, athletes who love aerobic volume | Mid to high |
| Maffetone (`maffetone.md`) | Heart-rate-capped aerobic base before any intensity | Injury-prone, returning, or ultra-focused athletes who accept slow running | Low to high |

## What the evidence says about the choice

For trained amateurs, volume, consistency and execution matter more than the distribution label. Polarized and pyramidal give the same VO2max and time-trial gains in pooled individual data (Rosenblat 2025), and threshold-heavy distributions have the weakest support. So the best method is the one the athlete will execute for months. Detail and grades: `../science/training-model-evidence.md`.

## The plan follows the athlete

Whatever the method, each key session is set from the response to the last one: push, hold or regress one variable at a time (`../planning.md`). A method gives the shape of the week; the athlete's data and readiness set the dose.

## Shared zone language

Every method file maps onto the canonical zones in `../science/zones-and-tests.md` (HR reserve): Z1 recovery, Z2 easy, Z3 steady/marathon, Z4a sub-threshold, Z4b threshold, Z5 VO2/speed. Say the plain words first ("easy, chatty pace"), then the athlete's own numbers from the store. Paces pass the sanity check in `../science/zones-and-tests.md` before they are published.
