# coach-me

A training coach skill for AI assistants (Claude, ChatGPT, Gemini, Codex, Cursor). It reads your watch data, plans your training week by week, and sends workouts to your watch after you approve them.

Covers running, trail, triathlon, cycling, swimming and strength.

## Install

Download the zip from the [latest release](https://github.com/piopi/coach-me/releases/latest), then follow the steps for your app.

<details open><summary><b>Claude</b></summary>

![Installing coach-me on Claude](docs/install/install-claude.png)

</details>

<details><summary><b>ChatGPT</b></summary>

![Installing coach-me on ChatGPT](docs/install/install-chatgpt.png)

On ChatGPT Business, Enterprise or Edu you can upload `coach-me-skill.zip` under Plugins › Skills instead.

</details>

<details><summary><b>Gemini</b></summary>

Upload `coach-me-skill.zip` as a skill. Details in [adapters/gemini](adapters/gemini/README.md).

</details>

**Claude Code**

```
/plugin marketplace add piopi/coach-me
```

```
/plugin install coach-me@coach-me
```

**Codex**

```sh
codex plugin marketplace add piopi/coach-me
```

**Other terminal agents** (Gemini CLI, Cursor, or any of the above without plugins)

```sh
git clone https://github.com/piopi/coach-me.git && cd coach-me && ./install.sh
```

`./install.sh --help` lists the project-level, copy and uninstall options.

## Start

In Claude Code, run `/coach-me` (or `/coach-me:coach-me` if you installed the plugin). Anywhere else, type:

```
coach me
```

On a terminal agent, start it in an empty folder: that folder becomes your training log.

## What it does

The first session sets you up in about 10 minutes. It connects to your watch, pulls your past activities and works out where you are now. Then it asks about the things your data can't show: injuries, races coming up, how you like to train. If you follow a method (Pfitzinger, Daniels, Hansons, 80/20, Norwegian, Canova, Lydiard, Maffetone) it uses that one; if not, it picks one and tells you why.

After that, most days you'll only need one of these:

- **"what's today?"**: today's workout, why you're doing it, and a shorter or easier version if you're not feeling it.
- **"done"**: it pulls the workout from your watch and compares it with the last time you did the same session.
- **"I'm tired"**, **"I'm sick"**, **"short on time"**: it adjusts the day and the rest of the week. Being sick always means no hard sessions.
- **"plan my week"**: it asks what your week looks like, builds the plan, and shows it as a page. Nothing goes to your watch until you say so.

It also keeps a season plan for your races, plans race week and race day, and adjusts after races, injuries and time off.

## Watches

| Watch | Connection |
|---|---|
| COROS | COROS's official connector. Reads your data and sends workouts to the watch. |
| Garmin, Suunto, Wahoo | Through [intervals.icu](https://intervals.icu). Reads your data and sends workouts to the watch. |
| Polar, Apple Watch | intervals.icu or exported files for your data; a calendar file for the plan. |
| Strava | Strava's official connector, or your Strava data export. |
| None | It works from how you feel. |

Setup for each is in [connectors](skills/coach-me/references/connectors/index.md).

## Your data

In a terminal, everything is stored as text files in your folder. In Claude, ChatGPT or Gemini, it's one JSON file kept in your own Google Drive or Notion, or one you attach each time. Nothing goes through a server of ours, and no passwords or keys are stored.

You can switch between the two with `ledger.py export` and `ledger.py import`.

## Contributing

Notes for anyone changing the skill are in [AGENTS.md](AGENTS.md) and [HARNESS.md](HARNESS.md). Run the checks before opening a PR:

```sh
python3 -m unittest discover -s tests -t tests
bash tests/test_install.sh
python3 -I scripts/package.py --check
```

This is training advice, not medical advice. If something hurts, stop and see someone qualified.

MIT license.
