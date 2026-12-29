"""N29-06: a smaller original with the mixed spectrum {1, 2} at L = D = 3.

  * exact occupancy sizes: the dawn section 4 construction with the multiplicities replaced by the least values the
    occupancy lemma needs (N29-02): C = (L-1)(2n + q - 1 - m) + 2 records per intermediate width and
    B = max(n, (L-1)(n + q + (n-1-m) C) + 1) full records; every other hypothesis of sections 2-4 rechecked with these values
    (m >= max(L, 3, 2r), n >= 3r + 1, m + 2 < n, 2^(m-1) >= C, n <= B <= 1 + 2^(n-2), n/2 >= D^2 m + 2D,
    n/2 - 1 > L, windows, antichain of supports); record counts against the dawn values, for L = D = 3 and the 30 cap
    pairs of the dawn grid with their least admissible m;
  * the three-variable census at (3, 3): every set of full clauses on x1, x2, x3 up to signed permutation, every
    model; the spectrum is a single value for every set, and the cube minus one point (7 clauses) is the only one
    with b = 2 (exact K28-03 search).

Writes experiments/results/n29-06-small/small.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import options
from experiments.claude_k28_03_caps import dpc
from experiments.claude_l28_05_glue import models, completed
from experiments.claude_n29_02_occupancy import antichain

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n29-06-small'


def sizes(L, D, m, q=1):
    n = 2 * (D * D * m + 2 * D)
    r = (n - 1).bit_length()
    C = (L - 1) * (2 * n + q - 1 - m) + 2
    B = max(n, (L - 1) * (n + q + (n - 1 - m) * C) + 1)
    a, wins = m + 1, []
    for _ in range(q + 1):
        h = D * (a - 1)
        wins.append((a, h))
        a = h + q + 2
    hyp = dict(m=m >= max(L, 3, 2 * r), n=n >= 3 * r + 1 and m + 2 < n, signs=2 ** (m - 1) >= C,
               full=max(n, 1) <= B <= 1 + 2 ** (n - 2), windows=2 * wins[-1][1] <= n, lower=n // 2 - 1 > L,
               clean=C - 1 > (L - 1) * (2 * n + q - 1 - m), pure=B > (L - 1) * (n + q + (n - 1 - m) * C))
    dawn = (n - 1 - m) * 4 * L * n + 8 * L * L * n * n
    return dict(L=L, D=D, m=m, n=n, C=C, B=B, nonunits=(n - 1 - m) * C + B, dawn_nonunits=dawn,
                units=n + q, windows=wins, ok=all(hyp.values()), hypotheses=hyp)


def least(L, D):
    m = max(L, 3)
    while not sizes(L, D, m)['ok']:
        m += 1
    return sizes(L, D, m)


def b33(R):
    R = sorted(set(map(tuple, R)))
    o = options(R)
    return next(c for c in (1, 2, 3, 4) if dpc(R, c, o, 3, 3))


def census():
    pts = list(itertools.product((1, -1), repeat=3))
    full = [tuple(-s * (i + 1) for i, s in enumerate(p)) for p in pts]
    syms = [(p, s) for p in itertools.permutations(range(3)) for s in itertools.product((1, -1), repeat=3)]
    img = lambda c, p, s: tuple(sorted((s[p[abs(l) - 1]] * (1 if l > 0 else -1) * (p[abs(l) - 1] + 1) for l in c), key=abs))
    seen, rows = set(), []
    for k in range(1, 8):
        for F in itertools.combinations(full, k):
            key = min(tuple(sorted(img(c, *g) for c in F)) for g in syms)
            if key in seen:
                continue
            seen.add(key)
            rows.append(dict(clauses=k, spectrum=sorted({b33(completed(list(F), a)) for a in models(list(F))})))
    return dict(classes=len(rows), mixed=sum(len(r['spectrum']) > 1 for r in rows),
                b2=[r['clauses'] for r in rows if 2 in r['spectrum']])


def main():
    main33 = sizes(3, 3, 18)
    grid = [least(L, D) for L in range(1, 7) for D in range(2, 7)]
    anti = antichain(main33['n'], main33['m'])
    cen = census()
    out = dict(L3D3=main33, antichain=anti, grid=[{k: g[k] for k in ('L', 'D', 'm', 'n', 'nonunits', 'dawn_nonunits')}
                                                 for g in grid], census=cen)
    print(json.dumps(dict(L3D3={k: main33[k] for k in ('C', 'B', 'nonunits', 'dawn_nonunits', 'ok')}, census=cen)), flush=True)
    ok = main33['ok'] and anti['ok'] and all(g['ok'] for g in grid)
    ok &= cen['mixed'] == 0 and cen['b2'] == [7]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'small.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
