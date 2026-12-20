# D20-08 — none of the 31 (D17-02) and 5 (S19-02) "timeouts" is an observed deadline signal. All 36 are **missing final events**: the driver records "timeout" whenever the worker printed no `final` line, and it discarded the worker's exit code and stderr. So deadline, crash and error cannot be told apart from the records. For 5 of the 36 the scratch files show that the worker got at least as far as writing a complete witness (D20-01), and for a sixth it died while writing one

Task (todo.md D20-08): check the worker exit records behind the 31 and five apparent timeouts. Distinguish observed deadline signals from missing final events, errors and lost logs. Report the strongest supported counts, with one example per nonempty class.

## What the records contain (read from the code and the committed results; nothing re-executed)

**Driver.** `experiments/claude_d17_02_budget.py`. S19-02 reused it unchanged through T19-24's first stage.

- `worker()` runs `python -m <arm> one SRC None CERTS TAG` with `subprocess.run(capture_output=True)`. It keeps **only** the stdout lines starting with `{` and looks for the first event containing `final`.
- **`pr.returncode` and `pr.stderr` are discarded.** No `.events` / stderr file is written, and the driver logs (`SCRATCH/d1702.out`, `SCRATCH/t1924.out`) contain only the per-pair rows.
- `result = fin['final'] if fin else 'timeout'`, and `stages()` then sets `worker_cpu = 10.0` when `fin` is missing. It also sets the note "route without stage events (gate route): only worker CPU" for every row lacking emit / verify stage times, which includes all of these.

**Deadline.** The arm's own `X1.worker` sets `RLIMIT_CPU` = (10, 11) inside the worker process. A deadline kill (SIGXCPU or SIGKILL) would show only in the discarded exit code.

## Classification

| Class | D17-02 (31) | S19-02 (5) | Evidence |
|---|---|---|---|
| observed deadline signal | **0** | **0** | exit code / signal never recorded |
| recorded error (worker's own `final: error` or a traceback) | **0** | **0** | the worker printed no `final`; stderr discarded |
| **missing final event** (all that is supported) | **31** | **5** | `result: timeout`, `worker_cpu: 10.0` is the driver's placeholder, `route: null` |
| …of which a complete witness was left in scratch (D20-01) | 2 | 3 | the worker reached emission, so the kill came after the solve |
| …of which an empty witness was left | 1 | 0 | killed while writing the certificate |
| lost logs (exit code, stderr, event stream) | 31 | 5 | never stored |

**One example per nonempty class.**

- **Missing final event, nothing left:** D17-02 03446 v7k23. AG1 decided it by cdcl in 9.32 s. In D17-02 (load 23.0) there is no `final` event, and no file remains under its tag.
- **Missing final event with a complete witness:** D17-02 02582 v7k23. AG1 decided it by family_shape in 6.76 s. Scratch holds `02582__v7k23.cert.json` (4,824,115 B), byte-identical to the arm v7k23t certificate accepted in the same run, plus the source copy (D20-01). The solve and the emission finished; the 10 s ran out during emission or in-process verification.
- **Missing final event with an empty witness:** D17-02 02910 v7k23t (AG1: v67, 8.97 s). `02910__v7k23t.cert.json` is 0 bytes.

**Strongest supported counts.** 36 missing final events, of which 5 provably got past the solve stage and 1 died while writing its witness. Observed deadlines: 0. Errors: 0. The rest cannot be classified from what was stored. Calling them all "timeouts" is a reasonable reading, given the 10 s RLIMIT and AG1 CPUs of 2.6–9.98 s at loads of 22.5–24.8 (D17-02) and 7.7–9.5 (S19-02), but it is an inference, not an observation.

**For future runs.** Store `returncode`, the last stderr lines and the full event stream per call. AE6.call already maps return codes −24, −9, 152 and 137 to "timeout" and others to "error" (`claude_ae6_v7k25a.py` line 69; X1 line 211). D17-02's private `worker()` did not.

Data: `experiments/results/d17-02-budget/runs.jsonl`, `experiments/results/s19-02-quiet/runs.jsonl`, `experiments/results/d20-01-inventory/inventory.json`.
