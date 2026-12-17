"""AR4: an untouched family -- Futoshiki -- against the frozen union.
GENERATOR, TRUTH, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN.

Family (no file in experiments/, research/ or verifier/ mentions Futoshiki before this module): fill an n x n grid with
1..n as a Latin square such that every inequality clue between two adjacent cells holds.
Instances (seed 'ar4:<n>:<k>'): a random Latin square (seeded backtracking, AQ4.latin); each horizontally or vertically
adjacent pair gets its true inequality as a clue with probability 1/2 (seeded); no given digits. That is the SAT member
(solvable by construction). The UNSAT member reverses one clue: clues are tried in seeded order, and the first whose
reversal leaves no solution under an exhaustive search (count: domain propagation for the Latin and inequality
constraints, branching on a smallest domain; at most 5,000,000 nodes per search -- a search that hits the cap counts as
undecided and the next clue is tried) is reversed; if no single reversal leaves no solution (n = 7, k = 1, found before the freeze), clues are
reversed cumulatively in the same order until none remains. n = 4, 5, 6, 7, 8 with k = 0, 1: 20 sources.
Encoding: x(r, c, v) one-hot per cell, each value exactly once per row and per column (at-least-one + pairwise
at-most-one); a clue a < b gives (-x(a, v) v -x(b, w)) for every v >= w.
Blinding as AC17 (seed 'ar4:blind:' + canonical hash); AG6's uniqueness check; manifest committed before evaluation.
Arm: the frozen union v7k23, one 10 s CPU clock per source, v11 replay.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ar4_futoshiki generate WORK | evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task AR4.
"""
from itertools import combinations
import hashlib
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/ar4-futoshiki')
CAP = 5_000_000


def clues_of(n, g, rng):
    out = []
    for r in range(n):
        for c in range(n):
            for r2, c2 in ((r, c + 1), (r + 1, c)):
                if r2 < n and c2 < n and rng.random() < 0.5:
                    a, b = (r, c), (r2, c2)
                    out.append((a, b) if g[r][c] < g[r2][c2] else (b, a))     # (smaller cell, larger cell)
    return out


def count(n, clues, limit=1):
    """(number of solutions up to limit, or None if the node cap was hit). Exhaustive search over cell domains:
    propagation to fixpoint (a decided cell removes its value from its row and column; a clue a < b keeps a's values
    below b's maximum and b's above a's minimum; an empty domain fails), then branching on a smallest open domain."""
    cells = [(r, c) for r in range(n) for c in range(n)]
    peers = {(r, c): [(r, j) for j in range(n) if j != c] + [(i, c) for i in range(n) if i != r] for r, c in cells}
    found, nodes = [0], [0]

    def prop(dom):
        changed = True
        while changed:
            changed = False
            for cell in cells:
                if len(dom[cell]) == 1:
                    v = next(iter(dom[cell]))
                    for p in peers[cell]:
                        if v in dom[p]:
                            dom[p] = dom[p] - {v}
                            if not dom[p]:
                                return False
                            changed = True
            for a, b in clues:
                hi, lo = max(dom[b]), min(dom[a])
                na = {v for v in dom[a] if v < hi}
                nb = {v for v in dom[b] if v > lo}
                if not na or not nb:
                    return False
                if na != dom[a] or nb != dom[b]:
                    dom[a], dom[b] = na, nb
                    changed = True
        return True

    def rec(dom):
        if found[0] >= limit or nodes[0] > CAP:
            return
        nodes[0] += 1
        if not prop(dom):
            return
        open_ = [cl for cl in cells if len(dom[cl]) > 1]
        if not open_:
            found[0] += 1
            return
        cell = min(open_, key=lambda cl: (len(dom[cl]), cl))
        for v in sorted(dom[cell]):
            d2 = dict(dom)
            d2[cell] = {v}
            rec(d2)
    rec({cl: set(range(1, n + 1)) for cl in cells})
    return None if nodes[0] > CAP and found[0] < limit else found[0]


def encode(n, clues):
    x = lambda r, c, v: (r * n + c) * n + v
    cnf = []
    for r in range(n):
        for c in range(n):
            cells = [x(r, c, v) for v in range(1, n + 1)]
            cnf.append(tuple(cells))
            cnf += [(-a, -b) for a, b in combinations(cells, 2)]
    for v in range(1, n + 1):
        for i in range(n):
            for grp in ([x(i, c, v) for c in range(n)], [x(r, i, v) for r in range(n)]):
                cnf.append(tuple(grp))
                cnf += [(-a, -b) for a, b in combinations(grp, 2)]
    for (ra, ca), (rb, cb) in clues:
        cnf += [(-x(ra, ca, v), -x(rb, cb, w)) for v in range(1, n + 1) for w in range(1, v + 1)]
    return cnf


def instances():
    import experiments.claude_aq4_skyscrapers as AQ4
    for n in (4, 5, 6, 7, 8):
        for k in (0, 1):
            rng = random.Random(f'ar4:{n}:{k}')
            g = AQ4.latin(n, rng)
            clues = clues_of(n, g, rng)
            yield dict(n=n, k=k, kind='true_clues', truth=True, clues=len(clues)), encode(n, clues)
            order = list(range(len(clues)))
            rng.shuffle(order)
            bad, tried = None, 0
            for i in order:
                tried += 1
                c2 = list(clues)
                c2[i] = (clues[i][1], clues[i][0])
                if count(n, c2, 1) == 0:
                    bad = c2
                    break
            reversed_ = 1
            if bad is None:                          # no single reversal works: reverse cumulatively in the same order
                c2, reversed_ = list(clues), 0
                for i in order:
                    c2[i] = (clues[i][1], clues[i][0])
                    reversed_ += 1
                    if count(n, c2, 1) == 0:
                        bad = c2
                        break
            yield dict(n=n, k=k, kind='reversed_clue', truth=False, clues=len(clues), tried=tried, reversed=reversed_), encode(n, bad)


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
        raw = AC17.dimacs(AC17.blind(cnf, f'ar4:blind:{ch}'))
        h = hashlib.sha256(raw).hexdigest()
        (d / f'{h[:16]}.cnf').write_bytes(raw)
        man.append(dict(name=h[:16], sha256=h, canonical_sha256=ch, n_clauses=len(cnf), **m))
        print(m, len(cnf), flush=True)
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1))


def evaluate(work):
    import experiments.claude_aq4_skyscrapers as AQ4
    AQ4.OUT = OUT
    AQ4.evaluate(work)


if __name__ == '__main__':
    {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
