# Planning: block, week, session

Read when: building or reviewing a block, planning a week, prescribing a session, progressing volume, placing a deload, giving fallback tiers, or re-shuffling a week that broke.

Sections: 1 Hierarchy · 2 Blocks · 3 Weekly structure · 4 Sessions · 5 Anchor lineages and push/hold/regress · 6 Volume progression · 7 Deloads · 8 Fallback tiers · 9 Life-fit planning · 10 Self-prescribed and social sessions.

The method (`methods/index.md`) sets the intensity mix and signature sessions. This file sets how any method is laid out in time. **The plan follows the athlete**: each key session is set from the response to the last one.

**Plan with what works for this athlete.** The card's What works for me (from `trends.py compliance` and `response`) places and doses sessions alongside the method. When a bullet and the method disagree ("misses Wednesday intervals" against a Wednesday VO2 slot), say so in one line and propose a time-boxed test: the change, the metric, the weeks, the date you will read it.

## 1. Hierarchy

| Level | Holds | Lives in the store as |
|---|---|---|
| **Season** | Every race with priority (A/B/C) and Dream / Target / Floor (`character.md`), blocks in order, each block's purpose and exit criteria, transitions and the off-season (`season.md`) | season plan, race records |
| **Block** | 4-12 weeks with one purpose; weekly template; 2-3 anchor lineages; development slots; exit criteria; end date | current block |
| **Week** | The confirmed week: sessions by day, variant (full / busy / crashed), life-load score, watch workout IDs, planned vs done | week record |
| **Session** | Warm-up, main set with targets, cool-down, RPE, what success means today, fallback tiers | inside the week |

See `storage/index.md` for where each lives in workspace and chat mode.

## 2. Blocks

**Phases** (practitioner convention):

| Phase | Purpose | Typical length |
|---|---|---|
| Base | Aerobic volume, consistency, strength, speed kept as strides | 6-12 weeks |
| Build | Race-relevant quality progresses; volume climbs | 4-8 weeks |
| Peak / specific | Race-pace work, race simulations; highest volume sits here, not in build | 2-3 weeks |
| Taper | Volume down, intensity kept short and sharp | 1-3 weeks by event (`sports/road-running.md`, `sports/triathlon.md`) |
| Bridge | Sport-emphasis change between peaks (run → triathlon, road → trail): the new sport's volume and skills come in, the old one drops to maintenance. Structured, with a week page and watch pushes | 3-6 weeks (`season.md` section 4) |
| Transition / off-season | Unstructured, mostly easy movement and other sports after an A race or the season's end; niggles treated; season review. No plan, no watch pushes | 2-4 weeks (`season.md` section 5) |

Race week, recovery after a race and the multi-race season: `racing.md` and `season.md`. Typical race-build lengths: 5k 8-10 weeks, 10k 10-12, half marathon 12-14, marathon 16-18, 70.3 16-20, Ironman 24-30 (practitioner convention).

**Every block file states:** purpose in one line; start and end dates; the weekly template; anchor lineages with their progression rule; development slots; exit criteria (what must be true to advance); the test that opens and closes it.

**Block review** (`rituals.md`) runs when the end date passes or an exit criterion is hit or failed. Score each criterion, then advance, extend or adjust, and write the next block. Coach from a stale block only after its review.

**Block ended but they kept training.** The review closes the old block at its planned end date, scores it with the weeks trained since included in the data, and the next block starts today: never backdated, never a restart of the old one. The next block keeps its end date when it serves a race and loses the weeks already spent (shorten its base or build, `season.md` section 6, Short on weeks); without a race, it runs its normal length from today.

**Cutting a block mid-way** (injury, illness, a race added or moved, a life change that breaks the structure): run the block review now with result `cut`, score the criteria as they stand, and start the block that fits the new situation today (a return-to-run block, a re-taper, a rebuild). Workspace: `workspace_tool.py close-block --result cut` (`rituals.md`, Block review).

**One emphasis at a time.** One primary sport or quality emphasis per block; other sports and qualities sit at maintenance (`sports/cycling.md`, `sports/swimming.md`).

## 3. Weekly structure

Place sessions in this order:

1. **Long run** first, on the day that fits the athlete's week; never the day after a hard session.
2. **Quality sessions** with at least one easy day between any two hard days. Speed the day before threshold has wrecked threshold sessions; avoid it.
3. **The day before the long run** is the easiest day of the week.
4. **Strength** by the placement rule in `sports/strength.md` (Placement): on a hard day after the run or 3+ h later, never the day before the long run or a key session; a capped weekday gets the 20-25 min minimum dose.
5. **Fixed social sessions** (club run, masters swim) as they are; they count as easy volume.
6. **Easy volume**, then bike/swim maintenance, then doubles, up to the time budget.

Rules:
- **Time caps count per day.** "60 min on weekdays" is all of that day's sessions together, unless the athlete said per session; onboarding asks once (`onboarding.md`, step 7) and the card's Preferences hold the answer beside the number (`schedule.max_weekday_minutes`). A day's sessions fit inside its cap, warm-up and strength included.
- **What counts as hard** in the method's intensity split: `science/zones-and-tests.md`, What counts as hard (everything above LT1).
- **Two quality sessions plus the long run** is the default quota for amateurs; a long run with race-pace work counts as one of the two. Three hard days a week at most.
- **One stimulus per quality session.** Combos and hybrids (reps from one protocol, recovery from another) overload athletes and fail.
- **Steady inside an easy run** (a few minutes of Z3, a fast finish, strides) counts as moderate time in the intensity mix, not as a hard day: it doesn't use a quality slot and doesn't break hard-day spacing. It becomes a quality session when the steady block is the session's purpose (a marathon-pace run, a tempo); then it takes a slot and the spacing rules. Keep it off the day before a key session or the long run.
- **Doubles** are fine (bike AM + run PM, easy run + strength or swim) except next to the long run, in deload or taper weeks, or when sick.
- **When something doesn't fit,** cut easy volume first, then bike intensity. Keep the anchors.
- **Missed session:** don't double up, don't make it up. Move a missed key session only if spacing still holds; otherwise drop it and log why (practitioner consensus: Pfitzinger, CTS, FIRST; no trials).

## 4. Sessions

Sessions come from `workouts/index.md`: invent a session only when the library has none, and say so to the athlete. A library id names the session's anchor lineage.

Every prescription includes:
- warm-up;
- main set with targets: quality, sub-threshold and long runs get zone-referenced HR and pace from the athlete's zones (`science/zones-and-tests.md`); easy, recovery and social runs get RPE 3-4 and the talk test only, with HR read afterwards as analysis;
- cool-down;
- target RPE;
- what success means today, in one line;
- fallback tiers for hard sessions (section 8);
- its label: **anchor** (and what it measures) or **development** (and what it builds).

**New formats:** before prescribing a format the athlete hasn't done, check rep count, recovery ratio and total quality volume against a published protocol. Fartlek reps scale with recovery: 1:1 work:recovery allows about 6-8 reps; 2:1 allows at most 5-6. A new format is a small step from one they have done.

**Sub-threshold** reps sit just below threshold with short recoveries and finish with one or two reps in the tank (RPE about 6-7); how to read HR in them: `science/zones-and-tests.md`, Rules for using HR.

**Variety:** check the last 2-3 weeks; development formats don't repeat two weeks running.

## 5. Anchor lineages and push/hold/regress

Separate two jobs so sessions feel fresh and progress stays visible:
- **Anchor lineages** (2-3 per block): the same session repeated every 1-2 weeks with one variable progressing, under comparable conditions (same route or treadmill), so the HR response to an identical session works as a fitness marker. Typical anchors: a sub-threshold set, a speed session, the long run.
- **Development slots** rotate formats from the method's session menu for the block's purpose and the athlete's other goals.

**Push / hold / regress** (one variable at a time, recorded in the lineage history in the block):

| Last instance | Next instance |
|---|---|
| GREEN day, on target, RPE 7 or less | **Push**: add a rep, lengthen reps, shorten recovery; long run: add late race-pace duration or fuel rate |
| On target, RPE 8+ | **Hold** |
| Missed on two GREEN days | **Regress** one step |
| Missed on an AMBER/RED day | Hold; the miss doesn't count |

Short speed reps (e.g. 400s) progress by more reps or shorter recovery, never by running them faster.

## 6. Volume progression

**Volume is the main lever** for amateurs: volume and long-run length predict marathon time (Fokkema 2020; Doherty 2020). Build toward the athlete's band and hold it.

**Single-run spike guard, not the 10% rule.**
- The weekly 10% rule didn't change injury rates in an RCT (20.8% vs 20.3%; Buist 2008).
- In 5,200 runners the injury signal was a single run more than about 10% longer than the longest run of the previous 30 days (HRR 1.64); the week-to-week ratio showed no association (Frandsen 2025).

So:
- Check every planned run against **110% of the longest run in the last 30 days**. Over it: flag once with the athlete's numbers and offer the safer variant (shorter, or split). Then it's their call.
- Weekly volume can climb faster when readiness is GREEN and the athlete's history shows they absorb it. Base the ramp on their history, not a textbook percentage.
- Coming back from a break, injury or illness: rebuild by the spike guard and readiness; the first week back is below the pre-break level.

**Week 1 with a new athlete.** Two cases, by where they are when they start with you:
- **New to this coach and not in a plan:** week 1 sits at or below their **last-4-weeks volume**, per sport: the total of the 28 days ending yesterday divided by 4, the mean `history_baseline.py --as-of <yesterday>` prints as "4 weeks" (with less history, it divides by the weeks there are and flags the window as short). Feel-only athletes: the sessions and longest run they told you (`onboarding.md`, Feel-only mode). This beats a named plan's bigger week 1 (`methods/index.md`, Named plans).
- **Already mid-plan** (`onboarding.md`, Already in a plan): continue their progression from their latest completed week, the plan's next step or that week's volume, not the 4-week mean, which would cut a build they are absorbing. The spike guard still checks every run, and a week that fails it changes and is said in one line.

Both cases keep the long-run share guideline below.
- Planning convention: the long run is usually no more than about 30-40% of weekly running volume; multi-sport athletes are the exception, where total hours count.

## 7. Deloads

- Every 3-4 weeks (a 4-week cycle: 3 load + 1 deload). Slow recoverers every 2nd-3rd week; fast recoverers every 4th-5th (practitioner convention).
- Cut running volume about 25-30%. Keep a small intensity dose (a shortened sub-threshold set, strides). Drop VO2 work and race-pace long runs.
- Strength: cut sets, keep load.
- Deeper deload (about 60% of the prior week, all easy) after illness, a crashed stretch, or a race.
- After a deload the next load week steps up from the last load week, not from the deload.
- Two weeks in a row at life load 4+ (section 9): bring the deload forward.
- The deload week hosts the monthly checkpoint and its tests (`rituals.md`). Tests replace a quality session, never add to one; stagger multi-sport tests across weeks; no tests in taper.

## 8. Fallback tiers

Give the tiers with every hard prescription, before the athlete starts. Each tier still produces a training stimulus; dropping a tier is a coaching decision, not a failure. Paces below are zone-relative; convert to the athlete's current numbers. Tiers are lettered A (as prescribed) to F; in `week.json` they are the integers 1-6 (1 = A), and the week page shows the letters.

**Long run with race-pace (MP) work** (prescribed example: a long run with a long continuous block at goal MP). Decide at the end of the warm-up: run the first part easy, test 1 km at MP, pick the tier from pace and HR.

| Tier | Trigger | Do | Still get |
|---|---|---|---|
| A | Legs good, HR in range at MP | As prescribed | Full race simulation |
| B | MP puts HR above the ceiling early | Same distance 5-10 s/km slower | Sustained MP-adjacent effort |
| C | Can't hold the continuous block | Split into 3 blocks with 1 km floats (about 90% of MP) | Same MP volume, structured |
| D | Legs heavy from the week | Alternating: 5-6 x 2 km at MP with 1 km floats | Most of the MP volume, proven format |
| E | Legs dead, still want a touch | Easy long run with 1 km at MP every 4-5 km | Pace reminders inside aerobic volume |
| F | Nothing there | Easy long run, shortened if needed | Aerobic endurance; still a long run |

**Threshold / sub-threshold** (prescribed example: 3 x 12 min at threshold, short jog). Give rep 1 at least 4 minutes before deciding; the body often takes 3-4 min to switch on.

| Tier | Trigger | Do | Still get |
|---|---|---|---|
| A | RPE 7-8, second-half HR under the ceiling | As prescribed | Full threshold stimulus |
| B | Target pace puts HR over the ceiling early | Hold threshold HR, let pace drift about 10 s/km slower | Same time at threshold effort |
| C | Can't hold the rep length | Shorter reps (3 x 10 or 4 x 8 min), same recovery | Nearly the same threshold time |
| D | Long reps feel impossible mentally | 6-8 x 1 km with 90 s jog | Same work, bite-sized |
| E | Threshold effort isn't there | Steady run (Z3) | Aerobic-threshold work |
| F | HR high at easy pace, or something hurts | Easy and home | Recovery; protects the next session |

**VO2max / speed** (prescribed example: 5 x 1000 m at VO2 pace, 3 min jog). If rep 1 is more than about 15 s/km off target with HR already near max, drop a tier immediately.

| Tier | Trigger | Do | Still get |
|---|---|---|---|
| A | On pace, HR recovering between reps | As prescribed | Full VO2 block |
| B | Pace fades on the last reps | Stop at 3-4 reps | Most of the VO2 time |
| C | Rep length feels too long | 6-8 x 800 m, slightly shorter recovery | Same VO2 time in shorter doses |
| D | Structured reps feel impossible | Fartlek with surges (e.g. Mona fartlek) | Quality and speed touches |
| E | Legs have nothing | Easy run with 6-8 x 100 m strides | Neuromuscular upkeep |

General:
1. Decide by data, not dread: warm up, test, then choose.
2. At most two tiers down in one session. At tier E/F the body is saying something; listen.
3. Log the tier executed. If an anchor keeps landing at tier C, the prescription is wrong; fix it.
4. Stopping for pain or illness is always right; no tier, log it.

Sessions without a table here (easy long runs, swims, rides, trail sessions) carry their tiers in their library entry (`workouts/index.md`), strength in `sports/strength.md`, all copied into the athlete's workout bank, on the same pattern: A as prescribed, each letter down a smaller dose of the same stimulus, the last tier the easiest version that still counts. Examples in readiness calls and chat use these letters with these meanings.

## 9. Life-fit planning

Build each week from the athlete's real week (calendar, life load, energy outlook) with priorities set in advance, rather than planning a template and patching it. Work, family, travel and sleep draw on the same recovery account as training (allostatic load, McEwen 1998): higher self-rated stress goes with smaller gains from identical training (Ruuska 2012) and slower muscle recovery (Stults-Kolehmainen 2012, 2014).

**Weekly build steps** (the order every week follows; the tables below feed them):
1. Pick the variant from the life-load score (below) and say why in one line. A travel or holiday week adds the travel plan (end of this section).
2. Place anchors on the days that fit, not the template's days (section 3 order).
3. Place the strength minimum in a slot that really exists, tied to a weekly cue.
4. Write each day's downgrade (busy and crashed versions) on the week page.
5. Write 2-3 **if-then plans** for this week's likely obstacles, into `week.json` `if_then` so the week page shows them. Implementation intentions improve follow-through (d = 0.65 across goals, Gollwitzer & Sheeran 2006; smaller for physical activity, larger when the plan names the barrier, Bélanger-Gravel 2013). Examples:
   - If work runs late on strength day, strength is the 25-min version at home.
   - If Saturday morning is taken, the long run moves to Sunday, fueled, and the bike drops.
   - If I feel great and want to go hard, I do the next planned quality session today, or one tier up; not an extra one.
   - If I slept under 6 h, the readiness rule decides and the session drops a tier instead of disappearing.
6. When a day breaks mid-week, re-shuffle the rest in the same turn and write it down. Sessions don't carry into next week.

**Life-load score** (asked in the weekly life check, `rituals.md`): one number 1-5 covering work, home, social calendar and sleep outlook.

| Score | Variant | What changes |
|---|---|---|
| 1-2 | **Full** | Template; lineages may push; volume builds |
| 3 | **Busy** | Anchors + strength minimum kept; lineages hold; easy volume down 15-20%; no doubles |
| 4-5 | **Crashed** | Priority-1 sessions (below) + strength minimum + fixed social sessions only; no progression, no tests. It's the plan, not a failure |

Add a point for anything that hits recovery or fueling that week (a medication dose change, illness at home, travel). The daily readiness call still runs on top of the variant. A travel or holiday week also gets the travel variant (below) on top of its life-load variant.

**Session priority** (what survives when time collapses):

| Priority | Session | Minimum dose |
|---|---|---|
| 1 | Long run (fueled) | Shorten, keep the fueling; can move a day |
| 1 | One quality session | The more urgent one, fewer reps at the same pace |
| 2 | Strength, legs first | One 20-25 min session, 2-3 hard sets per exercise, normal load (`sports/strength.md`) |
| 2 | Second quality session | Drop it, or strides on an easy run |
| 3 | Fixed social sessions | Keep: fixed, social, nearly free |
| 3 | Easy volume | Cut first; one 30-40 min easy run beats none |
| 4 | Extra bike, doubles, mobility | Optional |

Why the minimums hold: endurance is maintained for up to 15 weeks on as few as 2 sessions a week, or with volume cut by a third to two thirds, if intensity is kept (Spiering 2021). One weekly strength session maintains strength (Bickel 2011; Rønnestad 2010). One swim a week keeps technique (Mujika & Padilla 2000).

**Cut volume or intensity? Ask what's limiting.**
- Time-limited (calendar full, body fine): keep intensity, cut volume.
- Recovery-limited (poor sleep, AMBER/RED, athlete tired): cut the hardest intensity first, then volume, steady work last. When the athlete flags fatigue, less wins.

**Travel and holiday weeks.** Ask in the life check what the trip has: travel days, time zones crossed, gym or treadmill access, pool, safe running routes, the heat or altitude there, and whether it's a holiday they want to train on or rest through.

| Constraint | Plan |
|---|---|
| Travel days | Rest or a short easy run or walk after arriving; no key session on a flight day |
| No equipment | A hotel gym or any heavy load first (`sports/strength.md`, Minimum dose when time collapses). With none, a bodyweight session as an ordered table keeps the habit and the movement but sits below the effective dose (`sports/strength.md`, Placement); for a short trip that's fine, and normal loading resumes at home |
| Hotel treadmill | Quality by HR and RPE rather than the treadmill's pace; a 1% incline best matches the energy cost of outdoor running (Jones & Doust 1996); treadmill pace isn't logged as a fitness marker |
| Time zones and jet lag | Easy sessions in daylight in the first days; key sessions only once sleep and readiness are back. Adaptation takes days and is slower flying east (Waterhouse 2007, *Lancet*) |
| Heat or altitude at the destination | Early or indoor sessions in heat (`science/fueling-gi-heat.md`, Heat); easier efforts by HR at altitude |
| A holiday they want off | Plan it as a deliberate easy week or mini-transition: the strength minimum and whatever movement they enjoy. Logged as planned, not missed |

Anchors that can't happen on the trip move before or after it if spacing holds, otherwise they drop (section 3, Missed session). Travel to a race: `racing.md` section 2.

## 10. Self-prescribed and social sessions

A session the athlete adds on a good day is drive to channel. Choice within structure builds lasting motivation (Mageau & Vallerand 2003); picking the day's session by readiness within a fixed quota matched or beat a fixed order (McNamara & Stearne 2010).

- **The week is a quota, not a sequence:** two quality sessions + the long run. The outlet on a great day is the next planned quality session done today, or the current one a tier up, if spacing holds.
- **Count it, grade it, re-shuffle:** grade it on its own terms; count it as that week's session of its kind (a tempo is the threshold session); move or drop what it replaced; rebalance the week in the same turn and write it into the week record. No lecture. If it cost something (a test), say so in one line and reschedule.
- A self-prescribed session that would be a fourth hard day turns the next planned quality day easy (unless that day is the long run).
- **Social runs count:** group runs are easy volume graded on effort; a fast finish is the athlete's call except the day before a key session. Pacing a friend at the athlete's easy pace is easy volume. A coach-approved swap is never logged as "not as prescribed".
