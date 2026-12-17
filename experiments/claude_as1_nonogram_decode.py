"""AS1: AR8's nonogram decoding is complete for AP4's placement encoding at every board size (proof in the result doc);
checked on fresh blindings (seed 'as1:<n>') of seeded solvable boards (grid cells black with probability 1/2, seed
'as1:grid:<n>') n = 5, 6, ..., 25: the decoded lines must be exactly the 2n lines (count, and every decoded line's
placement set equal to a true line's), and AR8's route must return a model checked on every clause. Boards whose
encoding exceeds 1,500,000 clauses are reported as skipped (size), not decoded.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_as1_nonogram_decode
Written by Opus (Claude Opus 5.5) for todo.md task AS1.
"""
import json
import os
from pathlib import Path
import random
import time

OUT = Path('experiments/results/as1-nonogram-decode')
MAXC = 1_500_000


def main():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ap4_nonogram as AP4
    import experiments.claude_ar1_costas_recognition as AR1
    import experiments.claude_ar8_nonogram_route as AR8
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in range(5, 26):
        rng = random.Random(f'as1:grid:{n}')
        grid = [[int(rng.random() < 0.5) for _ in range(n)] for _ in range(n)]
        rows_c = [AP4.runs(r) for r in grid]
        cols_c = [AP4.runs([grid[r][j] for r in range(n)]) for j in range(n)]
        sizes = [len(AP4.placements(n, c)) for c in rows_c + cols_c]
        est = sum(s * (s - 1) // 2 + s * n + 1 for s in sizes) + 2 * n * n
        if est > MAXC:
            rows.append(dict(n=n, skipped='size', est_clauses=est, max_placements=max(sizes)))
            print(json.dumps(rows[-1]), flush=True)
            continue
        cnf = AP4.encode(n, rows_c, cols_c)
        seed = f'as1:{n}'
        b = [tuple(c) for c in AC17.blind(cnf, seed)]
        back = AR1.blind_map(cnf, seed)
        t = time.process_time()
        lines, why = AR8.decode(b)
        dcpu = time.process_time() - t
        true_groups = set()
        top = n * n
        for s in sizes:
            true_groups.add(frozenset(range(top + 1, top + s + 1)))
            top += s
        dec = {frozenset(abs(back[l]) for l in g) for _, g, _ in lines} if lines else set()
        t = time.process_time()
        res = AR8.route(b)
        rows.append(dict(n=n, clauses=len(cnf), decode_cpu=round(dcpu, 3), decoded=len(lines) if lines else 0, why=why,
                         lines_exact=dec == true_groups, route=res[0], route_cpu=round(time.process_time() - t, 3)))
        print(json.dumps(rows[-1]), flush=True)
    done = [r for r in rows if 'skipped' not in r]
    s = dict(load=os.getloadavg(), boards=len(rows), decoded=len(done), exact=sum(r['lines_exact'] for r in done),
             sat=sum(r['route'] == 'SAT' for r in done), skipped=[r['n'] for r in rows if 'skipped' in r])
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
