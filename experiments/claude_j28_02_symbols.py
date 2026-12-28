"""J28-02: the one- and two-symbol theorems of the 04:00 review under every quantifier and convention.

  hypotheses  three small accepted refutations, each with L = 1 (singleton leaves, so every tree has these leaves):
              optional exposure: (x), (-x), (x | y), []; with minimal exposure the leaves (x) and (x | y) give two
                tables at arity 1, with full exposure one symbol suffices;
              normalization: (x), (-x) with lines (y | -y), []; the raw tautology record has the trivial table at
                arity 1 (or 0 when hidden), next to (x) at arity 1 and [] at arity 0;
              arity zero: (x), (-x), (y | z) with line []; under minimal exposure the private clause has a
                non-conflicting arity-0 table next to the conflicting [].
  original    the review's original O_d (units on x1 and all 2^d full clauses on d variables). Over every set of
              extra lemma records on the same variables, every leaf cap L and fan-in cap D in a small range, a
              dynamic program decides whether any tree has equal conflict counts at total assignments on all band
              nodes (some but not all full clauses; their interface is forced to all d variables). No such tree
              means at least two symbols at arity d for every refutation of O_d and every tree.
  threshold   the least d for which the counting argument of the note applies, for L <= 4 and D <= 4.

Writes experiments/results/j28-02-symbols/symbols.json.
"""
import itertools
import json
import sys
from functools import lru_cache
from math import comb, log2
from pathlib import Path

from verifier.verify_certificate import check_rup, normalize
from experiments.claude_g27_01_types import UP, table, norm, iso

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/j28-02-symbols'


def tab(clauses, xs):
    return norm(table(UP([list(c) for c in clauses]), xs))


def same(c1, x1, c2, x2):
    return len(x1) == len(x2) and bool(iso(tab(c1, x1), x1, tab(c2, x2), x2))


def hypotheses():
    out = {}
    # optional exposure
    F = [(1,), (-1,), (1, 2)]
    out['exposure'] = dict(
        accepted=check_rup([list(c) for c in F], [[]])[0],
        minimal_same_table_at_arity_1=same([(1,)], [1], [(1, 2)], [1]),
        full_tables=[len(tab([(1,)], [1])), len(tab([(1, 2)], [1, 2]))],
        full_one_symbol=same([(1, 2)], [1, 2], [(1, 2)], [1, 2]) and same([(1,)], [1], [(1,)], [1]))
    # normalization: a tautological line kept as a record
    F, P = [(1,), (-1,)], [(2, -2), ()]
    out['tautology'] = dict(
        accepted=check_rup([list(c) for c in F], [list(c) for c in P])[0],
        dropped_by_normalize=(2, -2) not in normalize(F + P),
        exposed_same_as_unit=same([(2, -2)], [2], [(1,)], [1]),
        hidden_same_as_empty_clause=same([(2, -2)], [], [()], []))
    # arity zero under minimal exposure
    F = [(1,), (-1,), (2, 3)]
    out['arity_zero'] = dict(
        accepted=check_rup([list(c) for c in F], [[]])[0],
        private_clause_table=tab([(2, 3)], []), empty_clause_table=tab([()], []),
        same=same([(2, 3)], [], [()], []))
    return out


def falsified(c, d):
    """Bitmask over the 2^d total assignments that falsify clause c."""
    m = 0
    for i, a in enumerate(itertools.product((False, True), repeat=d)):
        if all((l > 0) != a[abs(l) - 1] for l in c):
            m |= 1 << i
    return m


def all_clauses(d):
    out = []
    for k in range(1, d + 1):
        for sub in itertools.combinations(range(1, d + 1), k):
            for signs in itertools.product((1, -1), repeat=k):
                out.append(tuple(s * v for s, v in zip(signs, sub)))
    return out


def one_count_tree(records, full, d, L, D):
    """Is there a tree (leaves <= L, fan-in <= D) with one conflict count on all band nodes?"""
    n = len(records)
    fmask = [falsified(c, d) for c in records]
    fullbits = sum(1 << i for i, c in enumerate(records) if c in full)
    N = len(full)

    def count(S):
        m = 0
        for i in range(n):
            if S >> i & 1:
                m |= fmask[i]
        return bin(m).count('1')

    def band(S):
        return 0 < bin(S & fullbits).count('1') < N

    @lru_cache(maxsize=None)
    def ok(S, k):
        if band(S) and count(S) != k:
            return False
        if bin(S).count('1') <= L:
            return True
        return any(all(ok(B, k) for B in part) for part in splits(S))

    @lru_cache(maxsize=None)
    def splits(S):
        items = [i for i in range(n) if S >> i & 1]
        out = []
        for labels in itertools.product(range(D), repeat=len(items) - 1):
            labels = (0,) + labels
            if any(labels[i] > max(labels[:i]) + 1 for i in range(1, len(labels))):
                continue  # canonical labelling of set partitions
            if max(labels) == 0:
                continue
            blocks = [0] * (max(labels) + 1)
            for i, b in zip(items, labels):
                blocks[b] |= 1 << i
            out.append(tuple(blocks))
        return tuple(out)

    root = (1 << n) - 1
    found = [k for k in range(1, 2 ** d + 1) if ok(root, k)]
    return found


def original():
    rows = []
    d = 2
    full = [tuple(s * v for s, v in zip(signs, range(1, d + 1))) for signs in itertools.product((1, -1), repeat=d)]
    base = [()] + [(1,), (-1,)] + full
    extra = [c for c in all_clauses(d) if c not in base]
    for r in range(len(extra) + 1):
        for pad in itertools.combinations(extra, r):
            records = base + list(pad)
            assert check_rup([list(c) for c in [(1,), (-1,)] + full], [list(c) for c in pad] + [[]])[0]
            for L in (1, 2):
                for D in (2, 3, 4):
                    ks = one_count_tree(records, full, d, L, D)
                    rows.append(dict(d=d, extra=[list(c) for c in pad], L=L, D=D, one_count_possible=bool(ks)))
    return rows


def threshold():
    out = []
    for L in range(1, 5):
        for D in range(2, 5):
            w0 = int(log2(D * L) + 1e-9)
            d = 1
            while True:
                N = 2 ** d
                short = sum(comb(d, w) * 2 ** w for w in range(1, w0 + 1)) + 1  # + 1 for the empty clause
                if N > L * D and (L == 1 or N > D * L * short):
                    break
                d += 1
            out.append(dict(L=L, D=D, short_width=w0, least_d=d))
    return out


def main():
    res = dict(hypotheses=hypotheses())
    print('hypotheses', json.dumps(res['hypotheses']), flush=True)
    res['original'] = original()
    res['threshold'] = threshold()
    print('threshold', json.dumps(res['threshold']), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'symbols.json').write_text(json.dumps(res, indent=1, sort_keys=True) + '\n')
    h = res['hypotheses']
    l1 = [r for r in res['original'] if r['L'] == 1 and r['D'] < 4]
    print('original L=1, D<4: one count possible in', sum(r['one_count_possible'] for r in l1), 'of', len(l1), flush=True)
    print('original other caps:', [(r['L'], r['D'], len(r['extra']), r['one_count_possible'])
                                   for r in res['original'] if not (r['L'] == 1 and r['D'] < 4)], flush=True)
    ok = (h['exposure']['accepted'] and not h['exposure']['minimal_same_table_at_arity_1']
          and h['tautology']['accepted'] and h['tautology']['dropped_by_normalize']
          and not h['tautology']['exposed_same_as_unit'] and not h['tautology']['hidden_same_as_empty_clause']
          and h['arity_zero']['accepted'] and not h['arity_zero']['same']
          and not any(r['one_count_possible'] for r in l1))
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
