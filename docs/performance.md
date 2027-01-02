# Profile processing on Windows

The [overhead harness](../benchmarks/overhead.py) now records the longest client-observed request in each arm, including transport and scheduling. The [clock test](../tests/test_overhead.py) verifies the maximum. Elevated A/A and A/B rounds were not available for this release, so maximum latency and compliance with the 2% goal are unknown.

Ran `python -m benchmarks.synthetic_profile` with the checkout's Python 3.15.3 virtual environment. Each cell is one fresh child process. Time includes row generation and excludes interpreter startup. Peak working set includes Python and imported modules. Input is streamed, one sample per row across 4,096 distinct paths. Diff uses two streams of the stated size. These results cannot predict memory at higher path diversity.

| Samples per input | Python tree, seconds / peak MB | Python diff, seconds / peak MB |
| ---: | ---: | ---: |
| 100,000 | 0.288 / 22.44 | 0.636 / 28.98 |
| 1,000,000 | 2.701 / 22.19 | 6.219 / 29.07 |
| 5,000,000 | 12.810 / 22.59 | 28.228 / 30.07 |

No prior performance file or synthetic benchmark was present. Neither rustc nor cargo resolved. MSVC and the usual VS Installer locator were unavailable. Python remains active. A proposed optional extension would handle parsing, path aggregation and diff counts. Keep normalization semantics, response shapes and rendering under Python parity tests. No Rust speedup measured.

These are offline processing times. Application overhead remains unverified against the 2% target. See [earlier controls](../evidence/final/audit.md).
