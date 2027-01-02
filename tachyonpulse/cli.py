"""Command-line interface for attaching TachyonPulse to a Python process."""

from __future__ import annotations

import argparse
import sqlite3
import tomllib
from collections.abc import Sequence
from pathlib import Path

from tachyonpulse import __version__
from tachyonpulse.blocker.detector import find_blockers
from tachyonpulse.diff.engine import diff_profiles
from tachyonpulse.flamegraph import read_folded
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
    parser.add_argument("--version", action="version", version=f"TachyonPulse {__version__} (Python core)")
    parser.add_argument("--config", type=Path, help="TOML file with async_aware = true or false")
    commands = parser.add_subparsers(dest="command", required=True)
    find = commands.add_parser("find", help="List a listening PID and its descendants")
    find.add_argument("--port", type=int, required=True)
    report = commands.add_parser("report", help="Export a standalone HTML report from folded text")
    report.add_argument("--input", type=Path, required=True)
    report.add_argument("--compare", type=Path)
    report.add_argument("--snapshot", type=Path)
    report.add_argument("--out", type=Path, required=True)
    report.add_argument("--pid", type=positive_duration, help="Known profile PID for display")
    report.add_argument("--duration", type=positive_duration, help="Known capture length in seconds")
    watch = commands.add_parser("watch", help="Save snapshots after repeated health failures")
    watch.add_argument("--pid", type=int, required=True)
    watch.add_argument("--health-url", required=True)
    watch.add_argument("--interval", type=float, default=2)
    watch.add_argument("--timeout", type=float, default=2)
    watch.add_argument("--failures", type=positive_duration, default=2)
    watch.add_argument("--min-gap", type=float, default=60)
    watch.add_argument("--dump-timeout", type=float, default=15)
    watch.add_argument("--retention", type=positive_duration, default=20)
    watch.add_argument("--out", type=Path, default=Path("snapshots"))
    watch.add_argument("--allow-remote", action="store_true")
    serve = commands.add_parser("serve", help="Serve profiles on http://127.0.0.1:8100")
    serve.add_argument("--port", type=int, default=8100)
    serve.add_argument("--open", action="store_true")
    serve.add_argument("--history", action="store_true")
    history = commands.add_parser("history", help="Inspect or prune local history")
    actions = history.add_subparsers(dest="action", required=True)
    actions.add_parser("list")
    actions.add_parser("prune").add_argument("--days", type=positive_duration, default=7)
    serve.add_argument("--interval", type=int, choices=range(1, 11), default=2)
    serve.add_argument("--alert-threshold", type=float, default=20)
    serve.add_argument("--alert-consecutive", type=positive_duration, default=2)
    serve.add_argument("--rolling-seconds", type=int, default=30, help="History in seconds (up to 120)")
    diff = commands.add_parser("diff", help="Compare folded profiles by leaf share")
    diff.add_argument("--out", type=Path, help="Offline HTML comparison")
    diff.add_argument("before", type=Path)
    diff.add_argument("after", type=Path)
    diff.add_argument("--min-samples", type=int, default=30)
    diff.add_argument("--threshold", type=float, default=2, help="Absolute percentage points")
    blockers = commands.add_parser("blockers", help="List likely loop blockers in folded stacks")
    blockers.add_argument("--input", required=True, type=Path, help="Collapsed text profile")
    blockers.add_argument("--profile-only", action="store_true",
                          help="Skip source inference and show unresolved callback hotspots (>=1%%)")
    blockers.add_argument("--show-stack", action="store_true", help="Print complete caller paths")
    blockers.add_argument("--threshold-pct", type=float, default=0, help="Minimum share of valid samples")
    blockers.add_argument("--blocker-threshold", help="Estimated consecutive run, e.g. 20ms (Gecko only)")

    attach = commands.add_parser("attach", help="Profile a running Python process")
    attach.add_argument("--pid", type=int, required=True, help="Target process ID")
    attach.add_argument("--duration", type=positive_duration, default=10, help="Positive whole seconds (default: 10)")
    attach.add_argument("--out", help="Save a profile to a file (default: print pstats)")
    attach.add_argument("--sampling-rate", help="Profiler sampling rate, e.g. 250hz (default: 1khz)")
    attach.add_argument("--format", choices=("pstats", "collapsed", "gecko"), default="pstats",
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
    scope = dump.add_mutually_exclusive_group()
    scope.add_argument("--all-threads", action="store_true", help="Include worker threads")
    scope.add_argument("--async-aware", action="store_true")
    serve.add_argument("--async-aware", action="store_true", help="Reconstruct running tasks in Live")
    watch.add_argument("--async-aware", action=argparse.BooleanOptionalAction, default=None)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Parse arguments, execute the selected profiler operation, and return its code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        config = vars(args).pop("config")
        if hasattr(args, "async_aware"):
            enabled = args.command == "watch"
            if config:
                enabled = tomllib.loads(config.read_text(encoding="utf-8-sig")).get("async_aware", enabled)
                if type(enabled) is not bool:
                    parser.error("async_aware must be a boolean")
            if args.command == "watch":
                if args.async_aware is None:
                    args.async_aware = enabled
            elif enabled and not getattr(args, "all_threads", False):
                args.async_aware = True
        if args.command == "find":
            from tachyonpulse.find import listeners
            rows = list(listeners(args.port))
            print("\n".join(rows) or "No visible TCP listener.")
            return 0 if rows else 1
        if args.command == "history":
            from tachyonpulse.history import History
            store = History()
            if args.action == "prune":
                print("Windows removed:", store.prune(args.days))
            else:
                for session in store.sessions():
                    print(session["id"], session["pid"], session["started_at"], session["ended_at"],
                          session["command"])
            return 0
        if args.command == "report":
            from tachyonpulse.report import build_report
            if any(path and path.resolve() == args.out.resolve()
                   for path in (args.input, args.compare, args.snapshot)):
                raise ValueError("Choose an output file separate from the inputs.")
            html = build_report(args.input, compare=args.compare, snapshot=args.snapshot,
                                pid=args.pid, duration=f"{args.duration} s" if args.duration else None)
            args.out.write_text(html, encoding="utf-8")
            size = args.out.stat().st_size
            print(f"Saved {args.out} ({size:,} bytes). Review private data before sharing.")
            if size > 3 * 1024 * 1024:
                print("Warning: report exceeds 3 MiB.")
            return 0
        if args.command == "watch":
            import asyncio

            import psutil

            from tachyonpulse.sampler.attach import check_pid, is_admin
            from tachyonpulse.watchdog import Watchdog
            check_pid(args.pid)
            if not is_admin():
                print("Warning: snapshots require Administrator rights.", flush=True)
            try:
                monitor = Watchdog(**{k: v for k, v in vars(args).items() if k != "command"})
                asyncio.run(monitor.run())
            except KeyboardInterrupt:
                pass
            except psutil.Error as exc:
                raise ValueError(f"Cannot monitor PID {args.pid}: {exc}") from exc
            return 0
        if args.command == "diff":
            for path in (args.before, args.after):
                if path.stat().st_size == 0:
                    raise ValueError(f"Empty profile: {path}")
            result = diff_profiles(read_folded(args.before), read_folded(args.after),
                                   args.min_samples, args.threshold)
            if args.out:
                from tachyonpulse.diff.report import export_html

                if args.out.resolve() in (args.before.resolve(), args.after.resolve()):
                    raise ValueError("Choose an output separate from both input profiles")
                export_html(result, args.out)
            print(f"Samples: {result.before_total} before, {result.after_total} after")
            for title, rows in (("Regressions", result.regressions),
                                ("Improvements", result.improvements),
                                ("New", result.new), ("Removed", result.removed)):
                print(f"\n{title} ({len(rows)})")
                if rows:
                    print(" Before    After      Change      Samples A/B    Function")
                for row in rows[:10]:
                    label = "" if row["significant"] else " (within noise)"
                    if row.get("basis"):
                        label += " (inclusive)"
                    print(f"{row['before_pct']:7.2f}% {row['after_pct']:7.2f}% "
                          f"{row['delta_pct_points']:+8.2f} pp "
                          f"{row['before_samples']:7}/{row['after_samples']:<7}  "
                          f"{row['name']}{label}")
            return 0
        if args.command == "serve":
            import uvicorn

            from tachyonpulse.sampler.attach import is_admin
            from tachyonpulse.server.app import DIST, app, origins
            if not 1 <= args.port <= 65535:
                parser.error("Invalid port")
            app.state.origins[:] = origins(args.port)
            from tachyonpulse.history import History
            app.state.sessions.history = History() if args.history else None
            if not (DIST / "index.html").is_file():
                print("Dashboard unavailable. Run npm run build in dashboard and reinstall.", flush=True)
            if not args.interval <= args.rolling_seconds <= 120:
                parser.error("--rolling-seconds must be between --interval and 120")
            if not is_admin():
                print("Warning: live capture requires Administrator rights. Saved profiles still work.", flush=True)
            app.state.sessions.interval = args.interval
            from functools import partial

            from tachyonpulse.server.live import Profiler
            app.state.sessions.factory = partial(Profiler, async_aware=args.async_aware)
            if not 0 <= args.alert_threshold <= 100:
                parser.error("--alert-threshold must be between 0 and 100")
            app.state.sessions.threshold = args.alert_threshold
            app.state.sessions.consecutive = args.alert_consecutive
            app.state.sessions.rolling = args.rolling_seconds
            if args.open:
                import webbrowser
                from threading import Timer
                Timer(1, webbrowser.open, args=(f"http://127.0.0.1:{args.port}/",)).start()
            uvicorn.run(app, host="127.0.0.1", port=args.port, ws_max_size=1024)
            return 0
        if args.command == "blockers":
            if args.blocker_threshold is not None:
                from tachyonpulse.blocker.ordered import report_runs
                if args.threshold_pct or args.show_stack:
                    parser.error("Folded stack options cannot be used with Gecko timing")
                return report_runs(args.input, args.blocker_threshold, args.profile_only)
            if not 0 <= args.threshold_pct <= 100:
                parser.error("--threshold-pct must be between 0 and 100")
            hits = find_blockers(read_folded(args.input), args.threshold_pct,
                                 profile_only=args.profile_only)
            if args.profile_only:
                print("Profile only. Hot leaves are unconfirmed and do not identify native calls.")
            print(f"{'Samples':>8} {'Share':>8}  {'Likely blocker':<28} {'Basis':<16} Attribution")
            for h in hits:
                print(f"{h['samples']:8} {h['percent_of_total']:7.2f}%  "
                      f"{h['leaf_function']:<28} {h['basis']:<16} {h['attribution']}")
                if args.show_stack:
                    print("  " + " -> ".join(h["stack"]))
            if not hits:
                print("No matching blocker candidates.")
            return 0
        if args.command == "attach":
            extra_args = ["--async-aware"] if args.async_aware else []
            if args.sampling_rate:
                extra_args.extend(["--sampling-rate", args.sampling_rate])
            if args.format in ("collapsed", "gecko"):
                if args.out is None:
                    parser.error(f"--format {args.format} requires --out")
                extra_args.append("--" + args.format)
            if args.all_threads:
                extra_args.append("--all-threads")
            return run_attach(args.pid, args.duration, args.out, extra_args)
        return run_dump(args.pid, args.out, all_threads=args.all_threads, async_aware=args.async_aware)
    except (AttachError, OSError, ValueError, sqlite3.Error) as exc:
        print(exc)
        return 1
