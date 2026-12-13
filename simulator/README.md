# TachyonPulse simulator

Run the deliberately unhealthy profiling target with:

```powershell
python simulator/target_app.py
```

The target listens on `http://127.0.0.1:8000` and prints its process ID at
startup. Its routes intentionally model common performance failures:

| Route | Demonstration |
| --- | --- |
| `GET /ok` | Healthy baseline response. |
| `GET /block` | Synchronous `time.sleep(0.05)` blocking the async event loop. |
| `GET /slow-json` | Large synchronous JSON parse on the event loop. |
| `GET /cpu` | CPU-heavy pure-Python work on the event loop. |
| `GET /leak` | A 10 KB memory allocation retained on every request. |
| `GET /thread-work` | A standard worker thread alongside async polling. |
| `GET /health` | Health endpoint for the future hung-process snapshot feature. |
