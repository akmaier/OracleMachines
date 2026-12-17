"""AQ4: an untouched family -- Skyscraper puzzles -- against the frozen union.
GENERATOR, TRUTH, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN.

Family (no file in experiments/, research/ or verifier/ mentions skyscraper puzzles before this module): fill an n x n
grid with heights 1..n forming a Latin square so that, for every clue, the number of buildings visible from that side
of the row / column (a building is visible if it is taller than all buildings before it) equals the clue.
Instances (seed 'aq4:<n>:<k>'): a random Latin square (seeded backtracking); all 4n clues of it give the SAT member
(solvable by construction); the UNSAT member changes one clue (the first side / line / value in a seeded order) to a
value for which an exhaustive search finds no Latin square meeting all clues. n = 4, 5, 6 with k = 0, 1: 12 sources
(n = 7 was dropped before the freeze: its exhaustive truth search did not finish within 30 min).
Encoding: x(r, c, h) one-hot per cell, each height once per row and per column (at-least-one + pairwise at-most-one);
per clue and line position j: m(j, h) "the maximum of the first j cells is >= h" (m(j, h) <-> m(j-1, h) or the j-th
cell's height >= h), vis(j) <-> (the j-th cell's height > the maximum of the first j - 1 cells), and exactly clue many
vis(j) by a sequential counter.
Blinding as AC17 (seed 'aq4:blind:' + canonical hash); AG6's uniqueness check; manifest committed before evaluation.
Arm: the frozen union v7k23, one 10 s CPU clock per source, v11 replay.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_aq4_skyscrapers generate WORK | evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task AQ4.
"""
from itertools import combinations
import hashlib
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/aq4-skyscrapers')


def visible(seq):
    m, c = 0, 0
    for h in seq:
        if h > m:
            c += 1
            m = h
    return c


def lines_of(n):
    """(side, index) -> list of cells (r, c) in viewing order."""
    out = {}
    for i in range(n):
        out[('top', i)] = [(r, i) for r in range(n)]
        out[('bottom', i)] = [(r, i) for r in reversed(range(n))]
        out[('left', i)] = [(i, c) for c in range(n)]
        out[('right', i)] = [(i, c) for c in reversed(range(n))]
    return out


def latin(n, rng):
    g = [[0] * n for _ in range(n)]

    def rec(i):
        if i == n * n:
            return True
        r, c = divmod(i, n)
        hs = list(range(1, n + 1))
        rng.shuffle(hs)
        for h in hs:
            if all(g[r][j] != h for j in range(c)) and all(g[j][c] != h for j in range(r)):
                g[r][c] = h
                if rec(i + 1):
                    return True
                g[r][c] = 0
        return False
    rec(0)
    return g


def count(n, clues, limit=1):
    """number of Latin squares meeting all clues (stops at limit)."""
    L = lines_of(n)
    g = [[0] * n for _ in range(n)]
    found = [0]

    def ok_partial():
        for key, cells in L.items():
            seq = [g[r][c] for r, c in cells]
            if 0 in seq:
                pre = seq[:seq.index(0)]
                if visible(pre) > clues[key]:
                    return False
            elif visible(seq) != clues[key]:
                return False
        return True

    def rec(i):
        if found[0] >= limit:
            return
        if i == n * n:
            found[0] += 1
            return
        r, c = divmod(i, n)
        for h in range(1, n + 1):
            if all(g[r][j] != h for j in range(c)) and all(g[j][c] != h for j in range(r)):
                g[r][c] = h
                if ok_partial():
                    rec(i + 1)
                g[r][c] = 0
    rec(0)
    return found[0]


def encode(n, clues):
    x = lambda r, c, h: (r * n + c) * n + h
    top = [n * n * n]

    def new():
        top[0] += 1
        return top[0]
    cnf = []
    for r in range(n):
        for c in range(n):
            cnf.append(tuple(x(r, c, h) for h in range(1, n + 1)))
            cnf += [(-x(r, c, a), -x(r, c, b)) for a, b in combinations(range(1, n + 1), 2)]
    for h in range(1, n + 1):
        for i in range(n):
            row = [x(i, c, h) for c in range(n)]
            col = [x(r, i, h) for r in range(n)]
            for grp in (row, col):
                cnf.append(tuple(grp))
                cnf += [(-a, -b) for a, b in combinations(grp, 2)]
    for key, cells in lines_of(n).items():
        k = clues[key]
        # ge(j, h): cell j's height >= h  (as the OR of x(cell, h'), h' >= h)
        m_prev = None
        vis = []
        for j, (r, c) in enumerate(cells):
            m = {}
            for h in range(1, n + 1):
                v = new()
                m[h] = v
                ge = [x(r, c, hh) for hh in range(h, n + 1)]
                # v <-> m_prev[h] or OR(ge)
                srcs = ([m_prev[h]] if m_prev else []) + ge
                cnf += [(v, -s) for s in srcs]
                cnf.append(tuple([-v] + srcs))
            vj = new()
            vis.append(vj)
            # vis(j) <-> OR_h (x(cell, h) and not m_prev[h])   (for j = 0: always visible)
            if m_prev is None:
                cnf.append((vj,))
            else:
                terms = []
                for h in range(1, n + 1):
                    t = new()
                    terms.append(t)
                    cnf += [(-t, x(r, c, h)), (-t, -m_prev[h]), (t, -x(r, c, h), m_prev[h])]
                cnf += [(vj, -t) for t in terms]
                cnf.append(tuple([-vj] + terms))
            m_prev = m
        # exactly k of vis by a sequential counter s(j, t) = at least t among vis[0..j]
        s = {}
        for j, v in enumerate(vis):
            for t in range(1, n + 2):
                s[(j, t)] = new()
                prev = s.get((j - 1, t))
                prevm = s.get((j - 1, t - 1)) if t > 1 else None
                cur = s[(j, t)]
                if prev:
                    cnf.append((-prev, cur))
                if t == 1:
                    cnf.append((-v, cur))
                    cnf.append(tuple([-cur, v] + ([prev] if prev else [])))
                elif prevm:
                    cnf.append((-prevm, -v, cur))
                    cnf.append(tuple([-cur] + ([prev] if prev else []) + [prevm]))
                    cnf.append(tuple([-cur] + ([prev] if prev else []) + [v]))
                else:
                    cnf.append((-cur,))
        cnf.append((s[(n - 1, k)],))
        cnf.append((-s[(n - 1, k + 1)],))
    return cnf


def instances():
    for n in (4, 5, 6):
        for k in (0, 1):
            rng = random.Random(f'aq4:{n}:{k}')
            g = latin(n, rng)
            clues = {key: visible([g[r][c] for r, c in cells]) for key, cells in lines_of(n).items()}
            yield dict(n=n, k=k, kind='true_clues', truth=True), encode(n, clues)
            keys = sorted(clues)
            rng.shuffle(keys)
            bad = None
            for key in keys:
                for v in range(1, n + 1):
                    if v == clues[key]:
                        continue
                    c2 = dict(clues)
                    c2[key] = v
                    if count(n, c2, 1) == 0:
                        bad = c2
                        break
                if bad:
                    break
            yield dict(n=n, k=k, kind='changed_clue', truth=False), encode(n, bad)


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
        raw = AC17.dimacs(AC17.blind(cnf, f'aq4:blind:{ch}'))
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
        r.update(n=m['n'], k=m['k'], kind=m['kind'], truth=m['truth'], n_clauses=m['n_clauses'], correct=(r['answer'] == m['truth']) if ok(r) else None)
    runs.sort(key=lambda r: (r['n'], r['k'], r['kind']))
    s = dict(load=[load0, os.getloadavg()], sources=len(runs), decided=sum(ok(r) for r in runs), wrong=sum(ok(r) and not r['correct'] for r in runs),
             first_miss={str(t): min((r['n'] for r in runs if r['truth'] is t and not ok(r)), default=None) for t in (True, False)},
             rows=[(r['n'], r['k'], r['kind'], r['truth'], r['n_clauses'], r['result'], r['route'], r['cpu'], r.get('replay')) for r in runs])
    (OUT / 'eval.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in runs))
    (OUT / 'eval.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
