"""One non-overlapping capture loop per watched process."""
import asyncio
import math
import tempfile
from collections import deque
from datetime import UTC, datetime
from pathlib import Path

import psutil

from tachyonpulse.blocker.detector import find_blockers
from tachyonpulse.flamegraph import folded_to_tree, parse_folded
from tachyonpulse.history import Writer
from tachyonpulse.sampler.attach import build_attach_command, is_admin
from tachyonpulse.server.alerts import Alerts


def live_rows(path):
    """Keep valid rows from transient windows. Saved imports remain strict."""
    if path.stat().st_size > 4_000_000:
        raise ValueError("Live profile exceeds size limit.")
    lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    if len(lines) > 10000 or any(line.count(";") > 200 for line in lines):
        raise ValueError("Live profile exceeds analysis limits.")
    rows = [line for line in lines if "\ufffd" not in line and parse_folded(line)]
    if not rows:
        raise ValueError(f"Profiler returned no valid folded stacks ({len(lines)} rows).")
    return rows, len(lines) - len(rows)


class Profiler:
    def __init__(self, pid, *, async_aware=False):
        self.flags = ["--collapsed"] + (["--async-aware"] if async_aware else [])
        self.pid = pid
        self.target = None
        self.rejected = 0

    async def __call__(self, seconds):
        if self.target is None:
            self.target = psutil.Process(self.pid)
        if not self.target.is_running():
            raise ProcessLookupError
        if not is_admin():
            raise RuntimeError("Start python -m tachyonpulse serve as Administrator.")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "window.txt"
            cmd = build_attach_command(self.pid, seconds, path, self.flags)
            # Cancellation during process creation still needs a handle to reap.
            launch = asyncio.create_task(asyncio.create_subprocess_exec(
                *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT))
            try:
                child = await asyncio.shield(launch)
                await asyncio.wait_for(child.communicate(), seconds + 15)
            finally:
                child = await launch
                if child.returncode is None:
                    try:
                        child.kill()
                    except ProcessLookupError:
                        pass
                    await child.communicate()
            if not self.target.is_running():
                raise ProcessLookupError
            if child.returncode or not path.is_file() or not path.stat().st_size:
                raise RuntimeError("Profiler returned no samples. Check access and Python versions.")
            rows, self.rejected = live_rows(path)
            return rows


def view(rows):
    return {"tree": folded_to_tree(rows), "blockers": find_blockers(rows)}


class LiveSession:
    def __init__(self, pid, sampler, interval=2, rolling=30, history=None):
        self.writer = Writer(history, pid) if history else None
        self.pid = pid
        self.sample = sampler
        self.interval = interval
        self.rolling = rolling
        self.clients = {}
        self.task = None
        self.windows = deque(maxlen=math.ceil(rolling / interval))

    def subscribe(self, threshold=20, consecutive=2):
        queue = asyncio.Queue(maxsize=1)
        self.clients[queue] = Alerts(threshold, consecutive)
        if self.task is None:
            self.task = asyncio.create_task(self.run())
        return queue

    def publish(self, message):
        for queue, evaluator in self.clients.items():
            event = message
            if message["type"] == "snapshot":
                alerts = evaluator.update(message["window"]["blockers"], message["timestamp"])
                event = dict(message, alerts=alerts)
            if queue.full():
                queue.get_nowait()
            queue.put_nowait(event)

    async def run(self):
        loop = asyncio.get_running_loop()
        seq = 0
        writing = asyncio.create_task(self.writer.run()) if self.writer else None
        try:
            while True:
                start = loop.time()
                started = datetime.now(UTC)
                rows = await self.sample(self.interval)
                if self.writer:
                    self.writer.submit(started, self.interval, rows)
                now = loop.time()
                self.windows.append((now, rows))
                while self.windows[0][0] <= now - self.rolling:
                    self.windows.popleft()
                seq += 1
                window = view(rows)
                combined = [row for _, batch in self.windows for row in batch]
                self.publish({"type": "snapshot", "seq": seq,
                    "rejected_rows": getattr(self.sample, "rejected", 0),
                    "timestamp": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
                    "window_seconds": self.interval, "total_samples": window["tree"]["value"],
                    "window": window, "rolling": dict(seconds=self.rolling, **view(combined))})
                await asyncio.sleep(max(0, self.interval - (loop.time() - start)))
        except (psutil.NoSuchProcess, ProcessLookupError):
            self.publish({"type": "ended", "message": f"PID {self.pid} exited or was not found."})
        except Exception as exc:  # noqa: BLE001 - notify all subscribers when the sampler task fails
            detail = str(exc) or type(exc).__name__
            if isinstance(exc, OSError) or "/" in detail or "\\" in detail:
                detail = "Sampler failed. Check local files and permissions."
            self.publish({"type": "error", "message": detail})
        finally:
            if writing:
                await self.writer.queue.put(None)
                await writing


class Sessions:
    """Serialize final teardown with new subscriptions, including rapid reconnects."""
    def __init__(self, factory=Profiler, interval=2, rolling=30, limit=3, clients=6):
        self.factory, self.interval, self.rolling = factory, interval, rolling
        self.limit, self.clients = limit, clients
        self.active = {}
        self.history = None
        self.threshold, self.consecutive = 20, 2
        self.lock = asyncio.Lock()

    async def join(self, pid, threshold=None):
        async with self.lock:
            session = self.active.get(pid)
            if session is None:
                if len(self.active) >= self.limit:
                    raise ValueError("Live session limit reached.")
                session = LiveSession(pid, self.factory(pid), self.interval, self.rolling, self.history)
                self.active[pid] = session
            elif session.task.done():
                raise ValueError("Session ended. Retry after disconnect.")
            if len(session.clients) >= self.clients:
                raise ValueError("Too many viewers for this PID.")
            return session.subscribe(self.threshold if threshold is None else threshold, self.consecutive)

    async def leave(self, pid, queue):
        async with self.lock:
            session = self.active[pid]
            del session.clients[queue]
            if not session.clients:
                session.task.cancel()
                await asyncio.gather(session.task, return_exceptions=True)
                del self.active[pid]
