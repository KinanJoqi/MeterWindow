"""Price measured intervals under a supplied tariff scenario."""
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, localcontext
from fractions import Fraction

from meter import energy


def decimal(value, places):
    value = Fraction(value)
    with localcontext() as ctx:
        ctx.prec = max(50, len(str(abs(value.numerator))) + places + 2)
        return format(Decimal(value.numerator) / Decimal(value.denominator), f".{places}f")


@dataclass
class Bucket:
    seconds: int = 0
    import_wh: Fraction = Fraction()
    export_wh: Fraction = Fraction()
    cost: Fraction = Fraction()
    credit: Fraction = Fraction()

    def add(self, seconds, imp, exp, rate):
        self.seconds += seconds
        self.import_wh += imp
        self.export_wh += exp
        if rate is not None:
            self.cost += imp * rate.buy / 1000
            self.credit += exp * rate.sell / 1000

    def record(self, priced=True):
        return {"seconds": self.seconds, "import_wh": decimal(self.import_wh, 6),
                "export_wh": decimal(self.export_wh, 6),
                "cost_eur": decimal(self.cost, 6) if priced else None,
                "credit_eur": decimal(self.credit, 6) if priced else None,
                "net_eur": decimal(self.cost - self.credit, 6) if priced else None}


def settle(points, book, max_gap=900):
    if max_gap <= 0:
        raise ValueError("max-gap must be positive")
    groups, known, unpriced = {}, Bucket(), Bucket()
    missing = 0
    previous = None
    for end, q in points:
        if previous is not None:
            start, p = previous
            span = end - start
            if span <= 0:
                raise ValueError("times must strictly increase")
            if span > max_gap:
                missing += span
            else:
                cursor = start
                while cursor < end:
                    rate, stop = book.segment(cursor, end)
                    midnight = (cursor // 86400 + 1) * 86400
                    stop = min(stop, midnight)
                    left = p + (q - p) * Fraction(cursor - start, span)
                    right = p + (q - p) * Fraction(stop - start, span)
                    imp, exp = energy(left, right, stop - cursor)
                    day = datetime.fromtimestamp(cursor, timezone.utc).date().isoformat()
                    group = groups.setdefault((day, rate.name if rate else None), Bucket())
                    group.add(stop - cursor, imp, exp, rate)
                    (known if rate else unpriced).add(stop - cursor, imp, exp, rate)
                    cursor = stop
        previous = end, q
    return {"priced": known.record(), "unpriced": unpriced.record(False), "measurement_gap_seconds": missing,
            "by_date_and_rate": [{"date_utc": day, "rate": name, **bucket.record(name is not None)}
                                 for (day, name), bucket in groups.items()]}
