# X36: the order proof under signed renamings

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X36 (test on untouched inputs, after X31).

## Transport

V88's renaming flips the sign of a random half of the variables. It permutes nothing and keeps the clause order. From the renamed clauses only:

1. **Recognize.** Find the pigeons and holes (X32's structure step), giving m and n, so k = (m − 1)/n. Regenerate V72's order PHP(k, n).
2. **Recover G**, the flipped variables. Compare the renamed and regenerated clause lists position by position. The variables must agree at every position, and every occurrence of a variable must agree on whether it was flipped.
3. **Confirm.** Flipping G in the renamed CNF must reproduce the generator's bytes exactly.
4. **Transport.** Take X31's branching-free certificate for the original and un-flip it by G with W98.unflip (hole-own variables only in proof lines), then re-share proofs by dedupe. Check the result with the standalone verifier on the **renamed** bytes.

**Inputs (untouched).** Fresh signed renamings (key `x36`) of:

* V72 order PHP at k = 2, 3, 4 and n = 16, 32, 64 (9);
* all 8 of W6's order PHP sources (order_2_32 … order_4_64).

The task named W24's w22 / w23 `order_renamed` sources. Those are mod-q counting instances whose exactly-one groups use the order encoding, **not** weak PHP: structure recovery finds 1 pigeon clause and 1 hole. X31's proof does not apply to them, and they are not included.

**Command:** `python3 -m experiments.claude_x36_order_renamed W6DIR`

## Result

| inputs | n | verified on renamed bytes | within 10 s (build + verify) | largest |
|---|---|---|---|---|
| fresh renamings, k = 2–4, n = 16–64 | 9 | **9** | **9** | order_4_64: 312,257 clauses, 49,334 flipped variables, 2.7 + 6.0 s |
| W6 order sources, renamed | 8 | **8** | **8** | order_4_64: 2.8 + 5.9 s |

* **17 / 17 verified, all within 10 s.** The recovered G always reproduced the generator's bytes.
* **The un-flipped proof cannot be shared across holes.** The verifier's canonical form keeps literal signs. Each hole's variables are flipped differently, so after un-flipping no two holes have the same canonical form. Every hole carries its own proof: n·((k + 1)·m + 1) lines, e.g. 82,304 at k = 4, n = 64. That is still linear in the instance and fits the clock.
* **Renamed order instances defeated the routes before** (W81, W114). With the explicit construction and sign recovery, they are certified as fast as the originals, up to the factor n for proof sharing.

## Limits

* This recovery uses V88's specific renaming: signs only, clause order kept.
* A shuffled or permuted renaming needs a matching of clauses and variables (X32's recognition plus an isomorphism step). That is not attempted here.

## Files

* Code: `experiments/claude_x36_order_renamed.py`
* Result: `experiments/results/x36-order-renamed/run.json`
