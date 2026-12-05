"""Integrate irregular, signed power samples into UTC-hour energy totals."""
import argparse
import csv
import json
import re
import sys
from datetime import datetime, timezone
from fractions import Fraction


def samples(stream):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != ["at", "watts"]:
        raise ValueError("expected at,watts")
    previous = None
    for row in reader:
        try:
            stamp, power = row
            dt = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            if dt.tzinfo is None or dt.microsecond:
                raise ValueError("whole seconds and timezone required")
            epoch = int(dt.timestamp())
            if previous is not None and epoch <= previous:
                raise ValueError("timestamps must strictly increase")
            if not re.fullmatch(r"[+-]?[0-9]{1,12}(\.[0-9]{1,6})?", power):
                raise ValueError("expected decimal watts, up to 12 integer and 6 fractional digits")
            value = Fraction(power)
            previous = epoch
            yield epoch, value
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"line {reader.line_num}: {exc}") from exc


def energy(p, q, seconds):
    """Return positive and negative areas in Wh, splitting the trapezoid at zero."""
    if p * q < 0:
        first = seconds * abs(p) / (abs(p) + abs(q))
        a = abs(p) * first / 7200
        b = abs(q) * (seconds - first) / 7200
        return (a, b) if p > 0 else (b, a)
    signed = (p + q) * seconds / 7200
    return max(0, signed), max(0, -signed)


def summarize(points, max_gap):
    if max_gap <= 0:
        raise ValueError("max-gap must be positive")
    hours = {}
    skipped_seconds = intervals = count = 0
    previous = None
    for end, q in points:
        count += 1
        if previous is not None:
            start, p = previous
            span = end - start
            if span <= 0:
                raise ValueError("timestamps must strictly increase")
            if span > max_gap:
                skipped_seconds += span
                intervals += 1
            else:
                cursor = start
                while cursor < end:
                    hour = cursor // 3600 * 3600
                    stop = min(end, hour + 3600)
                    left = p + (q - p) * Fraction(cursor - start, span)
                    right = p + (q - p) * Fraction(stop - start, span)
                    imp, exp = energy(left, right, stop - cursor)
                    bucket = hours.setdefault(hour, [0, Fraction(0), Fraction(0)])
                    bucket[0] += stop - cursor
                    bucket[1] += imp
                    bucket[2] += exp
                    cursor = stop
        previous = end, q
    rows = [{"utc_hour": datetime.fromtimestamp(t, timezone.utc).isoformat(),
             "covered_seconds": sec, "import_wh": round(float(imp), 6), "export_wh": round(float(exp), 6)}
            for t, (sec, imp, exp) in hours.items()]
    return {"samples": count, "skipped_intervals": intervals, "skipped_seconds": skipped_seconds, "hours": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv")
    parser.add_argument("--max-gap", type=int, default=900, help="maximum interpolated interval in seconds")
    args = parser.parse_args()
    try:
        with open(args.csv, newline="", encoding="utf-8-sig") as file:
            print(json.dumps(summarize(samples(file), args.max_gap), indent=2))
    except (OSError, ValueError, csv.Error, OverflowError) as exc:
        print(exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
