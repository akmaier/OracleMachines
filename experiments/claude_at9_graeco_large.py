"""AT9: AS4 continuation -- Graeco-Latin orders 8 and 9 (SAT members) through the frozen union, and the order-6 gap.
GENERATOR, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN.
Instances (seed 'at9:<n>:<k>', k = 0, 1): an orthogonal pair -- order 8: (r xor c, 2r xor c) over GF(8) with
x^3 + x + 1; order 9: (r + c, 2r + c) mod 9 -- scrambled by seeded row, column and two symbol permutations, n seeded
cells given (AS4's procedure and encoding, AS4.encode). 4 sources, all SAT by construction.
Blinding as AC17 (seed 'at9:blind:' + canonical hash); AG6's uniqueness check; manifest committed before evaluation.
Arm: the frozen union v7k23, one 10 s CPU clock per source, v11 replay (AQ4.evaluate).
Order-6 gap ('gap' command): V89 on AS4's order-6 no-pair source (canonical) in a 3,600 s slice; outcome and CPU.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_at9_graeco_large generate WORK | evaluate WORK | gap
Written by Opus (Claude Opus 5.5) for todo.md task AT9.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/at9-graeco-large')


def gf8mul(a, b):
    r = 0
    for i in range(3):
        if b >> i & 1:
            r ^= a << i
    for i in (4, 3):
        if r >> i & 1:
            r ^= 0b1011 << (i - 3)
    return r


def pair(n, rng):
    if n == 8:
        A = [[r ^ c for c in range(n)] for r in range(n)]
        B = [[gf8mul(2, r) ^ c for c in range(n)] for r in range(n)]
    else:
        A = [[(r + c) % n for c in range(n)] for r in range(n)]
        B = [[(2 * r + c) % n for c in range(n)] for r in range(n)]
    pr, pc, pa, pb = (rng.sample(range(n), n) for _ in range(4))
    A = [[pa[A[pr[r]][pc[c]]] for c in range(n)] for r in range(n)]
    B = [[pb[B[pr[r]][pc[c]]] for c in range(n)] for r in range(n)]
    assert len({(A[r][c], B[r][c]) for r in range(n) for c in range(n)}) == n * n
    return A, B


def instances():
    import experiments.claude_as4_graeco_latin as AS4
    for n in (8, 9):
        for k in (0, 1):
            rng = random.Random(f'at9:{n}:{k}')
            A, B = pair(n, rng)
            cells = rng.sample([(r, c) for r in range(n) for c in range(n)], n)
            yield dict(n=n, k=k, kind='givens', truth=True, givens=n), AS4.encode(n, {p: (A[p[0]][p[1]], B[p[0]][p[1]]) for p in cells})


def generate(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ag6_presentation_audit as AG6
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    items = list(instances())
    AG6.uniqueness_check(((m['n'], m['k'], m['kind']), cnf) for m, cnf in items)
    man = []
    for m, cnf in items:
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        raw = AC17.dimacs(AC17.blind(cnf, f'at9:blind:{ch}'))
        h = hashlib.sha256(raw).hexdigest()
        (d / f'{h[:16]}.cnf').write_bytes(raw)
        man.append(dict(name=h[:16], sha256=h, canonical_sha256=ch, n_clauses=len(cnf), **m))
        print(m, len(cnf), flush=True)
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1))


def evaluate(work):
    import experiments.claude_aq4_skyscrapers as AQ4
    AQ4.OUT = OUT
    AQ4.evaluate(work)


def gap():
    import experiments.claude_as4_graeco_latin as AS4
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    cnf = AS4.encode(6, {})
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf], Counter()), 3600.0)
    except V93.Slice:
        r = None
    out = dict(clauses=len(cnf), result=r[0] if r else 'timeout', cpu=round(time.process_time() - t, 1))
    (OUT / 'gap.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out))


if __name__ == '__main__':
    {'generate': generate, 'evaluate': evaluate, 'gap': lambda *a: gap()}[sys.argv[1]](*sys.argv[2:])
