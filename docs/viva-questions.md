# TachyonPulse viva • 56 questions

Cover each answer, speak first, then open its source. Paths are relative to the repository root at v1.0-final-review. “Verified” here applies to the specific experiment described.

## 1. Concepts

1. **How does sampling differ from tracing?** Sampling asks what is on the stack at selected instants. Tracing can record events such as each call and return, so a short call missed by a sampler may still appear in a trace. [CPython sampling](https://docs.python.org/3.15/library/profiling.sampling.html)

2. **What is overhead?** It is the change introduced by measuring a workload. We estimated signed throughput loss as 100 × (baseline − profiled) / baseline under matched load. `benchmarks/overhead.py::summarize`

3. **What are a frame and a stack?** A frame describes one active invocation. A stack orders those frames so you can follow the callers down to the observed leaf, for example from report to fetch_page. `evidence/final/administrator.txt`

4. **What does a wide flamegraph bar mean?** More sampled paths pass through that frame. Horizontal position does not tell you when a request arrived. `tachyonpulse/flamegraph.py::folded_to_tree`

5. **Decode `api;parse 7`.** Seven observations share the path api → parse. They may come from repeated observations of a single slow invocation. `tachyonpulse/flamegraph.py::parse_folded`

6. **Why distinguish self from inclusive counts?** Self means the function was the leaf. Inclusive means it appeared anywhere on the path, counted once per observation in our diff even with recursion. `tachyonpulse/diff/engine.py::_profile`

7. **How does asyncio share a thread?** A loop runs one task at a time and can switch when that task suspends. Awaiting an unfinished Future lets other work progress. [Task scheduling](https://docs.python.org/3.15/library/asyncio-task.html#task-object)

8. **Why does /block delay /ok?** Both depend on the same loop thread. A synchronous 50 ms sleep prevents that thread from dispatching the next callback until it returns. `simulator/target_app.py::block` and [asyncio](https://docs.python.org/3.15/library/asyncio-task.html)

9. **How does a worker thread differ from a task?** The OS can schedule a worker independently of the loop. In /thread-work the coroutine polls completion with an asynchronous sleep while a separate thread computes. `simulator/target_app.py::thread_work`

10. **Does the GIL cause the entire /block problem?** With the GIL enabled, one thread at a time executes Python bytecode in an interpreter. Even if other threads can run, the sleeping loop thread cannot dispatch its tasks. [Python glossary](https://docs.python.org/3.15/glossary.html#term-global-interpreter-lock) and `simulator/target_app.py::block`

11. **Do we use sys.monitoring for detection?** That API lets tools receive callbacks for selected execution events. Our detector instead consumes captured stack rows and can operate after the target exits. [sys.monitoring](https://docs.python.org/3.15/library/sys.monitoring.html) and `tachyonpulse/blocker/detector.py::find_blockers`

12. **What is a native frame pointer?** It provides a stable reference for finding a native stack frame and following caller links. It is distinct from the Python function label in a folded row. [PEP 831](https://peps.python.org/pep-0831/) and `tachyonpulse/flamegraph.py::parse_folded`

## 2. Python 3.15 profiling

The manual links below refer to [Python 3.15 profiling.sampling](https://docs.python.org/3.15/library/profiling.sampling.html). [Local CLI help](profiling-sampling-help.txt) records the installed options.

13. **What did PEP 799 introduce?** It organizes profiling tools under a dedicated package. The tracing and sampling submodules distinguish deterministic event collection from periodic observations. [PEP 799](https://peps.python.org/pep-0799/)

14. **What is Tachyon?** It is CPython’s statistical profiler exposed through profiling.sampling. TachyonPulse wraps that tool and supplies local analysis and presentation. [Manual](https://docs.python.org/3.15/library/profiling.sampling.html) and `tachyonpulse/sampler/attach.py::run_attach`

15. **Why can we attach without restarting FastAPI?** The profiler reads stack information externally from the running process. We pass the live PID to a separate interpreter invocation, so the route needs no profiler import. [Manual](https://docs.python.org/3.15/library/profiling.sampling.html) and `tachyonpulse/sampler/attach.py::build_attach_command`

16. **When should I use dump?** Use dump for a single view of a stalled service. Attach repeatedly samples over a period and supports a share calculation. [Manual](https://docs.python.org/3.15/library/profiling.sampling.html) and `tachyonpulse/sampler/attach.py::run_dump`

17. **Why ask for Administrator rights on Windows?** Reading another process’s memory requires permission. CPython documents administrative access or SeDebugPrivilege, while our wrapper explicitly checks Administrator status on Windows. [Platform requirements](https://docs.python.org/3.15/library/profiling.sampling.html#platform-requirements) and `tachyonpulse/sampler/attach.py::_check_target`

18. **Can a 3.14 profiler read a 3.15 target?** CPython requires matching minor versions for external sampling. If either interpreter is a prerelease, the exact versions must match. [Version requirements](https://docs.python.org/3.15/library/profiling.sampling.html)

19. **Does PEP 831 guarantee every native stack is complete?** It enables frame pointers by default for supported CPython builds and recommends broader adoption. The flags used by every local native dependency are (unverified). Inspect each build record or binary to settle that. [PEP 831](https://peps.python.org/pep-0831/) and `docs/concepts.md`

20. **What changes with --async-aware?** It requests task-based reconstruction. The CLI makes this mutually exclusive with --all-threads, while the watchdog takes two successive views. [Attach and dump help](profiling-sampling-help.txt), `tachyonpulse/cli.py::build_parser` and `tachyonpulse/watchdog.py::Watchdog.record`

## 3. Design decisions

21. **Why delegate sampling to CPython?** Interpreter-specific reading and stack reconstruction stay with the official tool. The wrapper owns argument validation, process execution and user-facing failures. `tachyonpulse/sampler/attach.py::run_attach`

22. **Why check a PID twice in spirit?** The initial existence check catches bad input quickly. A process can still exit before attachment, so the child exit code and diagnostic matter. `tachyonpulse/sampler/attach.py::check_pid` and `_print_profiler_failure`

23. **Why request collapsed output explicitly?** A default pstats file is binary when saved with the profiler output flag. Our importer needs text rows with positive counts, so we request collapsed output. `docs/profiling-sampling-help.txt` and `tachyonpulse/flamegraph.py::read_folded`

24. **Why one sampler per PID?** Multiple viewers can reuse the same completed window. A lock protects session creation, with default limits of three active PIDs and six viewers per PID. `tachyonpulse/server/live.py::Sessions.join`

25. **What happens to a slow viewer?** Its queue has one pending slot. Publishing drops the stale pending message to favor a recent view, so the viewer can miss sequence numbers. `tachyonpulse/server/live.py::LiveSession.publish`

26. **Who stops the sampler?** Each disconnect removes a subscription. When the last leaves, the manager cancels and awaits the task, with child cleanup in the profiler. `tachyonpulse/server/live.py::Sessions.leave` and `Profiler.__call__`

27. **Why normalize counts?** Identical work can yield different sample totals. A change from 20/100 to 40/200 leaves share unchanged at 20%. `tachyonpulse/diff/engine.py::diff_profiles`

28. **Is “significant” a hypothesis test?** No. The default rule needs at least 30 observations combined and an absolute change greater than 2 points. Exactly 2 points fails the second condition. `tachyonpulse/diff/engine.py::diff_profiles`

29. **Why consecutive failures and a cooldown?** Two failures reduce sensitivity to one transient timeout. Recovery re-arms monitoring and the default 60 s minimum gap limits repeated captures across incidents. `tachyonpulse/watchdog.py::Watchdog.check`

30. **Why bind to loopback and check Origin?** Loopback limits network exposure, but a page running in the local browser can still try to open a socket. The server checks the allowed dashboard origins and rejects a missing Origin by default. This is not user authentication. `tachyonpulse/cli.py::main` and `tachyonpulse/server/app.py::live`

31. **Why escape a locally generated report?** Profile labels and snapshot text are untrusted inputs. HTML escaping protects text and the JSON data attribute, while the renderer parses the stored JSON as data. `tachyonpulse/report.py::safe`, `build_report` and `tests/test_report.py`

32. **What stops a bad search from crashing the page?** Regex mode restricts patterns to 128 characters and compiles them with RE2JS. On error the function returns the original tree and an error message. `dashboard/src/lib/filterTree.js::filterTree`

## 4. Results and evidence

33. **What exactly ran in the final audit?** Ten workers alternated /ok and /health after a 10 s warm-up. Six baseline/profile pairs and four control pairs alternated order with 30 s observations at the default 1 kHz when profiling. [All rounds](../evidence/final/audit.md)

34. **Did we reach the 2% target?** Unverified. Baseline averaged 808.80 requests/s and profiled averaged 836.73, giving −3.45% signed loss. Control variation prevents a defensible speedup or upper bound. [Audit](../evidence/final/overhead-results.json)

35. **Why run A/A?** It estimates how far two unprofiled measurements can differ in this setup. Means of 827.81 and 871.40 requests/s gave 5.27% absolute variation, already above 2%. [Controls](../evidence/final/audit.md)

36. **How do you know /block slept?** Partly verified by sampling. The path ended at block:40 in 4,584 of 13,349 observations (34.34%). The local source identifies the synchronous call. [Analysis](../evidence/final/analysis.txt) and `simulator/target_app.py::block`

37. **What did the blind test miss?** Normal detection returned no matching candidate. Profile-only showed fetch_page:13 at 95.20%, and source inspection identified the sleep. [Analysis](../evidence/final/analysis.txt) and `simulator/mystery_helpers.py::fetch_page`

38. **Why are there two regression numbers?** The final pair moved compute_score from 35.44% to 62.30%, up 26.86 points. The earlier dashboard pair went from 35.08% to 63.21%, up 28.13 points. Always name the pair. [Final CLI](../evidence/final/analysis.txt) and [earlier capture](week3-diff-notes.md)

39. **Were updates exactly two seconds apart?** Only approximately. Across 29 windows, 28 server timestamp gaps averaged 2.203 s. The alert appeared in window 2 and cleared in 19. These times exclude browser rendering. [Live rows](../evidence/final/live.jsonl)

40. **Did cleanup prove that the watchdog worked?** The first two interactive demos cleaned up but skipped the freeze. The automatic run logged 11 timeouts, one saved dump at freeze:37, recovery and zero remaining PIDs out of 17. [Rehearsals](../evidence/final/rehearsals.txt) and [watchdog](../evidence/final/watchdog.txt)

## 5. Hard questions

41. **Give a false positive.** A JSON decode on the loop can be intentional and brief. A matching stack alone cannot prove it violated a response-time target. `tachyonpulse/blocker/detector.py::_classify`

42. **Give a false negative.** A helper can hide the native operation behind an unfamiliar Python leaf. The blind capture demonstrated this even with a very prominent caller. [Mystery results](../evidence/final/analysis.txt)

43. **Why can’t I call 34% a 340 ms stall?** That share aggregates sampled paths across the whole recording. It cannot distinguish one continuous pause from many separate calls and missed observations. `tachyonpulse/blocker/detector.py::find_blockers` and [capture log](../evidence/final/administrator.txt)

44. **What if /work traffic doubles between captures?** A function may gain share because it is invoked more often. Repeat with matched traffic, then check latency separately. `simulator/regression_demo/capture.py::capture` and [comparison limits](week3-diff-notes.md)

45. **What if a function is renamed or inlined?** Its old name may disappear, making a refactor look like removal or addition. Dropping file and line detail can also combine equal names from different modules. `tachyonpulse/diff/engine.py::_function` and `_profile`

46. **Can you extrapolate to production?** No. The client reached 99.2% of a logical processor while sharing the laptop with the target. Two lightweight routes cannot represent every workload. [Audit limits](../evidence/final/audit.md)

47. **Does it work on Linux or macOS?** End-to-end behavior is (unverified) on both. I would repeat installation, permission, attach, dump and cleanup checks on each platform. The non-Windows admin shortcut alone proves nothing about OS permissions. `tachyonpulse/sampler/attach.py::is_admin` and [manual](https://docs.python.org/3.15/library/profiling.sampling.html)

48. **What if the target Python differs?** Verify the actual target interpreter and run the wrapper from a compatible environment. A recognized version mismatch produces guidance, but an unfamiliar diagnostic may fall through to the general failure path. `tachyonpulse/sampler/attach.py::_print_profiler_failure` and [manual](https://docs.python.org/3.15/library/profiling.sampling.html)

49. **What if attach fails in front of the examiner?** Check the PID, version and Administrator terminal, then follow the time limit in the [review plan](review-day-plan.md). Explicitly identify the [fallback reports](fallback.md) as recorded data.

50. **What would you improve first?** Move load generation to another machine and repeat paired measurements with latency percentiles. Then test the detector against more applications with known blocking and harmless callbacks. [Review priorities](final-review.md#what-i-would-do-next)

## 6. Change it live

Use PowerShell from the root with the project venv active. These were tried in a separate clean checkout of c957ce7. The first two exercises used the real CLI configuration with Uvicorn startup mocked. No elevated capture was attempted. Stop a demonstration server before starting another. Relaunch without overrides to restore defaults.

51. **Raise the alert threshold to 35%.** In `tachyonpulse/cli.py::main`, trace `python -m tachyonpulse serve --alert-threshold 35` into the session defaults. With no viewer override, two 30% windows stayed quiet and two 35% windows activated the rule in `tachyonpulse/server/alerts.py::Alerts.update`.

52. **Use five-second captures.** Run `python -m tachyonpulse serve --interval 5` and follow `tachyonpulse/cli.py::main` to `tachyonpulse/server/live.py::LiveSession.__init__`. The tested 30 s deque capacity changed from 15 to 6. Real delivery intervals at this setting remain (unverified) until a timed Live run.

53. **Require 20,000 observations for a change.** Run `python -m tachyonpulse diff evidence/final/demo-before.txt evidence/final/demo-after.txt --min-samples 20000`. In `tachyonpulse/diff/engine.py::diff_profiles`, 6,179 + 11,393 falls below that minimum, so the regression list became empty. Omit the flag to restore 30.

54. **Only show large blocker candidates.** Run `python -m tachyonpulse blockers --input evidence/final/chaotic-samples.txt --threshold-pct 30`. Only the 34.34% sleep row survived in `tachyonpulse/blocker/detector.py::find_blockers`. Remove the option to include smaller matches.

55. **Disable source-assisted detection.** Run `python -m tachyonpulse blockers --input evidence/final/mystery-samples.txt --profile-only`. In `tachyonpulse/blocker/detector.py::find_blockers` the result was an unconfirmed fetch_page hotspot at 95.20%. Without the flag the ordinary detector returned no match.

56. **Limit both report rankings to three frames.** In a disposable copy of `tachyonpulse/report.py::build_report`, change `counts.most_common(10)` to `counts.most_common(3)` in the nested summary function. Call `build_report(Path("evidence/chaotic-samples.txt"))` with pathlib.Path and inspect both tables. The in-memory edit produced three data rows plus one header in each. Discard the copy or restore 10.

All overrides ended with their test processes. The report experiment used an in-memory copy of the function, leaving the file unchanged. The isolated checkout passed `git status --porcelain` with empty output afterward.
