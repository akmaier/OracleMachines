"""N29-05: the parity switches of the dawn review, section 5.

A fragment is given by its change sets (the positions of A turned positive); every record has the full support and
contains positive x1, so the sign pattern of a record on named coordinates Q is its change set intersected with Q.

  * trade lemma, d = 2..7: for one block of d pairs, the two parity classes of endpoint choices agree on every named
    projection of size <= d - 1 (counted with the change-set size); every full endpoint choice (2^d projections of
    size d) separates them by exactly one record;
  * several blocks with shared low positions (d = 2, 3; u1 = 6 low positions, g = 4 blocks whose low d-sets overlap,
    a common fill): over every pattern of switched blocks, the change sets form a set (no repeats, none empty, block
    sets distinct from singletons and fill); every named count of order <= s = d - 1 agrees; at order d every switched
    block is detected by its own projections with difference exactly 1, whatever the other blocks do (no
    cancellation); the coordinate-symmetric counts (sum over all named sets of one size) agree at every order;
  * cuts (fragments): every nonempty change touches H_i; the singletons of H_1 and the high blocks inside H_i are
    pairwise disjoint changes of the fragment, u1 + (blocks inside) of them;
  * capacity: for s = 1..3, L = 1..4, D = 2..4 and k = 2 the least m (a multiple of d with m >= 2 R_1 + 1, m >= L)
    meeting C(u1, d) >= g and 0 <= B - 1 - u1 - g 2^(d-1) <= 2^u1 - sum_{j<=d} C(u1, j); the dawn example
    L = 3, D = 2, s = 1, m = 256 meets them.

Writes experiments/results/n29-05-parity/parity.json.
"""
import itertools
import json
import sys
from collections import Counter
from math import comb
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n29-05-parity'


def block_sets(low, high, inside):
    """Change sets of one block: one endpoint per pair, parity of selected high endpoints = d (inside) or d + 1."""
    d = len(low)
    out = []
    for pick in itertools.product((0, 1), repeat=d):
        if (sum(pick) - d) % 2 == (0 if inside else 1):
            out.append(frozenset((low, high)[p][i] for i, p in enumerate(pick)))
    return out


def counts(changes, Q):
    return Counter((len(c), c & Q) for c in changes)


def trade(d):
    low, high = tuple(range(d)), tuple(range(d, 2 * d))
    a, b = block_sets(low, high, True), block_sets(low, high, False)
    pos = range(2 * d)
    agree = all(counts(a, frozenset(Q)) == counts(b, frozenset(Q)) for k in range(d) for Q in itertools.combinations(pos, k))
    full = [frozenset((low, high)[p][i] for i, p in enumerate(pick)) for pick in itertools.product((0, 1), repeat=d)]
    sep = all(abs(sum(c >= Q for c in a) - sum(c >= Q for c in b)) == 1 for Q in full)
    return dict(d=d, per_class=len(a), agree_below_d=agree, full_choices_separate=sep)


def fragment(low_sets, highs, H1, fill, inside):
    ch = [frozenset([x]) for x in H1] + list(fill)
    for i, (lo, hi) in enumerate(zip(low_sets, highs)):
        ch += block_sets(lo, hi, i in inside)
    return ch


def several(d):
    H1 = tuple(range(1, 7))
    low_sets = list(itertools.combinations(H1, d))[:: 3][:4]
    highs = [tuple(range(10 + d * i, 10 + d * (i + 1))) for i in range(4)]
    fill = [frozenset(c) for c in itertools.combinations(H1, d + 1)][:5]
    pos = sorted(set(H1) | {x for h in highs for x in h})
    pats = [frozenset(S) for k in range(5) for S in itertools.combinations(range(4), k)]
    frags = {S: fragment(low_sets, highs, H1, fill, S) for S in pats}
    simple = all(len(set(f)) == len(f) and all(f) for f in frags.values())
    agree = True
    for k in range(d):
        for Q in itertools.combinations(pos, k):
            Q = frozenset(Q)
            ref = counts(frags[pats[0]], Q)
            agree &= all(counts(f, Q) == ref for f in frags.values())
    detect = True
    for S, T in itertools.combinations(pats, 2):
        for i in range(4):
            choices = [frozenset((low_sets[i], highs[i])[p][j] for j, p in enumerate(pick))
                       for pick in itertools.product((0, 1), repeat=d)]
            diffs = {abs(sum(c >= Q for c in frags[S]) - sum(c >= Q for c in frags[T])) for Q in choices}
            detect &= diffs == ({1} if (i in S) != (i in T) else {0})
    sym = True
    for k in range(1, d + 2):
        tot = {S: sum(comb(len(c), k) for c in f) for S, f in frags.items()}
        sym &= len(set(tot.values())) == 1
    cuts = []
    for c in range(5):
        S = frozenset(range(c))
        f = frags[S]
        Hi = set(H1) | {x for i in S for x in highs[i]}
        touch = all(ch & Hi for ch in f)
        fam = [frozenset([x]) for x in H1] + [frozenset(highs[i]) for i in S]
        disjoint = all(not (a & b) for a, b in itertools.combinations(fam, 2)) and all(x in f for x in fam)
        cuts.append(dict(inside=c, touch=touch, disjoint_family=len(fam) if disjoint else None))
    return dict(d=d, patterns=len(pats), records=len(frags[pats[0]]), simple=simple, agree_below_d=agree,
                each_switched_block_detected_at_d=detect, symmetric_counts_agree=sym, cuts=cuts,
                ok=simple and agree and detect and sym and all(x['touch'] and x['disjoint_family'] == 6 + x['inside'] for x in cuts))


def big_ok(u1, d, B, g):
    rest = B - 1 - u1 - g * 2 ** (d - 1)
    if rest < 0:
        return False
    if u1 <= 4096:
        return rest <= 2 ** u1 - sum(comb(u1, j) for j in range(d + 1))
    return rest.bit_length() + 1 < u1 - d * (u1 + 1).bit_length()


def capacity(s, L, D, m=None):
    d = s + 1
    R1 = d * D
    R2 = 2 * d * D ** (2 * R1 + 1)

    def ok(m):
        n = (R2 + 2) * m
        u1, u2 = R1 * m, R2 * m
        g = (u2 - u1) // d
        return comb(u1, d) >= g and big_ok(u1, d, 8 * L * L * n * n, g)
    if m is not None:
        return dict(s=s, L=L, D=D, m=m, ok=ok(m))
    lo = max(2 * R1 + 1, L)
    lo += (-lo) % d
    hi = lo
    while not ok(hi):
        hi *= 2
        hi += (-hi) % d
    while hi - lo > d:
        mid = (lo + hi) // 2
        mid -= mid % d
        lo, hi = (lo, mid) if ok(mid) else (mid, hi)
    m = lo if ok(lo) else hi
    return dict(s=s, L=L, D=D, d=d, R=[R1, R2], least_m=m, n_bits=((R2 + 2) * m).bit_length(), ok=ok(m))


def main():
    tr = [trade(d) for d in range(2, 8)]
    sev = [several(2), several(3)]
    caps = [capacity(s, L, D) for s in (1, 2, 3) for L in range(1, 5) for D in (2, 3, 4)]
    example = capacity(1, 3, 2, 256)
    out = dict(trade=tr, several=sev, capacity=caps, dawn_example=example)
    print(json.dumps(dict(trade=tr, several=[{k: v for k, v in x.items() if k != 'cuts'} for x in sev],
                          example=example, caps_ok=all(c['ok'] for c in caps))), flush=True)
    ok = all(t['agree_below_d'] and t['full_choices_separate'] for t in tr) and all(x['ok'] for x in sev)
    ok &= all(c['ok'] for c in caps) and example['ok']
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'parity.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
