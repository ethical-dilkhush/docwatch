from __future__ import annotations

import argparse
import sys
from datetime import timedelta
from pathlib import Path

from .models import DriftLevel
from .reporter import render_drift_text, render_drift_json, render_events_text, summary_line
from .scanner import DocScanner


def _positive_timedelta(value: str, name: str) -> timedelta:
    try:
        seconds = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{name} must be an integer number of seconds")
    if seconds < 0:
        raise argparse.ArgumentTypeError(f"{name} must be non-negative")
    return timedelta(seconds=seconds)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="docwatch",
        description="Local documentation freshness watchdog.",
    )
    parser.add_argument(
        "roots",
        nargs="+",
        type=str,
        help="Document root directories or files to scan.",
    )
    parser.add_argument(
        "--warn-after",
        default=str(7 * 24 * 60 * 60),
        help="Seconds after which untouched files become WARN. Default: 604800.",
    )
    parser.add_argument(
        "--stale-after",
        default=str(30 * 24 * 60 * 60),
        help="Seconds after which untouched files become STALE. Default: 2592000.",
    )
    parser.add_argument(
        "--delete-after",
        default=str(14 * 24 * 60 * 60),
        help="Seconds after which a previously seen but now-missing file is marked deleted. Default: 1209600.",
    )
    parser.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="Output format for drift report.",
    )
    parser.add_argument(
        "--show-events",
        action="store_true",
        help="Print detected created/modified/deleted events before drift.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Optional output file path.",
    )
    parser.add_argument(
        "--fail-on",
        nargs="+",
        default=[],
        choices=[level.value for level in DriftLevel],
        help="Treat these drift levels as failure conditions.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    scanner = DocScanner(
        roots=args.roots,
        warn_after=_positive_timedelta(args.warn_after, "--warn-after"),
        stale_after=_positive_timedelta(args.stale_after, "--stale-after"),
        delete_after=_positive_timedelta(args.delete_after, "--delete-after"),
    )

    events, drift = scanner.scan()
    fail_levels = {level for level in DriftLevel if level.value in args.fail_on}

    if args.show_events:
        print(render_events_text(events))

    if args.format == "json":
        report = render_drift_json(drift)
    else:
        report = render_drift_text(drift, current={entry.path for entry in drift})

    if args.output:
        Path(args.output).write_text(report)
    else:
        print(report)

    print(summary_line(drift), file=sys.stderr)

    if any(entry.level in fail_levels for entry in drift):
        return 1
    return 0
