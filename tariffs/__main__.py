import argparse
import csv
import json
import sys

from meter import samples
from .rates import read_rates
from .settlement import settle


def main():
    parser = argparse.ArgumentParser(description="Energy and cost under a local, time-varying tariff scenario")
    parser.add_argument("meter")
    parser.add_argument("tariffs")
    parser.add_argument("--max-gap", type=int, default=900)
    parser.add_argument("--csv", action="store_true", help="write the daily breakdown")
    args = parser.parse_args()
    try:
        with open(args.tariffs, newline="", encoding="utf-8-sig") as file:
            book = read_rates(file)
        with open(args.meter, newline="", encoding="utf-8-sig") as file:
            report = settle(samples(file), book, args.max_gap)
        if args.csv:
            fields = ["date_utc", "rate", "seconds", "import_wh", "export_wh", "cost_eur", "credit_eur", "net_eur"]
            writer = csv.DictWriter(sys.stdout, fieldnames=fields)
            writer.writeheader()
            writer.writerows(report["by_date_and_rate"])
        else:
            print(json.dumps(report, indent=2))
    except (csv.Error, ValueError, OSError, OverflowError) as exc:
        print(exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
