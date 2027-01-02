"""Small, Windows-safe wrappers around ``profiling.sampling`` commands."""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

import psutil


class AttachError(RuntimeError):
    """An expected problem that should be presented without a traceback."""


def is_admin() -> bool:
    """Return whether this Windows process has Administrator rights."""
    if os.name != "nt":
        return True
    return bool(ctypes.windll.shell32.IsUserAnAdmin())


def check_pid(pid: int) -> None:
    """Ensure a process exists without using Windows' unsafe kill probe."""
    if pid <= 0 or pid > 0xFFFFFFFF or not psutil.pid_exists(pid):
        raise AttachError(f"No process with PID {pid}.")


def _check_target(pid: int, output_path: str | Path | None) -> None:
    check_pid(pid)
    if output_path is not None:
        path = Path(output_path)
        if not path.parent.is_dir():
            raise AttachError(f"Output folder does not exist: {path.parent}. Create it first.")
        if path.is_dir():
            raise AttachError(f"Expected an output file, but {path} is a folder.")
    if not is_admin():
        raise AttachError("Attaching needs Administrator rights. Reopen the terminal as Administrator.")


def build_attach_command(
    pid: int,
    duration: int,
    output_path: str | Path | None,
    extra_args: Sequence[str] = (),
) -> list[str]:
    """Build an attach command using flags recorded in the profiler help output."""
    command = [
        sys.executable,
        "-m",
        "profiling.sampling",
        "attach",
        "--duration",
        str(duration),
    ]
    if output_path is not None:
        command.extend(["--output", str(output_path)])
    command.extend(extra_args)
    command.append(str(pid))
    return command


def _print_profiler_failure(result: subprocess.CompletedProcess[str]) -> None:
    """Translate known profiler errors while preserving useful stderr."""
    detail = (result.stderr or result.stdout).strip()
    lower_detail = detail.lower()
    if any(term in lower_detail for term in ("permission", "access is denied", "requires administrator rights")):
        print("The profiler reported a permission error. Reopen the terminal as Administrator.")
        if result.stderr.strip():
            print(result.stderr.strip())
    elif "version mismatch" in lower_detail:
        print("The profiler and target must use the same Python 3.15 minor version.")
    elif "does not exist" in lower_detail and "pid" in lower_detail:
        print("The profiler could not find that PID; check that the process is still running.")
    else:
        print(f"The profiler failed with exit code {result.returncode}.")
        if detail and "traceback" not in lower_detail:
            print(detail)


def run_attach(
    pid: int,
    duration: int,
    output_path: str | Path | None,
    extra_args: Sequence[str] = (),
) -> int:
    """Attach for a bounded duration and save profiler output to ``output_path``."""
    _check_target(pid, output_path)
    command = build_attach_command(pid, duration, output_path, extra_args)
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode == 0:
        if output_path is not None:
            print(f"Sampling completed; output saved to {output_path}.")
        if result.stdout.strip():
            print(result.stdout.strip())
    else:
        _print_profiler_failure(result)
    return result.returncode


def run_dump(pid: int, output_path: str | Path | None = None, *, all_threads: bool = False,
             async_aware: bool = False) -> int:
    """Capture one stack snapshot, optionally saving the profiler's text output."""
    _check_target(pid, output_path)
    command = [sys.executable, "-m", "profiling.sampling", "dump"]
    if async_aware:
        command.append("--async-aware")
    if all_threads:
        command.append("--all-threads")
    command.append(str(pid))
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        _print_profiler_failure(result)
        return result.returncode

    snapshot = result.stdout
    if output_path is None:
        print(snapshot, end="" if snapshot.endswith("\n") else "\n")
    else:
        Path(output_path).write_text(snapshot, encoding="utf-8")
        print(f"Snapshot saved to {output_path}.")
    return 0
