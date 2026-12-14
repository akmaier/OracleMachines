# X198: the probing recovery's cost on table encodings is unit propagation; an exactly equivalent faster propagator gives identical recoveries 2.3–3.6× faster, so AB4's grid is recovered 120 / 120 (was 116) and table s = 7, t = 64 takes 15.8 s instead of 53.7 s

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task X198.

## Cost driver (base `9e2a34b9`)

On table chains (random labels, t = 64, measured without a profiler), 97–99 % of the recovery CPU is in `X162.Prop.run`:

* s = 4: 5,988 probe propagations, 2.23 of 2.29 s;
* s = 5: 6,000 probe propagations, 6.40 of 6.57 s.

Each probe propagates exactly one layer, because the next layer's carry is free. That layer's table has about s·2^s clauses, so the cost is probes × s·2^s, and the number of probes per layer does not grow with s.

**Tried first, no gain: LocalProp.** Propagation restricted to the clauses within H hops of the assigned variables. At s = 5, H = 2 / 3 / 4 took 7.99 / 8.82 / 9.36 s against 6.57 s, because propagation already stays within one layer. It is kept in the module as `prop='local'`, for the record.

## Change (`experiments/claude_x198_local_probing.py`)

**FastProp** = X162.Prop's unit propagation with:

* the true literals in a set;
* an explicit loop instead of a per-literal generator;
* values returned in the same insertion order (assignment, then propagation order).

Unit propagation is confluent (the same fixpoint, or a conflict, in every order), so FastProp returns exactly what X162.Prop returns: 0 mismatches on 4,000 random partial assignments over AB4's chains.

The order matters. A first version returned the values in set order. That changed which copy X162's matcher takes as a variable's representative, giving 30 / 90 different (but equally correct) maps on X162's chains; that first run is kept outside the repository. With the order preserved, every recovery is identical.

**recover_x198** = X190.recover_x190 with FastProp. X184, X190 and X162 are unchanged.

**Results files:** AB4 rerun `ab4/run.jsonl` (`08304c79…`), `ab4/run.json` (`a718d6d2…`); `x162.jsonl` (`75bbe35c…`), `run.json` (`67dd9045…`).

## Result

### AB4's 120-source grid (probing = recover_x198, compared with X190's AB4 rerun)

| cell | recall X190 → X198 | decided X190 → X198 | probing CPU max X190 → X198 |
|---|---|---|---|
| table / canonical / s = 3 / 4 / 5 | 6 → 6 each | unchanged | 0.48 → 0.14 / 1.52 → 0.41 / 4.43 → 1.16 s |
| **table / canonical / s = 6** | **4 → 6** | 5 → 5 | 10.0 (budget) → 3.14 s |
| table / random / s = 3 / 4 / 5 | 6 → 6 each | unchanged | 0.73 → 0.22 / 2.32 → 0.66 / 6.69 → 1.83 s |
| **table / random / s = 6** | **4 → 6** | **4 → 6** | 10.0 (budget) → 5.02 s |
| adder / random / s = 6 | 6 → 6 | unchanged | 0.71 → 0.30 s |
| **total** | **116 → 120** | **117 → 119** | |

One table / canonical / s = 6 source is recovered but still not decided within its construction / check budget, as before.

### Table chains beyond AB4's budget (random labels, UNSAT; 120 s cap)

| s | t | clauses | X198 | X190 |
|---|---|---|---|---|
| 6 | 4 / 16 / 64 | 3,086 / 12,314 / 49,222 | 0.38 / 1.16 / 5.59 s | 1.42 / 4.26 / 20.3 s |
| 7 | 4 / 16 / 64 | 7,183 / 28,699 / 114,763 | 0.94 / 3.94 / **15.8 s** | 3.53 / 13.8 / 53.7 s |

All 12 are recovered with the right (s, t, R) by both.

### Identity checks

* **X162's 90 renamed chains (s = 4 … 12):** 90 / 90 outputs identical to X190, 90 / 90 recalled; 31.1 s total vs 71.9 s.
* **X190's 108 perturbations:** 108 / 108 outputs identical to X190, so X190's result (0 false accepts) holds unchanged.

## Reading

* **A pure speedup with no behavioural change.** The probing recovery now finishes table chains up to s = 6, t = 64 within the 10 s budget, and s = 7, t = 64 in 16 s.
* **The growth rate is unchanged** (about ×2.8 per bit of s), because it is the table size. Bounding it further needs fewer probes per layer, not a faster propagator.
* **Proposed for review:** FastProp in place of X162.Prop wherever the probing recovery is used. It is exactly equivalent.

## Files

* Code: `experiments/claude_x198_local_probing.py`
* Results: `experiments/results/x198-local-probing/` (`ab4/`, `x162.jsonl`, `run.json`)
