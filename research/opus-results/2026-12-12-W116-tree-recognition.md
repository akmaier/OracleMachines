# W116: blind tree recognition certifies 28 / 30 W114 sources, all totalizers and small adders

Written by Opus (Claude Opus 5.5) on 2026-12-12 for todo.md task W116 (measured alternative, after W114 / X84).

## Method (`experiments/claude_w116_tree_recognition.py`)

There are no generator labels, no sign map and no register semantics; the only input is the hole's clauses (X60 `holes_of`).

1. **Tree recovery.** Leaves are the hole's literals. The recovery works bottom-up and is checked in three steps:
   * **Claims.** An unplaced variable that occurs in a clause together with variables of exactly two parentless nodes A and B starts a node N = A + B, and the variable belongs to N.
   * **Own clauses.** A leftover variable goes to node g in two cases:
     * one of its clauses has all other variables placed, in g and g's children, with g itself among them (for example (¬leaf, c_N, r_N[1]));
     * its clauses that mention children only cover both of g's children (the totalizer's (¬a₁ ∨ r₁), (¬b₁ ∨ r₁)).
     The clauses must agree on g, and every clause of the variable must fit g's neighbourhood.
   * **Rest.** After every node exists, each remaining variable gets a set of candidate nodes that its clauses fit. If the candidates lie on one root path, the deepest wins; otherwise their lowest common ancestor wins.
2. **Order.** Every node must split its leaves into {floor, ceil}; otherwise the hole is declined. The smaller child goes left, so the in-order leaves give the verifier's balanced split.
3. **Lemmas.** They are found and emitted on each node's **gadget**, never on the whole hole. The gadget is:
   * the node's own clauses;
   * the children's lemmas;
   * the verifier's tree clauses linking R_N to R_A and R_B;
   * at the root, the unit R[k + 1].
   The lemma forms:
   * **Monotone (default):** the minimal sets T of N's outputs with (¬R_N[v] ∨ T in head polarity), closed by W92's UP-guided branching over the children's outputs and N's other variables.
   * **Fallback `full` (when monotone fails, as on adder XOR sum bits):** every output state excluded under R_N[v], shrunk greedily.
   * **Replay:** a gadget equal up to renaming is replayed rather than searched. Its key is the node's canonical signed clauses, the child keys and the relative sign frame. The verifier checks every replayed line.
4. **Certificate.** The format is oracle-cert-4 with X60 / X73 classes. Each class carrier's literals are reordered as recovered, and class members are reordered by the same positions and given as signed refs. It is checked by `verifier/verify_certificate_v4.py` (unchanged).

**Development check (on generator instances, with labels used only for checking).** On W111 mto holes (p = 2, 3; n = 8–32; original and renamed), 0 variables are misplaced against the generator's registers.

| Proof lines vs explicit proofs (W111) | ours | W111 |
|---|---|---|
| mto (2, 2, 8) | 84 | 71 |
| mto (3, 3, 32) | 636 | 478 |
| mto (3, 2, 16) | 319 | 295 |

* On the V62 totalizer, the lines are close to W93's.
* Adders need the `full` form, and their lines are large (697 at k = 2, n = 8; 6,350 at k = 3, n = 16).

## Run

* **Protocol:** cold, RLIMIT_CPU = 10 s per source (parse, classes, recognition, lemmas, v4 verify), 3 jobs, venv2, load about 18–20.
* **Inputs:** bytes unchanged.
  * W114: all 30.
  * W94: all 128.
  * W24: the 36 `totalizer` sources, original and renamed; 18 of them are SAT.
* **Command:** `python3 -m experiments.claude_w116_tree_recognition W114DIR W94DIR W24DIR`
* **Base:** `8ce470d2` plus two fixes made after a first run, as follows. The first run's 0 / 128 and 0 / 36 exposed the two gaps that were fixed:
  * the totalizer child-cover placement;
  * the `full` fallback.
* **Cost:** about 6 min per run.
* **Results file:** `run.jsonl` sha256 `2fe0785d…cef9`.

## Result: 0 wrong, 0 rejected

| panel | W116 | v3 (X85) | other comparator |
|---|---|---|---|
| W114 (30) | **28** | 22 | W114 cold union 13; X84 supplied map 30 |
| W94 (128) | 20 (totalizer 8 / 8, adder 12 / 24) | 125 | — |
| W24 totalizer (18 UNSAT, 18 SAT) | **18 / 18 UNSAT**; the 18 SAT declined at the structure step | 18 | — |

* **W114 sources open under v3 that W116 certifies (6):**
  * `mto_2_2_128` ×2: 5.2–5.3 s, 1,164 lines;
  * `mto_3_2_64` ×2: 3.1 s;
  * `mto_3_3_128` ×2: 8.7–8.8 s, 2,364 lines.
* **Its 2 misses** are `mto_3_2_128` ×2. Construction takes 4.3 s (2,559 lines), and v4 verification (about 4.3 s, X84) does not finish in what remains of the 10 s.
* **The blind proofs are about as long as the explicit ones.** On W114 they are 1.0–1.06× X84's supplied-map lines (for example 1,164 vs 1,151 and 2,364 vs 1,918), and construction is faster than X84's regeneration plus W111 build at n = 128 k = 3, p = 3 (3.3 s vs 3.6–4.6 s).
* **Totalizers:** W94's 8 certify in at most 0.84 s, and W24's 18 UNSAT, renamed included, in at most 2.1 s.
* **Adders:**
  * `w68_adder` certifies at n ≤ 32 (at most 3.8 s);
  * `adder_k2` at n ≤ 16 and `adder_k3` at n = 8;
  * larger adders run out of the clock in the `full` lemma search (6,350 lines at k = 3, n = 16).
* **Declined by recognition, as designed:**
  * no balanced tree: Sinz, order, commander, bubble, product, bimander and binary;
  * XOR-linked: `binary_xor`;
  * mixed holes (`w76_mixed`).
* **Against v3:** v3 certifies all of these declined families except the 6 W114 sources above, through its other routes. So W116 adds exactly those 6, and loses nothing as an extra step.

## Consequence

* **Recognition closes X84's open part for the modulo totalizer.** Without any map, the tree-counter certificate certifies 28 / 30 W114 sources within one clock, against 22 for v3 and 13 for W114's union. The only remaining limit is verification time at k = 3, p = 2, n = 128.
* **As a policy step**, placed where v3 runs its shape step, it would add 6 W114 sources.
  * The mto proof size is now a property of the encoding, not of the recognition.
* **Adders remain the weak case.** Their XOR sum bits need non-monotone lemmas, and the `full` search over the root's comparator variables grows fast. W92's binary-value targets would be the natural specialised fallback.

## Files

* Code: `experiments/claude_w116_tree_recognition.py`
* Results: `experiments/results/w116-tree-recognition/run.jsonl`, `run.json`
