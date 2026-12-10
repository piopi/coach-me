"""paces.py against Daniels' published tables (Daniels' Running Formula, Tables 1 and 2, as reproduced at
coacheseducation.com/endur/jack-daniels-nov-00.php, checked 2026-12-08) and the worked examples in the references."""
import json
import re
import unittest

from helpers import SKILL, run

import paces

# VDOT -> Table 1 race times (5k, 10k, HM, M) and Table 2 paces (E/L per km, M per mile, T per km, I per km, R per 400 s).
DANIELS = {
    30: {"5k": "30:40", "10k": "63:46", "hm": "2:21:04", "m": "4:49:17", "E": "7:37", "Mmi": "11:02", "T": "6:24", "I": None, "R400": 136},
    40: {"5k": "24:08", "10k": "50:03", "hm": "1:50:59", "m": "3:49:45", "E": "6:07", "Mmi": "8:46", "T": "5:06", "I": "4:42", "R400": 106},
    50: {"5k": "19:57", "10k": "41:21", "hm": "1:31:35", "m": "3:10:49", "E": "5:07", "Mmi": "7:17", "T": "4:15", "I": "3:55", "R400": 87},
    60: {"5k": "17:03", "10k": "35:22", "hm": "1:18:09", "m": "2:43:25", "E": "4:25", "Mmi": "6:14", "T": "3:40", "I": "3:23", "R400": 75},
    70: {"5k": "14:55", "10k": "31:00", "hm": "1:08:21", "m": "2:23:10", "E": "3:54", "Mmi": "5:28", "T": "3:14", "I": "2:59", "R400": 65},
}
TOL = 0.01  # ±1%


def secs(text):
    return paces.parse_time(text)


class DanielsTableTest(unittest.TestCase):
    def close(self, got, want, what):
        self.assertLessEqual(abs(got - want) / want, TOL, f"{what}: got {got:.1f}, want {want:.1f}")

    def test_vdot_from_table_races(self):
        for vd, row in DANIELS.items():
            for d in ("5k", "10k", "hm", "m"):
                self.assertAlmostEqual(paces.vdot(paces.parse_dist(d), secs(row[d])), vd, delta=0.5, msg=f"VDOT {vd} {d}")

    def test_equivalents(self):
        for vd, row in DANIELS.items():
            for d in ("10k", "hm", "m"):
                self.close(paces.race_time(vd, paces.parse_dist(d)), secs(row[d]), f"VDOT {vd} {d}")

    def test_training_paces(self):
        for vd, row in DANIELS.items():
            tp = paces.training_paces(vd)
            self.close(tp["E"][0], secs(row["E"]), f"VDOT {vd} E")
            self.close(tp["M"] * paces.MILE_KM, secs(row["Mmi"]), f"VDOT {vd} M")
            self.close(tp["T"], secs(row["T"]), f"VDOT {vd} T")
            if row["I"]:
                self.close(tp["I"], secs(row["I"]), f"VDOT {vd} I")
            self.assertLessEqual(abs(tp["R"] * 0.4 - row["R400"]), 1.5, f"VDOT {vd} R per 400")
            self.assertGreater(tp["E"][1], tp["E"][0])
            self.assertTrue(tp["E"][0] > tp["M"] > tp["T"] > tp["I"] > tp["R"], f"VDOT {vd} paces not monotonic")


class ReferenceExamplesTest(unittest.TestCase):
    def test_riegel_threshold_example(self):  # zones-and-tests.md: 10K in 46:00 -> threshold ≈ 4:40/km
        self.assertEqual(paces.fmt_pace(paces.riegel_threshold(10, secs("46:00"))), "4:40")

    def test_goal_conventions(self):  # canova.md: 3:30 marathon, MP 4:59/km
        mp = secs("3:30:00") / 42.195
        self.assertEqual(paces.fmt_pace(mp), "4:59")
        self.assertEqual(paces.fmt_pace(mp * (2 - 0.95)), "5:14")
        self.assertEqual(paces.fmt_pace(mp * (2 - 1.05)), "4:44")
        self.assertEqual(paces.fmt_pace(mp * (2 - 1.10)), "4:29")
        self.assertEqual(paces.fmt_pace(mp / 0.95), "5:14")
        self.assertEqual(paces.fmt_pace(mp / 1.05), "4:44")

    def test_riegel(self):
        self.assertEqual(paces.fmt_time(paces.riegel(secs("20:00"), 5, 10)), "41:42")

    def test_hrr_template_matches_reference(self):
        """HRR_TEMPLATE mirrors the zone table in zones-and-tests.md (the home of the numbers)."""
        text = (SKILL / "references" / "science" / "zones-and-tests.md").read_text()
        tops = []
        for name, _ in paces.HRR_TEMPLATE[:-1]:
            row = next(l for l in text.splitlines() if l.startswith(f"| **{name}**"))
            tops.append(max(int(n) for n in re.findall(r"(\d+)%", row.split("|")[-2])) / 100)
        self.assertEqual(tops, [f for _, f in paces.HRR_TEMPLATE[:-1]])
        z5 = next(l for l in text.splitlines() if l.startswith("| **Z5"))
        self.assertIn(f"{round(paces.HRR_TEMPLATE[-2][1] * 100)}%", z5)


class ParseTest(unittest.TestCase):
    def test_pace_only_zones(self):
        r = run("paces.py", "zones", "--pace-only", "--race", "10k", "50:00")
        self.assertEqual(r.returncode, 0, r.stderr)
        head = "| " + " | ".join(paces.PACE_ONLY_HEADERS) + " |"
        self.assertIn(head, r.stdout)
        self.assertEqual(paces.PACE_ONLY_HEADERS[:4], paces.ZONES_MD_HEADERS[:4])  # zones.md shape + RPE after Pace
        rows = [ln for ln in r.stdout.splitlines() if re.match(r"\| Z\d", ln)]
        self.assertEqual(len(rows), 6)
        self.assertTrue(all("| n/a |" in ln for ln in rows), rows)
        self.assertIn("| Z2 Easy | easy, chatty | n/a | 6:07-6:43 | 3-4 | | |", r.stdout)  # Daniels E at VDOT 40
        self.assertIn("| Z1 Recovery | very easy, could chat forever | n/a | >= 6:44 | 2-3 | | |", r.stdout)
        data = json.loads(run("paces.py", "zones", "--pace-only", "--race", "5k", "24:06", "--json").stdout)
        self.assertIsNone(data["hr"])
        for km, t in (("5k", "30:41"), ("10k", "50:00"), ("hm", "1:31:31"), ("5k", "14:56")):  # monotonic, no gaps
            zs = paces.pace_only_zones(paces.parse_dist(km), paces.parse_time(t))
            for (_a, lo_a, _ha), (_b, _lb, hi_b) in zip(zs, zs[1:]):
                self.assertEqual(lo_a, hi_b + 1, (km, t, zs))
        r = run("paces.py", "zones", "--pace-only")
        self.assertEqual(r.returncode, 2)
        self.assertIn("--race", r.stderr)
        r = run("paces.py", "zones")
        self.assertEqual(r.returncode, 2)

    def test_zone_rpe_matches_reference(self):
        """ZONE_RPE mirrors the RPE table in zones-and-tests.md, Pace-only athletes."""
        text = (SKILL / "references" / "science" / "zones-and-tests.md").read_text()
        sect = text[text.index("## Pace-only athletes"):text.index("## Bike: FTP")]
        for zone, rpe in paces.ZONE_RPE.items():
            self.assertRegex(sect, rf"\| {re.escape(zone)} \| {re.escape(rpe)} \|")

    def test_dist(self):
        self.assertEqual(paces.parse_dist("5k"), 5)
        self.assertEqual(paces.parse_dist("HM"), 21.0975)
        self.assertEqual(paces.parse_dist("m"), 42.195)
        self.assertEqual(paces.parse_dist("12.5"), 12.5)
        self.assertEqual(paces.parse_dist("12km"), 12)
        self.assertEqual(paces.parse_dist("800m"), 0.8)
        self.assertAlmostEqual(paces.parse_dist("13.1mi"), 21.08241, places=4)
        with self.assertRaises(paces.UsageError):
            paces.parse_dist("far")

    def test_time_and_pace(self):
        self.assertEqual(secs("1:31:35"), 5495)
        self.assertEqual(secs("19:57"), 1197)
        with self.assertRaises(paces.UsageError):
            secs("1:75:00")
        self.assertEqual(paces.parse_pace("4:35"), 275)
        self.assertAlmostEqual(paces.parse_pace("8:00/mi"), 480 / paces.MILE_KM)
        self.assertEqual(paces.parse_pace_range("6:00-5:30"), (330, 360))


class CliTest(unittest.TestCase):
    def test_help(self):
        p = run("paces.py", "--help")
        self.assertEqual(p.returncode, 0)
        for cmd in ("vdot", "riegel", "threshold", "goal", "zones", "sanity"):
            self.assertIn(cmd, p.stdout)

    def test_vdot_json(self):
        p = run("paces.py", "vdot", "--race", "5k", "19:57", "--json")
        self.assertEqual(p.returncode, 0, p.stderr)
        d = json.loads(p.stdout)
        self.assertEqual(d["vdot"], 50.0)
        self.assertEqual(d["paces_per_km"]["T"], "4:15")
        self.assertEqual(d["paces_per_mile"]["T"], "6:51")

    def test_threshold_and_riegel(self):
        p = run("paces.py", "threshold", "--race", "10k", "46:00")
        self.assertIn("Riegel (exponent 1.06): 4:40/km", p.stdout)
        self.assertIn("VDOT T pace:", p.stdout)
        self.assertIn("Gap Riegel vs VDOT", p.stdout)
        p = run("paces.py", "riegel", "--race", "hm", "1:45:00", "--to", "m")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("Caveat:", p.stdout)

    def test_goal(self):
        d = json.loads(run("paces.py", "goal", "--time", "3:30:00", "--dist", "m", "--json").stdout)
        self.assertEqual([r["pct"] for r in d["rows"]], list(range(80, 116, 5)))
        self.assertEqual(d["rows"][3]["pace_convention_per_km"], "5:14")

    def test_zones(self):
        d = json.loads(run("paces.py", "zones", "--max-hr", "190", "--rest-hr", "50", "--lthr", "172", "--json").stdout)
        self.assertEqual(d["hrr"], 140)
        self.assertEqual(d["zones"][0]["hi_bpm"], round(50 + 0.58 * 140))
        self.assertEqual(d["zones"][1]["lo_bpm"], d["zones"][0]["hi_bpm"] + 1)
        self.assertEqual(d["zones"][-1]["hi_bpm"], 190)
        self.assertTrue(d["lthr"]["inside_template_z4b"])
        d = json.loads(run("paces.py", "zones", "--max-hr", "190", "--rest-hr", "50", "--lt1", "150", "--json").stdout)
        self.assertEqual(d["zones"][1]["hi_bpm"], 150)
        self.assertFalse(d["zones"][1]["template"])
        self.assertEqual(run("paces.py", "zones", "--max-hr", "50", "--rest-hr", "60").returncode, 2)
        md = run("paces.py", "zones", "--max-hr", "188", "--rest-hr", "52").stdout
        self.assertIn("| Zone | Plain words | HR (bpm) | Pace (/km) | Power (W) | Swim (/100m) |", md)  # zones.md shape
        self.assertIn("| Z1 Recovery | very easy, could chat forever | <= 131 | | | |", md)
        self.assertIn("| Z5 VO2 / speed | very hard, few words | >= 173 | | | |", md)

    def test_sanity(self):
        p = run("paces.py", "sanity", "--threshold", "4:40", "--easy", "5:40-6:15")
        self.assertEqual(p.returncode, 0, p.stdout)
        p = run("paces.py", "sanity", "--threshold", "4:40", "--easy", "4:30-5:00")
        self.assertEqual(p.returncode, 1)
        self.assertIn("FAIL monotonic", p.stdout)
        p = run("paces.py", "sanity", "--threshold", "4:40", "--easy", "5:40-6:15", "--logged-easy", "5:20-5:35")
        self.assertEqual(p.returncode, 1)
        self.assertIn("Fallback:", p.stdout)
        self.assertIn("RPE 3-4", p.stdout)
        p = run("paces.py", "sanity", "--threshold", "4:40", "--easy", "5:40-6:15", "--logged-easy", "5:31-5:50")
        self.assertEqual(p.returncode, 0, p.stdout)  # 9 s/km faster than the band: inside the 10 s/km tolerance
        self.assertIn("tolerance", p.stdout)
        p = run("paces.py", "sanity", "--threshold", "4:40", "--easy", "5:40-6:15", "--logged-easy", "5:29-5:50")
        self.assertEqual(p.returncode, 1, p.stdout)  # 11 s/km faster: fails
        p = run("paces.py", "sanity", "--threshold", "4:20", "--easy", "5:40-6:15", "--race", "10k", "46:00")
        self.assertEqual(p.returncode, 1)
        self.assertIn("FAIL threshold agrees", p.stdout)

    def test_bad_input(self):
        p = run("paces.py", "vdot", "--race", "5k", "abc")
        self.assertEqual(p.returncode, 2)
        self.assertIn("h:mm:ss", p.stderr)


if __name__ == "__main__":
    unittest.main()
