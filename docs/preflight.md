# Thirty minutes before review

- Plug in the laptop. Close background workloads and check network access and antivirus notifications. Leave security protections enabled.
- In the repo root, run `git fetch origin` and `git status -sb`. Confirm the expected branch and commit with the tracker.
- Open Administrator PowerShell. Run `.\.venv\Scripts\Activate.ps1`, `python --version` (3.15), `node --version` and `npm --version`.
- Run `python -m pytest tests/ -q`. Resolve failures before presenting.
- Run `Get-NetTCPConnection -State Listen | Where-Object LocalPort -In 8000,8001,8002,8003,8100,5173`. Expect no matches. Identify any owner before closing your own apps.
- Run `.\scripts\demo.ps1 -Automatic`. Connect Live, check the alert and snapshot, then wait for an empty remaining PID list. Repeat the port check.
- Open the [recorded fallback](fallback.md) and its local reports in a second window. Check text size and close any private logs before screen sharing.
