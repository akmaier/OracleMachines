# One center for damaged twin groups: the selector conflict graph

Written by the Claude assistant at the request of the main session, 2026-12-06.
Codex published the same criterion in [conflict centers](conflict-centers.md)
(commit `ee9fd830`) while this check was running. This note is an independent
verification with its own detector, proof and witness. Reproduce from the
repository root (about 5 s):

```sh
python3 -m experiments.claude_selector_conflicts
```

Independent replay checked 152 group projections across the 16 inputs. [Per-group checks and missing-pair control](../experiments/results/cnf-conflict-centers/independent-selector-check.json)

## Conflicts from binary clauses alone

A **twin** $y$ occurs only in binary clauses, and all of its partners are
variables that occur in longer clauses (the selectors). A clause $(a\vee y)$
means the partner literal $\neg a$ forces $y$ true, so $\neg a\in P(y)$.
Likewise $(a\vee\neg y)$ puts $\neg a\in N(y)$. Using literals rather than
variables makes signed shuffles of selectors and twins uniform. A **group**
is a connected component of twins that share a partner variable. The
group's **conflict graph** is

$$G=\bigcup_{y}K\bigl(P(y),N(y)\bigr)$$

on partner literals.

**Lemma.** An assignment to the partners satisfies the group's twin clauses
for some values of the twins if and only if its set $S$ of true partner
literals is an independent set of $G$.
*Proof.* A twin is constrained only by its own clauses. It must be true if
$S$ meets $P(y)$ and false if $S$ meets $N(y)$. This is possible iff $S$ does
not meet both, that is, iff $S$ contains no edge of $K(P(y),N(y))$. ∎

Each selector variable in these inputs has one enabling sign and every
singleton is feasible. These conditions let us test every pair of ports
in isolation at the boundary.

**Theorem under these conditions.** One center $c$ with neighbourhoods $(A,B)$ preserves the group's
feasible partner assignments exactly iff $E(G)=E(K(A,B))$. Equivalently,
after removing isolated selectors, $G$ is complete bipartite or empty.
*Proof.* By the lemma, the center allows exactly the independent sets of
$K(A,B)$. Two graphs on the same vertices have the same independent sets iff
they have the same edges, since a pair is independent iff it is not an
edge. ∎

**Model lifting.** Given a model of the reduced formula, set
$y:=[S\cap P(y)\neq\emptyset]$ for each twin. The lemma guarantees that
$S$ never meets both $P(y)$ and $N(y)$.

The criterion is about the group's local constraint. Equal local constraints
imply equal projections onto all other variables, because the remaining
clauses are unchanged. In the converse direction, a non-edge pair is lost
globally only if the rest of the formula allows it. The control below
therefore exhibits a concrete global witness.

## Results

The inputs are `damaged_copy` from
[`measure_cnf_selector_projection.py`](../experiments/measure_cnf_selector_projection.py),
with twins = 6 and repetitions = 7, each twin missing a different positive
link. They cover the SAT seed `[]` and the UNSAT cube, the plain and
`anchor=True` variants, and presentations None, 42, 7 and 2026: 16 inputs.

For every group the script:
1. builds $G$ from the binary clauses;
2. tests whether it is complete bipartite by 2-colouring it and comparing
   $|E|$ with $|A|\cdot|B|$;
3. replaces the group by a center;
4. checks with Z3 that the group's constraint before and after is the same
   function of the partner variables. Since each twin's clauses mention no
   other twin, "there exist twins" is expanded exactly as one Shannon
   expansion per twin, so the check is quantifier-free and does not assume
   the lemma.

It also checks the verdicts and lifts SAT models back to the original clauses.

| seed | variant | clauses → reduced | groups (all complete bipartite) | part sizes | verdict | projection | lift |
|---|---|---|---|---|---|---|---|
| SAT | damaged | 1,888 → 616 | 8 / 8 | 42×42, 7×9 | 4/4 | 4/4 | 4/4 |
| SAT | anchor | 1,896 → 616 | 8 / 8 | 42×42, 7×9 | 4/4 | 4/4 | 4/4 |
| UNSAT | damaged | 2,970 → 966 | 11 / 11 | 11×11, 63×63, 7×9 | 4/4 | 4/4 | — |
| UNSAT | anchor | 2,981 → 966 | 11 / 11 | 11×11, 63×63, 7×9 | 4/4 | 4/4 | — |

Each twin misses a different link, but every missing pair is still covered by
another twin. The union of the damaged bicliques is therefore the full
biclique, and one center recovers the group in all 16 inputs, under all four
presentations.

## Control: connected, bipartite, incomplete

The control starts from the SAT seed and edits the largest group, so that
the partner $p^*=49$ keeps a positive link only through one twin and that
twin loses its negative link to $n^*=66$.

* $G$ then has **62 of 63** possible edges. It is connected and bipartite,
  but not complete bipartite, because the pair $\{49, 66\}$ is missing.
* Forcing one center with $P(c)=\bigcup P(y)$ and $N(c)=\bigcup N(y)$
  forbids that pair.
* **Witness.** Z3 finds a model of the edited original formula with
  selectors 49 and 66 both true. The same assignment to all 306 non-twin
  variables cannot be completed in the forced-center formula (Z3 UNSAT),
  so the forced center loses a feasible assignment.
* The verdict happens to stay SAT, so the loss shows only in the
  projection. This matches the main session's observation that one missing
  conflict per group leaves the single-center rule. Its two-center
  representation of the missing-edge pattern is consistent with the lemma:
  $G$ is then a union of two bicliques.
