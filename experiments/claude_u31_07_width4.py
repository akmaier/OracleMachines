"""U31-07: can the width-four result be completed strictly?

S31-03 left the strict cuts 1 | 2 and 2 | 3 at beta = +1 and 2 | 3 at beta = -1 open for the clause (x v a v b v d)
with types T_c = (x, +-a, +-b, +-d), (beta), (a), (b), (d) (c true private literals; S31-03 `T`, `complete`).
  * contexts: two fresh-only binary clauses (z v w), (z v -w); and every two-clause context made of (z v w) with one
    of (x v z), (-x v z), (x v -z), (-x v -z), (z v -w), and (-z v w), (z v -w); fresh units positive; each at the signs
    where it is satisfiable with x = beta; exact strict minima (N29-10) for every count;
  * explicit strict masks for every upper value 1: a strict dynamic programme written here, recording one tree per
    state (leaves are single records; a parent's exposure is the shared positions plus a subset of the union of its
    children's exposures), re-checked node by node (legality, strict inclusion, one class per arity) and compared
    with the N29-10 decision on every record set;
  * lower values 2 rest on the N29-10 exact decision, which ranges over all groupings and exposures.

Writes experiments/results/u31-07-width4/width4.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab
from experiments.claude_n29_09_biip import cid
from experiments.claude_n29_10_counts import one_table_strict
from experiments.claude_s31_03_three import T, complete

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/u31-07-width4'
CONTEXTS = [[(5, 6)], [(5, -6)], [(5, 6), (1, 5)], [(5, 6), (-1, 5)], [(1, -5), (5, 6)], [(-1, -5), (5, 6)],
            [(5, 6), (5, -6)], [(-5, 6), (5, -6)]]


def strict_witness(R):
    """One strictly legal tree with one class per arity, or None."""
    R = sorted(set(map(tuple, R)))
    n = len(R)
    V = [frozenset(abs(l) for l in c) for c in R]
    full = (1 << n) - 1
    info = {}
    for mask in range(1, 1 << n):
        sup = frozenset().union(*(V[i] for i in range(n) if mask >> i & 1))
        out = frozenset().union(*(V[i] for i in range(n) if not mask >> i & 1)) if mask != full else frozenset()
        info[mask] = (sup & out, sorted(sup - out))

    def options(mask, allowed):
        sh, extra = info[mask]
        if not sh <= allowed:
            return []
        ins = [R[i] for i in range(n) if mask >> i & 1]
        extra = [v for v in extra if v in allowed]
        res = []
        for k in range(len(extra) + 1):
            for add in itertools.combinations(extra, k):
                xs = sorted(sh | set(add))
                res.append((frozenset(xs), (len(xs), cid(tab(ins, xs), xs))))
        return res

    def ok(st):
        d = {}
        for a, c in st:
            if d.setdefault(a, c) != c:
                return False
        return True

    res = {}
    for mask in sorted(range(1, 1 << n), key=lambda m: bin(m).count('1')):
        cand = {}
        if mask & (mask - 1) == 0:
            i = mask.bit_length() - 1
            for xs, c in options(mask, V[i]):
                cand.setdefault((frozenset([c]), xs), (R[i], sorted(xs)))
        else:
            low, sub = mask & -mask, (mask - 1) & mask
            while sub:
                if sub & low:
                    for (a, ea), ta in res[sub].items():
                        for (b, eb), tb in res[mask ^ sub].items():
                            u = a | b
                            if ok(u):
                                for xs, c in options(mask, ea | eb):
                                    if ok(u | {c}):
                                        cand.setdefault((u | {c}, xs), (ta, tb, sorted(xs)))
                sub = (sub - 1) & mask
        keep = {}
        for (s, xs), t in sorted(cand.items(), key=lambda kv: (len(kv[0][0]), sorted(kv[0][1]), repr(sorted(kv[0][0])))):
            if not any(e == xs and s2 <= s for (s2, e) in keep):
                keep[(s, xs)] = t
        res[mask] = keep
    return next(iter(res[full].values())) if res[full] else None


def check(R, t):
    R = sorted(set(map(tuple, R)))
    var = lambda rs: {abs(l) for c in rs for l in c}
    classes, legal, strict = {}, True, True

    def visit(nd):
        nonlocal legal, strict
        if len(nd) == 2:
            recs, E = [tuple(nd[0])], list(nd[1])
        else:
            ra, ea = visit(nd[0])
            rb, eb = visit(nd[1])
            recs, E = ra + rb, list(nd[2])
            strict &= set(E) <= set(ea) | set(eb)
        rest = [r for r in R if r not in recs]
        legal &= var(recs) & var(rest) <= set(E) <= var(recs)
        classes.setdefault(len(E), set()).add(cid(tab(recs, E), E))
        return recs, E
    used, _ = visit(t)
    return legal and strict and sorted(used) == R and all(len(v) == 1 for v in classes.values())


def tree_json(t):
    if len(t) == 2:
        return dict(leaf=list(t[0]), mask=list(t[1]))
    return dict(mask=list(t[2]), left=tree_json(t[0]), right=tree_json(t[1]))


def main():
    rows, ok = [], True
    for beta in (1, -1):
        cs = (0, 1, 2, 3) if beta == 1 else (1, 2, 3)
        for G in CONTEXTS:
            if not all(any(l == beta or (abs(l) > 1 and l > 0) for l in c) for c in G):
                continue
            vals, wit = {}, {}
            for c in cs:
                R = T(c, beta) + complete(G)
                d = one_table_strict(R)
                w = strict_witness(R)
                ok &= d == (w is not None)
                if w is not None:
                    ok &= check(R, w)
                    wit[str(c)] = tree_json(w)
                vals[str(c)] = 1 if d else 2
            cut = [c for a, c in zip(cs, cs[1:]) if vals[str(a)] != vals[str(c)]]
            rows.append(dict(beta=beta, context=[list(g) for g in G], strict=vals, cuts_before=cut, witnesses=wit))
            print(beta, G, vals, cut, flush=True)
    found = {b: sorted({c for r in rows if r['beta'] == b for c in r['cuts_before']}) for b in (1, -1)}
    data = dict(rows=rows, cuts_found={str(b): v for b, v in found.items()})
    print('cuts found', found, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'width4.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
