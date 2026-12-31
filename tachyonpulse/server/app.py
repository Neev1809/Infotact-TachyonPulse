"""Local evidence API and live profile subscriptions."""

import asyncio
import json
import os
import re
import sqlite3
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

import psutil
from anyio import CancelScope
from fastapi import (
    FastAPI,
    HTTPException,
    Query,
    Request,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException as StaticError
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.staticfiles import StaticFiles

from tachyonpulse.blocker.detector import find_blockers
from tachyonpulse.diff.engine import diff_profiles
from tachyonpulse.flamegraph import folded_to_tree, read_folded
from tachyonpulse.report import build_report
from tachyonpulse.server.live import Sessions
from tachyonpulse.watchdog import NAME

EVIDENCE = Path.cwd() / "evidence"
DIST = Path(__file__).resolve().parents[1] / "static"
if not DIST.is_dir():
    DIST = Path(__file__).resolve().parents[2] / "dashboard" / "dist"
SNAPSHOTS = EVIDENCE.parent / "snapshots"
app = FastAPI(title="TachyonPulse profiles")
app.state.sessions = Sessions()


def origins(port):
    local = [f"http://{host}:{port}" for host in ("127.0.0.1", "localhost")]
    return local + [s.strip() for s in os.getenv("TACHYON_ORIGINS", "").split(",") if s.strip()]


app.state.origins = origins(8100)
app.state.allow_missing_origin = os.getenv("TACHYON_ALLOW_MISSING_ORIGIN") == "1"
app.add_middleware(
    CORSMiddleware,
    allow_origins=app.state.origins,
    allow_methods=["GET", "POST"],
)


class BodyLimit:
    """Check streamed chunks before JSON decoding, even without Content-Length."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            return await self.app(scope, receive, send)
        total = 0

        async def bounded():
            nonlocal total
            message = await receive()
            total += len(message.get("body", b""))
            if total > 4_500_000:
                raise HTTPException(413, "Request body too large.")
            return message

        return await self.app(scope, bounded, send)


app.add_middleware(BodyLimit)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])


def profile(file: str):
    if (not file or len(file) > 255 or file == "." or ".." in file or any(c in file for c in "/\\:\0")
            or (os.name == "nt" and os.path.isreserved(file))):
        raise HTTPException(400, "Use a plain evidence filename.")
    path = EVIDENCE / file
    if EVIDENCE.is_symlink() or EVIDENCE.is_junction() or path.is_symlink() or path.resolve().parent != EVIDENCE.resolve():
        raise HTTPException(400, "Profile must be inside evidence.")
    if not path.is_file():
        raise HTTPException(404, "Profile not found.")
    try:
        if path.stat().st_size > 4_000_000:
            raise HTTPException(413, "Profile too large.")
        rows = read_folded(path)
        if len(rows) > 10000 or any(row.count(";") > 200 or len(row.rsplit(None, 1)[1]) > 11 for row in rows):
            raise HTTPException(413, "Profile exceeds analysis limits.")
        return rows
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except OSError as exc:
        raise HTTPException(404, "Cannot read profile.") from exc


@app.get("/api/files")
def files():
    names = []
    for path in EVIDENCE.glob("*"):
        try:
            profile(path.name)
        except HTTPException:
            continue
        names.append(path.name)
    return sorted(names)


@app.get("/api/flamegraph")
def flamegraph(file: str):
    return folded_to_tree(profile(file))


@app.get("/api/blockers")
def blockers(file: str):
    return find_blockers(profile(file))


class ReportInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    file: str | None = Field(None, max_length=255)
    compare: str | None = Field(None, max_length=255)
    rows: list[str] | None = Field(None, min_length=1, max_length=10000)
    pid: int | None = Field(None, ge=1, le=0xFFFFFFFF)
    seconds: int | None = Field(None, ge=1, le=120)
    rolling: bool = False


@app.post("/api/report")
def report(data: ReportInput, request: Request):
    origin = request.headers.get("origin")
    if origin and origin not in app.state.origins:
        raise HTTPException(403, "Untrusted origin.")
    if data.file is not None and data.rows is None:
        source = profile(data.file)
        comparison = profile(data.compare) if data.compare is not None else None
        title = data.file + (f" → {data.compare}" if comparison else "")
        html = build_report(source, compare=comparison, title=title)
    elif data.rows and data.file is None and data.compare is None and data.pid and data.seconds:
        if (sum(map(len, data.rows)) > 4_000_000 or
                any(row.count(";") > 200 or "\n" in row or "\r" in row or
                    not re.fullmatch(r".+ [1-9][0-9]{0,10}", row) for row in data.rows)):
            raise HTTPException(422, "Invalid or oversized live capture.")
        try:
            html = build_report(data.rows, pid=data.pid, title="Live profile",
                                duration=f"{data.seconds} s " + ("history" if data.rolling else "window"))
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
    else:
        raise HTTPException(422, "Select a saved file or supply a live window.")
    return HTMLResponse(html, headers={"Content-Disposition": 'attachment; filename="tachyonpulse.html"',
                                       "Cache-Control": "no-store"})


@app.get("/api/diff")
def compare(before: str, after: str, min_samples: int = Query(30, ge=1, le=10_000_000),
            threshold: float = Query(2, ge=0, le=100)):
    return asdict(diff_profiles(profile(before), profile(after), min_samples, threshold))


def private_folder(request):
    origin = request.headers.get("origin")
    if origin is not None and origin not in app.state.origins:
        raise HTTPException(403, "Untrusted origin.")
    if request.url.hostname not in {"127.0.0.1", "localhost", "testserver"}:
        raise HTTPException(403, "Local dashboard only.")
    if SNAPSHOTS.is_symlink() or SNAPSHOTS.is_junction():
        raise HTTPException(403, "Invalid snapshot folder.")


def snapshot_data(name, suffix):
    if not NAME.fullmatch(name):
        raise HTTPException(400, "Invalid snapshot name.")
    path = SNAPSHOTS / (name + suffix)
    if path.is_symlink() or path.resolve().parent != SNAPSHOTS.resolve():
        raise HTTPException(400, "Invalid snapshot path.")
    try:
        if path.stat().st_size > 4_000_000:
            raise HTTPException(413, "Snapshot too large.")
        data = path.read_text(encoding="utf-8")
        if suffix == ".txt":
            return data
        meta = json.loads(data)
        if not isinstance(meta, dict) or not all(k in meta for k in ("pid", "timestamp", "failure_type", "status")):
            raise ValueError
        return meta
    except OSError:
        raise HTTPException(404, "Snapshot unavailable.")
    except ValueError:
        raise HTTPException(422, "Unreadable snapshot.")


@app.get("/api/snapshots")
def snapshots(request: Request):
    private_folder(request)
    rows = []
    for path in SNAPSHOTS.glob("hung-*.json"):
        try:
            meta = snapshot_data(path.stem, ".json")
        except HTTPException:
            continue
        rows.append(dict(name=path.stem, **{key: meta[key] for key in
                         ("timestamp", "pid", "failure_type", "status")}))
    return sorted(rows, key=lambda row: row["name"].rsplit("-", 1)[1], reverse=True)


@app.get("/api/snapshots/{name}")
def snapshot(name: str, request: Request):
    private_folder(request)
    meta = snapshot_data(name, ".json")
    text = "" if meta["status"] == "process exited" else snapshot_data(name, ".txt")
    return {"metadata": meta, "text": text}


@app.get("/api/processes")
def processes():
    result = []
    for proc in psutil.process_iter():
        try:
            name = proc.name()
            if proc.pid == os.getpid() or not name.lower().startswith("python"):
                continue
            # Expose only the entry point. Arguments may contain credentials.
            args = proc.cmdline()[1:]
            entry = ""
            if args and args[0] == "-m" and len(args) > 1:
                entry = "-m " + args[1]
            elif args and args[0].endswith((".py", ".pyw")):
                entry = Path(args[0]).name
            result.append({"pid": proc.pid, "command": f"{name} {entry}".strip()[:80],
                               "start_time": proc.create_time()})
        except (psutil.Error, OSError):
            continue
    return result


async def stream(socket, queue):
    await socket.send_json({"type": "status", "message": "sampling"})
    while True:
        message = await queue.get()
        await asyncio.wait_for(socket.send_json(message), 10)
        if message["type"] in ("ended", "error"):
            await socket.close()
            return


@app.websocket("/ws/live")
async def live(socket: WebSocket):
    origins = socket.headers.getlist("origin")
    allowed = len(origins) == 1 and origins[0] and origins[0] in app.state.origins
    if not allowed and (origins or not app.state.allow_missing_origin):
        await socket.close(1008, "Untrusted or missing Origin.")
        return
    await socket.accept()
    raw = socket.query_params.get("pid", "")
    params = socket.query_params
    if (len(params.multi_items()) != len(params) or set(params) - {"pid", "threshold"}
            or not re.fullmatch("[1-9][0-9]{0,9}", raw)
            or int(raw) > 0xFFFFFFFF or int(raw) == os.getpid()):
        await socket.close(1008, "Use a positive PID other than the backend PID.")
        return
    pid = int(raw)
    sessions = app.state.sessions
    try:
        value = params.get("threshold", str(sessions.threshold))
        if len(value) > 20 or not 0 <= float(value) <= 100:
            raise ValueError("Threshold must be between 0 and 100.")
        queue = await sessions.join(pid, float(value))
    except ValueError as exc:
        await socket.close(1008, str(exc))
        return
    tasks = []
    try:
        await socket.send_json({"type": "status", "message": "connected",
                                "interval": sessions.interval, "rolling": sessions.rolling,
                                "threshold": float(value), "consecutive": sessions.consecutive})
        # This socket is outbound only. Watch for disconnect even during attach.
        tasks = [asyncio.create_task(stream(socket, queue)), asyncio.create_task(socket.receive())]
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            event = task.result()
            if event and event["type"] == "websocket.receive":
                await socket.close(1008, "Read-only stream.")
    except (WebSocketDisconnect, OSError, TimeoutError):
        pass
    finally:
        with CancelScope(shield=True):
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            await sessions.leave(pid, queue)


def history_query(request, keys):
    private_folder(request)
    query = request.query_params
    if set(query) != keys or len(query.multi_items()) != len(keys):
        raise HTTPException(422, "Supply each range parameter exactly once.")
    store = app.state.sessions.history
    if store is None:
        raise HTTPException(409, "Restart with serve --history to enable local recording.")
    return store


def history_rows(store, params, prefix=""):
    session, start, end = (params[prefix+k] for k in ("session", "from", "to"))
    if not re.fullmatch("[a-f0-9]{32}", session):
        raise HTTPException(422, "Invalid session ID.")
    try:
        if max(len(start), len(end)) > 40 or "T" not in start or "T" not in end:
            raise ValueError
        return store.profile(session, datetime.fromisoformat(start), datetime.fromisoformat(end))
    except (ValueError, TypeError, OverflowError):
        raise HTTPException(422, "Use timezone-aware ISO times, at most 24 hours and a smaller profile.")
    except LookupError:
        raise HTTPException(404, "No saved windows in this range.")


@app.exception_handler(sqlite3.Error)
async def unavailable(request, error):
    return JSONResponse({"detail": "History database unavailable."}, status_code=503)


@app.get("/api/history/sessions")
def history_sessions(request: Request):
    return history_query(request, set()).sessions()


@app.get("/api/history/profile")
def history_profile(request: Request):
    store = history_query(request, {"session", "from", "to"})
    rows = history_rows(store, request.query_params)
    return {"tree": folded_to_tree(rows), "blockers": find_blockers(rows)}


@app.get("/api/history/compare")
def history_compare(request: Request):
    keys = {p+k for p in ("", "other_") for k in ("session", "from", "to")}
    store = history_query(request, keys)
    return asdict(diff_profiles(history_rows(store, request.query_params),
                                history_rows(store, request.query_params, "other_")))


@app.get("/{path:path}", include_in_schema=False)
async def dashboard(path: str, request: Request):
    if path.split("/", 1)[0] in {"api", "ws"}:
        raise HTTPException(404)
    if ".." in path.split("/") or any(ch in path for ch in ("\\", ":", "\0")):
        raise HTTPException(400, "Invalid dashboard path.")
    if not (DIST / "index.html").is_file():
        raise HTTPException(503, "Build dashboard with npm run build and reinstall the package.")
    static = StaticFiles(directory=DIST)
    try:
        return await static.get_response(path or "index.html", request.scope)
    except StaticError as exc:
        if exc.status_code != 404 or path.startswith("assets/"):
            raise
        return await static.get_response("index.html", request.scope)
