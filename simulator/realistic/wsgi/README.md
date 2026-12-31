# Threaded delivery estimate service.

From the project root with requirements-realistic.txt installed, run:

```powershell
python simulator/realistic/wsgi/app.py
```

GET /health for the responding PID and /work for traffic on 127.0.0.1:8203. Stop with Ctrl+C.
