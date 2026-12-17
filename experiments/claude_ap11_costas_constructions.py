"""AP11: SAT recovery for AO11's missed Costas members (orders 14, 15, 16) by algebraic constructions.
  Welch W1 (p prime, g a primitive root): pi(i) = g^(i+1) mod p, i = 0..p-2 -> order p - 1 (16 from p = 17); removing the
          corner dot (row 0 maps to value 1 for the exponent start i = 0: g^0 = 1) gives order p - 2 (15).
  Lempel-Golomb G2 (q a prime power, alpha a primitive element of GF(q)): pi(i) = j iff alpha^i + alpha^j = 1,
          i, j = 1..q-2 -> order q - 2 (14 from q = 16, GF(16) = GF(2)[x] / (x^4 + x + 1), alpha = x).
Each permutation is checked for the Costas property, written as a full model of AN4's encoding (x(i, v) = pi(i) = v;
occurrence variables z(i, dx, dy) true iff the pair (i, i + dx) realizes displacement dy, allocated exactly as AN4's
costas() allocates them), checked on every canonical clause and, through AC17.blind (AO11's seed), on AO11's blinded
plain sources (sha256 = manifest).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ap11_costas_constructions
Written by Opus (Claude Opus 5.5) for todo.md task AP11.
"""
from itertools import combinations
import hashlib
import json
import os
from pathlib import Path
import random
import time

OUT = Path('experiments/results/ap11-costas-constructions')


def is_costas(pi):
    n = len(pi)
    d = [(j - i, pi[j] - pi[i]) for i, j in combinations(range(n), 2)]
    return sorted(pi) == list(range(n)) and len(set(d)) == len(d)


def welch(p):
    g = next(g for g in range(2, p) if len({pow(g, k, p) for k in range(p - 1)}) == p - 1)
    return [pow(g, i, p) - 1 for i in range(p - 1)], g          # values 0..p-2; pi(0) = 0 is the corner


def gf16():
    exp, x = [], 1
    for _ in range(15):
        exp.append(x)
        x <<= 1
        if x & 16:
            x ^= 0b10011                                       # x^4 = x + 1
    log = {v: i for i, v in enumerate(exp)}
    return exp, log


def lempel_golomb16():
    exp, log = gf16()
    pi = []
    for i in range(1, 15):
        t = exp[i] ^ 1                                         # alpha^j = 1 + alpha^i
        pi.append(log[t] - 1)
    return pi


def model(n, pi):
    x = lambda i, v: i * n + v + 1
    val = {x(i, v): pi[i] == v for i in range(n) for v in range(n)}
    top = n * n
    for dx in range(1, n):
        for dy in range(-(n - 1), n):
            if dy == 0:
                continue
            for i in range(n - dx):
                if not [v for v in range(n) if 0 <= v + dy < n]:
                    continue
                top += 1
                val[top] = pi[i + dx] - pi[i] == dy
    return val


def main():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_an4_costas as AN4
    OUT.mkdir(parents=True, exist_ok=True)
    man = {m['canonical_sha256']: m for m in json.loads(Path('experiments/results/ao11-costas/manifest.json').read_text())}
    w17, g = welch(17)
    cons = {16: ('Welch W1, p = 17, g = %d' % g, w17),
            15: ('Welch W1 minus corner, p = 17', [v - 1 for v in w17[1:]]),
            14: ('Lempel-Golomb, GF(16)', lempel_golomb16())}
    rows = []
    for n, (how, pi) in sorted(cons.items()):
        t0 = time.process_time()
        ok_c = is_costas(pi)
        val = model(n, pi)
        cnf = AN4.costas(n)
        canon = all(any(val[abs(l)] == (l > 0) for l in c) for c in cnf)
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        seed = f'ao11:blind:{ch}'
        b = AC17.blind(cnf, seed)
        rng = random.Random(seed)
        nv = max(abs(l) for c in cnf for l in c)
        perm = list(range(1, nv + 1))
        rng.shuffle(perm)
        sg = {v: rng.choice((1, -1)) for v in range(1, nv + 1)}
        bv = {perm[v - 1]: (val[v] if sg[v] == 1 else not val[v]) for v in range(1, nv + 1)}
        blind_ok = all(any(bv[abs(l)] == (l > 0) for l in c) for c in b)
        m = man[ch]
        rows.append(dict(n=n, construction=how, permutation=pi, costas=ok_c, model_canonical_ok=canon, source=m['name'],
                         manifest_match=hashlib.sha256(AC17.dimacs(b)).hexdigest() == m['sha256'], model_blinded_ok=blind_ok,
                         cpu=round(time.process_time() - t0, 3)))
        print(json.dumps(rows[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    main()
