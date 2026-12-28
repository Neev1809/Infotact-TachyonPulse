# Neev Jain
**Roll No. 2505047**

**TachyonPulse · Windows Python service profiler**

TachyonPulse wraps CPython 3.15's sampling profiler. It collects call stacks from a running service, groups them into flamegraphs and compares how often functions appear in two captures. A local dashboard shows successive windows and sustained blocker alerts. A separate watchdog saves stacks when a service stops answering health checks.

## Run the project

Follow the [Windows installation instructions](../README.md#install-on-windows) for Python 3.15 and Node.js. Return to the repository root, open Administrator PowerShell and run `.\scripts\demo.ps1`. Open http://localhost:5173/, choose Live and connect to the printed target PID. Choose Y to simulate a freeze. Check Snapshots and allow cleanup to finish. Without elevation, use the [offline walkthrough](fallback.md).

## Evidence and limits

The [evidence index](../evidence/README.md) separates recorded runs from [current checks](../evidence/final/README.md). In the fresh controlled comparison, compute_score gained 26.86 percentage points of self samples. This measures relative frequency. It cannot establish request latency by itself.

The [review table](final-review.md) tracks verification status. Sampling can miss short calls. The detector uses heuristics and source lines. A healthy endpoint can hide a stuck worker. The December 28 audit measured −3.45% apparent loss with 5.27% control variation. Overhead below 2% remains unverified. Reports can expose internal code and paths.

[Repository](https://github.com/Neev1809/Infotact-TachyonPulse) · [Final review tag v1.0-final-review](https://github.com/Neev1809/Infotact-TachyonPulse/tree/v1.0-final-review)
