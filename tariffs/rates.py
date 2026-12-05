import csv
import re
from bisect import bisect_right
from dataclasses import dataclass
from datetime import datetime
from fractions import Fraction


@dataclass(frozen=True)
class Rate:
    name: str
    start: int
    end: int
    buy: Fraction
    sell: Fraction


def epoch(raw):
    dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if dt.tzinfo is None or dt.microsecond:
        raise ValueError("use timestamps with an offset and whole seconds")
    return int(dt.timestamp())


def price(value):
    if not re.fullmatch(r"[+-]?[0-9]{1,6}(\.[0-9]{1,6})?", value):
        raise ValueError("price must use decimal EUR/kWh")
    return Fraction(value)


class RateBook:
    def __init__(self, periods):
        self.periods = sorted(periods, key=lambda p: p.start)
        self.starts = [p.start for p in self.periods]
        prev = None
        for period in self.periods:
            if period.start >= period.end or prev is not None and period.start < prev.end:
                raise ValueError("empty or overlapping tariff intervals")
            prev = period

    def segment(self, start, end):
        """Return the active price or None, and the next cut up to end."""
        idx = bisect_right(self.starts, start) - 1
        if idx >= 0 and start < self.periods[idx].end:
            active = self.periods[idx]
            return active, min(end, active.end)
        following = idx + 1
        return None, min(end, self.starts[following]) if following < len(self.starts) else end


def read_rates(file):
    rows = csv.reader(file, strict=True)
    if next(rows, None) != ["name", "from", "until", "import_eur_kwh", "export_eur_kwh"]:
        raise ValueError("invalid tariff header")
    periods = []
    for row in rows:
        try:
            name, start, end, buy, sell = row
            if not name.strip():
                raise ValueError("tariff name required")
            periods.append(Rate(name, epoch(start), epoch(end), price(buy), price(sell)))
        except ValueError as exc:
            raise ValueError(f"tariff line {rows.line_num}: {exc}") from exc
    return RateBook(periods)
