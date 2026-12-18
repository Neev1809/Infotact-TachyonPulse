"""Command-line interface for attaching TachyonPulse to a Python process."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from tachyonpulse.sampler.attach import AttachError, run_attach, run_dump


def positive_duration(value: str) -> int:
    """The sampling profiler accepts only whole seconds."""
    duration = int(value)
    if duration <= 0:
        raise argparse.ArgumentTypeError("duration must be greater than zero")
    return duration


def build_parser() -> argparse.ArgumentParser:
    """Build the public TachyonPulse command-line parser."""
    parser = argparse.ArgumentParser(prog="tachyonpulse", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    attach = commands.add_parser("attach", help="Profile a running Python process")
    attach.add_argument("--pid", type=int, required=True, help="Target process ID")
    attach.add_argument("--duration", type=positive_duration, default=10, help="Positive whole seconds (default: 10)")
    attach.add_argument("--out", help="Save a profile to a file (default: print pstats)")
    attach.add_argument("--format", choices=("pstats", "collapsed"), default="pstats",
                        help="Binary pstats with --out, or collapsed text stacks (requires --out)")
    scope = attach.add_mutually_exclusive_group()
    scope.add_argument("--all-threads", action="store_true", help="Include worker threads")
    scope.add_argument(
        "--async-aware",
        action="store_true",
        help="Enable the profiler's async-aware task-stack reconstruction",
    )

    dump = commands.add_parser("dump", help="Print one stack snapshot of a running Python process")
    dump.add_argument("--pid", type=int, required=True, help="Target process ID")
    dump.add_argument("--out", help="Optional path for the stack snapshot")
    dump.add_argument("--all-threads", action="store_true", help="Include worker threads")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Parse arguments, execute the selected profiler operation, and return its code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "attach":
            extra_args = ["--async-aware"] if args.async_aware else []
            if args.format == "collapsed":
                if args.out is None:
                    parser.error("--format collapsed requires --out")
                extra_args.append("--collapsed")
            if args.all_threads:
                extra_args.append("--all-threads")
            return run_attach(args.pid, args.duration, args.out, extra_args)
        return run_dump(args.pid, args.out, all_threads=args.all_threads)
    except (AttachError, OSError) as exc:
        print(exc)
        return 1

