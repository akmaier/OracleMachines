# AB14 / AC11: Placing AD6's guarded chain recognizers (AB1b, AB2b) in front of the frozen union v7k23 changes 0 of 192 decisions on a precommitted holdout. The guards decide all 32 genuine chains themselves (same medians, ~0.5 s, all certificates replay), but v7k23 already decided every one of them. On the 159-source complement they cost +2 % CPU (332.8 vs 326.3 s). 20,000 short decoys are all rejected, using 0.07 s in total. The guard is safe and cheap, but adds no coverage to this union

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md tasks AB14 and AC11 (one shared result).

## Method (`experiments/claude_ab14_guarded_union.py`, holdout frozen at commit `5c196bac`'s successor before any run)

**Arms**, one 10 s CPU clock per arm and source; RLIMIT is per process, so the guard's time counts against the union's:

| arm | definition |
|---|---|
| U | v7k23 unchanged |
| G | parse once; AB1b (table chains), then AB2b (adder chains) (AD6: ID bound, indexed scan) |

* **On guard acceptance:** decide by AA16 / X150 and write a model (oracle-model-1) or a RUP proof (oracle-cert-1 kind 'rup').
* **On guard rejection:** run v7k23 in the same process.

The arms alternate per source. Every artifact is replayed by verifier v11.

**Holdout:**

| group | n | content |
|---|---|---|
| member_table | 16 | Y11 table chains, s = 2–5, t ∈ {s, 2s}, SAT / UNSAT, clause order shuffled |
| member_adder | 16 | AA5 adder chains, s ∈ {2, 4, 6, 8}, t ∈ {4, 16}, SAT / UNSAT, shuffled |
| near_miss | 24 | every 4th member with one clause dropped / one literal flipped / one clause added |
| shuffled | 8 | members under a signed permutation (AB3) |
| sparse | 8 | members with the largest variable renamed to 10^9 |
| unrelated | 120 | seeded sample of W6 |

**Decoys (AC11):** 20,000 random CNFs, 1–12 clauses of width 1–4 over IDs 1–40, guard only.

**Results files:** `run.jsonl` `c24f51fb…`, `run.json` `99378bb1…`. Host load 18.2–20.0 throughout (AD9). Both arms ran under the same load.

## Result

| group | U decided | G decided | gains | losses | decided by the guard |
|---|---|---|---|---|---|
| member_table | 16 | 16 | 0 | 0 | 16 (guard_table) |
| member_adder | 16 | 16 | 0 | 0 | 16 (guard_adder) |
| near_miss | 24 | 24 | 0 | 0 | 1 (guard_adder) |
| shuffled | 8 | 8 | 0 | 0 | 0 (canonical-only guards reject) |
| sparse | 8 | 8 | 0 | 0 | 0 (ID bound rejects at once) |
| unrelated (W6) | 117 | 117 | 0 | 0 | 0 |

* **Changed decisions: none.** No gains, no losses, no answer changes, no replay failures, no wrong answers.
* **Members:** median CPU 0.55 s (U) vs 0.50 s (G). v7k23 already decides the table chains through its adder route (`adder` / `adder11`), so the guard's acceptance is not new coverage.
* **The one near miss the guard accepts** is certified and replays. Its perturbation left a valid chain (a different end set R), so the acceptance is correct, not a false accept.
* **Complement** (159 sources no guard accepts): U 326.3 s, G 332.8 s, so the guard costs +2.0 % CPU. Both decide 156 / 159; the 3 undecided are W6 timeouts in both arms.
* **Decoys:** 20,000 / 20,000 rejected, 0.072 s CPU in total, at most 44 µs each.

## Reading

* **AB14:** the guarded recognizer fits into the frozen union without changing any original decision. Its end-to-end cost on the complement is +2 % at this load.
* **AC11:** the canonical guard and v7k23's existing routes coexist. Arbitrary presentations (shuffled, sparse, decoys, unrelated) are rejected cheaply: decoys at microseconds each, the sparse-ID variants immediately by AD6's bound. Shuffled members are left to the union's signed routes, which decide all 8.
* **Value for this union is nil in coverage and slightly negative in cost.** The guard pays only if a later union drops its probing adder routes. Otherwise, keep it out.

## Files

* Code: `experiments/claude_ab14_guarded_union.py`
* Results: `experiments/results/ab14-guarded-union/run.jsonl`, `run.json`
