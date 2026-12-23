# Expected watchdog behaviour

Start `python simulator/hang_app.py` on loopback port 8003 with one worker. Use the printed PID.

- GET /ok and GET /health should return immediately.
- GET /freeze intentionally sleeps for 25 seconds on the event loop. Health polls should time out. Expect one incident with a freeze frame at the sleep line. The native function name might be absent. Wait for recovery and the 60-second minimum gap before the next incident.
- GET /thread-stuck starts one daemon worker blocked on an unreleased lock. Only the join is timed. Health should keep answering and the watchdog should remain quiet. Look for wait_forever in an all-thread dump. Restart the simulator to remove that worker.
