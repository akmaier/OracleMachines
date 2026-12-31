"""T31-05: does layout failure ever force a change of minimum?

The S31-04/05 pair: clauses (x v P) and (-x v P) on one group P of k private positions, k = 2, 3. Orient the private
units positive; T_c has c true private literals in both clauses (c = 1..k), the boundary unit (beta) and the k units:
    T_c = (x, P_c), (-x, P_c), (beta), (p) for p in P, where P_c has the first c literals positive.
The shared-column lemma gives no lowering (t = 2 >= c for c <= 2), and the matching theorem supplies a single bad
layout for T_2 -> T_1 (both positions of P matched by the two clauses).

  * contexts: every compatible set of nonunits on x and one fresh position with at most two nonunits (k = 2, 3), and on
    x and two fresh positions with at most two nonunits (k = 2), fresh units positive; exact local minima (N29-09)
    for every T_c; the contexts where b_1 != b_2, with their direction;
  * strict survey for k = 2 on the same contexts (N29-10 strict variant);
  * separators: local (beta v -z), (z) and strict (z v w), (z), (w): b_1 and b_2 by three exact decisions over all
    groupings and exposures (N29-09 local, the K28-03 search at cap 1, the N29-10 strict variant); an upper value 1
    under local exposure is certified by an explicit tree from N29-09 `witness`, re-checked here node by node
    (legality, one class per arity, and whether it is also strictly legal).

Writes experiments/results/t31-05-layout/layout.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab
from experiments.claude_n29_09_biip import one_table, k28_one, witness, cid
from experiments.claude_n29_10_counts import one_table_strict

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/t31-05-layout'


def T(k, c, beta):
    P = list(range(2, 2 + k))
    lits = [p if i < c else -p for i, p in enumerate(P)]
    return [(1, *lits), (-1, *lits), (beta,)] + [(p,) for p in P]


def complete(G, k):
    fresh = sorted({abs(l) for g in G for l in g} - set(range(1, 2 + k)))
    return [(f,) for f in fresh] + list(G)


def nonunits(vs, beta):
    out = []
    for w in range(2, len(vs) + 1):
        for S in itertools.combinations(vs, w):
            for sg in itertools.product((1, -1), repeat=w):
                c = tuple(s * v for s, v in zip(sg, S))
                if any(l > 1 or l == beta for l in c):
                    out.append(c)
    return out


def contexts(k, beta):
    z = 2 + k
    doms = [([1, z], 2)] + ([([1, z, z + 1], 2)] if k == 2 else [])
    seen, out = set(), []
    for vs, mk in doms:
        for m in range(mk + 1):
            for G in itertools.combinations(nonunits(vs, beta), m):
                key = tuple(sorted(G))
                if key not in seen:
                    seen.add(key)
                    out.append(list(key))
    return out


def check_tree(R, t):
    """Re-check a witness tree: leaves (record, E), internal (left, right, E). Returns (local one-class, strict)."""
    var = lambda rs: {abs(l) for c in rs for l in c}
    classes, ok, strict = {}, True, True

    def visit(n):
        nonlocal ok, strict
        if len(n) == 2:
            recs, E = [tuple(n[0])], sorted(n[1])
        else:
            ra, ea = visit(n[0])
            rb, eb = visit(n[1])
            recs, E = ra + rb, sorted(n[2])
            strict &= set(E) <= set(ea) | set(eb)
        rest = [r for r in R if r not in recs]
        ok &= var(recs) & var(rest) <= set(E) <= var(recs)
        classes.setdefault(len(E), set()).add(cid(tab(recs, E), E))
        return recs, E

    used, _ = visit(t)
    good = ok and sorted(used) == sorted(R) and all(len(v) == 1 for v in classes.values())
    return good, good and strict


def survey():
    out = {}
    for k in (2, 3):
        for beta in (1, -1):
            cs = contexts(k, beta)
            for vis, f in (('local', one_table), ('strict', one_table_strict)):
                if vis == 'strict' and k == 3:
                    continue
                vecs, seps = {}, []
                for G in cs:
                    v = tuple(1 if f(T(k, c, beta) + complete(G, k)) else 2 for c in range(1, k + 1))
                    vecs[v] = vecs.get(v, 0) + 1
                    if v[0] != v[1]:
                        seps.append(dict(context=[list(g) for g in G], minima=list(v),
                                         touches_x=any(abs(l) == 1 for g in G for l in g)))
                key = f'k{k}_beta{beta}_{vis}'
                out[key] = dict(contexts=len(cs), vectors={''.join(map(str, v)): n for v, n in sorted(vecs.items())},
                                separating_1_2=len(seps), touching_x=sum(s['touches_x'] for s in seps),
                                direction_b1_lt_b2=sum(s['minima'][0] < s['minima'][1] for s in seps),
                                first=seps[:3])
                print(key, {kk: vv for kk, vv in out[key].items() if kk != 'first'}, flush=True)
    return out


def separator():
    """Local separator (beta v -z), (z); strict separator (z v w), (z), (w). Three exact decisions each."""
    out, ok = {}, True
    for beta in (1, -1):
        for name, G, vis in (('local', [(beta, -4)], 'local'), ('strict', [(4, 5)], 'strict')):
            res = {}
            for c in (1, 2):
                R = sorted(set(T(2, c, beta) + complete(G, 2)))
                loc, k28, st = one_table(R), k28_one(R), one_table_strict(R)
                w = witness(R) if loc else None
                good, strict_tree = check_tree(R, w) if w else (False, False)
                res[f'T{c}'] = dict(local=1 if loc else 2, k28=1 if k28 else 2, strict=1 if st else 2,
                                    witness_checked=good, witness_strictly_legal=strict_tree)
            out[f'{name}_beta{beta}'] = dict(context=[list(g) for g in G], **res)
            ok &= res['T1'][vis] == 1 and res['T2'][vis] == 2 and res['T2']['local'] == res['T2']['k28']
            ok &= res['T1']['local'] == res['T1']['k28']
            ok &= (not res['T1']['witness_checked']) == (res['T1']['local'] == 2)
    return ok, out


def main():
    sv = survey()
    ok, sep = separator()
    print('separator', sep, flush=True)
    data = dict(survey=sv, separator=sep)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'layout.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
