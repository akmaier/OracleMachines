# AP11 — Costas orders 14, 15, 16 by Lempel–Golomb and Welch: checked models on AO11's blinded sources in ≤ 0.5 s

Task (todo.md AP11, SAT recovery): AO11's missed Costas SAT members (n = 14, 15, 16) get checked models from the Welch /
Lempel–Golomb constructions (orders p − 1, q − 2 and their corner deletions), mapped to the blinded sources.

**Verdict: confirmed.**

- All three orders get a Costas permutation by construction, and the Costas property is verified directly.
- Written as full models of AN4's encoding, they satisfy every canonical clause and every clause of AO11's exact blinded sources (sha256 = manifest).
- Each takes 0.28–0.48 s, mostly regenerating the 28k–49k-clause blinded source to check against.

## Constructions (`experiments/claude_ap11_costas_constructions.py`)

| order | construction | permutation (π(0..n−1)) |
|---|---|---|
| 16 | **Welch W1**: p = 17, primitive root g = 3, π(i) = g^i mod p − 1 | 0 2 8 9 12 4 14 10 15 13 7 6 3 11 1 5 |
| 15 | **Welch W1 minus the corner dot**: π(0) = 0 removed, rest shifted | 1 7 8 11 3 13 9 14 12 6 5 2 10 0 4 |
| 14 | **Lempel–Golomb** over GF(16) = GF(2)[x]/(x⁴ + x + 1), α = x: π(i) = j iff αⁱ + αʲ = 1, i, j = 1..14 | 3 7 13 0 9 12 8 1 6 4 11 10 5 2 |

**Models.**

- **Variables:** x(i, v) is true iff π(i) = v. Each occurrence variable z(i, dx, dy) is true iff the pair (i, i + dx) realizes displacement dy, allocated exactly as AN4's `costas()` allocates them.
- **Check:** the model is mapped through `AC17.blind` (AO11's seed) and evaluated on every blinded clause.

## Results

Results are in `experiments/results/ap11-costas-constructions/run.json`. Load average was about 22.

| order | AO11 source | Costas | canonical / blinded | CPU |
|---|---|---|---|---|
| 14 | `7b734059c0e36351` | yes | ok / **ok** | 0.28 s |
| 15 | `e631c159167ec275` | yes | ok / **ok** | 0.36 s |
| 16 | `28b439d75578ebc0` | yes | ok / **ok** | 0.48 s |

## Conclusion

AP11 is **confirmed**. The classical algebraic constructions recover AO11's three missed Costas SAT members (orders 14, 15, 16) as checked models in under half a second each. Welch covers p − 1 and p − 2, and Lempel–Golomb covers q − 2. The union's timeouts there come from the encoding's size, not from any difficulty in finding an array.
