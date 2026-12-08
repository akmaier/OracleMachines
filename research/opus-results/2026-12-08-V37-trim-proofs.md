# V37: trimming RUP proofs — little to trim in DPLL-style proofs

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V37.

* **Base revision:** `10286d18`.
* **Replay command:** `python3 -m experiments.claude_v37_trim_proofs`
* **Code:** [`experiments/claude_v37_trim_proofs.py`](../../experiments/claude_v37_trim_proofs.py).
* **Output:** [`run.jsonl`](../../experiments/results/claude-v37-trim-proofs/run.jsonl).
* **The run was stopped after its first four rows.** Building whole-source
  DPLL proofs for the longer chains does not finish. The four rows, plus a
  direct probe on V33's slowest case, are reported. There is no
  `run.json`.

## Method

**TraceEngine.** V18's watched-literal engine with a reason clause per
propagated literal.

**Two passes:**
1. **Forward:** each lemma's RUP check walks the implication graph back
   from the conflict and records the clauses it used.
2. **Backward:** starting from the empty clause, mark the lemmas actually
   needed.

**The core** (the marked lemmas, in order) is re-checked by V18's checker.

## Results (all cores accepted)

| source | proof | lines | core lines | core / full | full check | trim | core check |
|---|---|---:|---:|---:|---:|---:|---:|
| sepchain_k8_2_perturbed | V35 prover | 8,769 | 6,464 | 0.74 | 1.67 s | 1.83 s | 1.20 s |
| sepchain_k8_2_perturbed | DPLL | 8,769 | 6,452 | 0.74 | 1.69 s | 1.87 s | 1.25 s |
| sepchain_k16_0_perturbed | V35 prover | 17,063 | 13,442 | 0.79 | 8.15 s | 8.37 s | 5.67 s |
| sepchain_k16_0_perturbed | DPLL | 17,063 | 13,404 | 0.79 | 7.47 s | 8.03 s | 5.81 s |
| portstar_g12_2_s8000100 (probe) | DPLL | 37,829 | 26,637 | 0.70 | about 38 s | 48.5 s | 28.7 s |

## Reading

* **DPLL-tree proofs have little slack.** The core keeps 70–79 % of the
  lines. Trimming costs about as much as a full check, so trim plus core
  check costs *more* than checking the full proof. It does not bring any
  dropped verdict inside the budget.
* **The real fix for these sources is a better proof, not a trimmed one.**
  V36's CDCL proves the same sources with far fewer learned clauses (V38:
  every V13 source decided, median 0.006 s). V39 / V42 use CDCL instead.
