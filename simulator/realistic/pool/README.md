# Fetch an estimate without occupying the event loop.

From the project root with requirements-realistic.txt installed, run:

```powershell
python simulator/realistic/pool/app.py
```

GET /health for the responding PID and /work for traffic on 127.0.0.1:8205. Stop with Ctrl+C.
