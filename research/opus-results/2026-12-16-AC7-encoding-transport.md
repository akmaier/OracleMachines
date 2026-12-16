# AC7: One hole proof serves two different encodings. A sinz hole proof, transported through the shared prefix-counter interface, verifies on order holes of the same capacity at every size tried, including X253's k = 3, n = 116 (3,827 lifted lines, 0.15 s to check). Mixed sinz / order wphp certificates verify in verifier v4 up to 8.9 MB (4.2 s). The same transport is rejected at capacity k ± 1, and the SAT siblings are rejected by the global count

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AC7.

## The skeleton and the interface

**Skeleton:** verifier v4's capacity_hall certificate is the shared skeleton.
* **Global part:** pigeons, the holes covering every pigeon literal, and Σ c < #pigeons. It is independent of the hole encoding.
* **Per-hole part:** the claim "at most c of the hole's literals". It is checked by RUP against the hole's local clauses plus a counter built by the verifier above the hole's top variable.
* Holes of the same class (same encoding up to signed renaming) carry a signed **reference** to one proof-carrying hole.

So the only encoding-dependent object is the per-hole proof.

**Interface relation.** Both sinz (V62) and order (V72) are prefix counters over the hole's literals v_0 … v_{m−1}, in pigeon order:

| encoding | auxiliary a(i, j) means | direction | levels / range |
|---|---|---|---|
| sinz | "≥ j + 1 of v_0 … v_i" | one direction | j < k, i < m − 1 |
| order | "≥ j + 1 of v_0 … v_i" | both directions | j ≤ k |

**Recovering the layout.** One rule for both encodings, read off the local clauses (`layout`):
* a(i, 0) is the positive auxiliary of the binary clause (¬v_i, a);
* a(i, j ≥ 1) is the positive auxiliary of the ternary (¬v_i, ¬a(i−1, j−1), a);
* a(i−1, j) is the other variable of the binary (¬y, a(i, j)).

It recovers all (m − 1)·k sinz auxiliaries and m·(k + 1) − 1 order auxiliaries at every size.

**Transport φ:** sinz a(i, j) ↦ order a(i, j) for j < k, and v_i ↦ v_i. The lifted proof has two parts:
1. φ(every sinz local clause), each a RUP line over the order hole's clauses. For example, sinz's (¬v_i ∨ ¬a(i−1, k−1)) follows by propagation along order's level-k chain to its final unit ¬a(m−1, k).
2. φ(the sinz proof), with the counter variables shifted from the sinz hole's top to the order hole's top.

## Method (`experiments/claude_ac7_encoding_transport.py`)

**Grid:** k = 2, 3 and n = 20, 48, 116 (m = kn + 1 pigeons; X253's misses include order_3_116 and sinz_3_116).

**Measured:**

| item | what is done |
|---|---|
| class compilation | the sinz proof (W42 via X46.certificate) and the order proof compiled directly (X31), for comparison |
| transport | layout + φ + lines; the lifted proof's RUP check on the order hole (counter at c + 1 built as v4 does) |
| formula | mixed wphp: even holes sinz, odd holes order. Hole 0 carries the sinz proof, hole 1 the transported proof, the other 114 holes are signed references to their class (same-encoding renamings, the controls). Written as oracle-cert-4 and checked by verifier v4 on the bytes |
| changed capacity | an order hole over the same m literals with capacity k − 1 or k + 1, given the transported sinz-k proof at its own capacity |
| SAT sibling | m = kn pigeons (SAT by CDCL), n = 20. The two carriers' hole proofs are compiled directly by CDCL + trim (the per-hole claims are true), with the same certificate shape |

**Results file:** `run.jsonl` `ef0a6337…`.

## Result

| k | n | m | sinz compile | order compile (direct) | transport | lifted lines (check) | direct order lines (check) | mixed wphp: v4 | bytes / verify CPU |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 20 | 41 | 0.010 s | 0.019 s | 1.5 ms | 320 (9 ms) ✓ | 124 (8 ms) | ✓ | 99 KB / 0.07 s |
| 2 | 48 | 97 | 0.029 s | 0.103 s | 3.7 ms | 768 (16 ms) ✓ | 292 (15 ms) | ✓ | 0.64 MB / 0.32 s |
| 2 | 116 | 233 | 0.245 s | 0.521 s | 17 ms | 1,856 (46 ms) ✓ | 700 (33 ms) | ✓ | 4.0 MB / 1.80 s |
| 3 | 20 | 61 | 0.011 s | 0.037 s | 7 ms | 659 (16 ms) ✓ | 245 (11 ms) | ✓ | 0.21 MB / 0.10 s |
| 3 | 48 | 145 | 0.098 s | 0.198 s | 10 ms | 1,583 (42 ms) ✓ | 581 (44 ms) | ✓ | 1.4 MB / 0.59 s |
| **3** | **116** | **349** | 0.445 s | 1.074 s | 26 ms | **3,827 (154 ms) ✓** | 1,397 (74 ms) | **✓** | 8.9 MB / 4.20 s |

**Changed capacity** (same m literals, transported sinz-k proof claimed at the order hole's own capacity): **rejected in all 12 cases**.

| capacity | rejected at | why |
|---|---|---|
| k − 1 | a counter unit, e.g. [−1400] at k = 3, n = 116 | the sinz proof refutes "≥ k + 1", not "≥ k" |
| k + 1 | a mapped sinz local clause, e.g. [−6, −372] | sinz's "at most k" clause (¬v_i ∨ ¬a(i−1, k−1)) is not RUP in an order hole allowing k + 1 |

Each rejection takes ≤ 0.09 s.

**SAT siblings (n = 20, m = kn, SAT by CDCL):** v4 rejects both with "capacities not below #pigeons". The per-hole proofs are valid, and only the skeleton's global count fails (k = 2: 0.11 s; k = 3: 0.49 s).

**Controls:** the 114 same-encoding holes per formula are accepted only through v4's signed references (canon_signed equality to their class carrier). The two classes, sinz and order, each have one carrier.

## Reading

* **Yes: one proof skeleton serves different hole encodings at the same capacity.** This requires an interface relation that maps one encoding's auxiliaries onto the other's with the same meaning. Here that is the prefix count "≥ j + 1 among the first i + 1".
* **The transport is cheap but not free.** The transported proof carries the source encoding's local clauses as extra lines (≈ 2.7× the direct order proof's lines), and its check costs about 2× the direct proof's. It replaces compiling the order class; compiling directly is itself cheap here (1.07 s at k = 3, n = 116), because X31's explicit order proof exists.
* **Where transport would matter** is an encoding with no explicit family proof (totalizer, commander, bubble): X216's tables stop at n = 96, and CDCL compilation is the bottleneck. Those are not prefix counters: totalizer auxiliaries count subtrees. A φ onto sinz would need extension variables (sinz's a(i, j) defined from totalizer nodes), which v4's RUP-only hole proofs cannot introduce. So this transport does not extend to them, and a different interface (or an extension-capable hole format) is required.
* **On X253's actual n = 116 bytes,** the obstacle is upstream of the proof. X256 measured 10–13 s for the family pre-route's hole recovery and ordering on the transformed sources. This transport assumes the holes and pigeon order are known, as v4's skeleton does.

## Files

* Code: `experiments/claude_ac7_encoding_transport.py` (`… WORK` for the grid; `… WORK sat` for the SAT siblings)
* Results: `experiments/results/ac7-encoding-transport/run.jsonl`
