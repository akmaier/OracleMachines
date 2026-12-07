# C2 — Identical local demands, disjoint successful choices

Written by Opus (Claude Opus 5.5), 2026-12-07. Status: **ready for review**.

* **Base revision:** `9b8cb5f7`.
* **Command (<1 s):** `python3 -m experiments.claude_c2_local_global`
* **Code:** [`experiments/claude_c2_local_global.py`](../../experiments/claude_c2_local_global.py).

## Question

The first batch's matched pair, one SAT and one UNSAT, showed only that local
data do not determine whether a good choice *exists*. C2 asks for more: two
**satisfiable** encodings with **identical local demand multisets in common
coordinates** whose sets of successful choice tuples are **disjoint**. Then
the local data cannot even point to one choice that works in both.

## Generator

`claude_template_choice.build`:
* each variable gets a group with two private bits, and pairs $A=\{00,11\}$
  and $B=\{01,10\}$;
* each required width-3 table has one port per literal: a positive literal
  demands 00, a negative one 01;
* a two-literal clause $(a\vee b)$ is written as the table $(a,a,b)$.

A choice tuple is one pair per group. It is *successful* if its strong CNF,
with every port incompatible with both members excluded, is satisfiable.

## Result: such pairs exist; the smallest has two tables

* **Exhaustive search.** It covers every multiset of at most 3 two-literal
  clauses on $\{x,y,z\}$, written as tables and grouped by per-variable
  literal multiset. **63 pairs** are both SAT with disjoint nonempty sets of
  successful tuples.
* **Smallest pair:**
  $$\varphi_1=(y\vee z)(\neg y\vee\neg z)\ \ [y\neq z],\qquad \varphi_2=(y\vee\neg z)(\neg y\vee z)\ \ [y=z].$$
  Per group, both use exactly one positive and one negative port on $y$ and
  on $z$. Their full demands on the shared private bits are identical:
  demand 00 once and 01 once, per group.
* **A three-table example** with one-sided solution sets:
  $(x\vee y)(x\vee\neg y)(\neg x\vee y)$, which forces $x=y=1$, against
  $(x\vee y)(x\vee y)(\neg x\vee\neg y)$, which forces $x\neq y$.

## Verification of the smallest pair, from the CNF

The checks were run canonically and under **one common signed renaming**
(presentation 2026). Both encodings have the same variable set, so the
renaming of every common coordinate is identical; this is asserted.

| check | canonical | signed 2026 |
|---|---|---|
| both sources SAT, Z3 models checked on every clause | yes | yes |
| per-group demand multisets identical in common coordinates (from `recover`) | yes | yes |
| successful tuples of $\varphi_1$ / $\varphi_2$ (each tuple's strong CNF decided by Z3 and matched against the table clauses) | 2 / 2 | 2 / 2 |
| tuple sets disjoint (tuples named by their pair contents, comparable across encodings) | **yes** | **yes** |

## Interpretation

* **Coordination is global.** Any rule that chooses templates from the
  per-group demand multisets, whether by frequency, local consistency or
  other local statistics, picks the same tuple on $\varphi_1$ and
  $\varphi_2$. Since their successful tuples are disjoint, it fails on at
  least one of two **satisfiable** inputs. Choices must be coordinated
  through the required tables. The C1 2-SAT route does exactly that when
  every table touches at most two groups.
* **No restriction was needed.** The phenomenon appears already in the
  restricted generator, with two groups and two tables, so no relaxation was
  required.

## Limits

* Two-bit groups with full demands, two-group tables only. The three-group
  regime is NP-complete by the earlier template-choice reduction, and the
  phenomenon persists there trivially.
* Tuples are compared through pair contents in the shared private
  coordinates. This is meaningful because both encodings share those
  coordinates under one renaming.
