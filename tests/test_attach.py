"""Tests for the safe command construction and CLI argument handling."""

import sys

import pytest

from tachyonpulse.cli import build_parser
from tachyonpulse.sampler.attach import AttachError, build_attach_command, check_pid


def test_build_attach_command_uses_current_python_and_profiler_module() -> None:
    command = build_attach_command(1234, 10, "samples.txt", ["--async-aware"])

    assert command[:4] == [sys.executable, "-m", "profiling.sampling", "attach"]
    assert "--duration" in command
    assert "--output" in command
    assert "--async-aware" in command
    assert command[-1] == "1234"


def test_check_pid_rejects_an_impossible_pid() -> None:
    with pytest.raises(AttachError, match="No process with PID 99999999"):
        check_pid(99_999_999)


def test_parser_accepts_valid_attach_arguments() -> None:
    args = build_parser().parse_args(
        ["attach", "--pid", "1234", "--duration", "5", "--out", "samples.txt", "--async-aware"]
    )

    assert args.pid == 1234
    assert args.duration == 5
    assert args.out == "samples.txt"
    assert args.async_aware is True


def test_parser_rejects_attach_without_pid() -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["attach", "--out", "samples.txt"])
