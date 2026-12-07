"""A2: when is anchored repair exactly vertex cover?

Setting. A group has private bits 1..t. A demand type is a consistent partial
assignment (signed set of bits). Fix an anchor A (an observed type). A type is
retained if it does not miss both A and its complement on their shared bits.
A deletion set D of retained types "admits a completion" if some total
assignment x extending A makes every retained type outside D fit x or its
complement on the type's support.

Premise (P): every retained type overlaps supp(A). Then the overlap fixes its
orientation: types agreeing with A on the overlap are positive, those agreeing
with the complement are negative. Normalize by complementing the negative
ones. Disagreement graph G: two normalized types are adjacent iff they assign
opposite values to some bit.

Theorem. Under (P), D admits a completion iff D is a vertex cover of G.
Proof. (<=) If T\\D has no edge, the union of its normalized types is a
consistent partial assignment; it agrees with A on supp(A) (each type agrees
with A on its overlap), so extend A by it and arbitrarily elsewhere: every
normalized type fits x, i.e. every original type fits x or its complement.
(=>) A positive type cannot fit the complement of x on its overlap with
supp(A) (x extends A), so it must fit x; a negative type must fit the
complement; so every normalized type fits x. Two adjacent normalized types
cannot both fit x. Hence every edge has an endpoint in D.
Without (P) the theorem fails: an unpinned component can choose its
orientation, e.g. {+b} and {-b} for a bit b outside supp(A) disagree yet
both fit (x_b = 1 for the first, complement for the second).

Checks:
  1. Exhaustive over t = 3: every anchor (26 nonempty partial assignments),
     every set of at most 3 further types, every deletion set: completion by
     enumeration of all total assignments versus vertex cover of G whenever
     (P) holds; counterexamples counted when (P) fails. Repeated under a
     random signed bit relabelling per instance to confirm invariance.
  2. From original clauses (no generator labels): for the paired-defect family
     (r = 2, 5, 8) and the guarded star of A1 (r = 8, k = 7), canonical and
     signed 612383, recover the group's types and anchor from discover(),
     check (P), build G and report its shape (degree sequence, components).

Run from the repository root: python3 -m experiments.claude_a2_vertex_cover
Written by Opus (Claude Opus 5.5) for todo.md task A2.
"""
from collections import Counter
from itertools import combinations, product
import json
import random

import experiments.cnf_two_center_router as R
import experiments.claude_repair_compose as X
from experiments.claude_a1_repair_verdict import guarded_star
from experiments.measure_cnf_completed_templates import HELD_OUT, essential_family
from experiments.measure_cnf_one_bit_bounds import CUBE, presentation

T = 3


def fits(typ, x):
    return all(x[abs(l)] == (l > 0) for l in typ)


def fits_either(typ, x):
    return fits(typ, x) or all(x[abs(l)] != (l > 0) for l in typ)


def misses_both(typ, anchor):
    shared = [l for l in typ if any(abs(l) == abs(m) for m in anchor)]
    agree = all(l in anchor for l in shared)
    agree_c = all(-l in anchor for l in shared)
    return not agree and not agree_c


def completion_exists(retained, D, anchor):
    keep = [t for t in retained if t not in D]
    free = [v for v in range(1, T + 1) if all(abs(l) != v for l in anchor)]
    base = {abs(l): l > 0 for l in anchor}
    for bits in product((False, True), repeat=len(free)):
        x = {**base, **dict(zip(free, bits))}
        if all(fits_either(t, x) for t in keep):
            return True
    return False


def normalized(t, anchor):
    shared = [l for l in t if any(abs(l) == abs(m) for m in anchor)]
    positive = all(l in anchor for l in shared)
    return t if positive else frozenset(-l for l in t)


def graph_edges(types, anchor):
    norm = {t: normalized(t, anchor) for t in types}
    return {frozenset((a, b)) for a, b in combinations(types, 2) if any(-l in norm[b] for l in norm[a])}


def relabel(typeset, perm, sign):
    return frozenset(sign[abs(l)] * perm[abs(l)] * (1 if l > 0 else -1) for l in typeset)


def exhaustive():
    literals = [v * s for v in range(1, T + 1) for s in (1, -1)]
    all_types = []
    for k in range(1, T + 1):
        for vs in combinations(range(1, T + 1), k):
            for signs in product((1, -1), repeat=k):
                all_types.append(frozenset(v * s for v, s in zip(vs, signs)))
    rng = random.Random(20261206)
    stats = Counter()
    example = None
    for anchor in all_types:
        others = [t for t in all_types if t != anchor]
        for k in range(0, 4):
            for extra in combinations(others, k):
                types = [anchor, *extra]
                retained = [t for t in types if not misses_both(t, anchor)]
                premise = all(t & frozenset(abs(l) for l in anchor) or
                              any(abs(l) in {abs(m) for m in anchor} for l in t) for t in retained)
                premise = all(any(abs(l) in {abs(m) for m in anchor} for l in t) for t in retained)
                edges = graph_edges(retained, anchor)
                perm_list = list(range(1, T + 1))
                rng.shuffle(perm_list)
                perm = dict(zip(range(1, T + 1), perm_list))
                sign = {v: rng.choice((1, -1)) for v in range(1, T + 1)}
                r_anchor = relabel(anchor, perm, sign)
                r_retained = [relabel(t, perm, sign) for t in retained]
                for m in range(len(retained) + 1):
                    for D in combinations(retained, m):
                        comp = completion_exists(retained, set(D), anchor)
                        comp_r = completion_exists(r_retained, {relabel(t, perm, sign) for t in D}, r_anchor)
                        assert comp == comp_r, 'signed relabelling changed the answer'
                        cover = all(e & set(D) for e in edges)
                        stats['deletion_sets'] += 1
                        if premise:
                            stats['premise_cases'] += 1
                            assert comp == cover, ('theorem fails', anchor, retained, D)
                        else:
                            stats['no_premise_cases'] += 1
                            if comp != cover:
                                stats['no_premise_mismatches'] += 1
                                if example is None and m == 0:
                                    example = dict(anchor=sorted(anchor), retained=[sorted(t) for t in retained],
                                                   deletion=[], completion=comp, vertex_cover=cover)
                stats['instances'] += 1
                stats['instances_with_premise'] += premise
    return dict(stats), example


def from_clauses():
    rows = []
    cases = [('paired_defects', r, lambda seed, r=r: essential_family(seed, r, paired_defects=True)[0]) for r in (2, 5, 8)]
    cases.append(('guarded_star_k7', 8, lambda seed: guarded_star(seed, 8, 7)[0]))
    for name, r, gen in cases:
        for seed_name, seed in (('SAT', []), ('UNSAT', CUBE)):
            for shuffle in (None, HELD_OUT):
                source, _ = presentation(gen(seed), shuffle)
                cnf = R.physical_normalize(source, Counter())
                captured = []

                def capture(classes, anchor, size, work):
                    captured.append((dict(classes), tuple(anchor), size))
                    return None
                with X.patched():
                    R.complete_template = capture
                    R.discover(cnf, Counter(), completion=True)
                classes, (pos, neg), size = max(captured, key=lambda c: len(c[0]))
                anchor = frozenset([j + 1 for j in range(size) if pos >> j & 1] +
                                   [-(j + 1) for j in range(size) if neg >> j & 1])
                types = [frozenset([j + 1 for j in range(size) if p >> j & 1] +
                                   [-(j + 1) for j in range(size) if n >> j & 1]) for p, n in classes]
                retained = [t for t in types if not misses_both(t, anchor)]
                support = {abs(l) for l in anchor}
                premise = all(any(abs(l) in support for l in t) for t in retained)
                edges = graph_edges(retained, anchor)
                deg = Counter()
                for e in edges:
                    for v in e:
                        deg[v] += 1
                shape = sorted(deg.values(), reverse=True)
                rows.append(dict(family=name, r=r, seed=seed_name, shuffle=shuffle, bits=size,
                                 types=len(types), retained=len(retained), premise=premise,
                                 edges=len(edges), degree_sequence=shape,
                                 shape=('matching' if shape and max(shape) == 1 else
                                        f'star(k={max(shape)})' if shape and max(shape) == len(edges) else
                                        'empty' if not shape else 'other')))
                print(json.dumps(rows[-1]), flush=True)
    return rows


def main():
    stats, example = exhaustive()
    print(json.dumps(dict(exhaustive=stats, unpinned_counterexample=example)), flush=True)
    rows = from_clauses()
    print(json.dumps(dict(exhaustive=stats, unpinned_counterexample=example, from_clauses=rows), indent=1))


if __name__ == '__main__':
    main()
