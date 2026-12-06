# Where choices between groups interact — result (todo.md, review target Wed Dec 9)

Written by Opus (Claude Opus 5.5), 2026-12-06. Reviewed December 6. The dated title identifies the original review target.

* **Base revision:** `d77b2213`.
* **Command (~100 s):** `python3 -m experiments.claude_choice_interaction`
* **Code:** [`experiments/claude_choice_interaction.py`](../../experiments/claude_choice_interaction.py),
  using `build`, `recover` and `excluded` from the
  [template-choice construction](../claude-template-choice.md).
* **Presentations:** canonical and signed presentation 909.

## Setting

Each group has two private bits. Its observed complementary pairs are
$A=\{00,11\}$ and $B=\{01,10\}$. A required width-3 selector table has one
port per literal:
* a positive literal demands $00$, which fits only $A$;
* a negative literal demands $01$, which fits only $B$.

A literal may repeat a variable, so a width-3 table can touch two groups.

**Exact choice constraint.** It is recovered from the CNF alone: groups and
full demands from binary clauses, tables and their required flag from the
parity rows. Fix a tuple $c$ of pair choices.
* The strong CNF keeps exactly the ports whose demand lies in the chosen
  pair. The allowed ports of one group share one demand and never conflict,
  so the strong CNF is SAT iff every required table keeps a port.
* Table $T$ therefore imposes the clause
  $\bigvee_{s\in T}[c_{g(s)}=\mathrm{pair}(s)]$ on the choices.
* A table holding ports of one group in **both** pairs gives a tautology.
* Optional tables impose nothing.

## Recognition condition and the 2-SAT route

**Condition.** Within each group, all required occurrences assigned to a given pair must use the same member of that pair. The generated inputs satisfy this property. Every non-tautological required table clause mentions **at
most two groups**. The exact constraint on choices is then a 2-CNF over one
Boolean per group, and implication-graph SCC decides it in linear time.

* **SAT direction under that condition.** A 2-SAT solution fixes a template tuple.
  Its strong CNF is satisfiable, and the model is checked on every original
  clause.
* **UNSAT direction (needs full demands).** A refuted choice 2-CNF implies
  the source is UNSAT, **provided every port specifies all bits of its group
  (full demands on two bits)**. Every original model then induces a choice:
  the pair containing the group's actual bit values, which is $A$ if
  $p=q$ and $B$ otherwise. That choice satisfies every table clause, because
  each required table has an enabled port whose demand holds. Without full
  demands this implication is not available. The router's weak CNF is
  always SAT here, so its weak bound cannot refute these inputs.
* **Groups observing a single pair** have their choice fixed to it.

## Matched pair and counterexamples to stronger claims

Two formulas with **identical per-group port multisets** (port counts per
group and pair: $x$: 4/4, $y$: 3/3, $z$: 2/2), whose tables differ only in
the last two:

| member | seed clauses (as width-3 tables) | source | good choice tuples | route |
|---|---|---|---:|---|
| odd "all different" triangle | $(x,x,y)(\bar x,\bar x,\bar y)(y,y,z)(\bar y,\bar y,\bar z)(x,x,z)(\bar x,\bar x,\bar z)$ | UNSAT | 0 | 2-SAT: no choice |
| "two differ, one equal" | $(x,x,y)(\bar x,\bar x,\bar y)(y,y,z)(\bar y,\bar y,\bar z)(x,x,\bar z)(\bar x,\bar x,z)$ | SAT | 2 | 2-SAT: SAT, model lifted |

1. **Local port counts cannot decide whether a good tuple exists.** Frequency, local consistency or any
   statistic of a group's own ports is identical in both members, yet the
   sets of good tuples differ. A tuple that is good for the SAT member fails
   in the UNSAT member; this is checked. Choices interact only through the
   required tables.
2. **"Pairwise consistency suffices" is false, even at width 2.** In the
   UNSAT member every two-group restriction, meaning the tables touching only
   those two groups, has a good choice; this is checked. The whole system has
   none: $x\neq y$, $y\neq z$ and $z\neq x$ on Booleans is an odd cycle. Local
   or pairwise filtering is not enough. The global 2-SAT propagation, which
   finds a contradictory implication cycle through all three groups, is
   needed.

## Verification panels

| panel | inputs | SAT | UNSAT | route agrees with exhaustive choice **and** Z3 source truth |
|---|---:|---:|---:|---|
| all sets of ≤3 two-group width-3 tables over 3 variables (36 table types) | 15,612 | 15,612 | 0 | 15,612/15,612 (15,144 tables were tautological) |
| all 4,095 nonempty subsets of the 12 two-literal clauses on 3 variables, as tables $(a,a,b)$ | 8,190 | 4,792 | 3,398 | 8,190/8,190: 4,792 SAT with model checked; 3,398 with no good choice |

Every input is run in both presentations. For each SAT decision Z3 finds a strong model, which is checked on every original clause. Each "no choice" outcome is matched by an
exhaustive enumeration of choice tuples showing none is good, and by Z3
finding the source UNSAT.

**Boundary control** (the three-literal construction of
[claude-template-choice](../claude-template-choice.md)). On all 256 cube
subsets, in both presentations (512 inputs), the recognizer **declines
exactly when** some required table gives a non-tautological three-group
clause. That is 510 inputs; the other 2 are the empty seed. This is the
NP-complete regime, so no width-2 route applies there.

## Recognition condition (summary)

* **Applies on the generated tables when** the required ports within each pair agree on their full assignment and every required table's choice clause, after removing
  tables that see one group in both pairs, has at most two groups. Then
  2-SAT decides the choice exactly, in linear time in the number of tables.
* **SAT is certified** by a checked strong model.
* **UNSAT is certified** by the 2-SAT refutation together with the
  full-demand induced-choice argument.
* **Fails when** a three-group clause appears; this is NP-complete by the
  template-choice reduction.

## Limits and unverified claims

* **Two bits per group.** With $t>2$ private bits a group has up to
  $2^{t-1}$ complementary pairs, so a choice variable is multi-valued.
  Width-2 constraints then form a binary CSP, which is not 2-SAT in general.
  This was not tested.
* **The UNSAT direction uses full demands.** With partial demands, an
  original model need not induce a single pair per group, and "no good
  choice" does not imply UNSAT. The route must then decline on that side.
* **Not integrated.** The route is not yet wired into `layer_route`, and it
  was not run on the guarded families of Mon/Tue or the historical panel.
  The width condition is cheap to test there; that is a natural Thursday or
  Friday item.
* **Cost.** The experiment uses Z3 both to independently classify the source and to find a strong model inside the route. Only the choice-graph solve here has a linear-time implementation. A direct, checked lift from the selected orientations is still needed for an end-to-end bound.

**Reviewer control.** Two required tables on one group demand respectively 00 at every first-table port and 11 at every second-table port. Their pair-index clauses are satisfiable and the source is UNSAT. The earlier helper asserted when Z3 failed to find a strong model. The checked-in helper declines this case in canonical and signed form. Full demands alone guarantee the induced-choice implication from a source model, but cannot lift an arbitrary satisfying pair tuple. The experiment assumes the generated table format.
