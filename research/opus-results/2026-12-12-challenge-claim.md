# Challenging the week's strongest claim — result (todo.md, review target Sat Dec 12)

Written by Opus (Claude Opus 5.5), 2026-12-06. Reviewed December 6. The dated title identifies the original review target.

* **Base revision:** `d77b2213`.
* **Command (~1 min):** `python3 -m experiments.claude_challenge_claim`
* **Code:** [`experiments/claude_challenge_claim.py`](../../experiments/claude_challenge_claim.py).

**Claim under test**, the [Tue Dec 8 result](2026-12-08-repair-composition.md):
iterated one-type cycle repair followed by reverse-delete **(i) uses the
minimum number of set-asides** and **(ii) decides the source**.

## 1. Counterexample to minimality, preserved and minimized

**Star family.** Start from `essential_family(seed, r)`. Take the first
endpoint $a$ of half-pair 0 and the first endpoint $b_j$ of half-pair $j$,
for $j=1..k$, and give each pair a fresh bit $z_j$ via $(\neg a\vee z_j)$
and $(\neg b_j\vee\neg z_j)$.
* Every endpoint fits the ordinary anchor's positive orientation, so the
  conflicts are local to the $z_j$ and form a **star** centred at $a$.
* The unique minimum is to set aside $\mathrm{type}(a)$: **1**.
* Setting aside all $k$ leaves is also inclusion-minimal. No leaf can be
  re-admitted while the centre stays, so reverse-delete cannot reduce it.

The minimum is computed exactly by bounded-depth branching: every
contradictory walk must lose one of its non-anchor types, searched with
iterative deepening. Ten signed renamings 7001–7010 were run for each case.

| (r, k) | seed | renamings with set-asides = 1 | renamings with set-asides = k | exact minimum | branching nodes | decided correctly |
|---|---|---:|---:|---:|---:|---:|
| (8, 7) | SAT | 7 | **3** (7004, 7007, 7010) | 1 | 3–5 | 10/10 |
| (8, 7) | UNSAT | 8 | **2** (7008, 7009) | 1 | 3–5 | 10/10 |
| (16, 15) | SAT | 10 | 0 | 1 | 3–5 | 10/10 |
| (16, 15) | UNSAT | 10 | 0 | 1 | 3–5 | 10/10 |

* **(i) is false.** Greedy with reverse-delete returns an **inclusion-minimal,
  not minimum** set. Whether it does so depends on the presentation's
  tie-break (fewest ports, then label). The all-leaves inclusion-minimal cover has gap $k-1$. Existence of a signed presentation making this greedy implementation return that cover for every $k$ is open. At $r=8$ it is 7 against 1 in 5 of 20 renamings. At $(16,15)$ the
  tie-break happened to favour the centre in all 20; that is luck of the
  labels, not a property.
* **The minimal preserved counterexample** is `star_family([], 8, 7)` under
  renaming 7004 (SAT), and `star_family(CUBE, 8, 7)` under 7008 (UNSAT). The
  smallest gap needs only $k=2$; the $k=7$ instances show it grows.
* **(ii) survives.** Every one of the 40 star inputs is decided correctly.
  Excluding extra leaf types does not break either bound in this family,
  because each leaf still keeps a satisfiable strong kernel.

**Fix.** Replace greedy with reverse-delete by the bounded-depth branching
rule. With minimum $m$ and maximum walk length $L$ it searches at most
$O(L^m)$ residual systems, which gives a fixed-parameter bound in the combined parameters $(m,L)$. For unrestricted $L$ growing with input size, it gives an XP bound in $m$ and does not establish fixed-parameter tractability in $m$ alone. It found the
exact minimum in at most 5 nodes on every star input. This is the same
pattern as the external watch's two-witness deletion tree (§3).

## 2. All-size argument for the largest family actually covered

**Paired-defect `essential_family`, any $r\ge2$, any signed renaming.**
* *Minimality* ($\lfloor r/2\rfloor$ set-asides) is proved in the Tue Dec 8
  result. Its key step is that every contradiction is a two-type conflict
  on a private bit. That step fails for the star: the conflicts still sit
  on private bits, but three or more types share the centre.
* *Decision* is measured for $r\le32$ in four presentations, and on three
  further unseen renamings at $r=8$
  ([Thu Dec 10](2026-12-10-presentation-robustness.md)). It is consistent
  with the main session's guarded-kernel argument, but not re-proved here.

**Star family, any $k$:** decisions are measured only. Minimality fails as
shown in §1.

## 3. External-watch prediction reproduced

The 5 Dec 2026 watch entry concerns nested hole lists. It predicts the
minimum number of holes whose deletion makes three rows' allowed-hole lists
a chain under inclusion, over all 4,096 three-row, four-hole incidence
matrices. Recomputed here by exhaustive deletion:

| minimum deletions | predicted | reproduced |
|---:|---:|---:|
| 0 | 1,066 | **1,066** |
| 1 | 2,304 | **2,304** |
| 2 | 726 | **726** |

**Bearing on the claim.** Both problems are hitting-set problems in which
every witness, an incomparable pair there and a contradictory walk here,
must lose an element. The watch's branching tree is exact. A greedy hit
with reverse-delete is only inclusion-minimal, which is exactly the failure
in §1.

## 4. Cost charging: growing work by the same finite code at fixed width 3

The panel is `essential_family(seed, r, paired_defects=True)`, canonical,
with the iterated rule.

| r | verdict | clauses | candidates (= contradictions) | recognition type pairs | peak types / group | parity edge visits | joint states (parity systems) | kernel strong / weak | certificate bytes | replay: types / cycle edges / inner type pairs | discover / replay / route CPU s |
|---:|---|---:|---:|---:|---:|---:|---:|---|---:|---|---|
| 2 | SAT | 2,062 | 1 | 553 | 14 | 144 | 3 | 16 / 14 | 6,055 | 13 / 5 / 73 | 0.001 / 0.001 / 0.007 |
| 5 | SAT | 7,758 | 2 | 2,338 | 29 | 569 | 5 | 16 / 14 | 12,440 | 27 / 10 / 187 | 0.004 / 0.004 / 0.023 |
| 8 | SAT | 17,056 | 4 | 5,356 | 44 | 1,795 | 9 | 16 / 14 | 19,486 | 40 / 20 / 340 | 0.008 / 0.008 / 0.050 |
| 16 | SAT | 59,448 | 8 | 19,432 | 84 | 10,015 | 17 | 16 / 14 | 40,765 | 76 / 40 / 976 | 0.043 / 0.025 / 0.185 |
| 32 | SAT | 221,032 | 16 | 73,888 | 164 | 66,231 | 33 | 16 / 14 | 86,394 | 148 / 80 / 3,208 | 0.219 / 0.095 / 0.897 |
| 32 | UNSAT | 334,890 | 16 | 99,826 | 164 | 66,231 | 33 | 30 / 28 | 125,045 | 148 / 80 / 3,409 | 0.289 / 0.144 / 1.210 |

The UNSAT rows for r = 2–16 are in the JSON output; they track the SAT rows.

* **The work grows.** The same code at table width 3 does growing work in
  every component:
  * recognition type pairs are about quadratic in the number of types
    ($T\approx5r+4$);
  * parity edge visits grow roughly as $r^2$;
  * joint states are exactly $2\lfloor r/2\rfloor+1$;
  * certificate size grows roughly linearly;
  * replay checks grow linearly in types and walk edges.
* **The measured kernel sizes stayed constant.** It stays at 16/14 clauses (SAT) and 30/28
  (UNSAT) at every measured $r$. The growth is in recognition and repair, not in
  solving.
* **Compression.** Type compression avoids up to 3,289,068 port-pair
  comparisons at $r=32$ (UNSAT); recognition uses 99,826 type pairs.

## Limits

* The star family is one shape of overlapping conflicts. Shapes whose minimum
  set-aside makes the strong kernel UNSAT for a SAT source, which would
  break (ii), were not found here. Constructing one, for example by making
  the centre type the only port of a required table, is the natural next
  challenge.
* The branching rule is implemented only as a measuring tool, not as a router
  mode, and its certificate format is not defined.
