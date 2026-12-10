# Season plan

The season's home is `season.json` next to this file (schema: the skill's `schemas/season.schema.json`): blocks with phase, dates, purpose, exit criteria, status and exit result, and the race calendar. This table is its human view, kept in step by the scripts (`workspace_tool.py close-block`, `ledger.py import`, `season_page.py season --write-md`); when you change a block by hand, change `season.json` first, then this row, in the same turn. Exit criteria are separated by `;`. Render the season page with `season_page.py season data/plans/season.json`. Each race points at its goal: Goals holds its Dream / Target / Floor, odds and checkpoints, so change Goals first; `ledger.py export` copies those into `season.json`. The race's own name, date and priority stay as written in `season.json`: change a date in both files.

| ID | Block | Start | End | Purpose | Exit criteria | Status | Exit result |
|---|---|---|---|---|---|---|---|
