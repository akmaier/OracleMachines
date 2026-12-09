# V79: every UNSAT certificate of V67's run, verified independently

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V79.

* **Emitter:** [`experiments/claude_v79_emit_v67.py`](../../experiments/claude_v79_emit_v67.py).
* **Verifier:** [`verifier/verify_certificate.py`](../../verifier/verify_certificate.py),
  standard library only.
* **Output:** [`run.json`](../../experiments/results/claude-v79-v67-certificates/run.json).
  The certificate files are git-ignored.
* **Reviewer command (about 1 h):**
  ```
  python3 -m experiments.claude_v79_emit_v67
  python3 verifier/verify_certificate.py experiments/results/claude-v79-v67-certificates/certs
  ```

## Step to certificate kind

| V67 step | verifier kind | how it is re-derived |
|---|---|---|
| counting | `counting` | V41.find, 64 seeds |
| GF(2) | `xor` | V47's detector, width ≤ 12 |
| Hall, colouring | `hall` | V55.find on V53's structural sub-formula |
| Hall, shaped | `hall` | V55.find on V54's shaped sub-formula |
| Hall, overlap | `hall` | V59.find, 20 rounds |
| literal counting | `lit_counting` | V45.lit_find with the pre-pass |
| capacity | `capacity_hall` | V74.find, with V68 proofs on sequential or tree counters and canonical references |
| CDCL | `rup` | V36's proof, re-derived within 60 s |

## Results

All 1,243 UNSAT decisions of V67's run were reproduced.

| kind | emitted | standalone verified | verifier CPU (total) |
|---|---|---|---|
| rup | 715 | **715** | 54.6 s |
| capacity_hall | 200 | **200** | 18.3 s |
| hall | 124 | **124** | 0.3 s |
| counting | 95 | **95** | 0.3 s |
| xor | 65 | **65** | 3.5 s |
| lit_counting | 44 | **44** | 0.1 s |
| **total** | **1,243** | **1,243** | **≈ 77 s** |

**There are 0 disagreements** between the in-run checkers and the
standalone verifier. Every UNSAT verdict of the current dispatch can be
replayed from files alone, with a verifier that imports nothing from the
router or the experiments. SAT verdicts carry models, which `trial()`
checks.

Together with V51 (V48's run), V64 / V71 (capacity runs), V60 (an
independent RUP reference) and V75 (forgeries on SAT sources), this covers
every certificate kind the dispatch emits.
