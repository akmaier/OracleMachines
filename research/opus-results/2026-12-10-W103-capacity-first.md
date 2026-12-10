# W103: capacity-first cold route with fast emission

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W103.

* **Code:**
  * [`experiments/claude_w103_capacity_first.py`](../../experiments/claude_w103_capacity_first.py);
  * the W98 worker, with `--plain-first` and reference deduplication.
* **Command:** `python3 -m experiments.claude_w103_capacity_first W6WORKDIR W24WORKDIR 4`
* **Output:** [`run.json`](../../experiments/results/w103-capacity-first/run.json)

## Route

The route runs in a fresh process under RLIMIT_CPU = 10 s, the cold
protocol.

1. **Search.** V74.find with V81's fast capacity, on the **unoriented** CNF
   first, with the whole budget.
2. **Check.** The certificate is checked in-run (V68), then by the
   standalone verifier on the original bytes.
3. **Fallback.** If the plain CNF yields nothing, W98's oriented attempts
   follow, within the same budget.

## A fix found on the way: reference deduplication

V74 emitted a full proof on **every** hole. On `wphp_sinz_4_64` that was
64 holes and 262,528 lines, and verification took 18 s.

* **The fix:** before writing, any hole whose verifier canonical form,
  capacity and counter match an earlier proof-carrying hole gets a `ref`
  to it in place of its proof.
* **The step is repeated after un-flipping,** because W98's un-flip
  expands references for renamed holes.
* **Soundness:** the verifier checks every `ref` as usual, so this cannot
  cause a false accept.
* **Effect:** verification on that instance falls below 10 s, and the
  source certifies at 5.5 s in all.

## Results

**Inputs:** the W31-open UNSAT sources not already certified by W100 /
W101: 49 on W6's panel and 34 on W24's.

| panel | open UNSAT tried | **certified** | timeout | declined |
|---|---|---|---|---|
| W6 | 49 | **27** | 16 | 6 |
| W24 | 34 | **13** | 17 | 4 |

0 rejected. Every certification came from the plain, unoriented CNF.

* **W6 by group:**
  * **v62: 14 / 17.** These are the Sinz / totalizer sources diagnosed in
    W102.
  * v72: 10 / 17.
  * v70: 3 / 3.
  * Others: 0 (v61 0 / 4, v95, v104, v43, new).
* **W24:** W10 13 / 24; W14 and W23 0.

### Cold coverage, all routes so far

| panel | W31 | + W100 / W101 (un-flip) | **+ W103 (capacity first)** |
|---|---|---|---|
| W6 (3,500) | 3,414 | 3,423 | **3,450** |
| W24 held-out (380) | 288 | 323 | **336** |

## Reading

* **The cold losses on capacity families were mostly the route, not the
  problem.** V85 puts the capacity step fifth with a 2 s slice, and V79
  emits with V74's slow capacity.
* **An emitter fix applies to every capacity certificate:** share proofs
  among holes with equal canonical forms.
* **For W67:**
  * W67's route already includes capacity; its slice (2 vs 3 s) is being
    measured in-process.
  * The cold protocol itself should run capacity-first as its own route.
