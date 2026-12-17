"""AS4: an untouched family -- Graeco-Latin squares (pairs of orthogonal Latin squares) -- against the frozen union.
GENERATOR, TRUTH, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN.

Family (no file in experiments/, research/ or verifier/ mentions Graeco-Latin or orthogonal Latin squares before this
module): two Latin squares A, B of order n such that every pair (A[r][c], B[r][c]) occurs exactly once.
Instances:
  SAT members, n = 3, 4, 5, 7, k = 0, 1 (seed 'as4:<n>:<k>'): a constructed orthogonal pair -- (r + c, 2r + c) mod n for
    odd n, (r xor c, 2r xor c) over GF(4) for n = 4 -- scrambled by seeded row, column and two symbol permutations; n
    seeded cells are given (both their A and B values).
  UNSAT members: n = 2 and n = 6 with no givens (no orthogonal pair exists: Euler for 2, Tarry for 6); n = 4, 5, k = 0, 1:
    the SAT member's givens with one given's A value changed -- givens tried in seeded order, values in increasing
    order, the first change for which an exhaustive search (cells row-major, pairs checked against rows, columns and
    used pairs; at most 5,000,000 nodes, a capped search counts as undecided) finds no completion (or that breaks a
    row / column at once is skipped as trivial); if no A change works (n = 5, k = 0, found before the freeze), a given's
    A and B values are changed together, (v, w) in increasing order, under the same test; if that fails too (n = 5,
    k = 0, found before the freeze), the first given (pairs of givens in seeded order, different row and column) is
    set to another given's pair (A, B), which violates orthogonality (confirmed by the same exhaustive search).
  14 sources. (The A-and-B and repeated-pair fallbacks were added while the node cap was still hit at n = 5; with
  the sound given-pruning in count every n = 4, 5 member is found by a single A change, so they are never used.)
Encoding: a(r, c, v), b(r, c, v) one-hot per cell, each value exactly once per row and column in each square
(at-least-one + pairwise at-most-one); orthogonality: for every pair (v, w) and two cells, not both carry (v, w):
(-a(p, v) v -b(p, w) v -a(q, v) v -b(q, w)); givens as units.
Blinding as AC17 (seed 'as4:blind:' + canonical hash); AG6's uniqueness check; manifest committed before evaluation.
Arm: the frozen union v7k23, one 10 s CPU clock per source, v11 replay (AQ4.evaluate).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_as4_graeco_latin generate WORK | evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task AS4.
"""
from itertools import combinations
import hashlib
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/as4-graeco-latin')
CAP = 5_000_000
GF4 = [[0, 0, 0, 0], [0, 1, 2, 3], [0, 2, 3, 1], [0, 3, 1, 2]]


def pair(n, rng):
    if n == 4:
        A = [[r ^ c for c in range(n)] for r in range(n)]
        B = [[GF4[2][r] ^ c for c in range(n)] for r in range(n)]
    else:
        A = [[(r + c) % n for c in range(n)] for r in range(n)]
        B = [[(2 * r + c) % n for c in range(n)] for r in range(n)]
    pr, pc, pa, pb = (rng.sample(range(n), n) for _ in range(4))
    A = [[pa[A[pr[r]][pc[c]]] for c in range(n)] for r in range(n)]
    B = [[pb[B[pr[r]][pc[c]]] for c in range(n)] for r in range(n)]
    assert len({(A[r][c], B[r][c]) for r in range(n) for c in range(n)}) == n * n
    return A, B


def count(n, givens, limit=1):
    """completions up to limit, or None if the node cap was hit. givens: {(r, c): (a, b)}. Givens that clash with each
    other (same pair; same row or column and an equal value) give 0 at once; a non-given cell may not take a given's
    pair or a value given in its row / column (sound pruning)."""
    gl = list(givens.items())
    for (p, x), (q, y) in combinations(gl, 2):          # givens that clash with each other: no completion
        if x == y or ((p[0] == q[0] or p[1] == q[1]) and (x[0] == y[0] or x[1] == y[1])):
            return 0
    reserved = {x for _, x in gl}                       # a given's pair, and its values in its row / column, are taken
    rowA = {(p[0], x[0]) for p, x in gl}
    rowB = {(p[0], x[1]) for p, x in gl}
    colA = {(p[1], x[0]) for p, x in gl}
    colB = {(p[1], x[1]) for p, x in gl}
    A = [[None] * n for _ in range(n)]
    B = [[None] * n for _ in range(n)]
    used = set()
    found, nodes = [0], [0]

    def rec(i):
        if found[0] >= limit or nodes[0] > CAP:
            return
        if i == n * n:
            found[0] += 1
            return
        r, c = divmod(i, n)
        opts = [givens[(r, c)]] if (r, c) in givens else [(a, b) for a in range(n) for b in range(n)
                                                          if (a, b) not in reserved and (r, a) not in rowA and (r, b) not in rowB
                                                          and (c, a) not in colA and (c, b) not in colB]
        for a, b in opts:
            nodes[0] += 1
            if (a, b) in used or any(A[r][j] == a or B[r][j] == b for j in range(c)) or any(A[j][c] == a or B[j][c] == b for j in range(r)):
                continue
            A[r][c], B[r][c] = a, b
            used.add((a, b))
            rec(i + 1)
            used.discard((a, b))
            A[r][c] = B[r][c] = None
    rec(0)
    return None if nodes[0] > CAP and found[0] < limit else found[0]


def encode(n, givens):
    a = lambda r, c, v: (r * n + c) * n + v + 1
    b = lambda r, c, v: n ** 3 + (r * n + c) * n + v + 1
    cnf = []
    for f in (a, b):
        for r in range(n):
            for c in range(n):
                cells = [f(r, c, v) for v in range(n)]
                cnf.append(tuple(cells))
                cnf += [(-x, -y) for x, y in combinations(cells, 2)]
        for v in range(n):
            for i in range(n):
                for grp in ([f(i, c, v) for c in range(n)], [f(r, i, v) for r in range(n)]):
                    cnf.append(tuple(grp))
                    cnf += [(-x, -y) for x, y in combinations(grp, 2)]
    cells = [(r, c) for r in range(n) for c in range(n)]
    for v in range(n):
        for w in range(n):
            for (p, q) in combinations(cells, 2):
                cnf.append((-a(*p, v), -b(*p, w), -a(*q, v), -b(*q, w)))
    for (r, c), (x, y) in sorted(givens.items()):
        cnf += [(a(r, c, x),), (b(r, c, y),)]
    return cnf


def instances():
    for n in (2, 6):
        yield dict(n=n, k=0, kind='no_pair', truth=False, givens=0), encode(n, {})
    for n in (3, 4, 5, 7):
        for k in (0, 1):
            rng = random.Random(f'as4:{n}:{k}')
            A, B = pair(n, rng)
            cells = rng.sample([(r, c) for r in range(n) for c in range(n)], n)
            giv = {p: (A[p[0]][p[1]], B[p[0]][p[1]]) for p in cells}
            yield dict(n=n, k=k, kind='givens', truth=True, givens=n), encode(n, giv)
            if n in (4, 5):
                bad, tried = None, 0
                for p in cells:
                    for v in range(n):
                        if v == giv[p][0]:
                            continue
                        g2 = dict(giv)
                        g2[p] = (v, giv[p][1])
                        if any(q != p and q[0] == p[0] and g2[q][0] == v for q in g2) or any(q != p and q[1] == p[1] and g2[q][0] == v for q in g2):
                            continue                         # trivial clash with another given
                        tried += 1
                        if count(n, g2, 1) == 0:
                            bad = g2
                            break
                    if bad:
                        break
                both = False
                if bad is None:                              # fallback: change a given's A and B value together
                    both = True
                    for p in cells:
                        for v in range(n):
                            for w in range(n):
                                if v == giv[p][0] or w == giv[p][1]:
                                    continue
                                g2 = dict(giv)
                                g2[p] = (v, w)
                                if any(q != p and (q[0] == p[0] or q[1] == p[1]) and (g2[q][0] == v or g2[q][1] == w) for q in g2):
                                    continue
                                tried += 1
                                if count(n, g2, 1) == 0:
                                    bad = g2
                                    break
                            if bad:
                                break
                        if bad:
                            break
                dup = False
                if bad is None:                              # fallback: one given repeats another given's pair
                    dup = True
                    for p, q in combinations(cells, 2):
                        if p[0] != q[0] and p[1] != q[1]:
                            g2 = dict(giv)
                            g2[p] = giv[q]
                            if any(x != p and (x[0] == p[0] or x[1] == p[1]) and (g2[x][0] == g2[p][0] or g2[x][1] == g2[p][1]) for x in g2):
                                continue
                            tried += 1
                            if count(n, g2, 1) == 0:
                                bad = g2
                                break
                yield dict(n=n, k=k, kind='changed_given', truth=False, givens=n, tried=tried, both_changed=both, repeated_pair=dup), encode(n, bad)


def generate(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ag6_presentation_audit as AG6
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    items = []
    for m, cnf in instances():
        items.append((m, cnf))
        print(m, len(cnf), flush=True)
    AG6.uniqueness_check(((m['n'], m['k'], m['kind']), cnf) for m, cnf in items)
    man = []
    for m, cnf in items:
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        raw = AC17.dimacs(AC17.blind(cnf, f'as4:blind:{ch}'))
        h = hashlib.sha256(raw).hexdigest()
        (d / f'{h[:16]}.cnf').write_bytes(raw)
        man.append(dict(name=h[:16], sha256=h, canonical_sha256=ch, n_clauses=len(cnf), **m))
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1))


def evaluate(work):
    import experiments.claude_aq4_skyscrapers as AQ4
    AQ4.OUT = OUT
    AQ4.evaluate(work)


if __name__ == '__main__':
    {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
