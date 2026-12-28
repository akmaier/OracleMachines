"""L28-08: the UNSAT spectrum {1, 3} under binary joins with leaf cap L.

Theorem (short-clause count, after the 08:00 review). Let D = 2 and let F be an unsatisfiable original on n
variables. Every prefix containing the full cube on all n variables has b >= 2 at leaf cap L once
    short(n, L) = 1 + sum_{i=1}^{s} 2^i C(n, i) < 2^n / L,   s = floor(log2(2L)),
and adding both units on one variable gives b <= 2. So 2 is in the spectrum whenever n >= n0(L).

This module tabulates n0(L) for L = 1..64 and checks that the inequality holds for every n >= n0(L) up to n0 + 64
(the left side is polynomial in n, the right exponential).

Writes experiments/results/l28-08-thresholds/thresholds.json.
"""
import json
import sys
from math import comb
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/l28-08-thresholds'


def short(n, L):
    s = (2 * L).bit_length() - 1
    return 1 + sum(2 ** i * comb(n, i) for i in range(1, min(s, n) + 1))


def holds(n, L):
    return short(n, L) * L < 2 ** n and 2 ** n > 2 * L


def n0(L):
    n = 1
    while not holds(n, L):
        n += 1
    return n


def main():
    rows = []
    ok = True
    for L in range(1, 65):
        m = n0(L)
        ok &= all(holds(n, L) for n in range(m, m + 65))
        rows.append(dict(L=L, s=(2 * L).bit_length() - 1, n0=m, short_at_n0=short(m, L), cube_at_n0=2 ** m))
    print([(r['L'], r['n0']) for r in rows[:8]], rows[-1]['n0'], flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'thresholds.json').write_text(json.dumps(dict(rows=rows), indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
