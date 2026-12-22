# Live profiling on Windows

## Sampling decision

I checked the [Python 3.15 sampling manual](https://docs.python.org/3.15/library/profiling.sampling.html), our [saved help](profiling-sampling-help.txt) and fresh `python -m profiling.sampling attach --help`. The built-in `--live` option draws an interactive terminal display with keyboard controls. It offers no documented line-by-line feed of folded windows. A completed `--collapsed` capture gives us the same semicolon-separated frames and counts as saved profiles.

I chose sequential captures with `--duration 2 --collapsed --output FILE` at the default sampling rate. One child finishes and detaches before the next starts. Each new interpreter, attach, file read and cleanup adds cost and leaves a gap in observation. Two seconds describes capture duration. Measure actual delivery intervals separately. The rolling view includes snapshots completed within the last 30 seconds, so it can cover less than 30 seconds of sampled execution.
