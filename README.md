# endurance-coach

An AI endurance coach you run on your own LLM: Claude, ChatGPT, Gemini, Codex, Cursor. It onboards you, reads your watch data, plans your week as a visual page, sends workouts to your watch when you say yes, and adjusts when life happens.

For runners, trail runners, triathletes, cyclists and swimmers, from first 5k to sub-3 marathon. Strength is built in.

## What using it feels like

You only ever need four phrases:

| Say | You get |
|---|---|
| **"what's today?"** | Today's session, why it matters, the targets in plain words and numbers, and an easier version if you're tired |
| **"done"** | Your run pulled from your watch, a 3-5 line verdict compared with last time, and a couple of feel questions |
| **"I'm tired / sick / short on time"** | The day and the week adjusted. Being sick always means no hard sessions |
| **"plan my week"** | A quick life check, then your week as a page you can read at a glance. If you're happy with it: *send it to my watch* |

The first time, it onboards you in about 10 minutes:

1. You say which watch you have.
2. It syncs your history and works out your baseline.
3. It asks only what the data can't show.
4. You set your goals: a Dream, a Target and a Floor.
5. It picks a training method, or follows the one you name.

Methods it can follow: Pfitzinger, Daniels, Hansons, 80/20, Norwegian, Canova, Lydiard and Maffetone. If you don't know them, it picks for you and explains why.

## Install

### Terminal agents (Claude Code, Codex, Gemini CLI, Cursor)

```sh
git clone https://github.com/piopi/endurance-coach && cd endurance-coach
./install.sh
```

Then open an empty folder for your coaching, start your agent there and say **"coach me"**. Your data is stored as plain markdown in that folder. `./install.sh --help` shows the project-level, copy and uninstall options.

### Web chats

```sh
python3 -I scripts/package.py   # builds dist/endurance-coach-skill.zip and the ChatGPT Project kit
```

- **claude.ai**: upload the zip as a skill ([adapters/claude-ai](adapters/claude-ai/README.md)).
- **ChatGPT**: upload the zip as a skill, or use the Project kit on personal plans ([adapters/chatgpt](adapters/chatgpt/README.md)).
- **Gemini**: upload the zip as a skill ([adapters/gemini](adapters/gemini/README.md)).

Web chats have no folder, so the coach saves your state as one small JSON file, the **Athlete Ledger**. It goes in your own Google Drive (best), in Notion, or in a file you re-attach. You can move between terminal and chat at any time: `ledger.py export` / `import`.

## Watches and data

| On your wrist | How it connects |
|---|---|
| COROS | Official COROS MCP: reads your data and sends workouts to the watch |
| Garmin, Suunto, Wahoo | intervals.icu (free API key on terminal; MCP on web): reads your data and sends workouts to the watch |
| Polar, Apple Watch | intervals.icu or export files to read; calendar (.ics) for the plan |
| Strava only | Strava's official MCP, or your Strava bulk export |
| Nothing | Feel-only mode: talk test and effort scale |

The details are in [connectors/index.md](skills/endurance-coach/references/connectors/index.md). Nothing goes to your watch until you say yes, and a moved session updates the existing workout instead of creating a duplicate.

## Privacy

Your data stays in your folder or your own Drive or Notion. This repo has no server, holds no credentials and sends nothing anywhere.

## For maintainers

- [AGENTS.md](AGENTS.md): gotchas for agents editing the skill.
- [HARNESS.md](HARNESS.md): why each piece exists, and the incident log.
- [docs/wayfinder/](docs/wayfinder/map.md): the decisions, with their research.
- Tests: `python3 -m unittest discover -s tests -t tests`, `bash tests/test_install.sh`, `python3 -I scripts/package.py --check`.
- Cold-start evals: [evals/scenarios.md](evals/scenarios.md).

Coaching advice is not medical advice. Stop for pain, and see a doctor for anything that worries you.

MIT licensed.
