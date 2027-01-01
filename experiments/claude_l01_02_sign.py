"""L01-02: can an unrooted signed table isomorphism defeat recovery of the named sign? (Morning review, Section 4.)

First readings at small size (x = 1 with true literal beta, one private position p = 2, N = 2, M = 3): a core block
(every nonempty set of records of width <= 2 on {x, p} satisfied by x = beta, p true, plus blocks on p alone, where x
is only the free temporary boundary) joined with a short probe (-beta v M tags) and a long probe (beta v 2M tags), all
positions visible. The full tables are compared by the unrooted N29-09 class of the K28 table, so an isomorphism may
mix tags, core coordinates and x arbitrarily.

  * recovery: for every pair of core blocks, equal decorated classes iff the core tables are equal under a signed
    bijection fixing x with its sign (rooted), at both signs; mutual implication (x <-> p) and inconsistent inputs are
    part of the pool and of the tables;
  * both polarities: the same comparison with only the short probe, and with only the long probe; a pair with equal
    decorated classes but different rooted core classes shows that polarity alone does not recover the sign.

Writes experiments/results/l01-02-sign/sign.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab
from experiments.claude_n29_09_biip import cid

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/l01-02-sign'
M, P = 3, 2


def pool(beta):
    recs = []
    for w in (1, 2):
        for S in itertools.combinations((1, P), w):
            for sg in itertools.product((1, -1), repeat=w):
                c = tuple(sorted((s * v for s, v in zip(sg, S)), key=abs))
                if any(l == beta or l == P for l in c):
                    recs.append(c)
    return recs


def core_blocks(beta):
    rs = pool(beta)
    return [list(b) for k in range(1, len(rs) + 1) for b in itertools.combinations(rs, k)]


def rooted_key(blk, beta):
    xs = sorted({abs(l) for c in blk for l in c} | {1})
    best = None
    for s in (1, -1):                                       # signed bijections fixing x: p -> p or p -> -p
        b = [tuple(sorted(((P * s if l == P else -P * s if l == -P else l) for l in c), key=abs)) for c in blk]
        t = tab(b, xs)
        best = t if best is None or repr(t) < repr(best) else best
    return best


def decorated(blk, beta, which):
    short = list(range(10, 10 + M))
    long_ = list(range(20, 20 + 2 * M))
    cl = []
    if 'short' in which:
        cl.append(tuple([-beta] + short))
    if 'long' in which:
        cl.append(tuple([beta] + long_))
    R = list(blk) + cl
    xs = sorted({abs(l) for c in R for l in c} | {1})
    return cid(tab(R, xs), xs)


def main():
    data, ok = {}, True
    for beta in (1, -1):
        bs = core_blocks(beta)
        rk = [rooted_key(b, beta) for b in bs]
        for which in (('short', 'long'), ('short',), ('long',)):
            dk = [decorated(b, beta, which) for b in bs]
            agree = merged = split = 0
            example = None
            for i, j in itertools.combinations(range(len(bs)), 2):
                r, d = rk[i] == rk[j], dk[i] == dk[j]
                agree += r == d
                if d and not r:
                    merged += 1
                    if example is None:
                        example = [bs[i], bs[j]]
                split += r and not d
            key = f'beta{beta}_{"+".join(which)}'
            data[key] = dict(blocks=len(bs), rooted_classes=len({repr(k) for k in rk}), decorated_classes=len(set(dk)),
                             pairs=len(bs) * (len(bs) - 1) // 2, agree=agree, merged_despite_rooted_difference=merged,
                             split_despite_rooted_equality=split,
                             example=[[list(c) for c in e] for e in example] if example else None)
            print(key, {k: v for k, v in data[key].items() if k != 'example'}, flush=True)
            if which == ('short', 'long'):
                ok &= merged == 0 and split == 0
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'sign.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
