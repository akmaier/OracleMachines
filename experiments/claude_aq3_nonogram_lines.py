"""AQ3: SAT recovery for AP4's 15 x 15 solvable nonograms by line solving from the clues (not the generating grid): per
line, keep the placements (AP4.placements) consistent with the known cells; cells equal in all of them become known;
iterate to a fixpoint; when stuck, branch on the first unknown cell (depth-first, black first). The solution is written
as AP4's model (cells; per line the placement equal to the solved line true, the others false; variables allocated as
AP4.encode allocates them), checked on every canonical clause and, through AC17.blind (AP4's seed), on AP4's blinded
source (sha256 = manifest), within 10 s per puzzle.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aq3_nonogram_lines
Written by Opus (Claude Opus 5.5) for todo.md task AQ3.
"""
import hashlib
import json
import os
from pathlib import Path
import random
import time

OUT = Path('experiments/results/aq3-nonogram-lines')


def solve(n, rows, cols):
    import experiments.claude_ap4_nonogram as AP4
    rp = [AP4.placements(n, c) for c in rows]
    cp = [AP4.placements(n, c) for c in cols]
    stats = dict(rounds=0, branches=0)

    def propagate(g):
        changed = True
        while changed:
            changed = False
            stats['rounds'] += 1
            for r in range(n):
                ok = [p for p in rp[r] if all(g[r][k] in (None, p[k]) for k in range(n))]
                if not ok:
                    return False
                for k in range(n):
                    if g[r][k] is None and all(p[k] == ok[0][k] for p in ok):
                        g[r][k] = ok[0][k]
                        changed = True
            for k in range(n):
                ok = [p for p in cp[k] if all(g[r][k] in (None, p[r]) for r in range(n))]
                if not ok:
                    return False
                for r in range(n):
                    if g[r][k] is None and all(p[r] == ok[0][r] for p in ok):
                        g[r][k] = ok[0][r]
                        changed = True
        return True

    def rec(g):
        if not propagate(g):
            return None
        cell = next(((r, k) for r in range(n) for k in range(n) if g[r][k] is None), None)
        if cell is None:
            return g
        stats['branches'] += 1
        for v in (1, 0):
            h = [row[:] for row in g]
            h[cell[0]][cell[1]] = v
            out = rec(h)
            if out is not None:
                return out
        return None
    return rec([[None] * n for _ in range(n)]), stats


def model(n, rows, cols, grid):
    import experiments.claude_ap4_nonogram as AP4
    val = {r * n + k + 1: bool(grid[r][k]) for r in range(n) for k in range(n)}
    top = n * n
    lines = [([grid[r][k] for k in range(n)], rows[r]) for r in range(n)] + [([grid[r][k] for r in range(n)], cols[k]) for k in range(n)]
    for actual, clue in lines:
        for p in AP4.placements(n, clue):
            top += 1
            val[top] = list(p) == list(actual)
    return val


def main():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ap4_nonogram as AP4
    OUT.mkdir(parents=True, exist_ok=True)
    man = {m['canonical_sha256']: m for m in json.loads(Path('experiments/results/ap4-nonogram/manifest.json').read_text())}
    rows_out = []
    for k in (0, 1):
        n = 15
        rng = random.Random(f'ap4:{n}:{k}')
        hidden = [[int(rng.random() < 0.5) for _ in range(n)] for _ in range(n)]
        rows = [AP4.runs(r) for r in hidden]
        cols = [AP4.runs([hidden[r][j] for r in range(n)]) for j in range(n)]
        t0 = time.process_time()
        grid, st = solve(n, rows, cols)
        t1 = time.process_time()
        val = model(n, rows, cols, grid)
        cnf = AP4.encode(n, rows, cols)
        canon = all(any(val[abs(l)] == (l > 0) for l in c) for c in cnf)
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        seed = f'ap4:blind:{ch}'
        b = AC17.blind(cnf, seed)
        r2 = random.Random(seed)
        nv = max(abs(l) for c in cnf for l in c)
        perm = list(range(1, nv + 1))
        r2.shuffle(perm)
        sg = {v: r2.choice((1, -1)) for v in range(1, nv + 1)}
        bv = {perm[v - 1]: (val[v] if sg[v] == 1 else not val[v]) for v in range(1, nv + 1)}
        blind_ok = all(any(bv[abs(l)] == (l > 0) for l in c) for c in b)
        m = man[ch]
        rows_out.append(dict(n=n, k=k, source=m['name'], manifest_match=hashlib.sha256(AC17.dimacs(b)).hexdigest() == m['sha256'],
                             solve_cpu=round(t1 - t0, 3), rounds=st['rounds'], branches=st['branches'], same_as_generator=grid == hidden,
                             model_canonical_ok=canon, model_blinded_ok=blind_ok, total_cpu=round(time.process_time() - t0, 2)))
        print(json.dumps(rows_out[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows_out, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    main()
