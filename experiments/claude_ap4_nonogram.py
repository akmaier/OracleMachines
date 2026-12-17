"""AP4: an untouched family -- nonograms -- against the frozen union.
GENERATOR, TRUTH, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN.

Family (no file in experiments/, research/ or verifier/ mentions nonograms before this module): an n x n grid of cells,
black or white; every row and column has a clue (the lengths of its black runs, in order). Encoding: cell variables
c(r, k); per line, one variable per valid placement of its runs with exactly one placement chosen (at-least-one + pairwise
at-most-one), and each cell equivalent to the OR of the chosen line placements covering it (both directions: placement
-> cell value, cell value -> some placement agreeing).
Instances (seed 'ap4:<n>:<k>'): a random grid (density 0.5); SAT member = its own clues (a solution exists by
construction); UNSAT member = the same clues with the first run of row 0 lengthened by one cell where the row still fits
(else the first row where it fits) -- the row clues then demand one more black cell than the column clues allow, so no
grid exists (the counting argument; independent of search). n = 5, 10, 15, k = 0, 1: 12 sources.
Blinding as AC17 (seed 'ap4:blind:' + canonical hash); AG6's uniqueness check; manifest committed before evaluation.
Arm: the frozen union v7k23, one 10 s CPU clock per source, v11 replay.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ap4_nonogram generate WORK | evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task AP4.
"""
from itertools import combinations
import hashlib
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/ap4-nonogram')


def runs(line):
    out, k = [], 0
    for b in line:
        if b:
            k += 1
        elif k:
            out.append(k)
            k = 0
    if k:
        out.append(k)
    return out


def placements(n, clue):
    """all 0/1 lines of length n with the given runs."""
    if not clue:
        return [[0] * n]
    out = []

    def rec(i, pos, line):
        if i == len(clue):
            out.append(line + [0] * (n - len(line)))
            return
        need = sum(clue[i:]) + len(clue) - i - 1
        for s in range(pos, n - need + 1):
            rec(i + 1, s + clue[i] + 1, line + [0] * (s - len(line)) + [1] * clue[i] + ([0] if i + 1 < len(clue) else []))
    rec(0, 0, [])
    return [l[:n] for l in out if len(l) >= n and runs(l[:n]) == clue]


def encode(n, rows, cols):
    c = lambda r, k: r * n + k + 1
    top = [n * n]

    def new():
        top[0] += 1
        return top[0]
    cnf = []
    lines = [([c(r, k) for k in range(n)], rows[r]) for r in range(n)] + [([c(r, k) for r in range(n)], cols[k]) for k in range(n)]
    for cells, clue in lines:
        pl = placements(n, clue)
        ps = [new() for _ in pl]
        if not ps:
            cnf.append(())
            continue
        cnf.append(tuple(ps))
        cnf += [(-a, -b) for a, b in combinations(ps, 2)]
        for p, line in zip(ps, pl):
            cnf += [(-p, cells[k] if line[k] else -cells[k]) for k in range(n)]
        for k in range(n):
            black = [p for p, line in zip(ps, pl) if line[k]]
            white = [p for p, line in zip(ps, pl) if not line[k]]
            cnf.append(tuple([-cells[k]] + black))
            cnf.append(tuple([cells[k]] + white))
    return cnf


def instances():
    for n in (5, 10, 15):
        for k in (0, 1):
            rng = random.Random(f'ap4:{n}:{k}')
            grid = [[int(rng.random() < 0.5) for _ in range(n)] for _ in range(n)]
            rows = [runs(r) for r in grid]
            cols = [runs([grid[r][j] for r in range(n)]) for j in range(n)]
            yield dict(n=n, k=k, kind='solvable', truth=True), encode(n, rows, cols)
            bad = [list(r) for r in rows]
            for r in range(n):
                if bad[r] and sum(bad[r]) + len(bad[r]) - 1 + 1 <= n:
                    bad[r][0] += 1
                    break
            assert sum(map(sum, bad)) == sum(map(sum, cols)) + 1
            yield dict(n=n, k=k, kind='count_mismatch', truth=False), encode(n, bad, cols)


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
        raw = AC17.dimacs(AC17.blind(cnf, f'ap4:blind:{ch}'))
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
    runs_ = []
    for p in sorted((d / 'src').glob('*.cnf')):
        r = AE6.call('experiments.claude_x257_cdcl_first', p, certs, p.stem)
        r.pop('pre_cpu', None)
        if r['result'] == 'certified':
            r['replay'] = R.replay(certs, p.stem, verifier='verifier/verify_certificate_v11.py')
        runs_.append(dict(name=p.stem, **r))
    man = {m['name']: m for m in json.loads((OUT / 'manifest.json').read_text())}
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    for r in runs_:
        m = man[r['name']]
        r.update(n=m['n'], k=m['k'], kind=m['kind'], truth=m['truth'], n_clauses=m['n_clauses'], correct=(r['answer'] == m['truth']) if ok(r) else None)
    runs_.sort(key=lambda r: (r['n'], r['k'], r['kind']))
    s = dict(load=[load0, os.getloadavg()], sources=len(runs_), decided=sum(ok(r) for r in runs_), wrong=sum(ok(r) and not r['correct'] for r in runs_),
             first_miss={str(t): min((r['n'] for r in runs_ if r['truth'] is t and not ok(r)), default=None) for t in (True, False)},
             rows=[(r['n'], r['k'], r['kind'], r['truth'], r['n_clauses'], r['result'], r['route'], r['cpu'], r.get('replay')) for r in runs_])
    (OUT / 'eval.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in runs_))
    (OUT / 'eval.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
