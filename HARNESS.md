# HARNESS.md

What each piece of this coach is, **why** it exists, the incident that shaped it, and how to port it. SKILL.md tells a model how to coach; AGENTS.md tells a maintainer's agent the gotchas; this file tells whoever maintains or ports the coach why.

## 1. Principles

- **The coach should never have to guess.** Every recurring task has a ritual or a script; every trap is one line in the right reference.
- **Enforce before you explain.** A script that refuses the mistake (`log_lint.py`, `package.py --check`, `ledger.py validate`, the week schema) beats a sentence that warns about it. When a script starts enforcing a rule, delete the warning.
- **One skill, every surface.** The same `skills/coach-me/` folder runs on terminal agents and uploads to web chats. Surfaces differ only in where the store lives and how the week page renders.
- **The athlete's data is theirs.** It lives in their coaching folder, on their computer or in their own file store. The skill ships no backend, holds no credentials and phones nowhere.
- **Proof, not claims.** Every verdict cites a number from the athlete's own history; every fitness claim comes from a tracked marker.
- **Character over rules.** Behaviour is carried by six traits with worked examples; hard rules are kept only for costly, irreversible acts.
- **Lean and current.** References hold only what a model can't do well by default; every change leaves them more accurate.

## 2. Pieces and why

| Piece | Why it exists |
|---|---|
| `SKILL.md` router | Every branch (onboarding, session start, daily moments, week page) needs the same first steps; everything branch-specific is disclosed behind pointers so the router stays legible |
| Onboarding | A coach without history, goals and a method gives generic plans; a coach that asks 40 questions loses the athlete. Data first, then only what data can't show, in ≤4-question rounds |
| Store (coaching folder / Ledger) | The next session knows only what was saved. Every surface gets the same markdown folder, local or in a file store the chat can write; the JSON Ledger is the backup and the last-resort single file |
| Coach card + memory check | A fresh chat knows nothing; the card tells it who the athlete is and where their folder lives, and the memory check stops the coach from coaching on data it can't see |
| Week page | Amateurs approve a picture, not a wall of text. One `week.json` drives HTML, artifact, canvas and markdown renderings |
| Watch confirm | Pushing to a watch lands on the athlete's wrist and is messy to undo |
| Connector tiers | Data access differs per brand and per surface; one decision tree ("what's on your wrist?") hides that from the athlete |
| Methods library | Athletes who know a book want it honoured; athletes who don't want the coach to pick and explain |
| Scripts | Arithmetic (GAP, zones, FIT encoding, Ledger compaction) is where LLMs make confident mistakes |

## 3. Working with the athlete

- **Structured questions, batched.** A question in prose gets lost; a tappable option gets answered.
- **Ask only what only they know.** Handing a coaching call back as a question ("Do you want anything changed for Saturday?") reads as a coach who won't coach.
- **Manual steps in one checklist.** Connecting a watch or Drive is the athlete's job; give it as one plain-language checklist with a test at the end, never scattered across replies.

## 4. Self-improvement

- **Retro** (after any change to the skill): list what had to be discovered the hard way, file each where it belongs (AGENTS.md line, reference, script check), prune what it made stale.
- **Cold-start eval** (`evals/`): a fresh model with only the skill gets a realistic athlete scenario and must reach the expected behaviour. A gap is closed only when a fresh model gets it right.
- **Instance push-back.** The maintainer runs the skill on their own training (instance #1, with a personal overlay). A generic improvement found there comes back here, stripped of anything personal.

## 5. Porting

The skill is plain markdown, JSON Schema and stdlib python. To port to a new surface: decide where the store lives (must be readable and writable by the model), how the week page renders (rich output or markdown), and how questions are asked (structured tool or numbered options). Write those three into `references/storage/chat-stores.md`, `SKILL.md` section 4 and section 6.

## 6. Incident log

These come from the private harness the skill was extracted from (details generalised).

| Incident | What changed |
|---|---|
| A wrong VDOT entered early poisoned weeks of analysis | "Every number computed or checked"; zone sanity check before publishing paces |
| A pooled HR-to-speed fit put the steady zone far slower than threshold implied | Zones derived per athlete from anchors, with a pace sanity check |
| Duplicate workouts landed on the watch | List what is scheduled, update instead of creating; one writer per watch |
| The coach gatekept a stretch goal with odds first | "Find the path": levers, checkpoints, odds in words last |
| The coach handed its own calls back as questions | Decision rights table; ask only what only the athlete knows |
| Coaching from a plan past its end date gave wrong calls | Block review before coaching from a stale block |
| The athlete had to ask "did you log my runs?" | Pull and log every new activity at session start, unprompted |
| HR blamed on one cause (heat) when pace, sleep and medication all contributed | Walk every confounder and size each one |
| The extracted skill shipped without season planning, race-day plans or post-race recovery, though the source harness had them | Parity audit against the source harness before shipping (research/04-parity-audit.md); every port runs it |
| Too many questions after every run | Verdict first from data, then at most 3 feel questions; backlog shortcut at 5+ activities |

## 7. Open problems

- Web chats without code execution can't run the scripts: GAP, FIT export and Ledger compaction are done by hand or skipped there.
- Gemini web can't overwrite a Drive file from chat, so it runs on the Ledger fallback: the athlete pastes the update into a Doc each session.
- Strava's policy limits LLM access to its official MCP (subscribers only).
- Book-method numbers were fact-checked once (2026-12); a second pass against the books themselves is still owed.
