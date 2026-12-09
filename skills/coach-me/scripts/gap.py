#!/usr/bin/env python3
"""Grade-adjusted pace (GAP) per km for a run or hike FIT file, from any platform.

    python3 -I scripts/gap.py <activity.fit>

Download the activity's FIT file through the connector into its own empty directory and pass
the path. Prints a markdown table per km (moving pace, Strava-style GAP, Minetti GAP) and the
total; paste the GAP column into the log's splits.

Method:
- Records resampled every 10 m; altitude smoothed over ~60 m; grade per 10 m step.
- Like Strava, the adjustment applies to distance and only moving time counts (steps slower
  than 0.8 m/s are treated as stopped and dropped).
- Strava-style factor: 1 + 2.896 g + 15.14 g^2 (g = grade as a fraction), an approximation of
  Strava's unpublished 2017 heart-rate-based model (fellrnr.com/wiki/Grade_Adjusted_Pace); its
  minimum sits near -10% grade, like Strava's. The exact Strava number exists only on Strava.
- Minetti factor: Minetti et al. 2002 energy cost of running on grades / 3.6 J/kg/m. Downhills
  come out much cheaper than in the Strava-style model.

Exit codes: 0 table printed, 1 the file has no usable distance + altitude records, 2 usage or not a FIT file.
"""
import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # keep the skill folder free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
from coachlib import fit  # noqa: E402

F_TIMESTAMP, F_DISTANCE, F_ALTITUDE, F_ENH_ALTITUDE = 253, 5, 2, 78


def read_records(data):
    """Yield (timestamp_s, distance_m, altitude_m) from a FIT file's record messages."""
    for gnum, v in fit.decode(data):
        if gnum != fit.RECORD or F_TIMESTAMP not in v or F_DISTANCE not in v:
            continue
        alt = v.get(F_ENH_ALTITUDE, v.get(F_ALTITUDE))
        if alt is None or isinstance(alt, tuple):
            continue
        yield v[F_TIMESTAMP], v[F_DISTANCE] / 100, alt / 5 - 500


def minetti(g):
    g = max(-0.45, min(0.45, g))
    return (155.4 * g**5 - 30.4 * g**4 - 43.3 * g**3 + 46.3 * g**2 + 19.5 * g + 3.6) / 3.6


def strava(g):
    g = max(-0.45, min(0.45, g))
    return 1 + 2.896 * g + 15.14 * g**2


def fmt(sec_per_km):
    s = round(sec_per_km)
    return f"{s // 60}:{s % 60:02d}"


def compute(records):
    """Return (per_km dict, total dict) with t (s), d (m), m and s (adjusted metres)."""
    pts, nxt = [], 0.0
    for t, x, a in records:
        if x >= nxt:
            pts.append((t, x, a))
            nxt = x + 10
    alts = [p[2] for p in pts]
    smooth = [sum(alts[max(0, i - 3):i + 4]) / len(alts[max(0, i - 3):i + 4]) for i in range(len(alts))]
    total = {"t": 0.0, "d": 0.0, "m": 0.0, "s": 0.0}
    per_km = {}
    for i in range(1, len(pts)):
        dt_, dx = pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]
        if dx <= 0 or dt_ <= 0 or dx / dt_ < 0.8:
            continue
        g = (smooth[i] - smooth[i - 1]) / dx
        km = per_km.setdefault(int(pts[i][1] // 1000) + 1, {"t": 0.0, "d": 0.0, "m": 0.0, "s": 0.0})
        for r in (total, km):
            r["t"] += dt_
            r["d"] += dx
            r["m"] += minetti(g) * dx
            r["s"] += strava(g) * dx
    return per_km, total


def table(per_km, total):
    lines = ["| km | Moving pace | Strava-style GAP | Minetti GAP |", "|---|---|---|---|"]
    last_km = max(per_km)
    for k in sorted(per_km):
        r = per_km[k]
        if r["d"] < 200:
            continue
        label = f"last {r['d'] / 1000:.2f}" if k == last_km and r["d"] < 900 else str(k)
        lines.append(f"| {label} | {fmt(r['t'] / r['d'] * 1000)} | {fmt(r['t'] / r['s'] * 1000)} | {fmt(r['t'] / r['m'] * 1000)} |")
    lines.append(f"| **All** | **{fmt(total['t'] / total['d'] * 1000)}** | **{fmt(total['t'] / total['s'] * 1000)}** "
                 f"| **{fmt(total['t'] / total['m'] * 1000)}** |")
    lines.append(f"\nMoving time {total['t'] / 60:.1f} min over {total['d'] / 1000:.2f} km")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("fit_file")
    a = ap.parse_args(argv)
    try:
        data = Path(a.fit_file).read_bytes()
        per_km, total = compute(read_records(data))
    except OSError as e:
        print(f"error: cannot read {a.fit_file}: {e}", file=sys.stderr)
        return 2
    except ValueError as e:
        print(f"error: {a.fit_file}: {e}", file=sys.stderr)
        return 2
    if not per_km or total["d"] < 200:
        print(f"error: {a.fit_file} has no usable records with distance and altitude (indoor or treadmill activity?)",
              file=sys.stderr)
        return 1
    print(table(per_km, total))
    return 0


if __name__ == "__main__":
    sys.exit(main())
