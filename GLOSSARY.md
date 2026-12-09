# Glossary

**Athlete**: the person being coached. Referred to as they/them unless they say otherwise.
_Avoid_: user (except when talking about the LLM chat product)

**Coach**: the LLM running this skill.

**Athlete workspace**: the folder that holds one athlete's coaching data on a terminal agent. Created by onboarding; its config is `coach.json`.

**Athlete Ledger**: the portable, versioned JSON snapshot of everything the coach must remember. Chat mode lives on it; a workspace can export and import it.
_Avoid_: profile (a profile is one part of the Ledger), memory (that is the chat product's feature)

**Store**: wherever the athlete's state lives right now: a workspace or a Ledger in a connected store.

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
