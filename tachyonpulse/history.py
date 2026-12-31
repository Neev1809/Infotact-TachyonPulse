"""Local, opt-in archive of aggregated windows."""
import asyncio
import logging
import os
import sqlite3
from collections import Counter
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import psutil

from tachyonpulse.flamegraph import parse_folded

LOG = logging.getLogger(__name__)
SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions(
 id TEXT PRIMARY KEY, pid INTEGER, command TEXT, started_at TEXT, ended_at TEXT, label TEXT);
CREATE TABLE IF NOT EXISTS windows(
 id INTEGER PRIMARY KEY, session_id TEXT REFERENCES sessions(id),
 started_at TEXT, duration_seconds REAL, total_samples INTEGER);
CREATE INDEX IF NOT EXISTS by_session ON windows(session_id,started_at);
CREATE INDEX IF NOT EXISTS by_time ON windows(started_at);
CREATE TABLE IF NOT EXISTS stacks(
 window_id INTEGER REFERENCES windows(id) ON DELETE CASCADE,
 stack_text TEXT, count INTEGER, PRIMARY KEY(window_id,stack_text)) WITHOUT ROWID;
"""


def stamp(value):
    if value.tzinfo is None:
        raise ValueError("Include a timezone.")
    return value.astimezone(UTC).isoformat(timespec="microseconds")


class History:
    def __init__(self, path=None, days=7, cap=500_000_000):
        self.path = Path(path or os.getenv("TACHYON_HISTORY_DB", "data/history.sqlite3"))
        self.days, self.cap = days, cap
        if days < 1 or cap < 65536:
            raise ValueError("Use positive retention and at least 64 KiB.")

    @contextmanager
    def open(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=1)
        try:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA auto_vacuum=FULL")
            db.executescript(SCHEMA)
            with db:
                yield db
        finally:
            db.close()

    def _trim(self, db, days):
        cutoff = stamp(datetime.now(UTC) - timedelta(days=days))
        removed = db.execute("DELETE FROM windows WHERE started_at < ?", (cutoff,)).rowcount
        page = db.execute("PRAGMA page_size").fetchone()[0]
        while True:
            used = db.execute("PRAGMA page_count").fetchone()[0] - db.execute(
                "PRAGMA freelist_count").fetchone()[0]
            if used * page <= self.cap:
                break
            count = db.execute("""DELETE FROM windows WHERE id IN
                (SELECT id FROM windows ORDER BY started_at,id LIMIT ?)""", (1,)).rowcount
            if not count:
                break
            removed += count
        if removed:
            db.execute("DELETE FROM sessions WHERE NOT EXISTS (SELECT 1 FROM windows WHERE session_id=sessions.id)")
        return removed

    def prune(self, days=None):
        if days is not None and not 1 <= days <= 36500:
            raise ValueError("Retention must be between 1 and 36500 days.")
        with self.open() as db:
            return self._trim(db, days or self.days)

    def record(self, session, pid, start, duration, rows):
        counts = Counter()
        for row in rows:
            frames, count = parse_folded(row)
            counts[";".join(frames)] += count
        try:
            command = psutil.Process(pid).name()[:80]
        except (psutil.Error, OSError):
            command = "Python"
        with self.open() as db:
            db.execute("""INSERT INTO sessions VALUES(?,?,?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET ended_at=max(ended_at,excluded.ended_at)""",
                       (session, pid, command, stamp(start), stamp(start + timedelta(seconds=duration)), ""))
            window = db.execute("INSERT INTO windows VALUES(NULL,?,?,?,?)",
                                (session, stamp(start), duration, counts.total())).lastrowid
            db.executemany("INSERT INTO stacks VALUES(?,?,?)",
                           ((window, stack, count) for stack, count in counts.items()))
            self._trim(db, self.days)

    def sessions(self):
        with self.open() as db:
            return [dict(row) for row in db.execute(
                "SELECT * FROM sessions ORDER BY started_at DESC LIMIT 500")]

    def profile(self, session, start, end):
        if not timedelta(0) < end-start <= timedelta(days=1):
            raise ValueError("Select a positive range of at most 24 hours.")
        with self.open() as db:
            cursor = db.execute("""SELECT stack_text,sum(count) FROM windows
                JOIN stacks ON windows.id=stacks.window_id
                WHERE session_id=? AND started_at>=? AND started_at<?
                GROUP BY stack_text LIMIT 10001""", (session, stamp(start), stamp(end)))
            result = []
            size = 0
            for stack, count in cursor:
                size += len(stack)
                if len(result) >= 10000 or size > 4_000_000:
                    raise ValueError("Select a shorter range.")
                result.append(f"{stack} {count}")
            if not result:
                raise LookupError("No saved windows in that range.")
            return result


class Writer:
    """One bounded queue per shared sampler, independent of viewer count."""
    def __init__(self, history, pid):
        self.history, self.pid = history, pid
        self.session = uuid4().hex
        self.queue = asyncio.Queue(maxsize=4)

    def submit(self, start, duration, rows):
        try:
            self.queue.put_nowait((start, duration, rows))
        except asyncio.QueueFull:
            LOG.warning("History queue full, skipping window")

    async def run(self):
        while True:
            item = await self.queue.get()
            if item is None:
                return
            try:
                await asyncio.to_thread(self.history.record, self.session, self.pid, *item)
            except Exception:
                LOG.warning("History write failed, streaming continues", exc_info=True)
