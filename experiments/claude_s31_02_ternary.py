"""S31-02: the single ternary clause (x v a v b) with singleton leaves and binary joins (dawn proof, Section 4).

Types (x = 1, a = 2, b = 3, private units positive after orientation): T_c has c true private literals:
    T_0 = (x, -a, -b), T_1 = (x, a, -b), T_2 = (x, a, b), each with (beta), (a), (b); T_0 only at beta = +1.
  * table: exact local (N29-09) and strict (N29-10, written independently of the dawn replay) minima for every row
    of the dawn table: sign -, no context; sign +, no context; sign +, (-x v z) local; sign +, (-v v w), (-x v u v v)
    strict; all fresh positions with positive units;
  * census: the 27 pin choices on x, a, b (each +, - or free), satisfiable originals, labelled models, signed types
    (sign, count), original/type incidences, distinct nonempty pairs (fibre at +, fibre at -) and how many unordered
    pairs of distinct pairs overlap (share a type);
  * minimality of the strict cut {0, 1} -> 1, {2} -> 2 at sign +: every context on x and at most two fresh positions
    with at most two nonunits, and every context on x and three fresh positions with one nonunit, decided strictly.

Writes experiments/results/s31-02-ternary/ternary.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table
from experiments.claude_n29_10_counts import one_table_strict

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/s31-02-ternary'


def T(c, beta):
    lits = [(2 if c >= 1 else -2), (3 if c >= 2 else -3)]
    return [(1, lits[0], lits[1]), (beta,), (2,), (3,)]


def complete(G):
    fresh = sorted({abs(l) for g in G for l in g} - {1})
    return [(f,) for f in fresh] + list(G)


def row(beta, G, strict):
    f = one_table_strict if strict else one_table
    cs = (0, 1, 2) if beta == 1 else (1, 2)
    return {c: (1 if f(T(c, beta) + complete(G)) else 2) for c in cs}


def table_rows():
    rows = {}
    rows['minus_none'] = dict(local=row(-1, [], False), strict=row(-1, [], True))
    rows['plus_none'] = dict(local=row(1, [], False), strict=row(1, [], True))
    rows['plus_(-x,z)'] = dict(local=row(1, [(-1, 4)], False), strict=row(1, [(-1, 4)], True))
    G = [(-5, 6), (-1, 4, 5)]
    rows['plus_(-v,w)(-x,u,v)'] = dict(local=row(1, G, False), strict=row(1, G, True))
    return rows


def census():
    lits = {1: None, 2: None, 3: None}
    types_all, incid, pairs, sat, models = set(), 0, [], 0, 0
    for pins in itertools.product((1, -1, 0), repeat=3):
        fib = {1: set(), -1: set()}
        for vals in itertools.product((1, -1), repeat=3):
            if any(p and p != v for p, v in zip(pins, vals)):
                continue
            if not (vals[0] > 0 or vals[1] > 0 or vals[2] > 0):
                continue
            models += 1
            c = (vals[1] > 0) + (vals[2] > 0)
            fib[vals[0]].add((vals[0], c))
        if fib[1] or fib[-1]:
            sat += 1
            t = fib[1] | fib[-1]
            types_all |= t
            incid += len(t)
            pairs.append((frozenset(fib[1]), frozenset(fib[-1])))
    distinct = sorted(set(pairs), key=lambda p: (sorted(p[0]), sorted(p[1])))
    overl = sum(1 for p, q in itertools.combinations(distinct, 2) if (p[0] | p[1]) & (q[0] | q[1]))
    return dict(pin_choices=27, satisfiable=sat, labelled_models=models, signed_types=len(types_all),
                incidences=incid, distinct_pairs=len(distinct), pair_pairs=len(distinct) * (len(distinct) - 1) // 2,
                overlapping=overl)


def nonunits(vs):
    out = []
    for w in range(2, len(vs) + 1):
        for S in itertools.combinations(vs, w):
            for sg in itertools.product((1, -1), repeat=w):
                c = tuple(s * v for s, v in zip(sg, S))
                if any(l > 0 for l in c):          # compatible with x true and positive fresh units
                    out.append(c)
    return out


def minimality():
    target = {0: 1, 1: 1, 2: 2}
    found, checked = [], 0
    for vs, maxk in (([1, 4], 3), ([1, 4, 5], 2), ([1, 4, 5, 6], 1)):
        nu = nonunits(vs)
        for k in range(0, maxk + 1):
            for G in itertools.combinations(nu, k):
                checked += 1
                if row(1, list(G), True) == target:
                    found.append([list(c) for c in G])
    return dict(contexts_checked=checked, giving_the_strict_cut=found)


def main():
    rows = table_rows()
    cen = census()
    mini = minimality()
    data = dict(rows={k: {m: {str(c): v for c, v in d.items()} for m, d in r.items()} for k, r in rows.items()},
                census=cen, minimality=mini)
    print(json.dumps(data, sort_keys=True), flush=True)
    ok = rows['minus_none']['local'] == {1: 1, 2: 2} and rows['minus_none']['strict'] == {1: 1, 2: 2}
    ok &= rows['plus_none']['local'] == {0: 1, 1: 2, 2: 2} and rows['plus_none']['strict'] == {0: 1, 1: 2, 2: 2}
    ok &= rows['plus_(-x,z)']['local'] == {0: 1, 1: 1, 2: 2}
    ok &= rows['plus_(-v,w)(-x,u,v)']['strict'] == {0: 1, 1: 1, 2: 2}
    ok &= cen == dict(pin_choices=27, satisfiable=26, labelled_models=56, signed_types=5, incidences=52,
                      distinct_pairs=14, pair_pairs=91, overlapping=55)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'ternary.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
