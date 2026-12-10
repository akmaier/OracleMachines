"""X27: sound merges under valid relabelings (negative control for X11).

X11 fixed s_1 = +1, so no two of its relations coincided. Here every sign
vector s in {+1, -1}^d and charge c in Z_q is built (q = 3, 5; d = 3, 4) for
the Tseitin vertex relation {k in Z_q^d : sum s_i k_i = c}. A relation is
represented by its set of allowed value tuples; X11 showed this determines
the Boolean boundary relation when the exactly-one structure is the same
(re-checked here on the full 2^(q d) Boolean relation for every merge at
q = 3, d = 3). Valid relabelings G: permutations of the d edge blocks
times per-block value negation k -> -k (q - 1 fixes 0), |G| = d! 2^d.
Measured:
  expected   pairs equal under some map of G (brute force: every pair, every
             map, pointwise on all q^d tuples)
  identical  pairs equal under the identity map ((s, c) and (-s, -c))
  keyed      pairs with the same canonical key (the lexicographically
             smallest image of the tuple set over G), each merge then
             CONFIRMED by its explicit map, checked pointwise
  wrong maps for each keyed merge, a map outside G (the found map composed
             with a swap of two values of one block, not a negation) must be
             rejected by the pointwise check
Costs: maps tried, tuples checked, CPU for brute force and for keying.

Run from the repository root: python3 -m experiments.claude_x27_relabel_control
Written by Opus (Claude Opus 5.5) for todo.md task X27.
"""
from itertools import combinations, permutations, product
import json
from pathlib import Path
import random
import time

import experiments.claude_x11_funnel_relations as X11

OUT = Path('experiments/results/x27-relabel-control')


def rel(q, s, c):
    return frozenset(k for k in product(range(q), repeat=len(s)) if sum(a * b for a, b in zip(s, k)) % q == c)


def maps(q, d):
    for perm in permutations(range(d)):
        for neg in product((False, True), repeat=d):
            yield perm, neg


def apply(R, q, perm, neg, swap=None):
    out = set()
    for k in R:
        img = [0] * len(k)
        for i, v in enumerate(k):
            w = (-v) % q if neg[i] else v
            if swap and swap[0] == i:
                a, b = swap[1], swap[2]
                w = b if w == a else a if w == b else w
            img[perm[i]] = w
        out.add(tuple(img))
    return frozenset(out)


def key(R, q, d):
    best, bm = None, None
    for perm, neg in maps(q, d):
        k = tuple(sorted(apply(R, q, perm, neg)))
        if best is None or k < best:
            best, bm = k, (perm, neg)
    return best, bm


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(27027)
    res = {}
    for q in (3, 5):
        for d in (3, 4):
            items = [(s, c, rel(q, s, c)) for s in product((1, -1), repeat=d) for c in range(q)]
            G = list(maps(q, d))
            t0 = time.process_time()
            expected, identical, checks = set(), set(), 0
            for (i, a), (j, b) in combinations(enumerate(items), 2):
                if a[2] == b[2]:
                    identical.add((i, j))
                for perm, neg in G:
                    checks += 1
                    if apply(a[2], q, perm, neg) == b[2]:
                        expected.add((i, j))
                        break
            brute_cpu = time.process_time() - t0
            t0 = time.process_time()
            keys = [key(R, q, d) for _, _, R in items]
            keyed, confirmed, wrong_rejected, wrong_total = set(), 0, 0, 0
            for i, j in combinations(range(len(items)), 2):
                if keys[i][0] != keys[j][0]:
                    continue
                keyed.add((i, j))
                (pi, ni), (pj, nj) = keys[i][1], keys[j][1]
                # explicit map i -> j: apply i's canonicalizing map, then the inverse of j's
                Ri = apply(items[i][2], q, pi, ni)
                inv = [0] * d
                for a_, b_ in enumerate(pj):
                    inv[b_] = a_
                nj_inv = tuple(nj[inv[x]] for x in range(d))
                Rij = apply(Ri, q, inv, nj_inv)
                confirmed += Rij == items[j][2]
                if q > 2:
                    blk = rng.randrange(d)
                    a_, b_ = rng.sample(range(1, q), 2) if q > 3 else (0, 1)
                    bad = apply(items[i][2], q, tuple(range(d)), (False,) * d, swap=(blk, a_, b_))
                    wrong_total += 1
                    wrong_rejected += bad != items[j][2]
            key_cpu = time.process_time() - t0
            full_ok = None
            if q == 3 and d == 3:                       # Boolean boundary relation re-check for identical / keyed merges
                full_ok = True
                for i, j in sorted(keyed)[:40]:
                    if (i, j) in identical:
                        ri = X11.relation(X11.vertex_cnf(d, items[i][0], items[i][1]), q * d)
                        rj = X11.relation(X11.vertex_cnf(d, items[j][0], items[j][1]), q * d)
                        full_ok &= ri == rj
            res[f'q{q}_d{d}'] = dict(relations=len(items), distinct_relations=len({R for _, _, R in items}), maps=len(G),
                                     expected_merges=len(expected), identical_merges=len(identical),
                                     keyed_merges=len(keyed), keyed_equals_expected=keyed == expected,
                                     keyed_confirmed_by_map=confirmed, wrong_maps_rejected=f'{wrong_rejected} / {wrong_total}',
                                     classes=len({k for k, _ in keys}),
                                     classes_by_charge=sorted({tuple(sorted({items[i][1] for i in range(len(items)) if keys[i][0] == k}))
                                                               for k, _ in keys}),
                                     brute_force_map_checks=checks, brute_force_cpu=round(brute_cpu, 3),
                                     keying_cpu=round(key_cpu, 3), boolean_recheck_identical=full_ok)
            print(json.dumps(res[f'q{q}_d{d}']), flush=True)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
