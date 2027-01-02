"""Health polling and private, paired incident snapshots."""
import asyncio
import json
import math
import os
import platform
import re
import sys
import time
from collections import deque
from datetime import UTC, datetime
from pathlib import Path

import httpx
import psutil

NAME = re.compile(r"hung-[1-9][0-9]{0,9}-[0-9]{8}T[0-9]{12}Z")


def validate_url(url, allow_remote=False):
    try:
        parsed = httpx.URL(url)
    except httpx.InvalidURL as exc:
        raise ValueError("Invalid health URL") from exc
    if parsed.scheme not in ("http", "https") or not parsed.host or parsed.userinfo:
        raise ValueError("Use HTTP(S) without credentials.")
    if not allow_remote and parsed.host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Remote health checks require --allow-remote.")


async def dump(command):
    child = await asyncio.create_subprocess_exec(
        *command, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
        env={**os.environ, "PYTHONIOENCODING": "utf-8", "NO_COLOR": "1"})
    try:
        data, _ = await child.communicate()
        return child.returncode, data.decode("utf-8", "replace")
    finally:
        if child.returncode is None:
            try:
                child.kill()
            except ProcessLookupError:
                pass
            await child.communicate()


def save(folder, stem, meta, text, retention):
    folder.mkdir(parents=True, exist_ok=True)
    if folder.is_symlink() or folder.is_junction():
        raise ValueError("Use an ordinary snapshot directory.")
    if text is not None:
        with (folder / (stem + ".txt")).open("x", encoding="utf-8") as file:
            file.write(text)
    with (folder / (stem + ".json")).open("x", encoding="utf-8") as file:
        json.dump(meta, file, indent=2)
    files = sorted((p for p in folder.glob("hung-*.json") if NAME.fullmatch(p.stem)
                    and p.is_file() and not p.is_symlink()), key=lambda p: p.stem.rsplit("-", 1)[1])
    for old in files[:-retention]:
        old.with_suffix(".txt").unlink(missing_ok=True)
        old.unlink(missing_ok=True)


def log(message):
    print(datetime.now(UTC).isoformat(), message, flush=True)


class Watchdog:
    def __init__(self, pid, health_url, out="snapshots", *, interval=2, timeout=2,
                 failures=2, min_gap=60, retention=20, dump_timeout=15, allow_remote=False,
                 capture=dump, alive=None, clock=time.monotonic, async_aware=True):
        self.async_aware = async_aware
        validate_url(health_url, allow_remote)
        if not isinstance(pid, int) or not 0 < pid <= 0xFFFFFFFF:
            raise ValueError("Invalid PID")
        if any(not math.isfinite(n) or n <= 0 for n in (interval, timeout, dump_timeout, failures, retention)):
            raise ValueError("Timing, failures and retention must be positive.")
        if min_gap < 0 or not math.isfinite(min_gap):
            raise ValueError("Minimum gap must be finite and non-negative.")
        self.pid, self.url, self.out = pid, health_url, Path(out)
        self.interval, self.timeout, self.limit = interval, timeout, failures
        self.min_gap, self.retention, self.dump_timeout = min_gap, retention, dump_timeout
        self.capture, self.clock = capture, clock
        self.alive = alive or psutil.Process(pid).is_running
        self.checks = self.failed = self.snapshots = self.streak = 0
        self.times = deque(maxlen=10)
        self.armed = True
        self.last = -math.inf

    async def record(self, reason, exited=False):
        at = datetime.now(UTC)
        stem = f"hung-{self.pid}-{at:%Y%m%dT%H%M%S%fZ}"
        meta = {"timestamp": at.isoformat(), "pid": self.pid, "health_url": self.url,
                    "failure_type": reason, "failure_count": self.streak, "response_ms": list(self.times),
                    "python_version": platform.python_version(), "commands": [], "exit_codes": [],
                    "dump_exit_code": None, "status": "process exited"}
        sections = []
        if not exited:
            prefix = [sys.executable, "-m", "profiling.sampling", "dump"]
            try:
                async with asyncio.timeout(self.dump_timeout):
                    views = [["--all-threads"]]
                    if self.async_aware:
                        views.append(["--async-aware", "--async-mode", "all"])
                    for flags in views:
                        if not self.alive():
                            break
                        cmd = [*prefix, *flags, str(self.pid)]
                        meta["commands"].append(cmd)
                        code, output = await self.capture(cmd)
                        meta["exit_codes"].append(code)
                        sections.append(f"=== {' '.join(flags)} ===\n{output}")
                codes = meta["exit_codes"]
                if len(codes) == len(views):
                    meta["dump_exit_code"] = next((code for code in codes if code), 0)
                    meta["status"] = "failed" if any(codes) else "saved"
                    if len(codes) == 2 and codes[0] == 0 and codes[1] and "AsyncioDebug section not available" in sections[1]:
                        meta["status"] = "partial: threads saved, asyncio unavailable"
                    if any(not part.partition("\n")[2].strip() for part in sections):
                        meta["status"] = "empty dump output"
            except TimeoutError:
                meta["status"] = f"dump timed out after {self.dump_timeout}s"
                sections.append(meta["status"])
            except OSError as exc:
                meta["status"] = f"dump failed: {exc}"
                sections.append(meta["status"])
        meta["finished"] = datetime.now(UTC).isoformat()
        await asyncio.to_thread(save, self.out, stem, meta,
                                "\n".join(sections) if sections else None, self.retention)
        if meta["status"] == "saved":
            self.snapshots += 1
        log(f"{stem} {meta['status']}")

    async def check(self, client):
        start = self.clock()
        reason = None
        try:
            async with asyncio.timeout(self.timeout):
                response = await client.get(self.url, timeout=self.timeout)
            if response.is_server_error:
                reason = f"HTTP {response.status_code}"
        except (TimeoutError, httpx.TimeoutException):
            reason = "timeout"
        except httpx.ConnectError as exc:
            reason = "connection refused" if "refused" in str(exc).lower() or "10061" in str(exc) else "connection error"
        except httpx.RequestError as exc:
            reason = type(exc).__name__
        self.times.append(round((self.clock() - start) * 1000, 2))
        self.checks += 1
        if not self.alive():
            self.streak += 1
            self.failed += 1
            await self.record(reason or "process exited", exited=True)
            return False
        if reason is None:
            log("recovered and re-armed" if self.streak else "healthy")
            self.armed, self.streak = True, 0
        else:
            self.failed += 1
            self.streak += 1
            log(f"{reason} failure {self.streak} of {self.limit}")
            if self.armed and self.streak >= self.limit and self.clock() - self.last >= self.min_gap:
                self.armed, self.last = False, self.clock()
                await self.record(reason)
        return True

    async def run(self):
        try:
            async with httpx.AsyncClient(trust_env=False, follow_redirects=False) as client:
                while True:
                    start = self.clock()
                    if not await self.check(client):
                        break
                    await asyncio.sleep(max(0, start + self.interval - self.clock()))
        finally:
            log(f"{self.checks} checks, {self.failed} failures, {self.snapshots} snapshots taken")
