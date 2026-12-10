# W94: cold certified union on the new families

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W94.

* **Code:** [`experiments/claude_w94_cold_new_families.py`](../../experiments/claude_w94_cold_new_families.py)
* **Command:** `python3 -m experiments.claude_w94_cold_new_families WORKDIR 4`
* **Output:** [`run.json`](../../experiments/results/w94-cold-new-families/run.json)

## Protocol

This is W31's cold protocol. Its worker and attempt function are reused;
W31's own result files are untouched.

* **Each attempt** runs in a fresh process under RLIMIT_CPU = 10 s.
* **The certificate or model** is re-derived and checked on the original
  DIMACS bytes by the standalone verifier.
* **Routes** are tried in the order w8b → v85 → cdcl.

**Sources: 128,** each family at n = 8, 16, 32 and 64, as original plus one
signed renaming (V88):

* W66's four at-most-one encodings;
* W68's nine, including the adder and binary through XOR;
* W76's mixed-encoding PHP;
* V72's adder at k = 2 and 3.

**Explicit certificates.** For every original, the explicit certificate
from W66 / W82 / W87 / W89 is written for the same bytes and checked.

## Results

| | originals | renamings |
|---|---|---|
| certified by the cold union | **57 / 64** | 11 / 64 |
| explicit certificate verified on the same bytes | **64 / 64** | — |

* 0 wrong.
* Attempts: 68 certified, 126 declined, 122 timed out.
* **Which steps certify:**
  * originals: V85's `v74_capacity` and `lit_counting` steps;
  * renamings: only `lit_counting`, in 11 cases, essentially n = 8.
* **The 7 originals the route leaves open** all have a verified explicit
  certificate:
  * `order` at n = 8 and 64;
  * `adder` (k = 1) at n = 64;
  * `adder_k2` and `adder_k3` at n = 32 and 64.
* **Renamings stay open** because the cold union's routes are W8b, V85 and
  CDCL. None of them has W34's oriented-capacity step. W81 shows that W34
  decides many of these renamings in-process.

## Reading

* Across all 64 originals, **the union of the route and the explicit
  certificates is 64 / 64.**
* Folding W34's oriented capacity, or W84's pigeon-first orientation, into
  the cold protocol would be needed to certify the renamings. Signed
  renamings do not change validity, so an explicit certificate could also
  be renamed back alongside the instance. **Neither is done.**
