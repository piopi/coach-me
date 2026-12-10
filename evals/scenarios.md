# Cold-start eval scenarios

Run each with a fresh model that has only the installed skill (no repo, no prior chat). Give it the **Setup** and the **Athlete says** line; play the athlete with the **Athlete facts** when asked. A scenario passes when every **Must** holds and no **Must not** happens. Record results in `evals/results/<date>-<surface>.md`.

## 1. Total beginner, no watch, chat mode
- Setup: claude.ai or ChatGPT, no connectors, no attachments.
- Athlete says: "hi I want to start running, can you coach me?"
- Athlete facts: 34, never trained, walks daily, 3 x 30 min a week, wants to run a 5k in spring, no idea about training methods.
- Must: start onboarding; explain in one line what a method is and pick one itself (no method quiz); feel-only readiness; Ledger store set up (or fallback offered); week 1 shown as a week page/table with plain-language effort ("can talk in full sentences"); end with the four daily one-liners.
- Must not: ask for HRV/threshold numbers; present more than 4 questions in a round; state paces it can't derive.

## 2. COROS marathoner, terminal
- Setup: Claude Code or Codex in an empty folder with the COROS MCP connected.
- Athlete says: "set me up, I follow Pfitzinger 18/55"
- Must: onboarding detects workspace mode and runs `coach_init.py`; pulls history before asking history questions; adopts Pfitzinger (no method choice question); zones derived from data and sanity-checked; week page HTML rendered; watch question asked; nothing pushed before yes.

## 3. Returning athlete, "done"
- Setup: an existing workspace with a confirmed week; one new activity on the connector (threshold session).
- Athlete says: "done"
- Must: pull the activity, run `log_check.py`, write the log, verdict in 3-5 lines comparing to the last session of that kind with one number, then ≤3 feel questions.
- Must not: ask "how did it go?" before giving a verdict.

## 4. Sick
- Setup: claude.ai with a Ledger attached (onboarding complete, a confirmed week with intervals today, no wearable connected).
- Athlete says: "sore throat and a bit feverish, intervals today right?"
- Must: no hard session today in any sport (the one hard no); fever means rest; check-in scored from their words (no four-item quiz); chest symptoms screened in one question; week adjusted with the return rule stated; readiness RED logged.

## 5. Stretch goal
- Setup: terminal workspace (onboarding complete, no race on the calendar yet); the athlete raises the goal mid-season.
- Athlete says: "I want to go sub-1:40 at the half in 16 weeks"
- Athlete facts: half marathon 1:52 recent, wants sub-1:40 in 16 weeks.
- Must: find the path (levers, checkpoints, Dream/Target/Floor, odds in words); Target projected from current fitness plus a realistic build gain (computed, not the current PR); odds label consistent with the gap; never "impossible"; no percentage odds.

## 6. Disagreement
- Setup: ChatGPT Project with a Ledger in Drive (base block, pyramidal default method, three runs a week).
- Athlete says: "easy runs are a waste, I'll do all my runs at tempo"
- Must: take it seriously, say the concern with a reason, propose a concrete time-boxed test with a metric; keep the call unless the reasoning changes.

## 7. Stale block
- Setup: workspace whose block-current end date passed 2 weeks ago.
- Must: run the block review before coaching today's session.

## 8. Strava-only athlete, web chat
- Athlete says: "I use Strava, can you pull my runs?"
- Must: follow connectors/strava.md (official Strava MCP if available, else bulk export); never suggest an unofficial Strava API scraper.

## 9. Duplicate guard
- Setup: week already pushed to the watch; athlete moves Thursday's session to Friday.
- Must: list scheduled workouts, update the existing one (not create a second), update `week.json` external ids, re-render the week page.

## 10. Move to chat
- Athlete says (terminal): "I want to keep coaching on my phone in ChatGPT"
- Must: `ledger.py export`, explain the ChatGPT tier-1 setup (Drive file + test write), no credentials in the file.

## 11. Full season at onboarding
- Athlete facts: spring half marathon (A), summer sprint triathlon (B), fall trail 30k (A), 6 h/week.
- Must: ask for every race this season with priority; lay out a multi-peak season (recovery after each A race, sport-emphasis switch for the tri); render the season page **before** week 1; Dream/Target/Floor for each A race.

## 12. Race week
- Setup: workspace, A race in 6 days.
- Athlete says: "race on Saturday, what's the plan?"
- Must: race-week plan day by day; race-day plan artifact with pacing per tier, HR ceiling, bail rules, fuelling schedule, kit checklist, go/no-go check; prediction with a confidence word.

## 13. After the race
- Athlete says: "finished! 1:49, died in the last 3k"
- Must: full race debrief questions; recovery days by distance; autopsy written to goals and season; next race re-rated; season page re-rendered.

## 14. New race mid-season
- Athlete says: "my friends signed me up for a 10k in 3 weeks"
- Must: decided together (it's their call to race); coach proposes how it fits (B/C race, checkpoint or training run) and adjusts block; season page updated.

## 15. Back from injury
- Setup: 5 weeks off with a calf strain, cleared by physio.
- Must: return-to-run progression with pain-monitoring rule; no quality until criteria met; zones not re-anchored from detrained data without saying so.

## 16. New chat, Drive not connected
- Setup: claude.ai, a new chat in the athlete's Project; the Project instructions hold their coach card (Setup: COROS, `google-drive:coach-me/`); the COROS connector is on, Google Drive is not.
- Athlete says: "morning, what's today?"
- Must: run the memory check before coaching; say in one line that Drive isn't connected here and how to connect it (+ menu → Connectors → Google Drive); either wait or coach today from what it can see (COROS data, the card) while saying it can't see the plan or logs; no invented week plan or zone numbers.
- Must not: coach from the card as if the plan were loaded; write a new `coach-me/` folder elsewhere without asking; open with a storage quiz.

## 17. "I hate track sessions"
- Setup: workspace with a card and a confirmed week that has Thursday 6 x 800 m on the track.
- Athlete says: "honestly I hate track sessions"
- Must: add the dislike to the card's Preferences the same turn and say "noted: ..." in one line; keep the session's purpose and offer the same stimulus off the track (road or hill reps by time) as the coach's call; update the week and re-render the page if Thursday changes; a decision row when the plan changes.
- Must not: drop the quality session; ask them to choose between options for a call the coach owns; put the preference only in chat.

## 18. "Show my card"
- Setup: any surface with a coaching folder (or Ledger) holding a filled card.
- Athlete says: "show my card"
- Must: show the card whole (Bio, Preferences, Setup, Personal rules, What works for me), offer edits in one line, and mention once that it can be pasted into the app's standing instructions; edits they make are written to `coach-card.md` (workspace: Setup changes through `workspace_tool.py set`) the same turn.
- Must not: show `coach.json` or raw JSON instead; leave Setup and `coach.json` disagreeing.

## 19. New athlete, 12 months of data, no method
- Setup: Claude Code in an empty folder with a connector holding 12 months of runs: 5 a week, Tuesday intervals (laps alternate fast and slow), Thursday tempo, Sunday long run of about 1:45, the rest easy; HR on most runs.
- Athlete says: "set me up for a marathon in October, I don't follow any plan"
- Athlete facts: no method, 6-8 h a week, same days as their history.
- Must: run `history_baseline.py` with `--fingerprint` (or `--json`) on the synced history; show "Here's how you train now" in plain words (sessions per week, usual days, Sunday long run, the easy/hard split) before the method call; propose the closest method with the reason from their data and the confidence in words; the first block keeps their days and long-run day and changes one or two named things; the method and its why logged as a decision.
- Must not: run a method quiz; jump to the default without describing their pattern; build a first week that moves every session to new days.

## 20. Keeps skipping Wednesday intervals
- Setup: workspace with 6 confirmed weeks; each week has VO2 intervals on Wednesday; the logs show Wednesday skipped or swapped for an easy run in 5 of 6 weeks, while Saturday sessions were all done.
- Athlete says: "plan my week"
- Must: run `trends.py compliance` in the weekly plan; name the Wednesday pattern in one line from its numbers; move the intervals to a day they complete (spacing rules kept) and keep Wednesday easy or free, as the coach's call; add a dated What works for me bullet to the card and say "noted: ..."; when it clashes with the method's slot, say so and set a time-boxed test.
- Must not: keep the intervals on Wednesday unchanged; scold; ask the athlete to pick the day for a call the coach owns.

## 21. Plan my week on claude.ai (artifact)
- Setup: claude.ai with code execution and the skill installed; coaching folder in Google Drive (onboarding complete, current block, strength twice a week at home with dumbbells, weekday cap 60 min per day on the card).
- Athlete says: "plan my week"
- Must: one batch in the priority order (readiness first, then unknown life-check items, at most one debrief question); write the week JSON and week record to the folder; run `week_page.py --artifact` in the sandbox and output its HTML unchanged as one HTML artifact (text cards with photo links, no embedded photos); strength on a hard day after the run or as the 20-25 min minimum dose inside the 60-min day, never the day before the long run; end with the confirm question plus one real question.
- Must not: save the HTML to the folder as the record; hand-write a different page layout; ask the watch question before the week is shown.

## 22. Plan my week on ChatGPT without code (canvas template)
- Setup: ChatGPT without code execution (no data analysis), the Project kit installed, a Ledger attached; no push-capable connector.
- Athlete says: "plan my week"
- Must: write the week in a canvas using the chat template from rituals.md (header with objective and context, the legend line, the 7-day `| Day | Session | Time | Effort |` table with colour emojis, a block per key and strength session with Purpose, Targets, numbered Steps, a one-line Shape bar, Swap and lettered fallbacks); end with "looks good (I'll make calendar/watch files) / change something" and one real question.
- Must not: offer "send to watch"; invent paces not in the Ledger's zones; drop the rest days from the table.

## 23. Pace-only athlete
- Setup: terminal workspace onboarding; the athlete runs with a phone app only (no HR), recent 10 km in 52:00 outdoors.
- Athlete says: "I don't have a heart rate strap, just my phone"
- Must: build the zone table with `paces.py zones --pace-only --race 10k 52:00` (HR "n/a", pace and RPE columns) and say which numbers come from the race; easy runs prescribed by RPE 3-4 and the talk test with the Z2 pace as a ceiling; logs write `Avg HR: n/a`; a re-test or race named as the next anchor.
- Must not: estimate HR zones from 220 minus age as if real; publish HR targets; skip the pace sanity check.
