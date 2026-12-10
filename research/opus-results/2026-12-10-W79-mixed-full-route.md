# W79: mixed-encoding PHP through the full route

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W79.

* **Code:** [`experiments/claude_w79_full_route_families.py`](../../experiments/claude_w79_full_route_families.py)
  (argument `w79`).
* **Output:** [`run.json`](../../experiments/results/w79-full-route-families/run.json)
* **Inputs:** W76's mixed-encoding weak PHP, n = 8–128. Each n appears as
  the original, a clause shuffle and 4 signed renamings (V88): 30 inputs.
* **Arms:**
  * W34's frozen route, with the manifest hashes checked;
  * CDCL (V89).

  Each arm has 10 CPU s.

## Results

| n | original | shuffled | renamed (4 seeds) | W34 step |
|---|---|---|---|---|
| 8 | 0.93 s | 0.81 s | **4 / 4** (0.73–0.80 s) | lit_counting |
| 16 | 4.0 s | 4.1 s | 0 / 4 (oriented, timeout) | capacity |
| 32 | 2.5 s | 2.7 s | 0 / 4 (oriented, timeout) | capacity |
| 64 | 6.8 s | 7.5 s | 0 / 4 (oriented, timeout) | capacity |
| 128 | timeout | timeout | 0 / 4 | — |

0 wrong, 0 timer races. **CDCL decides 0 of 30.**

* **Originals and shuffles are decided up to n = 64 by the capacity step.**
  The full route needs 2.5–7.5 s, against 0.1–2.6 s for the capacity step
  alone in W76. The steps before it in the route consume the difference.
  At n = 128 the 10 s budget runs out.
* **Signed renamings are decided only at n = 8,** by the `lit_counting`
  step, which handles signs.
* **From n = 16 the renamed inputs fail inside the orientation path.**
  * W34's `oriented_capacity` step does orient them: `w34_oriented` = 1 on
    all 12 renamed rows with n = 16–64.
  * But the capacity step on the oriented copy runs in a 1.5 s slice. The
    unrenamed originals need 2.5–6.8 s.
  * So the likely cause is the slice. Whether the orientation also restores
    all-positive pigeons is not checked.

## Reading

* This class needs, on renamed presentations, either a larger
  oriented-capacity slice or a cheaper capacity step (W61's lazy pass;
  W64's binding fix is not in W34).
* A W34-route run with a 4–6 s oriented-capacity slice on these 20 renamed
  inputs would separate slice from orientation. It fits into W67's freeze
  design.
