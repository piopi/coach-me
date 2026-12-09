# Workout bank

This athlete's named sessions: the ones the plan repeats, with their fallback tiers, so a week is built by picking from here and progressing a lineage (`data/plans/block-current.md`). Targets name zones, never numbers: the numbers live only in `data/plans/zones.md`. Tier tables and their rules: `<skill>/references/planning.md` section 8.

Add a session when the plan uses it twice; retire one that stops serving a goal. Each entry:

- **Name** and **sport**, the **lineage** it belongs to (if any), and the **purpose** in one plain line.
- **Structure:** warm-up, main set with zone targets, cool-down; total time.
- **When to use:** phase, weeks to the race, what it must not sit next to.
- **Fallback tiers:** A = as prescribed, then down; each lower tier still trains something.
- **Last done:** date and the tier executed.

## Example entries (replace with the athlete's own)

### Threshold cruise intervals
- **Sport:** run. **Lineage:** threshold. **Purpose:** raise the pace they can hold for an hour.
- **Structure:** 15 min easy with 4 strides; 3 x 10 min at threshold (threshold zone in zones.md) with 2 min jog; 10 min easy. About 60 min.
- **When to use:** base and build, at most once a week; never the day before the long run.
- **Fallback tiers:**
  - A: As prescribed.
  - B: Hold threshold HR, let pace drift slower.
  - C: Shorter reps, same total time at threshold.
  - D: 1 km reps with short jogs.
  - E: Steady run (steady zone).
  - F: Easy and home.
- **Last done:**

### Long run, easy
- **Sport:** run. **Lineage:** long run. **Purpose:** aerobic endurance and time on feet.
- **Structure:** continuous at easy, chatty effort (easy zone), fuel practised on runs over 75 min.
- **When to use:** every week except deload and race weeks; the week's anchor.
- **Fallback tiers:**
  - A: As prescribed.
  - B: Same time, slower and with walk breaks on hills.
  - C: Cut by a quarter.
  - D: Cut by half.
  - E: Easy run of normal length.
  - F: Rest; the next long run does not make it up.
- **Last done:**

### Strength A, minimum dose
- **Sport:** strength. **Lineage:** strength. **Purpose:** keep strength through a busy week.
- **Structure:** the "Minimum dose" table in `data/strength/program.md`, about 25 min.
- **When to use:** busy and crashed weeks; any week strength was missed the week before.
- **Fallback tiers:**
  - A: As prescribed.
  - B: Two sets instead of three, same load.
  - C: Main lifts only.
  - D: One hard set of each main lift.
- **Last done:**
