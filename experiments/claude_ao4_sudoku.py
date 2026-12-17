"""AO4: an untouched family -- Sudoku -- against the frozen union.
GENERATOR, TRUTH, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN.

Family (no file in experiments/, research/ or verifier/ mentions Sudoku before this module): an m^2 x m^2 grid (m = 2, 3)
with values 1..m^2, each once per row, column and m x m box, extending given clues.
Clue sets (seeded 'ao4:<m>:<k>'): a random full solution (backtracking with a seeded value order), then clues removed in
a seeded order while the solution stays unique (exhaustive solution counting, stop at 2). SAT member: the clue set (unique
solution). UNSAT member: the same clue set with one non-clue cell given a value that makes the puzzle unsolvable (the
first cell / value in a seeded order whose addition leaves 0 solutions, by exhaustive counting).
Encoding: x(r, c, v) one-hot per cell; each value exactly once per row, column and box (at-least-one + pairwise
at-most-one); clue units.
Instances: m = 2 with k = 0, 1; m = 3 with k = 0, 1, 2 -- SAT + UNSAT each: 10 sources.
Blinding as AC17 (seed 'ao4:blind:' + canonical hash); AG6's uniqueness check; manifest committed before evaluation.
Arm: the frozen union v7k23, one 10 s CPU clock per source, v11 replay.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ao4_sudoku generate WORK | evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task AO4.
"""
from itertools import combinations
import hashlib
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/ao4-sudoku')


def count(m, grid, limit=2):
    N = m * m
    g = [row[:] for row in grid]

    def ok(r, c, v):
        if any(g[r][j] == v for j in range(N)) or any(g[i][c] == v for i in range(N)):
            return False
        br, bc = r - r % m, c - c % m
        return all(g[br + i][bc + j] != v for i in range(m) for j in range(m))
    cnt = [0]

    def rec():
        for r in range(N):
            for c in range(N):
                if g[r][c] == 0:
                    for v in range(1, N + 1):
                        if ok(r, c, v):
                            g[r][c] = v
                            rec()
                            g[r][c] = 0
                            if cnt[0] >= limit:
                                return
                    return
        cnt[0] += 1
    for r in range(N):                                   # given clues must be consistent
        for c in range(N):
            v = g[r][c]
            if v:
                g[r][c] = 0
                if not ok(r, c, v):
                    return 0
                g[r][c] = v
    rec()
    return cnt[0]


def full(m, rng):
    N = m * m
    g = [[0] * N for _ in range(N)]

    def ok(r, c, v):
        if any(g[r][j] == v for j in range(N)) or any(g[i][c] == v for i in range(N)):
            return False
        br, bc = r - r % m, c - c % m
        return all(g[br + i][bc + j] != v for i in range(m) for j in range(m))

    def rec(i):
        if i == N * N:
            return True
        r, c = divmod(i, N)
        vals = list(range(1, N + 1))
        rng.shuffle(vals)
        for v in vals:
            if ok(r, c, v):
                g[r][c] = v
                if rec(i + 1):
                    return True
                g[r][c] = 0
        return False
    rec(0)
    return g


def puzzles(m, k):
    rng = random.Random(f'ao4:{m}:{k}')
    sol = full(m, rng)
    N = m * m
    clues = [row[:] for row in sol]
    cells = [(r, c) for r in range(N) for c in range(N)]
    rng.shuffle(cells)
    for r, c in cells:
        v = clues[r][c]
        clues[r][c] = 0
        if count(m, clues) != 1:
            clues[r][c] = v
    bad = None
    order = [(r, c, v) for r in range(N) for c in range(N) if clues[r][c] == 0 for v in range(1, N + 1)]
    rng.shuffle(order)
    for r, c, v in order:
        g = [row[:] for row in clues]
        g[r][c] = v
        if count(m, g, 1) == 0:
            bad = g
            break
    return clues, bad


def encode(m, grid):
    N = m * m
    x = lambda r, c, v: (r * N + c) * N + v
    cnf = []
    for r in range(N):
        for c in range(N):
            cnf.append(tuple(x(r, c, v) for v in range(1, N + 1)))
            cnf += [(-x(r, c, a), -x(r, c, b)) for a, b in combinations(range(1, N + 1), 2)]
    units = []
    for v in range(1, N + 1):
        groups = [[(r, c) for c in range(N)] for r in range(N)] + [[(r, c) for r in range(N)] for c in range(N)]
        groups += [[(br + i, bc + j) for i in range(m) for j in range(m)] for br in range(0, N, m) for bc in range(0, N, m)]
        for gp in groups:
            cnf.append(tuple(x(r, c, v) for r, c in gp))
            cnf += [(-x(*a, v), -x(*b, v)) for a, b in combinations(gp, 2)]
    for r in range(N):
        for c in range(N):
            if grid[r][c]:
                units.append((x(r, c, grid[r][c]),))
    return cnf + units


def instances():
    for m, ks in ((2, (0, 1)), (3, (0, 1, 2))):
        for k in ks:
            clues, bad = puzzles(m, k)
            yield dict(m=m, k=k, kind='unique', clues=sum(v > 0 for row in clues for v in row), truth=True), encode(m, clues)
            yield dict(m=m, k=k, kind='conflict', clues=sum(v > 0 for row in bad for v in row), truth=False), encode(m, bad)


def generate(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ag6_presentation_audit as AG6
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    items = list(instances())
    AG6.uniqueness_check(((m['m'], m['k'], m['kind']), cnf) for m, cnf in items)
    man = []
    for m, cnf in items:
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        raw = AC17.dimacs(AC17.blind(cnf, f'ao4:blind:{ch}'))
        h = hashlib.sha256(raw).hexdigest()
        (d / f'{h[:16]}.cnf').write_bytes(raw)
        man.append(dict(name=h[:16], sha256=h, canonical_sha256=ch, n_clauses=len(cnf), **m))
        print(m, len(cnf), flush=True)
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1))


def evaluate(work):
    import os
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    d = Path(work)
    certs = d / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    load0 = os.getloadavg()
    runs = []
    for p in sorted((d / 'src').glob('*.cnf')):
        r = AE6.call('experiments.claude_x257_cdcl_first', p, certs, p.stem)
        r.pop('pre_cpu', None)
        if r['result'] == 'certified':
            r['replay'] = R.replay(certs, p.stem, verifier='verifier/verify_certificate_v11.py')
        runs.append(dict(name=p.stem, **r))
    man = {m['name']: m for m in json.loads((OUT / 'manifest.json').read_text())}
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    for r in runs:
        m = man[r['name']]
        r.update(m=m['m'], k=m['k'], kind=m['kind'], truth=m['truth'], n_clauses=m['n_clauses'], correct=(r['answer'] == m['truth']) if ok(r) else None)
    runs.sort(key=lambda r: (r['m'], r['k'], r['kind']))
    s = dict(load=[load0, os.getloadavg()], sources=len(runs), decided=sum(ok(r) for r in runs), wrong=sum(ok(r) and not r['correct'] for r in runs),
             first_miss={str(t): min(((r['m'], r['k']) for r in runs if r['truth'] is t and not ok(r)), default=None) for t in (True, False)},
             rows=[(r['m'], r['k'], r['kind'], r['truth'], r['n_clauses'], r['result'], r['route'], r['cpu'], r.get('replay')) for r in runs])
    (OUT / 'eval.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in runs))
    (OUT / 'eval.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
