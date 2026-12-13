# X125: gating the probSAT slice on uniform random CNF keeps X116's random-family gains with 0 UNSAT losses; planted `sat_*` gains are outside the gate

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X125 (SAT witness, after X116).

## Gate, fixed and committed before measurement (`287f4ef0`; `experiments/claude_x125_random_gate.py`)

`random_cnf(cnf)` holds when all three conditions hold:

* every clause has the same width w ≥ 3;
* there is no parity gadget (Y2's `xor_triples`);
* m / n lies within [0.75, 1.25] × the random w-SAT threshold (4.27, 9.93, 21.12, 43.37, 87.79 for w = 3–7), where n counts the occurring variables.

## Step 1: the gate on W6

* **Command:** `python3 -m experiments.claude_x125_random_gate gate W6DIR`
* **Results files:**
  * `gate.jsonl` sha256 `a52ddeb9…f441e`;
  * `gate.json` sha256 `cdaa87f9…19ac`.

| | all W6 (3,500) | X116 gains (9) | X116 losses (29) | X116 late sources (302) |
|---|---|---|---|---|
| gate passes | 859 (413 SAT, 446 UNSAT) | **3** | **0** | **7** |

* **Low truth precision does not matter much here.** The gate passes many W6 random-style families: sepchain, portstar, chain, ctl, rand_* and archive. Most of them are answered before X1's plan, so the gate only acts on the 7 late sources that reach the slice.
* **It misses 6 of the 9 X116 gains.** The planted `sat_100_2_0`, `sat_200_4_*`, `sat_400_0.25_1` and `sat_400_4_*` mix 2- and 3-clauses (e.g. `sat_400_4_0`: 1,998 ternary + 1,661 binary). The uniform-width rule excludes them by design. The gate was not widened after seeing this.
* **It passes 0 of the 29 losses.** All of them are g8 / g9 / g10 sources whose structure the gate rejects.

## Step 2: v7i, paired cold with v7g

* **v7i** (`experiments/claude_x125_policy_v7i.py`) is v7h with the probSAT slice only where the gate passes:
  * gate fails: v7g's plan, w8 → v67 → CDCL, exactly;
  * gate passes: v7h's plan, w8 → v67 → probSAT 2 s → CDCL.
* **Freezing.** The manifest (`experiments/results/x125-policy-v7i/manifest.json`) was frozen and committed in `0fcdca36` before the run.
* **Panel:**
  * the 7 gate-passing late sources;
  * 20 gate-failing late sources (seeded sample), as an identity check.
* **Run:** paired cold, RLIMIT_CPU = 10 s, 3 jobs, load about 20.
* **Results files:**
  * `run.jsonl` sha256 `5833bc8c…2cc2d`;
  * `run.json` sha256 `c5647f8f…0440a`.

**Result: 0 wrong, 0 rejected.**

| set | n | v7i | v7g | v7i only | v7g only | same route |
|---|---|---|---|---|---|---|
| gate passes | 7 | **3** | 1 | 2 (`random_200_1`, `rand5_50` SAT) | 0 | 4 |
| gate fails (identity) | 20 | 17 | 17 | 0 | 0 | **20 / 20** |

* **The three SAT gate-passers are certified by probSAT at 5.3–5.4 s,** after w8 and v67 use about 6 s.
  * v7g's CDCL misses `random_200_1` and `rand5_50` (02233).
  * It certifies `random_250_0` only at 9.87 s, at the clock edge, where X116's run had missed it.
* **The four UNSAT gate-passers** (`random_200_2`, `random_250_1` / `_2`, `rand5_50` 02235) time out in both arms. probSAT's 2 s cost no certification there.
* **Gate-failing sources run v7g's plan in v7i.** All 20 take the same route with CPU within +0.3 s in total.

## Consequence

* **v7i keeps X116's random-family SAT gains** (+2 here; 3 counting `random_250_0`'s clock-edge rescue) with **0 UNSAT losses**. On every gate-failing source it is v7g by construction.
* **v7i can replace v7g.** Its coverage effect is small, a few W6 sources.
* **The planted `sat_*` family (6 of X116's 9 gains) needs a different signal.** Mixed 2/3-SAT does not meet the uniform-width rule. A planted-instance gate (for example binary + ternary clauses only, with no other structure) would have to be defined and frozen before measurement, as this one was.

## Files

* Code: `experiments/claude_x125_random_gate.py`, `experiments/claude_x125_policy_v7i.py`
* Manifest: `experiments/results/x125-policy-v7i/manifest.json`
* Results:
  * `experiments/results/x125-random-gate/gate.jsonl`, `gate.json`;
  * `experiments/results/x125-policy-v7i/run.jsonl`, `run.json`
