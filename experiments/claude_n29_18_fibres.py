"""N29-18: disjoint two-type fibres from different cores on the small census (x = 1, private 2, 3; L = 1, D = 2, local).

  * census: all 2^18 originals with clauses of width 1 or 2 on {1, 2, 3}; completed types at x = 1 modulo private
    signed renaming (N29-14 canon); the 51 fibres with exactly two types (95 types) and their 1,268 disjoint pairs;
  * columns: the morning tests X, Z, A, M and the 16 compatible single nonunits on x and fresh 4, 5 (dawn list), with
    positive units on the fresh positions; exact local minima by the N29-09 decision for every type;
  * for each disjoint pair, the merged suite S = columns on which the two fibre responses (sets of minima) agree. A
    case for N29-18 needs S to distinguish all four types and each fibre from each of its own types, while some column
    outside S separates the fibres. Reported: how many pairs are separated, merged on every column, and qualifying.

Writes experiments/results/n29-18-fibres/fibres.json.  About 55 minutes.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table
from experiments.claude_n29_14_overlap import canon
from experiments.claude_p30_03_edge import NAMED, single_nonunits

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n29-18-fibres'


def census():
    lits = [l for v in (1, 2, 3) for l in (v, -v)]
    clauses = [(l,) for l in lits] + [(a, b) for a, b in itertools.combinations(lits, 2) if abs(a) != abs(b)]
    fib2 = set()
    for mask in range(1 << 18):
        F = [clauses[i] for i in range(18) if mask >> i & 1]
        fib = set()
        for a in itertools.product((1, -1), repeat=2):
            val = {1: 1, 2: a[0], 3: a[1]}
            if all(any((l > 0) == (val[abs(l)] > 0) for l in c) for c in F):
                fib.add(canon(set(F) | {(val[v] * v,) for v in (1, 2, 3)}))
        if len(fib) == 2:
            fib2.add(frozenset(fib))
    return sorted((sorted(f) for f in fib2))


def main():
    fib = census()
    types = sorted({t for f in fib for t in f})
    ctx = {k: v for k, v in NAMED.items() if not k.startswith('R')}
    ctx.update({'s' + str(c): [c] for c in single_nonunits()})
    names = list(ctx)
    M = {}
    for t in types:
        row = []
        for k in names:
            G = ctx[k]
            fr = sorted({abs(l) for c in G for l in c} - {1})
            row.append(1 if one_table(list(t) + [(f,) for f in fr] + G) else 2)
        M[t] = row
    print('types', len(types), 'profiles', len({tuple(r) for r in M.values()}), flush=True)
    fv = lambda f, k: frozenset(M[t][k] for t in f)
    disj = [(a, b) for a, b in itertools.combinations(fib, 2) if not set(a) & set(b)]
    sep = merged = qual = 0
    merged_distinct = 0
    for A, B in disj:
        S = [k for k in range(len(names)) if fv(A, k) == fv(B, k)]
        if len(S) == len(names):
            merged += 1
            merged_distinct += len({tuple(M[t]) for t in A + B}) == 4
            continue
        sep += 1
        sing = len({tuple(M[t][k] for k in S) for t in A + B}) == 4
        subs = all(any(fv(F, k) != frozenset([M[t][k]]) for k in S) for F in (A, B) for t in F)
        qual += sing and subs
    res = dict(fibres=len(fib), types=len(types), profiles=len({tuple(r) for r in M.values()}),
               disjoint_pairs=len(disj), separated=sep, merged_on_all=merged,
               merged_with_four_distinct_profiles=merged_distinct, qualifying=qual)
    print(json.dumps(res, sort_keys=True), flush=True)
    ok = res['fibres'] == 51 and res['types'] == 95 and res['disjoint_pairs'] == 1268
    ok &= res['separated'] == 831 and res['merged_on_all'] == 437 and qual == 0 and merged_distinct == 0
    data = dict(result=res, columns=names, minima={json.dumps([list(c) for c in t]): r for t, r in M.items()},
                fibres=[[json.dumps([list(c) for c in t]) for t in f] for f in fib])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'fibres.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
