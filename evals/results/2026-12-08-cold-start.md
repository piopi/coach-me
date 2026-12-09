# Cold-start eval 2026-12-08 (blind runs; skill copy only; connectors simulated; scripts real)

## Bugs (must fix)
- B1 DATA LOSS: `ledger.py export` drops readiness Sleep/HRV/RHR (coachlib/ledger_map.py num() only parses bare numbers but readiness.md prescribes `58 (7d 61, band 60-66)`); import then blanks the workspace log. Round trip erases history.
- B2 ledger.md says check-in items are 1-5 but schema requires strings → chat model writing ints gets import refused. Accept ints (and strings) or align docs+schema.
- B3 `coach_init.py --complete` refuses existing workspace; no script marks onboarding complete (workspace.md says it does). Add a `coach_config.py set` (or coach_init `--update`) for onboarding status, storage.mode, ledger_path, method.why/adopted_on.
- B4 schema_version mismatch: Ledger 1.1.0 vs coach.json "1.0" vs ledger.md "Version 1".
- B5 external id contract conflict: connectors/index.md §4 `<week>-<session id>` vs coros.md/schema storing connector idInPlan in watch.external_id. Define: session `id` stable (ours), `watch.external_id` = connector id; match by stored external_id, else date+name. Moving a sent session to a new date must be detected (week_page --check warns when a sent session's date changed vs watch.date).
- B6 `week_page.py --check` blocks a mid-week edit because of an unrelated incomplete session; offer `--allow-incomplete` or downgrade to warnings for already-confirmed weeks.
- B7 trends/session_brief load + trend lines meaningless on thin data (form -241%, 0.2 h/wk): suppress with "not enough history (N days)" below thresholds.
- B8 `trends.py distribution --by block` attributes planned (future) blocks as active.

## Missing capability
- M1 No VDOT / race-equivalent / Riegel / pace-table script though "computed, never recalled" is mandatory → add `scripts/paces.py` (VDOT from race, equivalents, Daniels training paces, Riegel, % of goal pace table, HRmax/HRR zone calc) + use it in onboarding step 3, zones-and-tests.md, racing.md prediction.
- M2 No script to close a block: move block-current to blocks/, set status in season.json; season exit criteria live in both season.md and season.json (one home: season.json; season.md is the human view generated or pointer).
- M3 Onboarding: say whether synced history becomes daily logs (recommended: write a `data/history/` normalized jsonl + set a "history synced through" marker so session start pulls only newer; don't write 12 months of daily logs).
- M4 Chat mode without code: hand fallbacks for validation (minimal checklist), .ics (write a tiny ICS by hand template), VDOT (table in zones-and-tests.md).
- M5 Strava/phone-only athletes without HR: log_lint must accept `Avg HR: n/a`; readiness feel-only.
- M6 Moving to ChatGPT: tell the athlete how to install the skill there (pointer to adapters) and flag in session_brief when workspace+ledger mode has a newer ledger or export is due.

## Doc friction
- D1 Question cap inconsistent: SKILL.md "≤3 feel questions" vs rituals debrief 4 items vs session-start batching; set one rule: one batch ≤4 questions; debrief ≤3 + check-in may share the batch.
- D2 First message: don't open with a store question when the athlete clearly is new or asks something direct; detect silently, ask about the store only at onboarding step 8 (and only "attach a coach file?" when returning-sounding).
- D3 Beginner/feel-only onboarding too long: define a short path (skip rounds/questions that don't apply; target ≤4 rounds).
- D4 Target rule: "what the data supports today" → for a build, Target = projected from current + realistic block gain (cite), not the current PR; odds label mapping from gap size + checkpoint status.
- D5 Trait order: ask their read first vs make one call — specify: acknowledge + one call + reason + test, question last.
- D6 Block ended but athlete continued: rule (start next block today; shorten it, don't backdate).
- D7 Readiness sleep from watch score → mapping to 1-5.
- D8 Illness day: check-in may be scored from their words; screen chest symptoms (neck check) and return rule.
- D9 Fallback tier examples vs planning.md A-F meanings mismatch in examples.
- D10 Decisions-log column order explicit in template.
- D11 Pfitzinger week-1 mileage vs "at or below last 4 weeks" rule; bridge-week vs plan alignment; brief flags bridge week as NO PLAN.
- D12 ledger export side effect (rewrites season.json) undocumented in --help.
- D13 "steady inside easy run" counts as hard day? clarify in planning.md.
- D14 Strava MCP paging/quota for 12-month sync; laps absent.
- D15 COROS push on ChatGPT unclear; state per surface.
- D16 Strength session photo rule vs offline text card OK.

## Run C additions (scenarios 11-15)
- C1 session_brief has no race-week / taper-window / race-finished trigger (SKILL §2 relies on it). Scenario 12 partial fail.
- C2 history_baseline off-by-one: 364 days flagged as gap.
- C3 race.schema prediction confidence enum = odds labels, racing.md says solid/rough/guess → align (use solid|rough|guess).
- C4 No block phase for a sport-change/bridge block → add `bridge` (or `transition-sport`) phase; transition = off-season only.
- C5 Onboarding on Mon-Wed: say week 1 = current week from tomorrow; Thu+ bridge.
- C6 Easy pace failing feel check → fallback RPE/HR rule.
- C7 week_page requires fallbacks on race sessions (duplicates race page) → exempt `race` sessions, point to race page.
- C8 Race week: one week page + race page (say so).
- C9 Full race debrief has 6 items vs 4-question cap → define 2 batches allowed for races.
- C10 After race with no next race: season review deferred ("not same breath") — state rule; transition phase: watch question skipped (say so).
- C11 season.json role cap 60 chars undocumented → document all caps in season.md or relax.
- C12 Decisions log supersede mechanic.
- C13 Blocks in season.md and season.json: trends --by block reads season.md only → season.json is the single home; season.md is a human view (pointer + regenerated table); trends reads season.json.
- C14 Return-to-run pain threshold inconsistency (5/10 soft tissue) — keep one rule, used everywhere.
- C15 Return-to-run start phase for fit athletes; pain score field in week schema (`pain_rule` text) optional.
- C16 Cut a block mid-block: script support (workspace_tool close-block --reason).
- C17 coach_init --complete prints "Next: write what onboarding learned…" (fine at init only).
- C18 week_page has no --today; SKILL §4 should name the html output.

## Grade vs Must lists
Pass: 1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 13, 14, 15. Partial: 12 (brief missed race week; coach still ran race week because the athlete asked). Fail: 10 (readiness data loss on ledger round trip).
