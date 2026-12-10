# Zones and Tests

Read when: building or re-anchoring an athlete's zones (with or without HR), publishing any pace/HR/power target, counting what is hard in the intensity split, scheduling or scoring a test, or updating the progress board.

The athlete's zone table lives in the store (one table, one home; `../storage/index.md`). This file is how to build, check and re-anchor it. Never restate an athlete's zone numbers anywhere else.

## Running HR zones: heart-rate reserve

HR is the anchor; pace and RPE are cross-checks. Boundaries use heart-rate reserve (Karvonen):

```
HRR      = HRmax − RHR
boundary = RHR + %HRR × HRR
```

Store each boundary as **%HRR** (the portable value) and recompute bpm whenever RHR moves. `python3 -I <skill>/scripts/paces.py zones --max-hr N --rest-hr N [--lt1 N] [--lthr N]` computes the table from the template below, using LT1 as the Z2 ceiling and checking LTHR against the threshold band when given. It prints the zone table in the store's shape (`Zone | Plain words | HR (bpm) | Pace (/km) | Power (W) | Swim (/100m)`, open ends as `<= N` and `>= N`), so it pastes as is.

### Anchors (all from the athlete's data)

| Anchor | How to get it |
|---|---|
| **HRmax** | Highest reliable HR in races or max tests (not a spike or cadence lock). A race finish usually sits 0-3 bpm under true max. Never 220 − age when data exists. |
| **RHR** | 7-day mean of overnight/morning resting HR from the device. |
| **LT2 / LTHR** | Friel method: average HR over the last 20 min of a 30-min solo all-out time trial (or the last 20 min of a flat 10k race). Cross-check: the athlete cannot have LTHR below the HR they held for a 100+ min race. |
| **LT1 (aerobic threshold)** | Decoupling breakpoint on steady, flat, outdoor runs of ~60+ min: the highest HR band where runs still decouple < 5% (first vs second half pace:HR). Needs many runs; report the uncertainty. |

### Zone names (canonical)

| Zone | Plain words | Use | Example starting %HRR |
|---|---|---|---|
| **Z1 Recovery** | very easy, could chat forever | recovery runs, warm-up, cool-down | ≤ ~58% |
| **Z2 Easy** | easy, chatty; ceiling = LT1 | the bulk of volume, long runs | ~59% to LT1 (~69%) |
| **Z3 Steady / marathon** | comfortably steady, short sentences | general aerobic, marathon-pace blocks | LT1 to ~79% |
| **Z4a Sub-threshold** | controlled hard, 1-2 reps left | Norwegian-style sub-threshold reps | ~80-85% |
| **Z4b Threshold (LT2)** | hard, sustainable ~1 h racing | continuous threshold, 10k-specific | ~86-88% (around LT2) |
| **Z5 VO2 / speed** | very hard, few words | 1 km reps, 400s, VO2 work | above ~88% |

The %HRR column is an **example starting template taken from one athlete's derived anchors**, not a law. Re-derive every boundary from the athlete's own HRmax, RHR, LT1 and LT2 as soon as the data exists, and say which boundaries are still template values.

### Rules for using HR

- **Short reps (≤ 6 min): prescribe by pace**, check HR on the last rep only. HR lags 1-2 min, so a threshold-pace rep can average a sub-threshold HR.
- **Longer sub-threshold reps:** apply the HR ceiling to the second half of each rep; let pace give before HR does (drift is expected, Talsnes 2024).
- **Easy, recovery and social runs:** prescribe by feel (RPE 3-4, talk test); read HR afterwards as analysis.
- **Long runs:** soft target, judged by decoupling (first vs last third of the steady running): under ~5% normal; 5-10% check fueling, heat, pace; over 10% ease off and find the cause. The 5% line is Friel's coaching convention, not a research threshold: recalibrate from the athlete's own long-run history after 3-4 instances.

## What counts as hard: the intensity split

The one definition every method, the weekly review and `trends.py` use. The line is **LT1, the Z2 ceiling**:

| Side | Canonical zones | Fitzgerald 80/20 zones | Seiler three-zone (polarized) |
|---|---|---|---|
| Low (the "80") | Z1-Z2 | Zones 1-2 | Zone 1 |
| Moderate-or-harder (the "20") | Z3, Z4a, Z4b, Z5 | Zones X, 3, Y, 4, 5 | Zone 2 (Z3-Z4a) + Zone 3 (Z4b-Z5) |

- **The 80/20 rule counts everything above LT1 as hard**: steady and marathon-pace blocks, tempo, cruise intervals, sub-threshold and threshold reps sit in the 20% with VO2 and speed work. That is Fitzgerald's split (80% of time in his Zones 1-2, 20% in Zones 3-5; *80/20 Running*), and the moderate-or-harder share `trends.py` reports (boundary `--lt1-hr`, default the Z2 ceiling of the zone table).
- **Polarized** is the same hard side split in two: between the thresholds (Seiler's Zone 2, canonical Z3-Z4a) and above LT2 (Zone 3, Z4b-Z5), with the between-thresholds share kept small. Apply that sub-split only when the athlete's method is strict polarized (`../methods/80-20.md`, Intensity distribution); every other method reads the two-row split above.
- Steady minutes inside an easy run count on the hard side as time, without making the day a hard day (`../planning.md` section 3).
- **Goal race pace sits on the hard side.** Marathon pace is canonical Z3 (the zone table). Half-marathon pace sits just below LT2: threshold is roughly the effort an athlete can race for about an hour (Daniels' T pace; Z4b above), and a half takes most amateurs longer, so their HM pace is a little slower than threshold, at the top of Z4a. Both count as moderate-or-harder time, and under strict polarized both fall in the between-thresholds share (Seiler's Zone 2).
- **Strict polarized and race-specific work.** As the race nears (the peak / specific block, `../planning.md` section 2), HM or MP work is allowed for a half, marathon or long-course goal: it is the race's own pace, not drift. Count it on the hard side and in the between-thresholds share, which rises above its base target for those weeks (coach convention); say so in the monthly audit rather than flag it. It takes a quality slot, never a third hard day: race-pace segments inside the long run (the last part at goal pace), or one of the two quality sessions becomes race-pace reps while the other stays above-LT2 work (`../methods/80-20.md`, Intensity distribution).

## Running paces

Pace columns come from a **recent outdoor race or test**, computed, never recalled. Workspace and any surface with code: `python3 -I <skill>/scripts/paces.py` computes all of this (`vdot` for VDOT, equivalents and Daniels paces; `riegel`; `threshold`; `goal` for a % of goal pace table; `zones` for the HRR table; `sanity` for the check below). The formulas follow, for surfaces without code.

- **Daniels VDOT** (Daniels-Gilbert equations):
  - VO2 = −4.60 + 0.182258·v + 0.000104·v² (v in m/min)
  - %VO2max = 0.8 + 0.1894393·e^(−0.012778·t) + 0.2989558·e^(−0.1932605·t) (t in min)
  - VDOT = VO2 / %VO2max
  Derive E / M / T / I / R paces from the VDOT with the formula or Daniels' tables in a script. Treadmill races overstate outdoor fitness: plan from outdoor results.
- **Threshold from Riegel** (pace sustainable ~60 min; `paces.py threshold` gives it beside VDOT T and their gap):
  - d60 = D × (60 / t)^(1/1.06) (D in km, t in min); threshold pace = 60 / d60 min/km.
  - Example: 10K in 46:00 → d60 ≈ 12.85 km → threshold ≈ 4:40/km.
- **Threshold from a 5k:** threshold speed = 5k speed × 0.935.
- **Race equivalents** (Riegel, t2 = t1 × (d2/d1)^1.06): `paces.py riegel --race DIST TIME --to DIST`.
- **Percent bands are % of speed, not pace.** Convert pace → speed (60 / pace), multiply, convert back. Sub-threshold bands as % of threshold speed: 90-94% low, 95-97% mid, 98-100% high. A % of goal pace table: `paces.py goal --time TIME --dist DIST`.
- **Marathon conversion is poor for many recreational runners** (Vickers & Vertosick 2016): use VDOT for training paces, not as the marathon target-setter.

### VDOT by hand (no code)

Find the row whose race time is closest to the athlete's recent outdoor race and read across; between rows, interpolate. Every value is `paces.py vdot` output for the 5 km time shown (Daniels-Gilbert equations; E at 62-70%, T at 88%, I at 97.5% of VDOT, calibrated against Daniels' *Running Formula* tables). E is a ceiling, not a target: easy runs still go by feel.

| VDOT | 5 km | 10 km | Half | Marathon | E pace /km | T pace /km | I pace /km |
|---|---|---|---|---|---|---|---|
| 30 | 30:41 | 1:03:49 | 2:21:18 | 4:49:50 | 7:39-8:23 | 6:24 | 5:54 |
| 35 | 26:59 | 56:03 | 2:04:15 | 4:16:10 | 6:47-7:28 | 5:40 | 5:13 |
| 40 | 24:06 | 50:00 | 1:50:53 | 3:49:35 | 6:07-6:43 | 5:06 | 4:41 |
| 45 | 21:49 | 45:14 | 1:40:16 | 3:28:20 | 5:34-6:08 | 4:38 | 4:16 |
| 50 | 19:56 | 41:20 | 1:31:31 | 3:10:40 | 5:07-5:38 | 4:15 | 3:55 |
| 55 | 18:22 | 38:05 | 1:24:15 | 2:55:53 | 4:44-5:13 | 3:56 | 3:37 |
| 60 | 17:03 | 35:22 | 1:18:10 | 2:43:25 | 4:25-4:52 | 3:40 | 3:23 |
| 65 | 15:55 | 33:03 | 1:12:56 | 2:32:39 | 4:08-4:34 | 3:26 | 3:10 |
| 70 | 14:56 | 31:02 | 1:08:25 | 2:23:17 | 3:54-4:18 | 3:14 | 2:59 |

The marathon column carries the conversion caveat above.

## Pace-only athletes (no HR)

No HR source (no strap, no watch HR, or wrist HR they don't trust): the athlete's zone table is built from pace, RPE and the talk test, and its HR column reads `n/a`.

1. **Anchor:** a recent outdoor race or time trial (feel-only athletes get one as their first checkpoint, `../onboarding.md`, Feel-only mode). `python3 -I <skill>/scripts/paces.py zones --pace-only --race DIST TIME` prints the table in the store's zone-table shape with an RPE column after Pace; paste it as is, and write `pace` as the anchor type with the race as its source.
2. **By hand:** Z2 = Daniels E pace (VDOT table above); Z4b = threshold (T) pace to 97.5% of T speed; Z4a = 95-97.5% of T speed (the sub-threshold bands in Running paces); Z3 between Z4a and E; Z1 slower than E; Z5 faster than T. Run the pace sanity check.
3. **RPE per zone** (1-10 scale, each zone's plain words are the talk test). Easy at RPE 3-4 and sub-threshold at about 6-7 are the targets `../planning.md` uses; the other rows are a coach convention spaced on the same scale:

   | Zone | RPE |
   |---|---|
   | Z1 Recovery | 2-3 |
   | Z2 Easy | 3-4 |
   | Z3 Steady / marathon | 5-6 |
   | Z4a Sub-threshold | 6-7 |
   | Z4b Threshold (LT2) | 7-8 |
   | Z5 VO2 / speed | 9-10 |

4. **Prescribing:** easy, recovery and long runs by RPE and the talk test, the Z2 pace as a ceiling; quality sessions by pace with the RPE as the check. Re-anchor at every race or time trial (Re-anchoring, below). HR-based checks (decoupling, the fixed submax test) wait for an HR source; use the same-pace RPE on a fixed route as the aerobic marker meanwhile.
5. **When HR arrives:** rebuild with `paces.py zones --max-hr N --rest-hr N`, keep the pace column, and log the re-anchor.

## Bike: FTP and power zones

- **FTP test:** 20-min all-out × 0.95, or a ramp test (use the platform's formula). Retest every 4-6 weeks in a bike-focused block.
- **Zones as % FTP** (5-zone): Z1 recovery < 55%; Z2 endurance 55-75%; **sweet spot 88-93%**; threshold 95-105%; VO2 > 105%.
- No power meter: HR zones from a bike-specific LTHR (bike LTHR usually sits below running LTHR; test it, don't assume).

## Swim: CSS

- **Test:** 400 m and 200 m all-out from a push start, well rested, same session (400 first, full recovery).
- **CSS speed** = (400 − 200) / (t400 − t200) m/s; **CSS pace per 100 m** = (t400 − t200) / 2.
- Retest every 4-6 weeks, at the end of a recovery week (Swim Smooth).

## Pace sanity check (before anything ships)

Run this before a zone table, a week page or a prescription with paces is shown:

1. **Monotonic:** paces get faster zone by zone. Any overlap or inversion is a bug.
2. **Threshold agrees** with a race-based VDOT T-pace, a Riegel/5k estimate, or the device's threshold estimate. Disagreement beyond ~5 s/km needs an explanation.
3. **Source quality:** prefer race- and test-derived paces over pooled HR-speed fits. A pooled fit over fatigued post-race runs once put an athlete's steady pace roughly a minute per km slower than reality; the athlete caught it.
4. **Conditions:** heat shifts pace, not the HR zones (same HR, slower pace in summer). Treadmill watch pace is often wrong; the real pace is in the activity notes or the treadmill display.
5. **Feel check:** easy pace should match what the athlete calls easy.

If the checks disagree, fix the table before anyone sees it, and write what changed to the store.

**When easy pace fails the feel check.** Easy pace is a ceiling, not a target: easy runs slower than the band (trails, heat, a recovery day) are fine. The check fails when their logged easy runs are more than 10 s/km faster than the computed band's fast end; up to 10 s/km is a tolerance for GPS and day-to-day noise (a coach convention, not a research number), and `paces.py sanity` applies the same tolerance. Then prescribe easy, recovery and long runs by RPE 3-4 and the talk test with an HR cap at the Z2 ceiling (RPE alone when there's no HR), read pace afterwards, and check the anchor: an old race, a treadmill or downhill course, or a hot race day understates their fitness, or the easy runs aren't easy. HR under the cap at those paces means the band is wrong: re-test and rebuild it. `paces.py sanity --logged-easy LO-HI` runs this check and prints the fallback.

## Re-anchoring

| Trigger | Action |
|---|---|
| Monthly checkpoint (deload week) | Recompute RHR, HRV baselines and boundaries; refresh pace columns from the latest test or race |
| Medication start/dose change or fast weight change shifting HR | Every 2-3 weeks: fixed submax test (same route or treadmill, same pace steps, same time of day, same post-dose day, similar temperature); if HR at a fixed easy pace rises by D bpm while other markers are flat or better, raise Z1-Z3 caps by D (cap the adjustment, e.g. +8) and leave LT2, Z4a-Z5 unless a threshold test moves them; prescribe Z4a-Z5 by pace meanwhile. See `weight-and-medication.md` |
| Any 5k/10k TT or race | Re-verify LT2; change it if it differs by ≥ 3 bpm |
| Steady runs at the Z2 ceiling decouple > 5% twice in a row | Lower the Z2 ceiling (LT1) by 3 bpm |
| HRmax exceeded in a race/test | Raise HRmax, recompute |

Weight loss changes **paces**, not HR anchors. Log every re-anchor (date, inputs, old → new) with the zone table.

## Test battery and the progress board

The progress board (in the store) shows proof of fitness against the athlete's own history. Each marker carries protocol, noise band, baseline, last, best, trend, next test date.

| Marker | Protocol | Starting noise band | Cadence |
|---|---|---|---|
| Aerobic marker | Fixed submax test (HR at fixed pace + RPE), fixed conditions | ±6 s/km pace-equivalent or ±3 bpm | Every 2-4 weeks (doubles as re-anchor) |
| Lineage HR response | Avg HR on a set rep of each anchor session at the same pace | ±3 bpm | Every instance |
| Long-run durability | HR:pace decoupling, first vs last third of steady running; late race-pace segment vs last instance | ±2 percentage points | Each long run |
| 5 km / 10 km / HM | Time trial or race, all-out | ±1% | Monthly rotation; races replace the TT |
| Bike FTP | 20-min × 0.95 or ramp | ±3% | Monthly rotation (when bike is on) |
| Swim CSS | 400/200 TT | ±2 s/100 m | Monthly rotation (when swim is on) |
| Body mass (only if the athlete tracks it) | 7-day average of morning weigh-ins | ±0.7 kg | Weekly |
| Volume, consistency, moderate-or-harder share | Device data; key sessions done ÷ planned | — | Weekly / monthly |

Noise bands are starting values; recalibrate from the athlete's first 4-6 weeks of repeated tests. Tests replace a quality session, sit in recovery weeks when possible, never in a taper, and multi-sport tests are staggered across weeks.

**Regression rule.** A marker has regressed only when **two consecutive tests fall outside its noise band in the bad direction with no confound** (illness, heat, sleep < 6 h, medication change, travel). Anything else is noise: say so plainly.
