# Expected change, recorded before capture

Commit B triples the loop in compute_score from 80,000 to 240,000 iterations. We expect its share of leaf samples to grow. Other functions may lose share even when their code is unchanged. Both versions use one local worker on port 8002.

From the repository root run `.venv\Scripts\python.exe simulator\regression_demo\capture.py` in Administrator PowerShell. Allow about two minutes. The helper starts each app, checks its PID, issues the same 60-second load, attaches for 20 seconds and closes the worker. It refuses to overwrite captures.
