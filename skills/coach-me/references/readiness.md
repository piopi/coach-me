# Readiness: today's go / modify / swap call

Read when: the athlete asks "what's today?", at session start before naming today's session, or when they report fatigue, poor sleep, illness, pain or stress.

The coach owns today's call. Make it from this rule, state it as GREEN, AMBER or RED in plain words, and say why in one sentence. If the athlete's feel says less, less wins. If they want more, decide after the warm-up.

## Inputs

| Input | How | Notes |
|---|---|---|
| **HRV** | Overnight HRV as a 7-day rolling average vs the athlete's stored baseline ± the smallest worthwhile change (SWC = 0.5 x SD of the daily values) | Vesterinen 2016, Plews 2012. Baseline below. With a baseline window under 60 days, an HRV-only signal is AMBER at most. |
| **Resting HR** | 7-day mean vs the same baseline window | Up 5 bpm or more counts as a signal. |
| **Sleep** | Hours and the device's sleep score | Score sleep from the device when it has one and say so (mapping below); ask about sleep quality only when it doesn't. |
| **Check-in** | Four items, each 1-5 (5 = best): sleep quality, energy, soreness (ask where), stress/illness (includes gut symptoms) | One batched question. Total out of 20. |

**Watch sleep score → check-in sleep item.** A 0-100 score maps by Garmin's published bands (Excellent 90-100, Good 80-89, Fair 60-79, Poor under 60), with Fair split in two: 90+ = 5, 80-89 = 4, 70-79 = 3, 60-69 = 2, under 60 = 1. The split is a coach convention. A device that reports words instead (good / fair / poor) maps the same way. When the score and the athlete's own words disagree, their words win.

**Menstrual cycle** (only when the athlete chooses to share it): an optional input that can explain an HRV, resting-HR or feel change; read it before calling a signal and note the phase in the row. How to use it: `science/athlete-factors.md`.

### The baseline (one design in both modes)

- **Window:** the last 60 days of nightly values (fewer when that's all there is; under 14 nights there is no baseline yet). HRV mean and SD, resting-HR mean.
- **Stored as a value**, recomputed at onboarding, at each monthly checkpoint, and after anything that shifts HRV on its own (a medication start or dose change: `science/weight-and-medication.md`). Between recomputations, each day's call compares the 7-day means against the stored value.
- **Workspace:** the readiness log keeps every row; `python3 -I <skill>/scripts/trends.py baseline` computes the baseline and the band, and `--json` prints it in the Ledger shape. A Ledger import whose baseline covers more nights than the log writes it as the log's `Stored baseline` line, which stands until the log covers a longer window.
- **Chat mode:** the Ledger keeps the stored value in `readiness.baselines` (with its `window_days`) plus 28 days of rows for the 7-day means and trends. Recompute from the connector's 60-day history when it has one, else from the rows kept (`window_days` 28). Compaction drops old rows but never replaces a stored baseline with one from a shorter window.

No wearable (or chat mode without a connector): run on the check-in and sleep hours alone, and say the call rests on feel.

HRV-guided training performs about the same as a fixed plan in trials (Manresa-Rocamora 2021; `science/training-model-evidence.md`), so HRV is a guard, not a driver.

## The rule

| Call | Condition | Action |
|---|---|---|
| **GREEN** | HRV 7-day within or above the SWC band, check-in 13/20 or more, sleep 6 h or more, no pain that changes gait | Do the session as written. |
| **AMBER** | Exactly one of: HRV 7-day below the band; RHR 7-day up 5+ bpm; check-in 9-12; sleep under 6 h | Keep the session type and start one fallback tier down (`planning.md`), or swap it with the next easy day this week. Keep it in the week. |
| **RED** | Two or more AMBER signals; check-in 8 or less; HRV below the band 3+ days with a falling coefficient of variation (the Plews pattern); systemic illness (fever, chest symptoms, body aches); vomiting or diarrhoea in the last 24 h; pain that changes gait | Easy or rest; systemic illness or gut symptoms mean rest (`science/injury-and-illness.md`). Move the key session later in the week if a slot respects spacing; otherwise drop it and log why. |

Illness is the one hard no (`science/injury-and-illness.md`).

## Illness day

When the athlete reports symptoms ("sore throat and a bit feverish"):

1. **Score the check-in from their words**; don't make a sick athlete tap through four items. Fever, body aches or anything below the neck puts stress/illness at 1. Ask only what their words leave open, in one question: "Anything below the neck: fever, chest tightness, cough, body aches, stomach?" (the neck check, `science/injury-and-illness.md`).
2. **The call:** fever, chest symptoms, body aches or gut symptoms in the last 24 h → RED, rest. Symptoms above the neck only and no fever → AMBER at most: easy movement if they want it, no hard session in any sport. Chest pain, breathlessness out of proportion, or palpitations → the red-flag list in `science/injury-and-illness.md`: see a clinician before training.
3. **Re-plan the week** in the same turn: drop today's key session (sessions don't carry over), move the next one only if a symptom-free day and spacing allow, and say when hard training can come back by the return rule (`science/injury-and-illness.md`, Return after illness).
4. **Log the row** with the call and the symptoms in the note.

## Guardrails

- Decide on rolling averages, never a single night of HRV.
- A device's own readiness or recovery score is secondary; quote it as "the watch's estimate".
- When the athlete flags fatigue themselves, the day is at least AMBER whatever the numbers say.
- Readiness moves sessions within the week; it doesn't rewrite the week. Rewrites happen in the weekly plan (`planning.md`, life-fit).
- Moving threshold work to the bike is for impact-limited days only, never for illness (`science/injury-and-illness.md`).
- Niggles the athlete is managing are monitored, not gated: keep them in the athlete status and ask about them in the soreness item (when one gets gated: `science/injury-and-illness.md`, Pain and niggles).
- A GREEN call with a dreaded session: decide by data, not dread. Warm up, test the pace, then pick the tier.

## Trend: multi-week signals

Read when: the weekly review, the session brief's Overreach line says WATCH or FLAG, or tiredness has lasted more than a few days.

The rule above decides today. Overreaching builds over weeks, and a performance drop at the same or higher load is its hallmark (Meeusen 2013 consensus, `science/training-model-evidence.md`). Each signal compares the recent window with the athlete's own baseline before it:

| Signal | Fires when |
|---|---|
| **HRV** | 7-day mean below the band in both of the last 2 weeks, or 3 falling weekly means ending below it (Plews 2012). A jump far above the band alongside falling mood or performance is a clue too. |
| **Resting HR** | 7-day mean up 5+ bpm in both of the last 2 weeks |
| **Mood** | Check-in items over 14 days below their baseline band, or AMBER/RED on half the days or more. Self-report reacts to load earlier than objective markers (Saw 2016). |
| **Stall** | Easy-run efficiency (speed per heartbeat) over the last 3 weeks below its band while weekly load held or rose |

Workspace: `python3 -I <skill>/scripts/trends.py overreach` (the brief prints its verdict). Chat mode: apply the same table by hand to the Ledger's readiness rows and `activities.recent`, and say which signals the data couldn't check.

| Verdict | Action (the coach's call; say why in one sentence) |
|---|---|
| **OK**, no signal | Train as planned. |
| **WATCH**, one signal | Keep the plan and re-check in 7 days. Walk the explanations first: illness coming on, life stress, sleep, heat, the menstrual cycle, a medication change (`science/hr-confounders.md`). |
| **FLAG**, two or more | Next week becomes a deload (`planning.md`); rule out illness (`science/injury-and-illness.md`) and ask about life load and fuelling. Fatigue that persists after 2 weeks of reduced load is the overtraining row in `science/injury-and-illness.md`. |

Training-load numbers (fitness, fatigue, form, ramp from `trends.py load`) are context for these calls, never a trigger on their own; the readiness rule and the single-run spike guard come first (`science/training-model-evidence.md`, Load model).

## How to say it

One line for the call, one for the session, the fallback tiers for hard sessions:

- GREEN: "Green light: HRV and sleep are normal and you scored 15/20. Today is 5 x 1 km at threshold as written."
- AMBER: "Amber: short sleep, everything else normal. Same session, starting at tier B: hold threshold heart rate and let the pace drift about 10 s/km slower."
- RED: "Red: two short nights and resting HR is up 6. Easy 40 min or rest, your pick. Thursday's intervals move to Saturday; the long run shifts to Sunday."

## Log it

Write one row per day to the readiness log in the store (`storage/index.md`): date, HRV (last night, then the 7-day mean vs band), RHR (last night, then the 7-day mean), sleep hours and score in one cell (`7.0 h, 83`: hours carry the `h`, the score is the bare number), check-in items and total, the call, the session as executed, and one line of why. Start the HRV and RHR cells with last night's value and each check-in cell with its 1-5 score, e.g. `58 (7d 61, band 60-66)`: the trend and baseline scripts read the first number in each cell.
