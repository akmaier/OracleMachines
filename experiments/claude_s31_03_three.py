"""S31-03: one clause (x v a v b v d) with three private positions, singleton leaves and binary joins.

Types (x = 1, a, b, d = 2, 3, 4, private units positive after orientation): T_c has c true private literals,
    T_c = (x, +-a, +-b, +-d), (beta), (a), (b), (d); c = 0..3 at beta = +1 and c = 1..3 at beta = -1.
At fixed sign the fibre of a pinned original is an interval of counts, so a test is a context whose exact minimum is
computed for every T_c, and an interval I responds with the set {b(T_c) : c in I}.
  * tests (fixed list, every decision exact; no time cap, so nothing here is a timeout):
      - no context;
      - every single nonunit on x and one or two fresh positions, up to renaming fresh positions, satisfiable with
        x = beta and positive fresh units (both visibility rules);
      - the chain pairs (s x v u v v), (r v v w) for s, r in {+, -}, when satisfiable (local); the dawn pair
        s = r = - also strictly;
    all fresh positions have positive units;
  * for each sign and visibility: the intervals, the pairs of distinct intervals no listed test separates, and
    whether the singleton intervals are pairwise separated.

Writes experiments/results/s31-03-three/three.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table
from experiments.claude_n29_10_counts import one_table_strict

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/s31-03-three'


def T(c, beta):
    lits = [(p if i < c else -p) for i, p in enumerate((2, 3, 4))]
    return [(1, *lits), (beta,), (2,), (3,), (4,)]


def complete(G):
    fresh = sorted({abs(l) for g in G for l in g} - {1})
    return [(f,) for f in fresh] + list(G)


def sat(G, beta):
    return all(any(l > 1 or l == beta for l in c) for c in G)


def tests(beta):
    out = [('none', [], True)]
    for s in (1, -1):
        for p, n in ((1, 0), (0, 1), (2, 0), (1, 1), (0, 2)):
            C = (s,) + tuple(range(5, 5 + p)) + tuple(-v for v in range(5 + p, 5 + p + n))
            if sat([C], beta):
                out.append((str(list(C)), [C], True))
    for s, r in itertools.product((1, -1), repeat=2):
        G = [(s, 5, 6), (r * 6, 7)]
        if sat(G, beta):
            out.append((str([list(c) for c in G]), G, s == r == -1))
    return out


def intervals(cs):
    return [(i, j) for i in cs for j in cs if i <= j]


def analyse(cs, cols):
    ivs = intervals(cs)
    resp = {I: tuple(tuple(sorted({col[c] for c in range(I[0], I[1] + 1)})) for col in cols) for I in ivs}
    unres = [[list(I), list(J)] for I, J in itertools.combinations(ivs, 2) if resp[I] == resp[J]]
    single = all(resp[(c, c)] != resp[(e, e)] for c, e in itertools.combinations(cs, 2))
    return unres, single


def main():
    data = {}
    for beta in (1, -1):
        cs = (0, 1, 2, 3) if beta == 1 else (1, 2, 3)
        rows, cols = {}, {'local': [], 'strict': []}
        for name, G, do_strict in tests(beta):
            r = {}
            for vis, f in (('local', one_table), ('strict', one_table_strict)):
                if vis == 'strict' and not do_strict:
                    continue
                col = {c: (1 if f(T(c, beta) + complete(G)) else 2) for c in cs}
                r[vis] = {str(c): v for c, v in col.items()}
                cols[vis].append(col)
                print(beta, name, vis, col, flush=True)
            rows[name] = r
        res = {}
        for vis in ('local', 'strict'):
            unres, single = analyse(cs, cols[vis])
            res[vis] = dict(tests=len(cols[vis]), unresolved_interval_pairs=unres,
                            interval_pairs=len(intervals(cs)) * (len(intervals(cs)) - 1) // 2,
                            singletons_separated=single)
        data['plus' if beta == 1 else 'minus'] = dict(rows=rows, recovery=res)
    print(json.dumps({k: v['recovery'] for k, v in data.items()}, sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'three.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
