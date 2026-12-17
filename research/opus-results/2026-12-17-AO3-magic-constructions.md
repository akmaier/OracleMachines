# AO3 — magic squares of orders 4 and 5 by construction: checked models on AN11's blinded sources in ≤ 0.8 s

Task (todo.md AO3, SAT recovery): AN11's magic-square misses (orders 4, 5) get checked models within 1 s from
constructions (the doubly-even pattern for 4, the Siamese method for 5), mapped to AN11's blinded sources.

**Verdict: confirmed.**

- Orders 4 and 5, plus order 3 for completeness, get their squares in at most 7 ms.
- Each square, written as a full model of AN11's encoding, satisfies every canonical clause and every clause of AN11's exact blinded source (sha256 = manifest).
- End-to-end CPU is 0.15 s (order 4) and 0.78 s (order 5), mostly regenerating the 75,782-clause blinded source to check against.

## Constructions (`experiments/claude_ao3_magic_constructions.py`)

- **Doubly-even (n ≡ 0 mod 4):** fill 1..n² row by row, then replace the entries on both diagonals of each 4 × 4 block with n² + 1 − value.
- **Siamese (odd n):** start in the middle of the top row and move up-right with wrap-around; when the cell is taken, step down instead.

**Model.**

- **Cells:** the one-hot cell values.
- **Sums:** per line, the partial-sum states actually reached are true and all others false, with the state variables allocated exactly as AN11's `magic()` allocates them.
- **Check:** the model is mapped through `AC17.blind`'s signed permutation (AN11's seed) and evaluated on every blinded clause.

## Results

Results are in `experiments/results/ao3-magic-constructions/run.json`. Load average was about 25.

| order | square | AN11 source | construct | canonical / blinded | total |
|---|---|---|---|---|---|
| 3 | 8 1 6 / 3 5 7 / 4 9 2 | `9a30d6d436708aa8` | 0.5 ms | ok / ok | 0.03 s |
| **4** | 16 2 3 13 / 5 11 10 8 / 9 7 6 12 / 4 14 15 1 | `d304bd01c7ab5982` | 2.8 ms | ok / **ok** | 0.15 s |
| **5** | 17 24 1 8 15 / 23 5 7 14 16 / 4 6 13 20 22 / 10 12 19 21 3 / 11 18 25 2 9 | `95892ec3c58098fe` | 6.6 ms | ok / **ok** | 0.78 s |

## Conclusion

AO3 is **confirmed**. The classical constructions recover AN11's SAT misses (orders 4 and 5) as checked models within 1 s. The union's timeouts there come from the encoding's size (17k–76k clauses), not from any difficulty in finding a square.
