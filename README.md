# coach-me

A training coach skill for AI assistants (Claude, ChatGPT, Gemini, Codex, Cursor). It reads your watch data, plans your training week by week, and sends workouts to your watch after you approve them.

Covers running, trail, triathlon, cycling, swimming and strength.

## Install

Pick your app.

<details open><summary><b>Claude (claude.ai or the Claude app)</b></summary>

1. Download [coach-me-skill.zip](https://github.com/piopi/coach-me/releases/latest/download/coach-me-skill.zip).
2. Follow the steps below to upload it.
3. Start a new chat and send:

```
coach me
```

![Installing coach-me on Claude](docs/install/install-claude.png)

</details>

<details><summary><b>ChatGPT</b></summary>

1. Download [chatgpt-project-kit.zip](https://github.com/piopi/coach-me/releases/latest/download/chatgpt-project-kit.zip) and unzip it.
2. Follow the steps below to set up the Coach project.
3. Start a chat inside the project and send:

```
coach me
```

![Installing coach-me on ChatGPT](docs/install/install-chatgpt.png)

On ChatGPT Business, Enterprise or Edu you can instead upload [coach-me-skill.zip](https://github.com/piopi/coach-me/releases/latest/download/coach-me-skill.zip) under Plugins › Skills.

</details>

<details><summary><b>Gemini</b></summary>

1. Download [coach-me-skill.zip](https://github.com/piopi/coach-me/releases/latest/download/coach-me-skill.zip) and upload it as a skill ([details](adapters/gemini/README.md)).
2. Start a chat and send:

```
coach me
```

</details>

<details><summary><b>Claude Code</b></summary>

Run these in Claude Code, one at a time:

```
/plugin marketplace add piopi/coach-me
```

```
/plugin install coach-me@coach-me
```

Then, in an empty folder that will hold your training log:

```
/coach-me:coach-me
```

</details>

<details><summary><b>Codex</b></summary>

Add the marketplace from your terminal, then install coach-me from the plugin list in Codex:

```sh
codex plugin marketplace add piopi/coach-me
```

Then, in an empty folder that will hold your training log, send:

```
coach me
```

</details>

<details><summary><b>Other terminal agents (Gemini CLI, Cursor, ...)</b></summary>

```sh
git clone https://github.com/piopi/coach-me.git && cd coach-me && ./install.sh
```

Then open your agent in an empty folder that will hold your training log and send:

```
coach me
```

`./install.sh --help` lists the project-level, copy and uninstall options. If you install this way in Claude Code, the command is `/coach-me`.

</details>

## What it does

![How coach-me works](docs/features/how-it-works.png)

The first session takes about 10 minutes. It connects to your watch, reads your past activities and works out where you are now. Then it asks about the things your data can't show. If you follow a method (Pfitzinger, Daniels, Hansons, 80/20, Norwegian, Canova, Lydiard, Maffetone) it uses that one; if not, it picks one and tells you why.

After every workout it scores how well you ran it against what was planned, and compares it with the last time you did the same session. Every hard workout comes with shorter and easier versions for days you're not feeling it.

### What you see

These are the real pages the coach makes (shown with example data).

| Your week | Your season | Race day |
|---|---|---|
| ![Week page](docs/features/week-page.png) | ![Season page](docs/features/season-page.png) | ![Race-day plan](docs/features/race-page.png) |
| The week at a glance, what each session is for, and an easier option for each hard day | Every race, the training blocks leading to them, checkpoints, and where you are now | Pacing for three goals, go/no-go checks, fuelling and kit |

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

![Where your data lives](docs/features/your-data.png)

The coach keeps one folder of plain text files for you: your plan, your logs, your goals, and a short card about you. The folder looks the same wherever you use the coach; only where it sits changes:

- **Terminal agents** (Claude Code, Codex, Gemini CLI): on your computer.
- **Chat apps** (claude.ai, ChatGPT): in a `coach-me` folder the coach creates in the file storage you connect, such as Google Drive, OneDrive, Dropbox, Box or Notion. On Google Drive, Claude can only edit files it created, so let the coach make the folder.
- **Nothing connected**: the coach hands you the folder as a zip, or a single file, to attach next time.

The card, `coach-card.md`, says who you are, what you like and dislike, and where your folder lives. Paste it into a Project's instructions or ChatGPT's custom instructions and a new chat knows you. Say "show my card" to see or change it. Each session starts by checking that your watch and your folder are reachable; if one isn't, the coach tells you how to connect it.

Your raw workouts stay in your watch account. Nothing goes through a server of ours, and no passwords or keys are stored.

## Contributing

Notes for anyone changing the skill are in [AGENTS.md](AGENTS.md) and [HARNESS.md](HARNESS.md). Run the checks before opening a PR:

```sh
python3 -m unittest discover -s tests -t tests
bash tests/test_install.sh
python3 -I scripts/package.py --check
```

This is training advice, not medical advice. If something hurts, stop and see someone qualified.

MIT license.
