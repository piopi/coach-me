# Glossary

**Athlete**: the person being coached. Referred to as they/them unless they say otherwise.
_Avoid_: user (except when talking about the LLM chat product)

**Coach**: the LLM running this skill.

**Coaching folder**: one athlete's coaching data as a folder tree (`coach-card.md`, `coach.json`, `data/`), the same on every surface; only its location changes (the computer, a connected file store such as Google Drive, or a zip).

**Athlete workspace**: the coaching folder on a terminal agent, where the scripts run on it. Created by onboarding; its config is `coach.json`.

**Coach card**: `coach-card.md`, under about 60 lines: bio, preferences, setup (watch connector, storage location, units, timezone, method), personal rules and what works for me (dated patterns from their own data: days they complete, sessions they execute well, blocks that moved fitness). Portable: pasted into any agent's standing instructions, it tells a fresh chat who the athlete is and where their folder lives.

**Training fingerprint**: how an athlete trains now, read from their history at onboarding (`history_baseline.py --fingerprint`): sessions per week by sport and type, usual days, long-session day, intensity split, and the closest method with a confidence word.

**Memory check**: the first step of every session: read the card's Setup and confirm the watch connector and storage are reachable here before coaching.

**Athlete Ledger**: the portable, versioned JSON snapshot of everything the coach must remember. The export and backup of a coaching folder, and the store only when a chat has no file store and no code execution.
_Avoid_: profile (a profile is one part of the Ledger), memory (that is the chat product's feature)

**Store**: wherever the athlete's state lives right now: the coaching folder (local, in a connected file store, or a zip), or the Ledger fallback.

**Connector**: how activity and health data reach the coach: an MCP server, an API script, a file import, or manual entry.

**Method**: the training philosophy a plan follows: a named book method or the coach's default.
_Avoid_: methodology, program

**Module**: a sport add-on (trail/ultra, triathlon, bike, swim, strength) switched on at onboarding.

**Overlay**: an athlete's personal rules and portrait on top of the generic skill.

**Week page**: the visual rendering of one week's plan (`week.json`) that the athlete approves before anything goes to the watch.

**Watch push**: sending confirmed structured workouts to the athlete's watch or calendar through a connector.

**Dream / Target / Floor**: the three tiers of a goal. Dream is what they train for, Target is what checkpoints say is on, Floor is a win on a bad day.

**Checkpoint**: a dated test, tune-up race or key-session marker that re-rates the Target.

**Odds label**: how likely a goal is right now, in words (stretch bet, on the edge, on track, in the bag).
_Avoid_: percentage odds
