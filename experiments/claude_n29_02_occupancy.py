"""N29-02: audit of the occupancy lemma of the dawn review (section 2) for leaves of up to L records.

Checks, independent of the dawn script (supports rebuilt from the text):
  * antichain: for the stated (n, m) the supports S_j (m < j < n) are pairwise incomparable, and so are the chain
    supports X_j against every S_k; both contain x1 and only S_j contains t;
  * displacement counts: with E = n + q + (n - 1 - m) exceptional records (units and chain clauses), each sharing a
    leaf with at most L - 1 others, C - 1 > (L - 1) E (an ordinary record of every width lies in a clean leaf) and
    B > (L - 1)(n + q + (n - 1 - m) C) (some leaf holds full records only), on the 30 cap pairs and the L = D = 3 example;
    the margins and the least violating L for the stated sizes;
  * the shortest-width invariant on actual tables: a miniature with n = 7, intermediate supports of widths 4, 5, 6
    containing x1 and t, and the full width 7; random clean leaves of 1 to 3 records, fully exposed. For each:
    mu = least number of assigned positions with a conflict or a new force equals the shortest width minus one;
    mu is unchanged under a random signed relabelling of the table; a leaf mixing widths has arity above its
    shortest width; a single-support leaf forces nothing on empty input and conflicts on exactly as many total
    inputs as it has records;
  * mixed leaves (with a unit or a chain clause): mu = 0 with a unit; with a chain clause the arity still exceeds
    the shortest width, so admitting chain clauses into clean leaves would not change the descent.

Writes experiments/results/n29-02-occupancy/occupancy.json.
"""
import itertools
import json
import random
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab
from experiments.claude_g27_01_types import relabel

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n29-02-occupancy'


def supports(n, m):
    """Section 2: x1 = 0, t = n - 1, markers 1..r-1, pairs (r + 2i, r + 2i + 1), filler from 3r (zero-based)."""
    r = (n - 1).bit_length()
    S = {}
    for j in range(m + 1, n):
        if j <= n - r:
            s = {0, n - 1} | set(range(1, r)) | {r + 2 * i + (j >> i & 1) for i in range(r)}
            s |= set(range(3 * r, 3 * r + j - (2 * r + 1)))
        else:
            i = n - j
            s = set(range(n)) - {i} - set(range(r, r + i - 1))
        S[j] = frozenset(s)
    return S


def antichain(n, m):
    S = supports(n, m)
    X = {j: frozenset(range(j)) for j in S}
    ok = all(len(S[j]) == j and {0, n - 1} <= S[j] for j in S)
    ok &= all(not S[j] <= S[k] for j in S for k in S if j != k)
    ok &= all(not X[j] <= S[k] and not S[k] <= X[j] for j in S for k in S)
    return dict(n=n, m=m, supports=len(S), ok=ok)


def counts(n, m, L, D, q):
    r = (n - 1).bit_length()
    C, B = 4 * L * n, 8 * L * L * n * n
    exc = n + q + (n - 1 - m)
    ok = n >= 3 * r + 1 and m >= max(L, 3, 2 * r) and m + 2 < n and 2 ** (m - 1) >= C
    clean = C - 1 - (L - 1) * exc
    pure = B - (L - 1) * (n + q + (n - 1 - m) * C)
    return dict(L=L, D=D, n=n, m=m, q=q, clean_margin=clean, pure_margin=pure, ok=ok and clean > 0 and pure > 0)


def mu(t, w):
    best = None
    for a, v in zip(itertools.product((-1, 0, 1), repeat=w), t):
        if v is None or v:
            k = sum(1 for s in a if s)
            best = k if best is None or k < best else best
    return best


def miniature(seed=0, count=400):
    S = {4: (1, 2, 3, 7), 5: (1, 2, 4, 5, 7), 6: (1, 3, 4, 5, 6, 7), 7: tuple(range(1, 8))}
    recs = []
    for j, s in S.items():
        free = [v for v in s if v not in (1, 7)] if j < 7 else [v for v in s if v != 1]
        for sg in itertools.product((1, -1), repeat=len(free)):
            d = dict(zip(free, sg))
            recs.append(tuple(sorted((v * d.get(v, 1) for v in s), key=abs)))
    rng = random.Random(seed)
    rows, ok = 0, True
    for _ in range(count):
        leaf = rng.sample(recs, rng.randint(1, 3))
        xs = sorted({abs(l) for c in leaf for l in c})
        t = tab(leaf, xs)
        wmin = min(len(c) for c in leaf)
        m_ = mu(t, len(xs))
        ok &= m_ == wmin - 1
        perm = rng.sample(range(1, len(xs) + 1), len(xs))
        sigma = {}
        for x, y in zip(xs, perm):
            s = rng.choice((1, -1))
            sigma[x], sigma[-x] = s * y, -s * y
        ok &= mu(relabel(t, xs, sigma)[0], len(xs)) == m_
        if len({len(c) for c in leaf}) > 1:
            ok &= len(xs) > wmin
        if len({frozenset(abs(l) for l in c) for c in leaf}) == 1:
            total = [v for a, v in zip(itertools.product((-1, 0, 1), repeat=len(xs)), t) if all(a)]
            ok &= t[(3 ** len(xs) - 1) // 2] == () and sum(v is None for v in total) == len(set(leaf))
        rows += 1
    unit_leaf = [recs[0], (2,)]
    xs = sorted({abs(l) for c in unit_leaf for l in c})
    unit_mu = mu(tab(unit_leaf, xs), len(xs))
    chain = (1, -2, -3, -4, -5)
    chain_leaf = [chain, recs[0]]
    xs = sorted({abs(l) for c in chain_leaf for l in c})
    chain_ok = len(xs) > min(len(c) for c in chain_leaf) and mu(tab(chain_leaf, xs), len(xs)) == 3
    return dict(records=len(recs), leaves=rows, ok=ok, unit_leaf_mu=unit_mu, chain_leaf_arity_exceeds=chain_ok)


def main():
    grid = []
    for L in range(1, 7):
        for D in range(2, 7):
            m = 32
            grid.append(counts(2 * (D * D * m + 2 * D), m, L, D, 1))
    example = counts(336, 18, 3, 3, 1)
    anti = [antichain(336, 18)] + [antichain(g['n'], g['m']) for g in grid[:2]]
    least = None
    for L in range(1, 200):
        if not counts(336, 18, L, 3, 1)['ok']:
            least = L
            break
    mini = miniature()
    out = dict(grid=len(grid), grid_ok=all(g['ok'] for g in grid), example=example, antichains=anti,
               least_failing_L_at_336_18=least, miniature=mini,
               min_margins=dict(clean=min(g['clean_margin'] for g in grid), pure=min(g['pure_margin'] for g in grid)))
    print(json.dumps(out), flush=True)
    ok = out['grid_ok'] and example['ok'] and all(a['ok'] for a in anti) and mini['ok']
    ok &= mini['unit_leaf_mu'] == 0 and mini['chain_leaf_arity_exceeds']
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'occupancy.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
