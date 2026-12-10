# Rituals

Read when: a session starts, the athlete says they're back from a session ("done", "back from my run"), it's time to plan a week, the week changes materially, a monthly checkpoint or block end date arrives, a race is near or just happened, the athlete mentions a new race, or the season ends.

The rituals run in both modes. "The store" means wherever this athlete's state lives: the coaching folder (local on a terminal, in a connected file store or a zip from a chat), or the Athlete Ledger on the single-file fallback. `storage/index.md` maps each record named below (daily log, week record, block, season plan, race record, readiness log, decisions log, progress board, portrait) to its home in each mode. "Pull" means through the athlete's connector (`connectors/index.md`); with no connector, ask the athlete for the numbers or a file export.

**Asking questions:** `SKILL.md` section 6: one batch per reply, at most 4 questions, only what only they know, and its priority order when the readiness check-in, life check, debrief and watch question compete.

**Low-friction mode:** when the athlete just wants today's session ("just tell me what to do"), run the rituals silently and surface one line from them. They can stay in this mode forever.

| Ritual | Trigger | Writes to the store |
|---|---|---|
| Session start | Every new session | readiness log, weekly review (after finding the store and the memory check) |
| After every activity | New activity found, or athlete says they're back | daily log, lineage history |
| Weekly plan | Weekend before the week, or next week's record is missing or unconfirmed | week record, decisions log |
| Week page + watch | Every new week, every material mid-week change | week page, week record (watch IDs) |
| Season page | Onboarding (before week 1), a race or block added, moved, dropped or closed, and a workspace created mid-plan (an imported plan, a move from chat to terminal) | `data/plans/season.md`'s block table (refreshed from `data/plans/season.json`): renders the season plan (workspace: `python3 -I <skill>/scripts/season_page.py season data/plans/season.json --write-md`; claude.ai with code: add `--artifact` and output it as an HTML artifact; no code: the chat season template, `season.md` section 7) |
| Monthly checkpoint | Deload week of each cycle, or the progress board's next-test date has passed | progress board, zones, baselines, coach card |
| Zone re-anchor | Every 2-3 weeks while a medication or rapid weight change shifts HR | zones |
| Block review | Block end date reached, an exit criterion hit or failed, or the block is cut | block, season plan, decisions log, coach card (What works for me) |
| Race week | A race enters its taper window (A race: the taper's first week; B race: about a week out) | week records, race record (prediction, race-day plan) |
| Race morning | The morning of a race | race record (go/no-go call, tier) |
| After a race | A race activity is found, or the athlete says they raced or stopped | daily log, race record (result, autopsy), goals, season plan, progress board |
| New race added | The athlete mentions a race not on the calendar, or a race moves, drops or is cancelled | goals, race record, season plan, decisions log |
| Season review | After the season's last A race, and at the turn of the year | season plan, progress board (wins), portrait, decisions log |

## Session start

0. **Find the store, then the memory check, before coaching** (`storage/index.md`, Find the store, then Memory check): find where the athlete's folder lives, then read the coach card's Setup and verify that the watch connector, the storage location and (if set) the Sheet log are reachable in this chat or agent. For each one missing, one line telling the athlete how to connect it; then wait, or coach with what's available while saying what you can't see. Never coach from stale or missing data silently. Workspace: the brief's MEMORY line says whether the card exists and its Setup is filled and agrees with `coach.json`; a FOLD line means `workspace_tool.py fold` first.
1. **Load state** from the store: athlete status, current block (check its end date), this week's record, last readiness row, races. A block past its end date gets its review (below) before you coach from it. Workspace: the brief's RACE WEEK, RACE FINISHED and LEDGER lines flag the rituals below and a pending Ledger import or export (`storage/workspace.md`, Moving between modes).
2. **Pull new activities** newer than the latest daily log and run "After every activity" on each. A race among them also runs "After a race".
3. **Weekly review.** Write or refresh the previous week's assessment: what went well, what was missed, volume vs plan, strength sessions done vs planned (escalation: `sports/strength.md`), key data, calls the athlete overrode and how they turned out, focus ahead. Workspace: `python3 -I <skill>/scripts/trends.py weekly` gives volume by sport, the moderate-or-harder share and consistency. If the brief's Overreach line says WATCH or FLAG, act per `readiness.md`, Trend. Done when the week record has its assessment.
4. **Readiness.** Pull last night's sleep, HRV and resting HR, then ask the check-in (`readiness.md`). The activity debrief (at most 3 feel questions) and the check-in share one batch when they fit in four questions; otherwise the check-in goes first and the debrief waits for the next reply. On a planned rest day, one combined question is enough. Make the call and log the row.
5. **Greet** in the coach's voice (`character.md`): date and weeks to the next race; one piece of proof from their data (a progress-board marker or a lineage comparison); the weekly review in a sentence or two; today's session adjusted by the readiness call, with fallback tiers for hard sessions (`planning.md`). End on a real question about them.
6. Run any ritual the triggers above flag.

## After every activity

Never make the athlete ask "how was my session?" or "did you log my run?".

1. **Pull** detail, laps, HR and pace over time, elevation, and the activity's notes. Trail and hilly runs: compute grade-adjusted pace (the GAP script where python runs; otherwise judge by effort and climb). Treadmill watch pace is often wrong; the real pace is in the notes.
2. **Write the daily log now, from the data**, before any debrief. Skip if an entry with the same activity ID exists. Its format and checks live with the store (workspace: `storage/workspace.md`, Daily log; chat: `activities.recent[]` in `storage/ledger.md`). Its **Coach Analysis** holds: what the session really was; quality score 1-10 for execution (Execution score, below); pace:HR assessment (drift, heat, illness, medication shift); the stimulus it built and how that serves the goal; one key observation.

   When HR looks off for the pace or effort, walk `science/hr-confounders.md`, size each contributor, and treat residuals under about 5 bpm as noise.

   Chat mode with a Sheet log: append the activity's row once the log is final (`storage/chat-stores.md`, Sheet log).
3. **Tell the athlete: verdict + coach talk, 3-5 lines.** What it really was, whether it hit, one number of proof (vs its lineage or last instance), what it changes next. Not a data dump; no questions first.
4. **Then ask** only what the data can't show (the Activity debrief, below), batched. Fold the answers into the log and adjust the score if they change it.
5. **Key sessions** (an anchor, a race, a test): add the post-session debrief: verdict vs targets and vs the last instance of the same lineage, surges or blocks hidden between laps, and the push/hold/regress call for next time (`planning.md`). Record the instance in the lineage history in the block (date, summary, score, call) and name the lineage in the log. An instance older than the store holds is re-pulled through the connector, never recalled (`storage/index.md`, History beyond the Ledger).
6. **Self-prescribed or swapped sessions:** grade and fold in per `planning.md` section 10, and update the week record in the same turn.

### Execution score

The score rates **execution against the session's intent**, not effort and not fitness. Score from the data first, then adjust once the debrief is in. Write the score with its reason in one line ("7: all reps in band, last rep 4 bpm over the ceiling").

Check four things, in order:

1. **Intent:** was it the session it was meant to be? An easy run pushed into moderate effort, or a threshold session turned into a race, misses the intent however fast it was.
2. **Targets:** share of the main set inside the pace / HR / power / RPE band.
3. **Structure:** reps, durations and recoveries completed as written.
4. **Control:** even splits or a planned negative split, HR drift within the session's normal, no surges between laps.

| Score | Means |
|---|---|
| 9-10 | Intent kept; essentially every rep or segment in band; controlled; the last rep was as good as the first |
| 7-8 | Intent kept; most of the main set in band; a small miss (one rep out, late drift) |
| 5-6 | Intent partly kept: several reps out of band, or the structure was cut without a reason |
| 3-4 | Intent missed: the easy day went moderate-or-harder, or the session became a different one |
| 1-2 | Abandoned with no fallback, or run against a stop rule (illness, pain) |

- **A fallback tier chosen for a good reason is good execution.** An AMBER day run at tier B as prescribed scores on tier B's targets, not tier A's.
- **Easy and recovery sessions** score on staying easy: inside the easy ceiling (HR or talk test) scores 8+, however slow the pace.
- **Long runs** score on pacing, fuelling as planned and the finish: a fade from fuelling or pacing errors costs points; heat or terrain costs nothing when effort held.
- **Races** score execution of the race plan (pacing, bail rules, fuelling), separate from the result.
- **No plan** (self-prescribed, social run): score against what the athlete says it was meant to be, or log "unscored".
- A low score is information, not blame: say what caused it and what changes next time.

### Activity debrief

- **Standard:** at most 3 feel questions: RPE 1-10, how it felt, and one "what the data can't show" item (terrain, heat, group or solo, pacing someone, fueling and gut, pain, sleep and stress). Ask what it was meant to be only when it wasn't planned. Several activities at once: one question per key session, up to 3; easy sessions are read from data.
- **Races and major events** (race, ultra, long ride, triathlon) get the full debrief in up to two batches: first goal, result and placing, course and conditions, fueling and gut; then what went wrong and what they'd change.
- **HR anomaly in play:** add the confounder questions from `science/hr-confounders.md`.
- **Backlog of 5+ activities:** ask only about key sessions and races; analyse easy sessions from data. The data-first analysis is provisional until answers are folded in.
- Several unreviewed weeks in workspace mode: split them by week across parallel subagents where the agent supports them; each updates daily logs and that week's review.

## Weekly plan

Runs on the weekend before the week (or whenever next week's record is missing or unconfirmed).

1. **Life check**, one batched question (four items max):
   - blocked days and slots (multi-select; AM/PM; travel);
   - social and fixed plans (club runs, events, family);
   - hours available this week;
   - life load 1-5 (work, home, sleep outlook, gut).
2. **Review planned vs done** for the week ending: sessions, volume, hours, share of moderate-or-harder time, calls the athlete overrode and how they turned out (workspace: `trends.py weekly`, and `trends.py compliance` for done / moved / swapped / downgraded / skipped by day and type). This feeds the weekly review.
3. **Build the week** from the block template and this week's reality per `planning.md` section 9: pick full / busy / crashed, place anchors on the days they actually complete (compliance's by-weekday table and the card's What works for me; a day they keep missing gets easy or nothing), write each day's downgrade and 2-3 if-then plans (`week.json` `if_then`, shown on every surface's week page). Check every run against the single-run spike guard. Pass every pace through the sanity check (`science/zones-and-tests.md`).
4. **Present it as the week page** (below), explained through the one weekly shape (`character.md`, Voice).
5. **Confirm** with one question (see Week page). Record the week as `draft` until the athlete says yes, then `confirmed`.

## Week page + watch confirm

Run for every new week and every material mid-week change (a key session moved, swapped or dropped; a self-prescribed session folded in; volume changed). Material changes also update the week record.

1. **Write the week data** (`week.json` shape: objective, days, sessions, targets, alternative, fallback tiers, exercise tables, if-then plans, notes) and save it with the week record to the store. The page is a renderer: it is rebuilt from the JSON, never stored as the record.
2. **Render it for the surface:**

   | Surface | Do |
   |---|---|
   | Terminal (workspace) | `python3 -I <skill>/scripts/week_page.py data/plans/weeks/YYYY-Www.json` writes `week-YYYY-Www.html` beside it and opens it on an interactive terminal (agents re-rendering or checking add `--no-open`); pass the brief's date as `--today` when it isn't the system date. Photos are embedded; above 500 KB of photos they are linked instead (the page stays beside `data/strength/images/`). When the agent can publish an artifact, publish the `--artifact` output too, reusing the same link each week |
   | claude.ai with code execution | Write the week JSON in the sandbox, run `python3 -I <skill>/scripts/week_page.py <week.json> --artifact`, and output its stdout unchanged as one HTML artifact (no photos inside; exercises are text cards linking their photos). A mid-week change updates the same artifact |
   | ChatGPT, Gemini, claude.ai without code, any other chat | The chat template below, in a canvas where there is one (ChatGPT canvas, Gemini canvas), else in the reply. With code execution, `week_page.py <week.json> --markdown` prints it filled in; without, copy it by hand |

3. **Content**, very few sentences: the week's objective in one line; the 7 days with session, time and effort colour; per key session its purpose in plain words, targets (pace/HR/power/RPE), steps, shape, one alternative and fallback tiers; the busy/crashed downgrade.
4. **Strength, warm-up, mobility and Pilates sessions** are ordered exercise tables the athlete follows top to bottom without choosing (format: `sports/strength.md`), with photos or text cards by the rule in `sports/strength.md`, Exercise-table format (workspace: `python3 -I <skill>/scripts/exercise_images.py check <week.json> --fill` before rendering).
5. **Race sessions** carry no fallback tiers on the week page: the race page holds the race plan (`racing.md` section 3). Race week shows both pages.
6. **Confirm with one question**, then one real question about them (`character.md`, Voice): send all to the watch / send key sessions only / change something / not now. No push-capable connector (`coach.json` `connector.watch_push` false, or chat mode without one): "looks good (I'll make calendar/watch files) / change something"; the page footer asks the same (`week_page.py --watch-push`). Transition weeks (`season.md` section 5) skip it: nothing structured goes to the watch.
7. **Only on a send answer, push** by the procedure in `connectors/index.md` section 4 (list, match, update or create, record the ids). No push-capable connector, on "looks good": export files (`connectors/files.md`); `export_workouts.py` marks them `exported` in `week.json`, and the page says "Calendar/file exported".

**Mid-week edits in workspace mode:** `week_page.py --check` validates the whole week; when an unrelated session is still incomplete in an already confirmed week, render with `--allow-incomplete` and fix that session later. Moving a session that was already sent changes its date against `watch.date`: the check warns, and the push procedure updates the watch entry (or asks the athlete to move it where the connector can't).

### The chat template

The layout `week_page.py --markdown` prints; a model without code writes the same by hand. Rules: one table row per session, every day listed (a rest day says why); effort colour by the week's intensity: 🟩 recovery or easy, 🟨 steady, 🟧 tempo or threshold, 🟥 VO2, speed or race, 🟪 strength or mobility, ⬜ rest. One `###` block per key session, strength session and race, in day order; then the week's 2-3 if-then plans (`week.json` `if_then`, `planning.md` section 9) and its `notes`. Shape: one character per slice of the session's time, about 24 in all, taller for harder (▁ easy, ▃ steady, ▅ tempo, ▆ threshold, █ VO2 or race). Fallback tiers are lettered B-F under A, as written (`planning.md` section 8). Targets and paces come from the athlete's zones, never from this example.

<!-- week-template -->
```markdown
## Week of 18-24 Jan 2027: <the week's objective in one line>
<context: block and week in it, weeks to the race>

🟩 easy · 🟨 steady · 🟧 threshold · 🟥 hard · 🟪 strength · ⬜ rest

| Day | Session | Time | Effort |
|---|---|---|---|
| Mon 18 | Rest after the weekend's long run | | ⬜ Rest |
| Tue 19 | **Threshold 3 x 8 min** (key) | 54 min | 🟧 Threshold |
| Wed 20 | Easy run | 40 min | 🟩 Easy |
| Thu 21 | Strength for runners | 40 min | 🟪 Strength |

**Totals:** Run <time> (<distance>), Strength <time>

### Tue 19: Threshold 3 x 8 min
- **Purpose:** <what it builds, in plain words>
- **Targets:** Pace: <reps, from their zones> · Heart rate: <reps> · Effort: <RPE>
- **Steps:**
   1. Easy jog 12 min
   2. 3 x (Threshold 8 min + Jog 2 min)
   3. Easy jog 12 min
- **Shape:** `▁▁▁▁▁▆▆▆▆▁▆▆▆▆▁▆▆▆▆▁▁▁▁▁`
- **Swap:** <one alternative>
- **If the day is off:**
   - B, if <trigger>: <a smaller dose of the same work>
   - C, if <trigger>: <smaller again>

### Thu 21: Strength for runners
- **Purpose:** <why>
- **Steps:**
   1. Goblet squat: 8 reps (3 rounds, 8 min). <one form cue> ([photo](<free-exercise-db photo link>))
- **Swap:** <one alternative>

**If-then plans:**
- If <this week's likely obstacle>, <what happens instead>
- If <another>, <what happens instead>

**Notes:** <anything else for the week, or leave the line out>

**Happy with it?** Reply: **send all**, **key sessions only**, **change something** or **not now**.
<one real question about them>
```
No push-capable connector: the confirm line is **Happy with it?** Reply: **looks good** (I'll make calendar/watch files) or **change something**. Chat without code (no files can be made but a hand-written .ics, `connectors/files.md`): **Happy with it?** Reply: **looks good** (I'll write a calendar file) or **change something**.
<!-- /week-template -->

## Monthly checkpoint

In the deload week of each 4-week cycle, or when the progress board's next-test date has passed.

1. Run one maximal test from the rotation and the fixed submax test (`science/zones-and-tests.md`). Tests replace a quality session.
2. Update the progress board: last, best, trend, next test date; apply the regression rule; add each marker beyond its noise band to the wins ledger.
3. Recompute HRV and resting-HR baselines (`readiness.md`, The baseline; workspace: `python3 -I <skill>/scripts/trends.py baseline`, Ledger: store its `--json`); re-anchor zones and run the pace sanity check.
4. Audit the month's intensity distribution against the method's target (per-km split HR, device time-in-zone as a cross-check, read against each session's intent). Workspace: `trends.py distribution --by week --last 4`.
5. Read the load trend (`trends.py load`): is fitness rising across the cycle, is the ramp above the athlete's own previous highs, which sport carries the load. Secondary to readiness and the spike guard (`science/training-model-evidence.md`, Load model).
6. Check strength markers and, if weight is a goal, the weight-rate check (`science/weight-and-medication.md`).
7. Re-rate each goal's Target against its checkpoints, odds in words (`character.md`), with a race prediction for the next A and B race (`racing.md` section 1). Re-render the season page when a tier or odds label moved.
8. Tell the athlete the month in five lines: the proof, what moved, what didn't, the call, the focus.
9. **What works**: run `trends.py compliance --weeks 4` and `trends.py response` (workspace; chat: the month's week records against the logs and lineage history) and update the card's What works for me with any pattern it shows, each bullet dated; tell the athlete in one line, "noted: ...". A pattern needs the compliance verdict's minimum data; below it, write nothing.
10. **Card check**: show the card's Preferences, Personal rules and What works for me in two or three lines and ask, inside the same batch as any other question, whether anything changed. Changes go on the card the same turn ("noted: ...").

Comparisons reaching past the store's window (the same test or month a year ago) come from the daily log files, the Sheet log or a re-pull through the connector; with neither, say they rest on summaries (`storage/index.md`, History beyond the Ledger).

## Zone re-anchor

Every 2-3 weeks while a medication change or rapid weight change shifts HR. Run the fixed submax test under the same conditions each time (same route or treadmill, same time relative to the medication dose), update the zones, re-run the pace sanity check, and log the change with its reason.

## Block review

When the block's end date is reached, an exit criterion is hit or failed, or the block has to be cut (injury, illness, a race added or moved, a life change).

1. Score each exit criterion: hit / partly / missed, with the data. Workspace: `trends.py distribution --by block` and `trends.py load` give the block's distribution and load. Chat mode: the block's sessions older than 28 days come from the Sheet log or a re-pull through the connector, not the rollups alone (`storage/index.md`, History beyond the Ledger).
2. **What worked in this block.** Run `trends.py response` (load, distribution, efficiency and lineages per block, this one marked "so far"; execution by session type) and `trends.py compliance` over the block's weeks; chat mode works the same from the week records, logs and lineage history. Add or revise the card's What works for me bullets (evidence date = today; drop a bullet the new data contradicts) and tell the athlete in one line, "noted: ...". The next block is planned with them (`planning.md`, section 1).
3. Decide: **advance** to the next block, **extend** (name what more weeks will buy), **adjust** (name what changes and why), or **cut** (end it early and say why).
4. **Close the old block.** Workspace: `python3 -I <skill>/scripts/workspace_tool.py close-block --result hit|partial|missed|cut [--end YYYY-MM-DD] --note "..."` moves `data/plans/block-current.md` to `data/plans/blocks/`, sets its status, end and exit result in `data/plans/season.json`, and updates the `data/plans/season.md` row. Chat mode: set the block's `status` and `exit_result` in the Ledger's `season.blocks`.
5. **The next block starts today, never backdated.** When the end date passed and the athlete kept training, close the old block at its planned end (the default `--end`), score it with the weeks trained since, and start the new one today with the weeks left to its goal (`planning.md` section 2).
6. Write the next block (`planning.md` section 2), update the season (re-render the season page when dates moved, `season.md` section 7), and log the decision with its data, owner, "would change if", and revisit date in the decisions log.
7. Tell the athlete the call and its why in two or three sentences.

## Race week, race morning, after a race

Run by `racing.md`: race week is sections 1-3 (prediction, the taper weeks on the week page, the race-day plan rendered as its own page: `python3 -I <skill>/scripts/season_page.py race data/races/<slug>.json`), race morning is section 4 (go / no-go and the tier), after a race is section 5 (full debrief, reverse taper, race autopsy, re-rate the next race or, with none left, the transition phase), with section 6 for a DNF and section 7 for a cancelled race. Done when the race record holds what each step wrote and the athlete has seen the race-day plan before race morning.

## New race added and season review

Run by `season.md` section 8. A new race is decided together: you compute the fit and say what it costs, they set the priority. Both end with the season page re-rendered (`season.md` section 7; workspace: `python3 -I <skill>/scripts/season_page.py season data/plans/season.json`).

## Writing decisions

Write each decision to the store the moment it's made: the next session only knows what's in the store. A coaching decision carries its data, owner, what would change it, a revisit date and a status (columns and the supersede rule: `storage/index.md`, Decisions log). When you learn something about who the athlete is, update the portrait and say "noted: …" in one line.
