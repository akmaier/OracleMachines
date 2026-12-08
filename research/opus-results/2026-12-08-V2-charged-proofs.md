# V2: proof production and checking charged to the source

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V2.

* **Base revision:** `8cfe902b`.
* **Replay command (~15 min):** `python3 -m experiments.claude_v2_charged_proofs`
* **Stand-alone check of one saved proof:**
  `python3 -m experiments.claude_v2_charged_proofs --check split <name>`.
  The sources file (`sources.json`, 25 MB) is rebuilt by the replay
  command and is not committed.
* **Code:** [`experiments/claude_v2_charged_proofs.py`](../../experiments/claude_v2_charged_proofs.py).
* **Output:**
  * [`run.json`](../../experiments/results/claude-v2-charged-proofs/run.json);
  * [`attempts.jsonl`](../../experiments/results/claude-v2-charged-proofs/attempts.jsonl),
    with every attempt, failed ones included;
  * [`proofs/`](../../experiments/results/claude-v2-charged-proofs/proofs/),
    holding the 9 proofs that were fully written.

## Setup

* **One cold deadline per source.** Each attempt is a fresh Python process
  with `RLIMIT_CPU` = 10 s, counted from process start, so imports and
  source loading are charged. When `SIGXCPU` fires, the process records the
  stage it was in.
* **Arm `split`.** In order:
  * F114's frozen route;
  * if it answers UNSAT, F85's class-representative certificate in F111's
    compact form, written to disk;
  * the file reloaded and checked with F111's compact checker.
* **Arm `rup`.** An original-clause proof: F45's DPLL prover writes a RUP
  proof over the source's own clauses, then F45's independent checker
  replays it from the file. This is the only original-clause proof
  available for these sources.
* **Inputs.** F111's 33 sources: F107's family-3 inputs and f2_g7_29.
* **Order.** The cheapest, median and most expensive F111 check (excluding
  f2_g7_29): f3_g6_10, f3d_g6_38 and f3d_g8_33. Then f2_g7_29, then the
  rest.

## Results

| arm | certified | timeout in emit | timeout in check | completed decline | max peak RSS | max proof |
|---|---:|---:|---:|---:|---:|---:|
| split (F114 route + F111 compact) | **1** (f3_g6_10, 6.28 s) | 24 | 8 | 0 | 368 MB | 40 KB |
| rup (F45 DPLL proof, original clauses) | **0** | 33 | 0 | 0 | 367 MB | – |

**The first four profiles (CPU s by stage):**

| source | F111 check (archived) | import | load | route | emit | check | outcome |
|---|---:|---:|---:|---:|---:|---:|---|
| f3_g6_10 (cheapest) | 1.71 | 0.37 | 1.02 | 1.14 | 1.82 | 1.90 | **certified, 6.28 s** |
| f3d_g6_38 (median) | 23.39 | 0.36 | 1.00 | 1.30 | 7.37 + | – | timeout: emit |
| f3d_g8_33 (most expensive) | 172.96 | 0.37 | 1.03 | 3.00 | 5.63 + | – | timeout: emit |
| f2_g7_29 | 201.26 | 0.38 | 1.02 | 3.11 | 5.52 + | – | timeout: emit |

**Stage costs, split arm, all 33 (min / median / max):**
* import 0.35 / 0.37 / 0.42 s;
* load 0.97 / 1.02 / 1.11 s. Most of this is parsing the 25 MB sources
  file, a harness cost that a per-source file would cut.
* route 1.0 / 1.55 / 3.1 s.

**The 8 check-stage timeouts** wrote their proof (36–52 KB). They had
archived F111 check costs of 4.0–7.7 s. Emitting costs about as much as
checking, so emit + check is about twice the archived check cost.

## Reading

* **Charged to the source, the compact certificates certify 1 of 33.** The
  review's 14 (route + check ≤ 10 s) excluded proof generation. Generation
  costs about the same as checking, because F85.make re-runs the probes and
  kernel replays that the checker repeats. Within 10 s, only sources with a
  check cost of about ≤ 2.5 s fit.
* **The original-clause arm certifies nothing.** F45's DPLL prover does not
  finish a proof for any source in about 8.6 s. Tree-like DPLL proofs over
  these 300–1,000-variable sources are far larger than the split's
  structure.
* **Where the budget goes.** For a typical source: route about 1.5 s,
  emission about 7 s or more, and a fixed overhead of about 1.4 s (imports
  plus loading). Within one deadline the route alone is cheap; the proof is
  the cost.
* **Levers for V5.**
  * Emit the certificate from the route's own probe and kernel work instead
    of recomputing it. That removes about half the cost.
  * Use cheaper checking per kernel: F109 found UP refutes 99.98 % of the
    kernels, so a UP certificate per representative kernel could replace
    replay + DPLL.
  * Use smaller source files.
