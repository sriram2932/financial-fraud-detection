"""Command line: rank, score, explain, validate.

Exit codes: 0 is fine, 1 means --fail-on-flag found a flagged company,
2 means bad input.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import report
from .anomaly import find_anomalies
from .beneish import assess_all
from .model import load_companies

DEFAULT_DATA = Path(__file__).resolve().parent.parent / "data" / "sample_companies.json"


def _load(path: str | None):
    companies = load_companies(path or DEFAULT_DATA)
    assessments = assess_all(companies)
    return assessments, find_anomalies(assessments)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="financial-fraud-detection",
        description="Screen company accounts for earnings manipulation "
                    "with the Beneish M-Score and a peer anomaly check.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    rank = sub.add_parser("rank", help="rank every company, riskiest first")
    rank.add_argument("file", nargs="?", help="JSON or CSV file (default: sample data)")
    rank.add_argument("--format", choices=("text", "md", "csv", "json"), default="text")
    rank.add_argument("--fail-on-flag", action="store_true",
                      help="exit 1 if any company is flagged")

    score = sub.add_parser("score", help="one company in detail")
    score.add_argument("name", help="company name, or part of it")
    score.add_argument("file", nargs="?", help="JSON or CSV file (default: sample data)")
    score.add_argument("--format", choices=("text", "md", "json"), default="text")

    sub.add_parser("explain", help="the eight indices in plain words")

    validate = sub.add_parser("validate", help="check a file loads cleanly")
    validate.add_argument("file", nargs="?", help="JSON or CSV file (default: sample data)")

    args = parser.parse_args(argv)
    try:
        if args.command == "explain":
            print(report.explain_text(), end="")
            return 0
        if args.command == "validate":
            companies = load_companies(args.file or DEFAULT_DATA)
            print(f"OK: {len(companies)} companies loaded, figures check out.")
            return 0
        assessments, anomalies = _load(args.file)
        if args.command == "rank":
            if args.format == "md":
                print(report.ranking_markdown(assessments, anomalies), end="")
            elif args.format == "csv":
                print(report.ranking_csv(assessments, anomalies), end="")
            elif args.format == "json":
                print(report.ranking_json(assessments, anomalies), end="")
            else:
                print(report.ranking_text(assessments, anomalies), end="")
            if args.fail_on_flag and any(a.verdict == "flagged" for a in assessments):
                return 1
            return 0
        if args.command == "score":
            matches = [a for a in assessments
                       if args.name.lower() in a.name.lower()]
            if not matches:
                print(f"No company matching '{args.name}'.", file=sys.stderr)
                return 2
            if len(matches) > 1:
                names = ", ".join(a.name for a in matches)
                print(f"'{args.name}' matches more than one: {names}",
                      file=sys.stderr)
                return 2
            chosen = matches[0]
            if args.format == "md":
                print(report.detail_markdown(
                    chosen, anomalies.get(chosen.name, []), len(assessments) - 1), end="")
            elif args.format == "json":
                print(report.ranking_json([chosen], anomalies), end="")
            else:
                print(report.detail_text(
                    chosen, anomalies.get(chosen.name, []), len(assessments) - 1), end="")
            return 0
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 2
