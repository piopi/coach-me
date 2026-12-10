# Onboarding: the first run

Read when: no store was found and the athlete is new ("I'm new"), an onboarding was left half-done, a new athlete is already part-way through a plan, or an athlete who started in feel-only mode connects a watch.

Onboarding turns a stranger into an athlete you can coach tomorrow morning. The athlete may be a sub-3 marathoner or someone who has never heard the word "threshold"; the flow is the same, only the depth of each answer changes. Run the ten steps in order. Each ends on a **done when** line; the step is finished only when that line is true. First-timers and athletes with no watch data take the **short path** (below): the same steps in at most four rounds.

**The first message.** Never open with a storage question. If their first message asks something direct ("can I run today?"), answer it in a line, then start step 1. "Plan my week" gets a week in the first answer (Plan my week first, below). Where the coach file lives is settled at step 8, after they've seen what the coach does.

**Who decides.** The athlete owns their schedule, goals and medical facts: ask. You own the method when they don't name one, the block, the week and every target: decide and say why in a sentence (`character.md`, Decision rights).

**Asking.** As in `SKILL.md` section 6, plus: an "Other" free-text escape where the tool allows it, and each round opens with one line on why you're asking. Ask only what the data can't show.

**The working copy.** From step 1, keep every fact, answer and computed number in one working copy (the Ledger's shape, `storage/ledger.md`). "Save as you go" (below) writes it after every round; step 8 finishes the store setup.

## Time budget: 10 minutes of the athlete's time

The athlete taps; you compute. Aim for these rounds, and cut questions before you add rounds:

| Step | Athlete's part | Budget |
|---|---|---|
| 1 Welcome | read 3 lines | 15 s |
| 2 Connector | 1 round + the connector checklist | 1-3 min |
| 3 History sync | nothing (read the 5-line summary) | 30 s |
| 4 Interview | 3 rounds | 3 min |
| 5 Goals | 1-2 rounds | 1.5 min |
| 6-7 Method, schedule, modules | 2 rounds | 1.5 min |
| 8 Store and card | chat: connect a file store once (or take the zip / file fallback); workspace: nothing; both: glance at the card | 0-1 min |
| 9 Season and week 1 | look at the season page and the week page, 1 round | 1.5 min |

### Short path: first-timers and feel-only athletes (four rounds)

Use it when they have no watch data, or are just starting (under a year of regular training). Same steps and done-when lines; fewer questions:

| Round | Asks | Skips |
|---|---|---|
| 1 | What's on your wrist (step 2) · sports now · sessions a week lately · longest continuous run or walk-run (or "can you run 10 minutes without stopping?") | step 3's sync when there's no data (Feel-only mode, below) |
| 2 | Round 3 (current reality) as written: pain, life load, health condition, medication | round 2 (story): the story comes from their first message; loves and hates are learned over the first weeks (portrait reads "to learn") |
| 3 | Event or goal (with its date) · which days · time per week · long-session day | the method question (the coach picks, step 6), round 6 (strength: the rule below), the gap question |
| 4 | The watch question on week 1 (step 9), or "looks good / change something" with no watch | |

**Strength on the short path:** week 1 includes strength only when they said they already do it (round 1's sports answer "Strength or gym"), placed by `sports/strength.md`, Placement. Otherwise week 1 holds only the run (or walk-run) sessions, so the habit lands first, and strength (home bodyweight, `methods/default-pyramidal.md`) enters in week 2 after the round-6 question, asked in the week-1 review.

Chat mode adds the store setup at step 8 as one line inside round 4's reply, not a round of its own.

### Plan my week first (no store yet)

When a new athlete's first ask is "plan my week", the week is the first answer; onboarding runs around it.

1. **Minimum facts:** the goal (race and date, or "no race, fitter"), one fitness anchor (a recent race time, their easy pace, or for feel-only athletes how much they run now), and their days and time caps. Ask only the missing ones, in one batch (first-timers: round 1's "can you run 10 minutes without stopping?" stands in for the anchor).
2. **Same turn, a provisional week:** the week by Which week to plan (step 9), sized by `planning.md` section 6 (Week 1 with a new athlete), every pace through the sanity check and every target from those facts; what isn't known yet is written as effort in words. Render it for the surface (`rituals.md`, Week page) as a `draft`, say in one line that it is provisional until the rest of setup, and show the season page with it when a race is known (step 9 shows both together).
3. **Then the rest, around the week:** the remaining rounds (connector and history, interview, method, schedule) fill in over the next replies; each answer that changes the week changes it in the same reply. The week is confirmed and goes to the watch only after the steps' done-when lines hold, or on their explicit yes with what's known.
4. **The store question is asked once.** Put it in one line beside the week ("Where should I keep your plan? Google Drive / a file you re-attach / later"). "Later" is a full answer: keep the working copy, never ask again this session, and at session end save by the fallback for the surface (`storage/index.md`, When to save) without a second question.

A connector that needs account setup (an intervals.icu account, a COROS sign-in) can blow the budget: offer "connect later" and carry on in feel-only mode (below).

## Step 1. Welcome and surface check

Say what the coach does in three lines, then start. Example:

> I'm your coach. I read what you've already done, build your training a week at a time around your real life, and adjust it each day to how you feel.
> You tell me "done" after a session; I tell you what it meant and what's next.
> Setup takes about ten minutes of your time; I do the number-crunching.

Then check the surface silently, without asking the athlete:

- **Filesystem and python3** (try `python3 --version`): both present → workspace mode. Otherwise → chat mode.
- **Connector tools** already loaded: COROS, intervals.icu, Strava, Garmin, or a Health integration (by tool names).
- **Store tools**: any file store that can read, write and list (Google Drive, OneDrive, Dropbox, Box, Notion, GitHub), Google Sheets, and code execution (`storage/chat-stores.md`).
- **Question tool** and **renderer** (artifact, canvas, or neither).

Write what you found into the working copy (`connectors`, `connectors.store`). Done when the mode is set and you know which connector, store and question tools exist.

## Step 2. Connector: "what's on your wrist?"

Round 1 (two questions; sports scopes the sync):

| Question | Options | Kind |
|---|---|---|
| What's on your wrist when you train? | COROS · Garmin · Another watch (Apple, Polar, Suunto, Wahoo) · No watch / phone app or nothing | single |
| Which sports do you do now, even a little? | Running (road or trail) · Cycling · Swimming · Strength or gym | multi |

"Another watch" gets one follow-up naming the brand. "Phone app" gets one follow-up: Strava, the watch brand's app, Apple Health, or none.

Then open `connectors/index.md`, pick the connector for that brand and surface, and give the athlete the human steps as **one checklist** in a single message (connect the app, sign in, allow access). One writer per watch: if two connectors could both push, name the one that will. When they say it's done, **verify with a test pull**: fetch their most recent activity and read its date, sport and distance back to them ("Got it: Sunday's 8.2 km run."). A failed pull: walk the connector file's troubleshooting once, then offer "connect later".

Done when a test pull returned a real activity, or the athlete chose feel-only mode (no watch, no data, or connect later).

## Step 3. History sync and baseline facts

Pull the last 12 months, or all the connector allows (some keep only about 30 days; a bulk export zip fills the rest: `connectors/files.md`). Then compute the baseline.

**Compute it with the script** where python runs: write the pulled history as normalized rows (JSON lines or CSV: `date`, `sport`, `duration_s`, and where known `distance_m`, `elevation_m`, `avg_hr`, `max_hr`, `source`, `id`, `race`, the activity's `name`, and its `laps` in JSON lines), then `python3 -I <skill>/scripts/history_baseline.py <file> --json` (add `--max-hr` and `--rest-hr`, and `--lt1-hr` and `--lthr` when known) prints the volume, longest-session, consistency, best-effort, intensity-mix and data-gap rows below, plus the training fingerprint. Zone anchors and the readiness baseline come from `paces.py` and `trends.py`, as the table says.

**Where the history goes.** Synced history is input for the baseline, not a year of daily logs. Workspace: write it once as normalized rows in `data/history/` (one JSON object per activity per line: date, sport, distance, moving time, avg HR, source id), then set the marker with `python3 -I <skill>/scripts/workspace_tool.py set history.synced_through=YYYY-MM-DD`; session start pulls only activities newer than the marker, and daily logs start from onboarding day. Chat mode: keep only the computed facts below; the raw history stays with the connector. Compute with python where it runs; without code execution, work it out from the pulled summaries step by step and leave out any number you couldn't compute. Every number here goes into the store, so each must pass hard rule 3.

| Fact | How | Feeds |
|---|---|---|
| Weekly volume by sport | Mean km and hours per week by sport over the last 4 weeks, last 12 weeks and 12 months; the peak week | Week 1 volume, block ramp |
| Longest sessions | Longest session per sport in the last 30 days and in 12 months | Single-run spike guard (`planning.md` section 6), long-run start |
| Consistency | Weeks with at least one session out of the weeks counted; sessions per week; every gap of 14+ days with its dates | Interview (ask about the gaps), block length |
| Best efforts | Races and all-out efforts with date, distance, time; outdoor only for paces | Goal path, pace anchor |
| Zone anchors | HRmax, resting HR, LTHR, LT1 and pace anchor (VDOT or threshold pace from a recent outdoor race or test), each by the rules in `science/zones-and-tests.md`; compute with `python3 -I <skill>/scripts/paces.py vdot`, `threshold` and `zones` | Zone table |
| Intensity mix | Share of time moderate or harder, where HR data exists | Method choice |
| Readiness baseline | HRV mean and SD and resting-HR mean over the last 60 nights the connector has (`readiness.md`, The baseline); workspace: `python3 -I <skill>/scripts/trends.py baseline --readiness FILE --json` on the pulled nights. Under 14 nights: none yet | Readiness calls from day 1; `readiness.baselines` |
| Gaps in the data | No HR, no races, treadmill only, missing sports, a short window | What to ask; first tests |
| Training fingerprint | How they train now: sessions per week by sport and by type (easy, long, threshold/tempo, VO2/intervals, hills, race/test, strength, cross), usual weekdays, long-session day and length, time below / around / above threshold, and the closest method with a confidence word (solid / rough / guess) and its reasons; `history_baseline.py --fingerprint`, or by hand from names, laps and durations | Method (step 6), first block, where key sessions go |

Build the zone table now. Each boundary is either derived from their data or marked as a template value; run the pace sanity check (`paces.py sanity`) before any pace is written. No qualifying race or test: zones run on HR from HRmax and resting HR only, with paces left out until the first test (step 9 schedules it).

Tell the athlete what the data says in at most five lines, plain words first, proof before gaps:

> Here's what your last year says. You've run about 3 times a week, 24 km on average over the last 12 weeks, with a longest run of 16 km in October. Your best recent effort is the 10 km in 52:40 from September, which puts your easy pace around 6:20-6:50/km. Two gaps stand out: most of July and three weeks in November. I'll ask about those.

(Every number in that example is a placeholder; yours come from the computation.)

Then show the fingerprint in plain words, three or four lines headed "Here's how you train now", with no method names unless they used one (the numbers are placeholders again):

> Here's how you train now: about 5 runs a week, Tuesday, Thursday and the weekend. Your long run is Sunday, around 1:40. Most of your running is easy, with one tempo and one interval session most weeks. That pattern is closest to 80/20, and I'm fairly sure of it.

The confidence word sets how firmly you say it: solid → "that's an 80/20 week", rough → "closest to 80/20", guess → "too little data to say yet". Hold the method call for step 6.

Done when every row of the table is computed or marked "no data", the zone table passed the sanity check, and the athlete has the five-line summary and the fingerprint.

## Step 4. History interview

Three rounds, in this order: **story → current reality → goals** (goals are step 5). Ask only what the data can't show, and quote the data in the question when it sharpens it ("Your data goes quiet in July: what happened?"). Skip any question the data or an earlier answer already settled.

**Round 2: story.** Why: "so the plan fits you, not a template."

| Question | Options | Kind |
|---|---|---|
| How long have you been training regularly? | Just starting · Under a year · 1-3 years · More than 3 years | single |
| What do you love about it? | Being outside · Racing and chasing times · The people · Headspace and stress relief | multi |
| What do you dread or skip? | Intervals and hard efforts · Long sessions · Early mornings · Nothing, I like it all | multi |
| *(only when the data shows a gap of 14+ days)* What happened in July? | Injury · Illness · Life got busy · Just took a break | single |

Past races and PRs: ask only for what predates the data window ("Any race before this year you're proud of?"), as free text in the gap question's slot when there is no gap; otherwise it waits for a later session.

**Round 3: current reality.** Why: "so I know what to protect." Put the privacy note in the round's opening line: "The last two are optional. Your answers stay in your own coach file and are used only to read your heart rate and fuelling right. 'Prefer not to say' is always fine."

| Question | Options | Kind |
|---|---|---|
| Any pain or injury now, or in the last 12 months? | None · Foot, ankle or Achilles · Knee or shin · Hip, back or hamstring | multi |
| How heavy is life right now (work, home, sleep)? | 1 light · 2 · 3 busy · 4-5 crushed | single |
| Any health condition, or a doctor's advice to limit exercise? | None · Yes, I'll describe it · Prefer not to say | single |
| Any medication that affects heart rate, appetite or fuelling (for example beta blockers, thyroid medication, weight-loss medication)? | None · Yes, I'll describe it · Prefer not to say | single |

Any injury answer gets one follow-up: where exactly, current or past, does it change how they run. Chest pain, fainting or dizziness with effort, or a known heart condition: say plainly that a doctor's check comes before hard training, keep week 1 easy, and record it as a health flag. Medical decisions stay theirs and their doctor's.

Write the answers into `health`, `schedule.life_load` and `portrait` (story in their words, loves, hates). Done when the portrait has a story, loves and hates, and health has an explicit answer (including "none" or "not shared") for injuries, conditions and medication.

## Step 5. Goals

**Round 4.** Why: "so every week points somewhere."

| Question | Options | Kind |
|---|---|---|
| Are there events you're aiming at this season? | Yes, I have dates · Thinking about some · No race, I just want to get fitter | single |
| *(events)* List every race this season, even the fun ones: name, date, sport and distance, and how much each matters (A = the big one, B = want a good result, C = for training or fun) | free text, one race per line | text |
| *(events)* For your A race, what would make you proud on the day? | free text: a time, a placing, or "finish strong" | text |
| Anything else you want from training this year? | Feel fitter and healthier · Get stronger · Lose some weight · Stay injury-free | multi |

What they say they'd be proud of is the **Dream**. Then you build the path (`character.md`, Stretch goals): compute what has to be true from their numbers, set a **Target** projected for race day (today's fitness converted to the race distance plus the gain the build can realistically add, `character.md`, Stretch goals, step 3), a **Floor** that's a win on a bad day, 2-3 dated **checkpoints**, and the odds label from the gap and checkpoints. Show it in four lines and let them adjust the Dream:

> Dream: sub-1:55 at the half in April. Target: 1:57, your September 10 km converted to the half plus what a 14-week build has added for you before. Floor: finish strong and fuelled. Checkpoints: a 5 km test in week 4 and a 10 km race in February. Today it's on the edge; the February 10 km tells us a lot. We train for the Dream.

**Every race goes on the calendar** (`season.md` section 1): one or two A races, the rest B or C, as the athlete ranks them. A third A race, or two A races too close together (`season.md` section 3), gets your read in one line and their call. A B race usually doubles as a checkpoint. B races get Dream / Target / Floor the same way, in one line each; C races need only a date and their role. When a race date isn't known yet, write it as approximate and keep going.

**No race, just fitter.** Turn "fitter" into something both of you can see move, with the same three tiers. Offer one round with up to four concrete goals fitted to their level, for example: run 5 km without stopping, run 30 minutes easy three times a week, a faster 5 km than today's best, or easy pace getting faster at the same heart rate. Their pick becomes the Dream; set Target, Floor and checkpoints as above. First-timers: `methods/default-pyramidal.md`, First-timers.

Weight goals and medication: `science/weight-and-medication.md`.

Done when every race this season is on the calendar with sport, date and priority, every A and B goal has a Dream, Target, Floor, at least one dated checkpoint and an odds label, and the athlete has seen them.

## Step 6. Method

Ask one question, inside round 5 (below): "Do you follow a training approach already?" Options: "Yes, I follow one (name it)" · "Not sure, you pick" · "What's a method?".

- **"What's a method?"**: answer in one line, then treat it as "you pick": "A method is a recipe for how hard and how often you train; you don't need one, I'll pick one that fits and explain it."
Combine their answer with the step 3 fingerprint:

- **Named** (Pfitzinger, Daniels, Hansons, 80/20, Norwegian, Canova, Lydiard, Maffetone, or a coach's plan): adopt it per `methods/index.md`. Then name the gap between the method and the fingerprint in one or two lines, and how the first block bridges it: "Pfitz wants 5-6 runs a week; you run 4. The first block adds a fifth easy run and keeps your Sunday long run."
- **Unsure, or "you pick"**: this call is yours. Propose the fingerprint's closest method when its confidence is solid or rough and it suits their goal and hours (`methods/index.md`, Chooser); otherwise the default, volume-first pyramidal. Give the reason from their own data in two plain lines, without offering alternatives: "You already run mostly easy with two hard days, which is 80/20 in all but name, so we'll run 80/20 and sharpen it."
- **The first block starts close to their current habits** (minimal change, coach convention): keep their usual days, long-session day and session count, and change one or two things per block (a session type, the intensity split, a day), each named in the block file. It fits the evidence that the method they will execute for months beats the distribution label (`methods/index.md`, What the evidence says).

Write `method` {name, chosen_by, why, adopted_on} (the why names the fingerprint when it drove the choice) and log the choice in the decisions log. Done when the method is written with its why, the athlete has heard the two lines, and the first block's one or two changes are named.

## Step 7. Schedule and modules

**Round 5.** Why: "so the plan fits your real week." The method question rides in this round.

| Question | Options | Kind |
|---|---|---|
| Which days can you train? | Any day · Weekdays only · Weekends plus 2-3 weekdays · Specific days (I'll list them) | single |
| How much time per week, all sports together? | Under 3 h · 3-5 h · 5-8 h · More than 8 h | single |
| Which day suits your longest session? | Saturday · Sunday · A weekday · Varies | single |
| Do you follow a training approach already? | as in step 6 | single |

**Round 6** (only what round 5 and the data left open):

| Question | Options | Kind |
|---|---|---|
| Strength training: what can you use? | A gym · Dumbbells or kettlebells at home · Bodyweight only · None yet, show me | single |
| When do you usually train? | Morning · Lunchtime · Evening · It varies | single |
| On a weekday, how much time in total (all sessions that day together)? | 30 min · 45 min · 60 min · 90 min or more | single |
| Fixed sessions to keep (club run, masters swim)? | None · Yes, I'll list them | single |

**Modules.** Switch on from the sports in round 1 and the goals, and say which in one line ("Trail and strength are on; swimming stays off until you want it."). Each module's rules are in `sports/`. A triathlon goal switches on bike and swim; a trail or ultra goal switches on trail.

Write `schedule` (available and blocked days, long day, hours, max session length, weekday cap, time of day, strength preference with the equipment, fixed sessions, life load) and `profile.modules_on`. The weekday cap counts per day; when they say it's per session ("two short sessions are fine"), write that beside the number. Both answers also go on the card's Preferences ("Weekday cap: 60 min per day", "Strength: dumbbells at home"): strength placement and the week's build read them (`sports/strength.md`, Placement). Done when every schedule field above has a value and the modules are named to the athlete.

## Step 8. Store and coach card

Follow `storage/index.md` for the mode: the same coaching folder everywhere, only its place changes.

- **Workspace mode**: the workspace already exists from the first save (below, They stop mid-way). Write the whole working copy into its files (record map: `storage/index.md`) and set `onboarding.last_step` in `coach.json`. The card's Setup says `local:<folder>`; when the folder sits in a Drive, OneDrive or Dropbox desktop-synced folder, set the store's place instead (`workspace_tool.py set storage.location=google-drive:coach-me/`) so a chat can find it.
- **Chat mode**: detect the store tools this chat has, propose where to keep the folder in one line, and set it up per `storage/chat-stores.md` (Setting up the folder): the coach creates `coach-me/` itself (on Google Drive, Claude can edit only files it created: say so), writes the files, and **reads back** `coach-card.md`. Nothing connected: the zip where code runs, else the Ledger file (`storage/chat-stores.md`). A failed test falls to the next option in the same turn, said in one line. A Sheet log only if the athlete wants one (`storage/chat-stores.md`, Sheet log).
- **The card, both modes**: write `coach-card.md` (`storage/index.md`, Coach card): Bio from the story round, Preferences from the loves, dreads and schedule rounds, Setup (watch connector, storage location, Sheet log, units, timezone, method), Personal rules if they stated any, What works for me empty until the first block review. Show it in one message and tell them they can paste it into this app's standing instructions (Claude Project instructions, ChatGPT custom instructions, an `AGENTS.md`) so any new chat knows them and where their folder lives. Tell them once that they can turn the chat's own memory off for coaching because the folder and card replace it.

Done when the store holds the working copy and a read-back confirmed it (workspace: the files exist and `coach.json` points at them), and the card's Setup is filled.

## Step 9. First block, week 1, the watch question

1. **Season and first block.** Build the whole season from the calendar (`season.md` section 6): every race, a build to each A race, recovery and transitions between peaks, the off-season after the last one. Write the first block in full: purpose in one line, start and end dates, weekly template, 2-3 anchor sessions with their progression rule, exit criteria, and the test that opens or closes it. A first-timer's first block is the foundation block in `methods/default-pyramidal.md`, First-timers.
2. **Season page, with week 1.** Write the season file (`data/plans/season.json` in workspace mode) and render it (`season.md` section 7). Showing the season and week 1 together in one turn is fine at onboarding: the season first, then the week. Walk the athlete through the season in three or four lines: where today sits, the block they're starting and its purpose, each race with its tier and first checkpoint. Their corrections to dates or priorities are theirs to make, and a correction applies to both: fix the season, then rebuild the week on it in the same reply.
3. **Week 1.** Sized by `planning.md` section 6 (Week 1 with a new athlete: at or below the last-4-weeks volume, or the plan's progression when they are mid-plan), every run inside the spike guard, the life-load variant from round 3 (`planning.md` section 9). When a named book's first week is bigger, run the athlete's level and close the gap through the block (`methods/index.md`, Named plans). Put the first test or checkpoint on the calendar (usually the block's opening test) and the progress board's first markers with their next test date.

   **Which week to plan** (the one rule; today is the session brief's Today line, which `week_page.py` and `season_page.py` share through `--today`):
   - **Today is Monday to Wednesday:** plan the current ISO week. It is week 1 (or, already in a plan, the plan's week N); the days already gone are marked rest, or carry what they really did.
   - **Thursday to Sunday:** the rest of this week is a **bridge**: easy running for a new athlete, the rest of the plan's week N as written (after the checks) for one already in a plan. Write it as its own week record and `week.json` (status `confirmed`, objective starting "Bridge:"), so session start sees a plan and never flags NO PLAN. Week 1 (or the plan's week N+1) starts Monday.
4. **Week page.** Write `week.json` and render it for the surface (`rituals.md`, Week page). Explain it through the one weekly shape ("Tue easy with strides, Thu steady, Sat long run, everything else easy; strength Mon and Wed").
5. **Watch question**, one round: send all to the watch / key sessions only / change something / not now. Only on a send answer, push by `connectors/index.md` section 4. No push-capable connector: "looks good (I'll make calendar/watch files) / change something", and "looks good" gets the export files (`connectors/files.md`); a chat without code: "looks good (I'll write a calendar file) / change something"; no watch at all: "looks good / change something".
6. **Write**: season plan and race records, block, week record (`draft`, then `confirmed` on their yes), zones, progress board, and decisions (method, first block, zone derivation, week 1 volume) with their data and revisit dates. Save and read back.

Done when the season page was shown with or before week 1, the week record is `confirmed` (or `draft` with "not now"), any push is recorded with its watch IDs, and the save read back.

## Step 10. Closing message

Mark onboarding complete in the store (`onboarding.status: complete`; workspace: `python3 -I <skill>/scripts/workspace_tool.py set onboarding.status=complete`), then close with what tomorrow looks like and the four things they can say. Example:

> You're set. Tomorrow is a 35-minute easy run, chatty pace; your watch has it.
> From here, four things are all you need:
> "what's today?" for today's session and why
> "done" after a session, and I'll tell you what it meant
> "I'm tired", "I'm sick" or "short on time", and I'll adjust
> "plan my week" each weekend
> What's the one thing most likely to get in the way of tomorrow's run?

End on a real question about them (`character.md`, Voice).

## Branches

### Feel-only mode (no wearable, no data, or connect later)

- **Step 3** computes nothing. Ask one round instead: how many sessions a week lately, the longest continuous run or ride, any race in the last year with its time, and (for a first-timer) whether they can run 10 minutes without stopping.
- **Zones** are plain-word effort levels with the talk test and RPE (easy = full sentences, RPE 3-4). Leave HR and pace numbers out until a test or race gives them. Estimating HRmax from age is a placeholder at best: label it as one, or skip it.
- **Readiness** runs on the check-in and sleep hours alone; say the call rests on feel (`readiness.md`).
- **Week page** targets are time and RPE. Activities are logged from what they tell you ("done, 30 min, felt easy, RPE 4"), with a phone-app screenshot or export welcome; a log with no heart rate writes `Avg HR: n/a`.
- **First checkpoint** is a simple timed effort in week 3-4 that fits their level; its result becomes the first pace anchor.
- Write `connectors.primary` as `none` and the zone anchor's source as `feel`, so a later connection knows what to replace.

### Already in a plan ("I'm week 6 of a plan")

They bring a plan they're following (a book plan, an app, a coach's PDF). Adopt it instead of building a new one:

1. **Ask for the plan** in the goals round: its name or a paste, photo or file of the remaining weeks, and which week they're in. A named book plan maps to its method file (`methods/index.md`, Named plans).
2. **Import what's left, not what's gone.** Write the remaining weeks as the season and current block (the plan's phases become blocks, its race the A race), each marked `assumed` in the decisions log: "imported from <plan>, week N of M; not yet checked against their data". The weeks already done are not invented as logs: the history sync (step 3) and the connector are their record; with no data, the week record says "before onboarding: followed <plan>, not logged".
3. **This week is the plan's week N, or a bridge** by Which week to plan (step 9), written as `week.json` from the plan's sessions, passed through the spike guard, the pace sanity check and their zones; anything that fails is changed and said in one line. Volume continues their progression (`planning.md` section 6, Week 1 with a new athlete), not the 4-week mean.
4. **The first weekly review checks reality against the plan**: what they really ran in the last weeks (from the sync) against what the plan asked, the gap named in two lines, and the next block keeps the plan, adjusts it, or replaces it, as a coach decision with its why.
5. Render the season page (`rituals.md`, Season page) so they see the rest of the plan as blocks, together with week N's page.

### They connect later

Run step 2's test pull, then steps 3 and 4 again in delta form: sync the history, compute the baseline, rebuild the zone table from data, then ask only the interview questions the data has now made relevant (a gap, a race the data shows). Replace feel targets with numbers in the current and next week, log a decision for the zone change, re-render the week page if it changed, and tell the athlete in three lines what the data showed and what changed.

### They stop mid-way

**Save as you go.** After every round, save the working copy with an `onboarding` status: the last completed step and the facts so far.

- Workspace mode: the first save runs `python3 -I <skill>/scripts/coach_init.py <dir> --last-step N` with whatever is known (name, units, timezone, connector; every option is optional, `--help` lists them), in the working directory, or in a new `coach-me/` folder inside it when it already holds unrelated files (said in one line). Later saves write into its files and update `coach.json`'s `onboarding` block (`last_step` is the last completed step, 0-9).
- Chat mode, before step 8: if the athlete says they have to go, run step 8 now with what you have; if no store is connected yet, hand them the partial folder as a zip (or, without code, the partial Ledger as a download) in one line: "Attach this next time and we'll pick up where we stopped."

**Resume.** When the store shows onboarding incomplete, greet them back in one line, say what's done ("We have your history and goals; schedule and your first week are left."), and start at the first step whose done-when isn't true. Re-ask nothing already in the store.

## Completion checklist

Coaching starts only when every line is true in the store. A line can be satisfied by an explicit "none", "not shared" or "no data".

- [ ] **Profile**: first name, units, timezone, sports, modules on, experience
- [ ] **Connector**: primary connector with a successful test pull, or `none` (feel-only); push on or off; one writer per watch
- [ ] **Store**: the coaching folder written where the card's Setup says (local, a connected store, or a zip), or the Ledger file handed over; a confirmed read-back
- [ ] **Card**: `coach-card.md` with Bio, Preferences, a filled Setup, and Personal rules (or none yet); shown to the athlete
- [ ] **Baseline**: weekly volume by sport, longest session per sport in the last 30 days, consistency, best efforts, readiness baseline, data gaps, training fingerprint (or "no data")
- [ ] **Zones**: anchor with source and date (or `feel`), table passed the pace sanity check, template values marked
- [ ] **Health**: injuries, conditions, medication (or "none" / "not shared"), illness now, any doctor's-check flag
- [ ] **Portrait**: story, loves, hates (short path: loves and hates may read "to learn")
- [ ] **Goals**: every race this season with sport, date and priority (A/B/C); each A and B goal with Dream, Target, Floor, at least one dated checkpoint and odds label
- [ ] **Method**: name, chosen by athlete or coach, why, date
- [ ] **Schedule**: available days, long day, hours per week, max weekday session, time of day, strength preference, fixed sessions, life load
- [ ] **Season and block**: season plan covering every race on the calendar, rendered as the season page with or before week 1; current block with purpose, dates, template, anchors, exit criteria
- [ ] **Week 1**: `week.json` rendered as a week page; week record `confirmed`, or `draft` after "not now"; watch IDs if pushed
- [ ] **Progress board**: first markers with baseline (or "pending test") and next test date
- [ ] **Decisions log**: method, first block, zone derivation, week 1 volume, each with data and revisit date
- [ ] **Onboarding status**: `complete`, and the closing message sent
