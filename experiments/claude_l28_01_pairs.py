"""L28-01: the binary two-record case of Lemma (R), L = D = 2.

Setting as in K28-01 / K28-03 / the noon review: normalized record sets that conflict by unit propagation from the
empty assignment; trees with leaves of one or two records and binary internal nodes; a node exposes every variable
shared with its exterior and may expose more of its support (the root may expose any subset of its support); its
label is its G27-01 table up to signed renaming of the exposure.

A trace is a sequence of reasons r_1..r_k, each forcing a new variable x_i with all its other literals already false,
followed by a record kappa falsified by the forced literals. U is the set of unused records, h the number of forced
variables that occur in U. Theorem 1 (binary, singleton leaves): if some arity a in [h, k] is the width of no record,
the chain tree with the conflict node exposed at a has at most two classes per arity. Theorem 2 (L = 2): the same
holds if no unused record has width k, with the leaf {r_k, kappa}. The module builds both trees explicitly and counts
their classes per arity for every trace of every record set it meets.

Census: every UP-conflicting record set on three variables with at most seven records, up to signed renaming. For
each: the least cap at (L, D) = (2, 2) over all trees and exposures (dynamic program of K28-03), whether some trace
satisfies Theorem 1 or 2, and the least cap when every node must expose its whole support (with the forest
relaxation used for padding arguments). Explicit witness for the smallest residual set S4 = (x1), (x2), (x1 | x2),
(-x1 | -x2): two classes per arity with a hidden variable, three with full exposure.

Writes experiments/results/l28-01-pairs/pairs.json.
"""
import itertools
import json
import sys
from pathlib import Path

from verifier.verify_certificate import check_rup
from experiments.claude_k28_01_single import cls, capok, minimize, options
from experiments.claude_k28_03_caps import dpc

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/l28-01-pairs'


def vs(cs):
    return frozenset(abs(l) for c in cs for l in c)


def conflicts(cs):
    return check_rup([list(c) for c in cs], [[]])[0]


def traces(R):
    """Every trace: (reasons in order, forced literals in order, kappa)."""
    out = []

    def rec(reasons, lits, used):
        val = set(lits)
        for i, c in enumerate(R):
            if i in used:
                continue
            if all(-l in val for l in c):
                out.append((tuple(reasons), tuple(lits), c))
        for i, c in enumerate(R):
            if i in used:
                continue
            free = [l for l in c if l not in val and -l not in val]
            if len(free) == 1 and all(-l in val for l in c if l != free[0]) and not any(l in val for l in c):
                rec(reasons + [c], lits + [free[0]], used | {i})
    rec([], [], frozenset())
    return out


def node(recs, R, exp):
    """Label of a node with records recs (indices into R) exposing exp, after checking the exposure is permitted."""
    ins = [R[i] for i in recs]
    outs = [R[i] for i in range(len(R)) if i not in recs]
    sup, sh = vs(ins), vs(ins) & vs(outs)
    assert sh <= set(exp) <= sup, (recs, exp)
    return cls(ins, set(exp))


def theorem_tree(R, tr):
    """The Theorem 1 or Theorem 2 tree for trace tr, or None when neither applies. Returns its classes."""
    reasons, lits, kappa = tr
    k = len(reasons)
    idx = {c: i for i, c in enumerate(R)}
    xs = [abs(l) for l in lits]
    M = [idx[c] for c in reasons] + [idx[kappa]]
    U = [i for i in range(len(R)) if i not in M]
    h = len(set(xs) & vs([R[i] for i in U]))
    widths = {len(c) for c in R}
    free = [a for a in range(h, k + 1) if a not in widths]
    pair = not any(len(R[i]) == k for i in U)
    if k == 0 or (not free and not pair):
        return None
    aN = free[-1] if free else k
    inleaf = [] if free else M[-2:]
    labels = [node([i], R, vs([R[i]])) for i in range(len(R)) if i not in inleaf]
    if inleaf and k >= 2:
        labels.append(node(inleaf, R, vs([R[i] for i in inleaf])))
    for i in range(2, k + 1 if free else k):
        labels.append(node(M[:i], R, xs[:i]))
    cur = M[:]
    sh = set(xs) & vs([R[i] for i in U])
    labels.append(node(cur, R, sorted(sh | set([x for x in xs if x not in sh][:aN - len(sh)]))))
    order = sorted(U, key=lambda i: not (vs([R[i]]) - set(xs)))
    for i in order:
        cur = cur + [i]
        sup = vs([R[j] for j in cur])
        outs = [R[j] for j in range(len(R)) if j not in cur]
        sh = sup & vs(outs)
        if len(sup) > k:
            exp = sup
        else:
            pad = [x for x in sorted(sup) if x not in sh][:aN - len(sh)]
            exp = sh | set(pad)
        labels.append(node(cur, R, sorted(exp)))
    return labels


def theorem_ok(labels):
    return labels is not None and capok(set(labels), {None: 2})


def full_game(R, cap):
    """Least classes with every node exposing its whole support; the parts of a forest are joined to conflict
    nodes, so some part must conflict (the relaxation behind padding by full clauses)."""
    n = len(R)
    opt = {m: {cls([R[i] for i in range(n) if m >> i & 1], vs([R[i] for i in range(n) if m >> i & 1]))}
           for m in range(1, 1 << n)}
    caps = {None: cap}
    T = {}
    for mask in sorted(range(1, 1 << n), key=lambda m: bin(m).count('1')):
        k, cand = bin(mask).count('1'), set()
        if k <= 2:
            cand.update(frozenset([c]) for c in opt[mask])
        low, sub = mask & -mask, (mask - 1) & mask
        while k >= 2 and sub:
            if sub & low:
                for a in T[sub]:
                    for b in T[mask ^ sub]:
                        u = a | b
                        if capok(u, caps):
                            cand.update(u | {c} for c in opt[mask] if capok(u | {c}, caps))
            sub = (sub - 1) & mask
        T[mask] = minimize(cand)
    full = (1 << n) - 1
    tree = bool(T[full])
    fo = {0: [frozenset()]}
    for mask in sorted(range(1, 1 << n), key=lambda m: bin(m).count('1')):
        low, cand, sub = mask & -mask, set(), mask
        while sub:
            if sub & low:
                for a in T[sub]:
                    for b in fo[mask ^ sub]:
                        if capok(a | b, caps):
                            cand.add(a | b)
            sub = (sub - 1) & mask
        fo[mask] = minimize(cand)
    forest = any(capok(a | b, caps) for m in range(1, 1 << n) if conflicts([R[i] for i in range(n) if m >> i & 1])
                 for a in T[m] for b in fo[full ^ m])
    return tree, forest


def census(nv, kmax):
    V = range(1, nv + 1)
    cands = [tuple(s * v for s, v in zip(sg, c)) for k in range(1, nv + 1) for c in itertools.combinations(V, k)
             for sg in itertools.product((1, -1), repeat=k)]
    G = [{s * v: s * sg[i] * p[i] for i, v in enumerate(V) for s in (1, -1)}
         for p in itertools.permutations(V) for sg in itertools.product((1, -1), repeat=nv)]
    key = lambda S: min(tuple(sorted(tuple(sorted((g[l] for l in c), key=abs)) for c in S)) for g in G)
    seen, rows = set(), {}
    examples = []
    for k in range(2, kmax + 1):
        row = dict(sets=0, two_all_exposures=0, covered_by_theorems=0, theorem_trees_checked=0,
                   residual=0, residual_full_exposure_three=0, full_exposure_tree_three=0, full_exposure_forest_three=0)
        for S in itertools.combinations(cands, k):
            if not conflicts(S):
                continue
            kk = key(S)
            if kk in seen:
                continue
            seen.add(kk)
            R = list(S)
            row['sets'] += 1
            two = bool(dpc(R, 2, options(R), 2, 2))
            row['two_all_exposures'] += two
            trees = [theorem_tree(R, tr) for tr in traces(R)]
            built = [t for t in trees if t is not None]
            assert all(theorem_ok(t) for t in built)
            row['theorem_trees_checked'] += len(built)
            covered = bool(built)
            row['covered_by_theorems'] += covered
            tree, forest = full_game(R, 2)
            row['full_exposure_tree_three'] += not tree
            row['full_exposure_forest_three'] += not forest
            if not covered:
                row['residual'] += 1
                row['residual_full_exposure_three'] += not tree
                if len(examples) < 5:
                    examples.append(dict(records=[list(c) for c in R], full_exposure_tree=2 if tree else 3))
        rows[k] = row
        print(k, row, flush=True)
    return rows, examples


def s4_witness():
    R = [(1,), (2,), (1, 2), (-1, -2)]
    labels = [node([0, 2], R, [1, 2]), node([3], R, [1, 2]), node([1], R, [2]),
              node([0, 2, 3], R, [2]), node([0, 1, 2, 3], R, [])]
    per = {}
    for a, t in labels:
        per.setdefault(a, set()).add(t)
    tree, forest = full_game(R, 2)
    covered = any(theorem_tree(R, tr) is not None for tr in traces(R))
    return dict(records=[list(c) for c in R], tree='((({x1, x1|x2} on x1 x2, {-x1|-x2} on x1 x2) on x2), {x2} on x2) '
                'on nothing', classes_per_arity={a: len(t) for a, t in sorted(per.items())},
                hidden_variable='x1, inside the left child of the root', covered_by_theorems=covered,
                full_exposure_two=tree, least_all_exposures=2 if dpc(R, 2, options(R), 2, 2) else 3)


def main():
    w = s4_witness()
    print(json.dumps(w), flush=True)
    rows, ex = census(3, 7)
    out = dict(s4=w, census_three_variables=rows, residual_examples=ex)
    ok = max(w['classes_per_arity'].values()) <= 2 and not w['covered_by_theorems'] and not w['full_exposure_two']
    ok &= all(r['two_all_exposures'] == r['sets'] for r in rows.values())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'pairs.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
