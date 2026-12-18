"""Tests for the safe command construction and CLI argument handling."""

import os
import sys

import pytest

from tachyonpulse.cli import build_parser, main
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
    command = build_attach_command(args.pid, args.duration, args.out)
    assert command[command.index("--duration") + 1] == "5"


@pytest.mark.parametrize("duration", ["0", "-1", "1.5"])
def test_reject_invalid_duration(duration):
    with pytest.raises(SystemExit):
        build_parser().parse_args(["attach", "--pid", "1234", "--out", "x", "--duration", duration])


def test_dump_without_admin(monkeypatch, capsys):
    monkeypatch.setattr("tachyonpulse.sampler.attach.is_admin", lambda: False)
    monkeypatch.setattr("tachyonpulse.sampler.attach.check_pid", lambda pid: None)
    assert main(["dump", "--pid", "1234"]) == 1
    assert "Administrator" in capsys.readouterr().out


def test_bad_pid_without_output(capsys):
    assert main(["attach", "--pid", "99999999"]) == 1
    assert "No process with PID" in capsys.readouterr().out
    assert "--output" not in build_attach_command(123, 10, None)


@pytest.mark.parametrize("command", ["attach", "dump"])
def test_invalid_destination_before_permissions(command, tmp_path, capsys):
    args = [command, "--pid", str(os.getpid()), "--out"]
    assert main(args + [str(tmp_path / "missing" / "out.txt")]) == 1
    assert "folder does not exist" in capsys.readouterr().out
    assert main(args + [str(tmp_path)]) == 1
    assert "is a folder" in capsys.readouterr().out


def test_parser_rejects_attach_without_pid() -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["attach", "--out", "samples.txt"])


def test_async_scope(monkeypatch):
    from unittest.mock import Mock

    run = Mock(return_value=0)
    monkeypatch.setattr("tachyonpulse.cli.run_attach", run)
    args = ["attach", "--pid", "42", "--async-aware"]
    assert main(args) == 0
    run.assert_called_once_with(42, 10, None, ["--async-aware"])
    with pytest.raises(SystemExit):
        main(args + ["--all-threads"])


def test_collapsed_command(monkeypatch):
    from unittest.mock import Mock

    run = Mock(return_value=0)
    monkeypatch.setattr("tachyonpulse.cli.run_attach", run)
    assert main(["attach", "--pid", "42", "--format", "collapsed",
                 "--out", "my stacks.txt", "--all-threads"]) == 0
    run.assert_called_once_with(42, 10, "my stacks.txt", ["--collapsed", "--all-threads"])


@pytest.mark.parametrize("fmt", ["unknown", "collapsed"])
def test_invalid_format_or_missing_collapsed_destination(fmt):
    with pytest.raises(SystemExit):
        main(["attach", "--pid", "42", "--format", fmt])
