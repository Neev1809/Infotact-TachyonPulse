# TachyonPulse dashboard

The React dashboard displays saved profiles, comparisons, live samples and watchdog snapshots. Follow the [project setup](../README.md) for Node versions and backend startup. Run the dashboard on localhost port 5173 so its Origin matches the API allowlist.

Search settings persist in the URL. The selected profile data stays on the local machine. See [filterTree.js](src/lib/filterTree.js) for the rules and [browser checks](../evidence/day15-checks.md) for export results.
