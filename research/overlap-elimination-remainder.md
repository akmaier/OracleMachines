# The remainder of fixed overlap and clause-growth rules contains all of 3-SAT

For every fixed overlap cap $k\ge 0$ and additive clause-growth allowance
$B\ge 0$, a polynomial-time transformation sends any nonempty exact-3-CNF
$F$ to an equisatisfiable exact-3-CNF. Some assignment falsifies more than
$k$ clauses in the output, and **every possible first Davis–Putnam variable
elimination adds more than $B$ clauses**, even after complete duplicate,
tautology and subsumption removal. The output also misses all seven original
root recognizers. Its explicit parity subsystem is consistent and leaves
coupling clauses. This gives a polynomial many-one reduction of 3-SAT into
the part of the input space missed by these particular rules. The starting
NP-completeness result is the usual exact-three-literal formulation.
[Trevisan's reduction from SAT to 3-SAT](https://theory.stanford.edu/~trevisan/notes/complexitynotes01.pdf#page=14)

There is also a way *into* this remainder. A uniform procedure recovers the
original formula up to variable names from the raw clauses, with no supplied
gadget boundaries. For example, an unbounded family of connected parity
systems, both satisfiable and unsatisfiable, is again decidable in polynomial
time after this transformation. For general seeds, recovery returns a 3-SAT
instance as hard as the seed. [Construction and recovery](../experiments/cnf_overlap_elimination_remainder.py)

## What happens on the saved frontier

We combined two existing procedures on the Horn-renaming planner's 87 open
original sources. Both comparison arms normalize the same raw source and test
the same overlap terminal. Either constant assignment can cheaply exhibit
three false clauses. Otherwise the terminal runs the full graph test. The
second arm also tries the existing greedy clause-count-nonincreasing
elimination, with the same 64-candidate and 64-opposing-pair limits at each
step. It repeats the terminal test on every projected formula. SAT decisions
transfer through these existential projections. Raw model counts generally
do not.

| Measured work | Direct overlap | Elimination and overlap |
|---|---:|---:|
| Sources decided | 1 | 1 |
| Constant-assignment rejection of an overlap test | 86 | 229 |
| Pair tests in the full overlap graph | 8,256 | 8,256 |
| Accepted elimination steps | 0 | 143 |
| Opposing clause pairs visited in pivot discovery | 0 | 104,544 |

Case 742 closes at the root in both arms. Of the 86 remaining inputs, 62
admit at least one checked elimination. Even the longest selected chain
(11 steps) gives no additional source decision. The baseline uses the same
cheap rejection check, and both arms can exhaust their stated per-step
budgets. The comparison measures work rather than a runtime speedup. It
leaves alternative pivot choices on these 86 inputs open. The construction
below addresses *every* first choice on a different family.
[Saved comparison and counters](../experiments/results/cnf-overlap-elimination-remainder/summary.json) · [Elimination policy](clause-bound-elimination.md)

We also applied the recovery procedure described below before any pivot.
It changed 28 of the 87 normalized sources. Two sources, 742 and 1086,
retain a nonempty affine boundary and the procedure declines. Pairwise
overlap decides none of the other 85 recovered cores. The synthetic
coverage theorem therefore gives zero incremental source decisions on
this archive. Trying direct overlap first preserves case 742.

## A conservative encoding with bounded occurrence

Start with distinct clauses of three distinct variables. Give every literal
occurrence its own copy of the variable, preserving its sign. For the copies
of each variable, add a directed cycle of implications to make their values
equal. A singleton needs no links. Encode each implication $a\to b$
using two ternary clauses $(\neg a\vee b\vee z)$ and
$(\neg a\vee b\vee\neg z)$ with a fresh $z$. Their conjunction is exactly
the implication for both values of $z$.

Call the resulting variables *anchors*, including the fresh $z$'s. Every
anchor occurs in at most five core clauses. Each occurrence copy is in one
original clause and at most two incoming and two outgoing clauses. Every
core scope occurs at most twice, too few clauses to encode a ternary parity
equation. The number of anchors and clauses is linear in the original number
of literal occurrences.

Choose $d\ge3$ with $4d(d-2)>B+55$, and an odd $t\ge d$ with
$d\lfloor t/2\rfloor>k$. Attach a separate block to every anchor.
One block has three disjoint sets of variables $A_i,B_i,C_i$, indexed
modulo $t$. Identify only $A_0$ with its anchor. On the following scopes
encode each XOR equation by its four forbidden assignments.

$$
 A_i\oplus B_{i+s}\oplus C_{i+2s} = i\bmod 2,
 \qquad 0\le i<t,\quad 0\le s<d .
$$

Here the right-hand side uses the representative $i\in\{0,\ldots,t-1\}$.
Every variable belongs to $d$ scopes. A pair of variables belongs to at
most one scope. The differences of the indices determine $s$ for the
$A,B$ and $B,C$ pairs, and $2s$ determines $s$ for an $A,C$ pair
because $t$ is odd. Each block has $3t-1$ private variables and $4dt$
clauses. The final formula has a linear number of literal occurrences for fixed
$k,B$, or $O(L\log L)$ bits with dense binary labels for $L$ source
occurrences. Every output variable has at most $4d+5$ occurrences,
independently of the source size.

Every anchor value extends to a block solution. Set $A_i=i\bmod 2$,
$B_i=C_i=0$, and, if necessary, flip every $A_i$ and every $B_i$.
This leaves all equations true. Eliminating the blocks existentially
therefore imposes no restriction on the anchors. Conversely, any output
model satisfies the implication cycles and projects to a source model.

The number of extensions is independent of the source model. If the
block coefficient matrix has rank $r$, its affine solution space has
$2^{3t-r}$ points. Flipping the two shores pairs the two anchor fibers, so
each fixed anchor has $2^{3t-r-1}$ extensions. For $a$ anchors and $f$
fresh implication fillers, every model on the seed's occurring variables
therefore has exactly $2^{f+a(3t-r-1)}$ output models above it. This
factor concerns the displayed construction.

## Why the first step fails for every pivot

The all-zero assignment falsifies one distinct clause in each of
$d\lfloor t/2\rfloor$ scopes per block. The all-one assignment fails in the
other parity class. These assignments each fail one of the constant-witness
tests and exhibit both all-positive and all-negative ternary clauses. Width
and sign therefore exclude Horn, dual Horn, 2-CNF and the matching syntax.
Multiple scopes exclude the full single-parity syntax. An arbitrary signed
renaming transports the overlap witness and preserves elimination growth.
On a satisfiable input a deliberate polarity choice can expose a constant
satisfying assignment, so the seven-recognizer exclusion is stated for the
constructed polarities and ordinary variable permutations.

Consider a pivot in a block. It occurs in four clauses of each of $d$
scopes. Two opposing clauses within one scope resolve to a tautology. Two
different incident scopes have disjoint two-variable tails. Across a pair of
scopes there are eight different four-literal resolvents, four for each
orientation of the pivot signs. Their signs differ within a given support.
Different pairs of scopes have different supports. Thus $4d$ removed block
clauses give $8\binom d2$ distinct new clauses, a net increase of
$4d(d-2)$ inside the block.

All these internal resolvents survive subsumption. A retained triple inside
one of their four-variable supports would have to contain two variables of
the same tail. In the block the unique triple containing those two already
contains the pivot and was removed. Outside the block every retained triple
shares at most its one anchor. For a private pivot all non-tautological
resolvents have width four, so none strictly subsumes another.

For an anchor pivot the internal resolvents use only private variables. A
mixed core/block resolvent has two anchor variables and two private
variables. Only a core/core resolvent could have width below four, and
its at least two variables are anchors. Such a resolvent can never remove
an internal resolvent or a retained block clause. At most five core clauses
were removed at the pivot. Any additional retained core clause removed by
subsumption contains a variable from one of their tails. There are at most
ten such variables and at most five core clauses per variable. Even charging
all 55 potential losses and crediting no new mixed or core clauses leaves
growth strictly greater than $B$. The normalized input itself has no units,
pure variables, tautologies, duplicate clauses or strict subsumptions.

Checking whether a given first pivot fits the budget takes polynomial time
by forming its opposing pairs and comparing the resulting clauses. For
fixed $k$, compatibility of any $k+1$ distinct clauses can be checked
by inspecting their literals. Thus the syntactically specified remainder
is polynomially recognizable and SAT restricted to it is NP-complete. A
finite list of these fixed-cap rules still has maximum caps and the same
construction applies. The argument gives no lower bound for arbitrary
preprocessors, recursively chosen decompositions or all SAT algorithms.

## Recovering the core without generator labels

1. Group normalized clauses by support and forbidden parity, using the
   repository's checked affine extractor. Each attached scope yields its
   complete row. Each core clause remains in the residual. Project the
   equations onto the variables occurring in the residual, and replay the
   row operations. The construction has an empty list of boundary
   constraints. On arbitrary input, the recovery procedure declines if
   projection leaves any constraint.
2. Within each surviving scope containing exactly two clauses that differ
   on one sign, replace their conjunction by their common clause. This
   removes the filler from each implication. The copied source clauses
   have individual scopes and are preserved.
3. Compute strongly connected components of the binary implication graph.
   Use the existing forward/backward path certificates to substitute each
   equivalence class and delete tautologies. The cycles recover exactly
   the source variables. Three-literal source clauses remain three-literal
   throughout because they refer to distinct classes.

The decoder consumes raw CNF alone. The fixture map is used only after
decoding to verify exact equality of clause sets and bijectivity of the
surviving labels. The saved substitutions lift a positive core model in
reverse order. Folded fillers can be free, and checked affine back-substitution
extends the boundary assignment. The implementation then evaluates every
original clause.

All stages are polynomial in the raw input size. For example, with $M$
clauses and $N$ variables, either Gaussian pass uses at most $O(M^2)$
row XORs of $O(N)$ bits. Its dependency lists can retain $O(M^2)$
indices. Each accepted equivalence step removes at least one variable.
At most $N$ passes rescan the remaining clauses, run the binary graph
search, verify the paths and compact the names. Model lifting also rechecks
the projection and visits the original literals. The number of rules stays
fixed while work and stored certificates grow.

On a parity prism with one edge variable per edge and one equation per
vertex, every edge occurs twice. An odd total right-hand side gives a
contradiction by summing the rows, and all-zero right-hand sides admit the
zero model. The same recovered-core Gaussian solver decides both cases for
every prism size, including after signed variable renaming. More generally
the recovery composes with any uniform decision scheme on its returned
core. Its coverage includes the corresponding encoded inputs whenever the
recovered labeling belongs to that scheme's domain.

## What repeating the same rule changes

Write $G$ for the encoding with fixed caps. Its output is again a
nonempty exact-3-CNF, so it can be fed back into the same construction.
For any **fixed** number $h$ of decoding passes, map a seed $F$ to
$G^{h+1}(F)$. This is a polynomial-size reduction for each fixed $h$.
After zero through $h$ passes there is still at least one full encoded
layer. On these unsigned encodings the equality cycles preserve polarity,
so all seven root tests still miss, and every first pivot still exceeds
the budget at each such stage. Thus the remainder stays NP-complete even
after adding any fixed number of these decoding passes to the stated
rules.

One loop can instead try its terminal solver at every stage and decode
again whenever clause count strictly decreases. This is a uniform
polynomial procedure with any fixed polynomial partial terminal. On
arbitrary input it makes at most one more terminal call than the initial
number of clauses. Variable support and maximum clause width never
increase during recovery, so repeated verification and storing the model
lifts also have polynomial cost. On genuine nested encodings each layer
expands an $m$-clause seed to at least $(1+12dt)m$ clauses. Only
logarithmically many passes in the listed input size are therefore needed
to reach the seed. Writing the *forward* encoding costs exponentially many
clauses in nesting depth, and the final seed may itself require a general
SAT solver.

The blind loop reduced a physical two-layer input from **182,707 clauses to
301 to one**, applied a terminal on at most three variables, then lifted
and verified its assignment on the entire input. No depth, layer boundary,
variable binding or source formula was passed to the loop.

## Independent checks

The replay tests 60 small random ternary formulas at **every pivot** against a
separate all-pairs subsumption implementation. It also checks the recovery
on all 512 subsets of the two-variable clause universe, with an added
tautology-only variable, and checks lifting of every accepted core model.
On 256 additional four-variable inputs with sparse names it compares the
recovered relation pointwise to the existential projection of the raw
truth table on the surviving labels whenever recovery succeeds.
Twelve shuffled protected formulas include SAT and UNSAT, both ordinary
and signed permutations, and caps $(k,B)=(5,0),(19,32)$.
An independent Z3 run checked the raw verdicts. The linked report includes
the results for both permutations of each seed. On the one-clause and
mixed seeds, Z3 also checked every assignment to the original variables
against extension to the raw formula (80 pinned checks across the four
inputs). For each 45-variable encoding of the single clause, model blocking
enumerated exactly 56 raw models, eight per satisfying seed assignment
by the fiber calculation. The report records
every pivot minimum and maximum, the exact recovered size and verification
counters. [Replay script](../experiments/measure_cnf_overlap_elimination_remainder.py) · [Deterministic results](../experiments/results/cnf-overlap-elimination-remainder/summary.json)

| Shuffled seed | Raw variables | Raw clauses | Minimum first-pivot growth after subsumption | Recovered clauses |
|---|---:|---:|---:|---:|
| All but one clause of a three-variable full cube (SAT) | 630 | 4,249 | 59 | 7 |
| Full cube (UNSAT) | 720 | 4,856 | 59 | 8 |
| Three-clause mixed seed, growth allowance 32 | 432 | 3,473 | 95 | 3 |
| Even / odd triangular prism | 2,160 | 14,568 | 59 | 24 |

For each prism the raw graph permits over 1,400 clauses to be false
simultaneously. The decoder recovers the 24 source clauses, recognizes the
six parity rows and checks the verdict. The satisfiable witness was lifted
and checked against all 43,704 raw literal occurrences. These comparisons
measure the size barrier and recovered structure. They do not establish a
wall-clock advantage over a general SAT solver.

Reproduce with `python3 -m experiments.measure_cnf_overlap_elimination_remainder`.
Add `--check-z3` for the additional independent solves.
