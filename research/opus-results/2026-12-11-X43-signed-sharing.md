# X43: proof sharing under signs (verifier v4)

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X43 (growing-family bound, after X36 / X46).

## The new rule (`verifier/verify_certificate_v4.py`; v1–v3 unchanged)

* **Format.** oracle-cert-4's capacity_hall accepts `{"ref": r, "signed": true}`. Such a hole must have the same `canon_signed` as its carrier r.
  * `canon_signed` is v1's canonical form with one change: each auxiliary variable's sign is normalized at its first occurrence. Hole literals are already sign-normalized relative to the listed literals.
* **Everything else** is v1's capacity check, copied so v1 stays byte-identical: source membership of pigeons and local clauses, the RUP check of the carrier's proof, agreement of c and counter kind, and capacities below the number of pigeons.
* **Soundness** (also in the verifier's docstring).
  * Equal signed canonical forms give a bijection σ. It maps hole literal i to hole literal i, every auxiliary variable to a possibly negated auxiliary variable, and local_r onto local_h.
  * Suppose an assignment satisfied local_h with more than c hole literals true. Composing it with σ would satisfy local_r with more than c true, contradicting r's checked claim.

## Measured (`python3 -m experiments.claude_x43_signed_sharing`)

* **Instances:** V88 renamings of V72 order, V62 Sinz and V72 adder PHP at k = 2–4 and n = 16–64, plus order / Sinz at k = 2, n = 128. That is 29 instances.
* **Certificates,** both on the renamed bytes:
  * **v1:** X36's un-flipped certificate, with one proof per hole;
  * **v4:** one carrier proof plus signed refs.

| family, k, n (selection) | clauses | v1 lines / CPU | **v4 lines / CPU** |
|---|---|---|---|
| order 4, 64 | 312,257 | 82,304 / 6.0 s | **1,286 / 2.3 s** |
| order 2, 128 | 361,601 | 98,816 / 7.0 s | **772 / 2.8 s** |
| Sinz 4, 64 | 147,457 | 82,048 / 3.7 s | **1,282 / 1.0 s** |
| Sinz 2, 128 | 163,841 | 98,560 / 4.1 s | **770 / 1.2 s** |
| adder 3, 64 | 279,745 | 304,064 / 10.5 s | **4,751 / 2.3 s** |
| adder 4, 32 | 84,385 | 203,424 / 7.7 s | **6,357 / 0.9 s** |
| adder 4, 64 | 340,417 | 820,544 / **31.2 s** | **12,821 / 3.4 s** |

`run.json` has all 29 instances.

* **29 / 29 verified under both v1 and v4.**
  * v4's proof is exactly one hole's proof, so it is n times shorter than v1's.
  * Verify CPU falls by **2.5–9×** (median 3.8×).
  * What remains is checking the source and one hole's RUP proof, plus a linear-time canonical comparison per referencing hole.
* **Every case now fits within 10 s.** That includes X46's slowest instance, adder 4_64 (31.2 s → 3.4 s).

**Tamper controls** (order k = 3, n = 16), each rejected:

| edit | result |
|---|---|
| a signed ref whose hole literals are listed in a different order | rejected: bad reference |
| the `signed` flag removed (v1's sign-keeping canon applies) | rejected: bad reference |
| a ref with a different capacity c | rejected: bad reference |
| one local clause of a referencing hole negated | rejected: bad reference |

* In the last case, the negated clause happened to be in the source (hole 2's encoding contains it), so the canonical comparison rejected it rather than the membership check.

## Consequence

* **Signed renamings no longer cost a factor of n in certificate size or verify time.** X36 / X46's transports can emit oracle-cert-4 directly.
* The remaining verify cost is that of the original family's certificate on one hole, plus reading the source.

## Files

* Verifier: `verifier/verify_certificate_v4.py`
* Code: `experiments/claude_x43_signed_sharing.py`
* Result: `experiments/results/x43-signed-sharing/run.json`
