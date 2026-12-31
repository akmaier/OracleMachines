"""P30-27: which disjoint two-versus-two fibre pairs of the small census do the verified columns settle, per sign?

Census (N29-14/N29-18): all 2^18 originals with clauses of width 1 or 2 on x = 1 and private 2, 3; completed types
modulo private signed renaming; fibres with exactly two types at each boundary sign.

Columns: the morning tests X, Z, A, M and the 16 compatible single nonunits on x and fresh 4, 5 (dawn list), with
positive fresh units, restricted at each sign to the contexts satisfiable with that value of x. Exact local minima
by the N29-09 decision. At beta = +1 the minima are read from the tracked N29-18 output; at beta = -1 they are
computed here.

For every disjoint pair of two-type fibres and every column the two responses (sets of minima) are compared on that
column first; a pair is settled when some column gives different sets. For the unsettled pairs, report whether any
has four distinct type profiles over the columns (a residual pair of the requested kind) or certify that none does.

Writes experiments/results/p30-27-pairs/pairs.json.  About 55 minutes.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table
from experiments.claude_n29_14_overlap import canon
from experiments.claude_p30_03_edge import NAMED, single_nonunits

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'experiments/results/p30-27-pairs'
N18 = ROOT / 'experiments/results/n29-18-fibres/fibres.json'


def census(beta):
    lits = [l for v in (1, 2, 3) for l in (v, -v)]
    clauses = [(l,) for l in lits] + [(a, b) for a, b in itertools.combinations(lits, 2) if abs(a) != abs(b)]
    fib2 = set()
    for mask in range(1 << 18):
        F = [clauses[i] for i in range(18) if mask >> i & 1]
        fib = set()
        for a in itertools.product((1, -1), repeat=2):
            val = {1: beta, 2: a[0], 3: a[1]}
            if all(any((l > 0) == (val[abs(l)] > 0) for l in c) for c in F):
                fib.add(canon(set(F) | {(val[v] * v,) for v in (1, 2, 3)}))
        if len(fib) == 2:
            fib2.add(frozenset(fib))
    return sorted((sorted(f) for f in fib2))


def contexts(beta):
    ctx = {k: v for k, v in NAMED.items() if not k.startswith('R')}
    ctx.update({'s' + str(c): [c] for c in single_nonunits()})
    ok = {}
    for k, G in ctx.items():
        if all(any((abs(l) == 1 and (l > 0) == (beta > 0)) or (abs(l) != 1 and l > 0) for l in c) for c in G):
            ok[k] = G
    return ok


def analyse(fib, M, names):
    fv = lambda f, k: frozenset(M[t][k] for t in f)
    disj = [(a, b) for a, b in itertools.combinations(fib, 2) if not set(a) & set(b)]
    settled = unsettled = residual = 0
    example = None
    for A, B in disj:
        if any(fv(A, k) != fv(B, k) for k in range(len(names))):
            settled += 1
        else:
            unsettled += 1
            if len({tuple(M[t]) for t in A + B}) == 4:
                residual += 1
                example = example or [A, B]
    return dict(fibres=len(fib), disjoint_pairs=len(disj), settled=settled, unsettled=unsettled,
                unsettled_with_four_distinct_profiles=residual, columns=len(names),
                profiles=len({tuple(M[t]) for f in fib for t in f}),
                residual_example=None if example is None else [[json.dumps(t) for t in f] for f in example])


def main():
    out = {}
    d = json.loads(N18.read_text())
    M1 = {tuple(map(tuple, json.loads(t))): r for t, r in d['minima'].items()}
    fib1 = [[tuple(map(tuple, json.loads(t))) for t in f] for f in d['fibres']]
    out['beta+1'] = analyse(fib1, M1, d['columns'])
    print('beta+1', json.dumps(out['beta+1'], sort_keys=True), flush=True)
    fib = census(-1)
    types = sorted({t for f in fib for t in f})
    ctx = contexts(-1)
    names = list(ctx)
    M = {}
    for t in types:
        row = []
        for k in names:
            G = ctx[k]
            fr = sorted({abs(l) for c in G for l in c} - {1})
            row.append(1 if one_table(list(t) + [(f,) for f in fr] + G) else 2)
        M[t] = row
    out['beta-1'] = analyse(fib, M, names)
    out['beta-1']['column_names'] = names
    print('beta-1', json.dumps(out['beta-1'], sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'pairs.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    ok = out['beta+1']['disjoint_pairs'] == 1268 and out['beta-1']['disjoint_pairs'] == 1268
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
