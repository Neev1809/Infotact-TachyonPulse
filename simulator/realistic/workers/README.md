# Order pricing with multiple processes.

From the project root with requirements-realistic.txt installed, run:

```powershell
python -m uvicorn simulator.realistic.workers.app:app --workers 2 --host 127.0.0.1 --port 8204 --no-access-log
```

GET /health for the responding PID and /work for traffic on 127.0.0.1:8204. Stop with Ctrl+C. Use fresh connections to observe both workers. The parent supervises them.
