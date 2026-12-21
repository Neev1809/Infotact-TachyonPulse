"""Read-only localhost API for folded profiles in the project's evidence folder."""

import os
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from tachyonpulse.diff.engine import diff_profiles
from tachyonpulse.blocker.detector import find_blockers
from tachyonpulse.flamegraph import folded_to_tree, read_folded

EVIDENCE = Path(__file__).resolve().parents[2] / "evidence"
app = FastAPI(title="TachyonPulse profiles")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET"],
)


def profile(file: str):
    if (not file or file == "." or ".." in file or any(c in file for c in "/\\:\0")
            or (os.name == "nt" and os.path.isreserved(file))):
        raise HTTPException(400, "Use a plain evidence filename.")
    path = EVIDENCE / file
    if path.is_symlink() or path.resolve().parent != EVIDENCE.resolve():
        raise HTTPException(400, "Profile must be inside evidence.")
    if not path.is_file():
        raise HTTPException(404, "Profile not found.")
    try:
        return read_folded(path)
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


@app.get("/api/diff")
def compare(before: str, after: str, min_samples: int = Query(30, ge=1, le=10_000_000),
            threshold: float = Query(2, ge=0, le=100)):
    return asdict(diff_profiles(profile(before), profile(after), min_samples, threshold))
