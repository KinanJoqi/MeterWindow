import io
import unittest
from fractions import Fraction

from meter import energy, samples, summarize


class MeterTests(unittest.TestCase):
    def test_asymmetric_crossing(self):
        self.assertEqual(energy(Fraction(300), Fraction(-900), 3600), (Fraction(75, 2), Fraction(675, 2)))

    def test_boundary_and_gap(self):
        report = summarize([(3300, 600), (3900, -600), (4200, -600), (7200, 1200), (7800, 1200)], 900)
        self.assertEqual([x["covered_seconds"] for x in report["hours"]], [300, 600, 600])
        self.assertEqual([x["import_wh"] for x in report["hours"]], [25, 0, 200])
        self.assertEqual([x["export_wh"] for x in report["hours"]], [0, 75, 0])
        self.assertEqual(report["skipped_seconds"], 3000)

    def test_equivalent_offsets_and_invalid_watts(self):
        for body in ["2026-01-01T10:00:00Z,10\n2026-01-01T11:00:00+01:00,20",
                     "2026-01-01T10:00:00,100", "2026-01-01T10:00:00Z,NaN"]:
            with self.assertRaises(ValueError):
                list(samples(io.StringIO("at,watts\n" + body)))

    def test_no_extrapolation_and_gap_threshold(self):
        self.assertEqual(summarize([(1, 200)], 10)["hours"], [])
        self.assertEqual(summarize([(1, 200), (11, 200)], 10)["hours"][0]["covered_seconds"], 10)
        self.assertEqual(summarize([(1, 200), (12, 200)], 10)["hours"], [])

    def test_offset_across_midnight(self):
        points = list(samples(io.StringIO("at,watts\n2026-01-02T00:55:00+01:00,120\n2026-01-02T01:05:00+01:00,120")))
        hours = summarize(points, 600)["hours"]
        self.assertEqual([x["utc_hour"][:13] for x in hours], ["2026-01-01T23", "2026-01-02T00"])
        self.assertEqual([x["import_wh"] for x in hours], [10, 10])
