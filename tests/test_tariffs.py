import io
import unittest
from fractions import Fraction

from meter import samples
from tariffs.rates import Rate, RateBook, read_rates
from tariffs.settlement import settle


class TariffTests(unittest.TestCase):
    def test_example_separates_two_kinds_of_gap(self):
        with open("examples/prices.csv") as f:
            book = read_rates(f)
        with open("examples/meter.csv") as f:
            data = settle(samples(f), book)
        self.assertEqual(data["unpriced"]["export_wh"], "30.000000")
        self.assertEqual(data["measurement_gap_seconds"], 3000)
        self.assertEqual(data["priced"]["net_eur"], "-0.007900")
        self.assertIsNone(data["unpriced"]["net_eur"])

    def test_rate_change_and_zero_crossing(self):
        book = RateBook([Rate("A",0,1800,Fraction("0.3"),Fraction("0.1")),
                         Rate("B",1800,3600,Fraction("0.5"),Fraction("0.2"))])
        report = settle([(0,1000),(3600,-1000)],book,3600)
        self.assertEqual(report["priced"]["net_eur"],"0.025000")
        self.assertEqual(report["priced"]["import_wh"],"250.000000")

    def test_midnight_and_empty_prices(self):
        data = settle([(86300,3600),(86500,3600)], RateBook([]),200)
        self.assertEqual([x["seconds"] for x in data["by_date_and_rate"]], [100,100])
        self.assertEqual(data["unpriced"]["import_wh"],"200.000000")

    def test_overlapping_rates_and_shapes_rejected(self):
        with self.assertRaises(ValueError):
            RateBook([Rate("a",0,3,1,1),Rate("b",2,4,1,1)])
        with self.assertRaises(ValueError):
            read_rates(io.StringIO("invalid\n"))

    def test_touching_periods_and_unpriced_prefix(self):
        book = RateBook([Rate("a",10,20,1,1), Rate("b",20,30,1,1)])
        self.assertEqual(book.segment(1,40), (None,10))
        self.assertEqual(book.segment(20,40)[0].name,"b")
        self.assertEqual(book.segment(30,40), (None,40))
