"""AO3: SAT recovery for AN11's magic-square misses (orders 4, 5) by construction -- the doubly-even pattern for 4 (fill
1..16 row by row, replace the entries on both diagonals of the 4 x 4 block by 17 - value) and the Siamese method for 5
(start in the middle of the top row, move up-right with wrap-around, step down when the cell is taken) -- written as
AN11's model (one-hot cells; per line the partial-sum states actually reached true, all others false; the state
variables allocated exactly as AN11's magic() allocates them), checked on every canonical clause and, through
AC17.blind's signed permutation, on AN11's blinded sources (sha256 = manifest). Order 3 by the Siamese method as well.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ao3_magic_constructions
Written by Opus (Claude Opus 5.5) for todo.md task AO3.
"""
import hashlib
import json
import os
from pathlib import Path
import random
import time

OUT = Path('experiments/results/ao3-magic-constructions')


def siamese(n):
    g = [[0] * n for _ in range(n)]
    r, c = 0, n // 2
    for v in range(1, n * n + 1):
        g[r][c] = v
        nr, nc = (r - 1) % n, (c + 1) % n
        if g[nr][nc]:
            nr, nc = (r + 1) % n, c
        r, c = nr, nc
    return g


def doubly_even(n):
    g = [[r * n + c + 1 for c in range(n)] for r in range(n)]
    for r in range(n):
        for c in range(n):
            if r % 4 == c % 4 or (r % 4) + (c % 4) == 3:
                g[r][c] = n * n + 1 - g[r][c]
    return g


def model(n, g):
    """AN11's variables: x(cell, v) = cell * N + v; partial-sum states allocated as magic() does."""
    N = n * n
    M = n * (N + 1) // 2
    vals = [g[cell // n][cell % n] for cell in range(N)]
    val = {}
    for cell in range(N):
        for v in range(1, N + 1):
            val[cell * N + v] = vals[cell] == v
    top = N * N
    lines = [[r * n + c for c in range(n)] for r in range(n)] + [[r * n + c for r in range(n)] for c in range(n)]
    lines += [[i * n + i for i in range(n)], [i * n + (n - 1 - i) for i in range(n)]]
    for line in lines:
        top += 1
        s = {(0, 0): top}
        reached = {(0, 0)}
        acc = 0
        for k in range(n):
            acc += vals[line[k]]
            reached.add((k + 1, acc))
        for k in range(n):
            for t in range(M + 1):
                if (k, t) not in s:
                    continue
                for v in range(1, N + 1):
                    if t + v <= M and (k + 1, t + v) not in s:
                        top += 1
                        s[(k + 1, t + v)] = top
        for key, var in s.items():
            val[var] = key in reached
    return val


def main():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_an11_magic as AN11
    OUT.mkdir(parents=True, exist_ok=True)
    man = {m['canonical_sha256']: m for m in json.loads(Path('experiments/results/an11-magic/manifest.json').read_text())}
    rows = []
    for n in (3, 4, 5):
        t0 = time.process_time()
        g = doubly_even(n) if n % 4 == 0 else siamese(n)
        val = model(n, g)
        t1 = time.process_time()
        cnf = AN11.magic(n)
        canon = all(any(val.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        seed = f'an11:blind:{ch}'
        b = AC17.blind(cnf, seed)
        rng = random.Random(seed)
        nv = max(abs(l) for c in cnf for l in c)
        perm = list(range(1, nv + 1))
        rng.shuffle(perm)
        sg = {v: rng.choice((1, -1)) for v in range(1, nv + 1)}
        bv = {perm[v - 1]: (val.get(v, False) if sg[v] == 1 else not val.get(v, False)) for v in range(1, nv + 1)}
        blind_ok = all(any(bv[abs(l)] == (l > 0) for l in c) for c in b)
        m = man[ch]
        rows.append(dict(order=n, square=g, construct_cpu=round(t1 - t0, 4), model_canonical_ok=canon, source=m['name'],
                         manifest_match=hashlib.sha256(AC17.dimacs(b)).hexdigest() == m['sha256'], model_blinded_ok=blind_ok,
                         total_cpu=round(time.process_time() - t0, 3)))
        print(json.dumps(rows[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    main()
