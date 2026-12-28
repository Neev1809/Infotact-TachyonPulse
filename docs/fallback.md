# Review without live attachment

Say “This part is shown from a recorded run.” Open the [pack](../evidence/fallback/README.md) locally. No server or internet connection is required for the HTML. In the chaotic report zoom to block:40 and explain that the sleep label comes from source. In the diff report find compute_score. In the hang report find freeze:37. The dump is a separate incident from the profile. Use the alert screenshot to explain what the live viewer previously displayed.

With dependencies installed, run these in ordinary PowerShell from the repository root.

```powershell
.\.venv\Scripts\Activate.ps1
python -m tachyonpulse blockers --input evidence/chaotic-samples.txt
python -m tachyonpulse blockers --input evidence/mystery-samples.txt --profile-only
python -m tachyonpulse diff evidence/demo-before.txt evidence/demo-after.txt
python -m tachyonpulse report --input evidence/chaotic-samples.txt --out replay.html
python -m tachyonpulse serve
```

In a second terminal from the root run `Set-Location dashboard` then `npm run dev -- --host localhost --port 5173 --strictPort`. Open http://localhost:5173/ and use Single with chaotic-samples.txt or Compare with demo-before.txt and demo-after.txt. Avoid Live. Stop both servers with Ctrl+C. Keep exports private until reviewed.
