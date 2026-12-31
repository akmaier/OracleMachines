"""W31-03: is the finite test necessary? (December 31 evening review, Section 3, necessity.)

Packet decoration, checked on small cores (written here, independent of the review's boundary check): x = 1 oriented
true, core positions {x}, {x, p} (p = 2) or {x, p, r} (r = 3); n = number of core positions. A packet is 2n clones z with (-x v z),
(x v -z) and n guards y with (-x v y); k packets per node. Blocks: every nonempty set of records from
(x v p), (x v -p), (-x v p), (x), (p) (all satisfied by the positive marks), plus the one-position block (x); for
three positions every set from (x v p v r), (x v -p), (-x v r), (p v -r), (x), (p), (r) with full support and at most two
records (n = 3, k = 1: 3 + 6 + 3 = 12 decorated positions).
  * full tables (K28 `tab`) of the decorated block on all its positions; unrooted classes (N29-09 `cid`) of the
    decorated tables must coincide exactly when the core tables are equal under a signed bijection fixing x with its
    sign (the rooted class), for every pair of blocks on the same support, with k = 1, and with k = 2 for n = 1;
  * clone symmetry: exchanging x with any clone (unsigned) and any two guards leaves the decorated table unchanged;
  * orientation: the singleton input x true succeeds and forces at least 3kn outputs; x false conflicts or forces
    at most 2kn + n - 1;
  * projection back: for every pair with equal decorated class, the core tables agree on all partial inputs at once
    under the rooted map (identity or p -> -p);
  * forced variables and coincident classes: blocks whose empty input forces a non-boundary core position, and pairs equal as unrooted core
    classes but different as rooted ones, are counted and must still be separated.

Writes experiments/results/w31-03-packets/packets.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab
from experiments.claude_n29_09_biip import cid

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/w31-03-packets'
POOL = [(1, 2), (1, -2), (-1, 2), (1,), (2,)]
POOL3 = [(1, 2, 3), (1, -2), (-1, 3), (2, -3), (1,), (2,), (3,)]


def packet(n, k, start):
    start = max(start, n + 2)
    recs, clones, guards = [], [], []
    v = start
    for _ in range(k):
        for _ in range(2 * n):
            recs += [(-1, v), (1, -v)]
            clones.append(v)
            v += 1
        for _ in range(n):
            recs.append((-1, v))
            guards.append(v)
            v += 1
    return recs, clones, guards


def inputs(xs):
    return list(itertools.product((-1, 0, 1), repeat=len(xs)))


def as_dict(t, xs):
    return dict(zip(inputs(xs), t))


def rooted_equal(b1, b2, xs):
    """Core tables equal under a signed bijection of the core fixing x with its sign."""
    t1 = tab(b1, xs)
    rest = [v for v in xs if v != 1]
    for perm in itertools.permutations(rest):
        for sg in itertools.product((1, -1), repeat=len(rest)):
            sig = {1: 1}
            sig.update({v: s * w for v, w, s in zip(rest, perm, sg)})
            b2r = [tuple(sorted((sig[abs(l)] if l > 0 else -sig[abs(l)] for l in c), key=abs)) for c in b2]
            if tab(b2r, xs) == t1:
                return True
    return False


def decorated(block, n, k):
    recs, clones, guards = packet(n, k, 3)
    xs = sorted({abs(l) for c in block for l in c} | set(clones) | set(guards))
    return list(block) + recs, xs, clones, guards


def symmetry_ok(block, n, k):
    R, xs, clones, guards = decorated(block, n, k)
    t = tab(R, xs)
    ok = True
    for z in clones[:2] + guards[:1]:
        pair = (1, z) if z in clones else (guards[0], guards[-1])
        if pair[0] == pair[1]:
            continue
        sw = {pair[0]: pair[1], pair[1]: pair[0]}
        R2 = [tuple(sorted(((sw.get(abs(l), abs(l))) * (1 if l > 0 else -1) for l in c), key=abs)) for c in R]
        ok &= tab(R2, xs) == t
    return ok


def orientation_ok(block, n, k):
    R, xs, clones, guards = decorated(block, n, k)
    d = as_dict(tab(R, xs), xs)
    i = xs.index(1)
    pos = tuple(1 if j == i else 0 for j in range(len(xs)))
    neg = tuple(-1 if j == i else 0 for j in range(len(xs)))
    tp, tn = d[pos], d[neg]
    return tp is not None and len(tp) >= 3 * k * n and (tn is None or len(tn) <= 2 * k * n + n - 1)


def run(n, k):
    pool = POOL3 if n == 3 else POOL
    xs_core = list(range(1, n + 1))
    sizes = range(1, 3) if n == 3 else range(1, len(pool) + 1)       # three positions: blocks of at most two records
    blocks = [list(b) for m in sizes for b in itertools.combinations(pool, m)
              if {abs(l) for c in b for l in c} == set(xs_core)]
    if n == 1:
        blocks = [[(1,)]]
    dec = []
    for b in blocks:
        R, xs, _, _ = decorated(b, n, k)
        dec.append(cid(tab(R, xs), xs))
    agree = disagree = coincident = coincident_separated = forced = 0
    for i, j in itertools.combinations(range(len(blocks)), 2):
        r = rooted_equal(blocks[i], blocks[j], xs_core)
        d = dec[i] == dec[j]
        agree += r == d
        disagree += r != d
        u = cid(tab(blocks[i], xs_core), xs_core) == cid(tab(blocks[j], xs_core), xs_core)
        if u and not r:
            coincident += 1
            coincident_separated += not d
    for b in blocks:
        e = as_dict(tab(b, xs_core), xs_core)[tuple(0 for _ in xs_core)]
        forced += e is not None and any(abs(l) != 1 for l in e)
    sym = all(symmetry_ok(b, n, k) for b in blocks)
    ori = all(orientation_ok(b, n, k) for b in blocks)
    rooted = len({min(i2 for i2 in range(len(blocks)) if rooted_equal(blocks[i2], blocks[i1], xs_core))
                  for i1 in range(len(blocks))})
    return dict(n=n, k=k, blocks=len(blocks), rooted_classes=rooted, decorated_classes=len(set(dec)),
                pairs=agree + disagree, agree=agree, disagree=disagree,
                coincident_unrooted_pairs=coincident, coincident_separated=coincident_separated,
                blocks_forcing_p=forced, clone_symmetry=sym, orientation=ori)


def main():
    data, ok = {}, True
    for n, k in ((2, 1), (1, 1), (1, 2), (3, 1)):
        r = run(n, k)
        data[f'n{n}_k{k}'] = r
        print(r, flush=True)
        ok &= r['disagree'] == 0 and r['clone_symmetry'] and r['orientation']
        ok &= r['coincident_separated'] == r['coincident_unrooted_pairs']
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'packets.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
