# Strength

Everything about this athlete's strength, plyometrics, mobility, warm-ups and recovery flows. Rules and evidence: `<skill>/references/sports/strength.md`.

- `program.md`: the phased program (what each phase is for, the sessions, weekly placement). Update it at every phase change and every block review.
- `exercise-library.md`: every exercise the plan uses, with its photo id. Generated; do not edit by hand.
- `images/<id>/`: two photos per exercise (`0.jpg` start, `1.jpg` end) and `images/<id>/meta.json`, from the public free-exercise-db (Unlicense). Never copy them into the skill folder.

Photos, from the workspace root:

1. `python3 -I <skill>/scripts/exercise_images.py search split squat` finds the database id.
2. `python3 -I <skill>/scripts/exercise_images.py add <id> --name "Split squat"` downloads both photos and regenerates the library.
3. In the week file, set the exercise's `ref` to that id, then `python3 -I <skill>/scripts/exercise_images.py check data/plans/weeks/YYYY-Www.json --fill` writes the photo paths and lists anything still missing.

No network (some chat sandboxes run offline): the script says so. The exercise goes on the page as a text card (a `cue` with one or two form cues, no photos) and gets its photos in the next session with network.
