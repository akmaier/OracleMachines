"""S19 batch B.
  S19-15  AC16's 20 slowest non-member membership tests (by recorded CPU, any cell) rerun under AG2's ag2-1 ledger at
          caps 5 s and 60 s (the whole source's tests via AG2.one; the named cell's status and CPU reported): is D17-06's
          3.6-5.0 s gap stable, and do any new caps appear?
  S19-18  AT12's repaired nonogram decoding on mixed boards: seeded boards n = 5-12 (seed 's19-18:<n>') where each row
          and each column is, with probability 0.2 each, forced full or empty, the rest random; blinded 's19-18:b:<n>';
          AR8.decode exactness (mapped back) and AR8.route verdict with checked model.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_s19_batch_b SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md tasks S19-15, S19-18.
"""
import json
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/s19-batch-b')


def main(scratch):
    sys.path.insert(0, 'verifier')
    scratch = Path(scratch)
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    import experiments.claude_ac16_ordered_cells as AC16
    import experiments.claude_ag2_cap_ledger as AG2
    rows = [json.loads(l) for l in open('experiments/results/ac16-ordered-cells/run.jsonl')]
    tests = sorted(((r['mcpu'][c], r['id'], c) for r in rows for c, m in r['member'].items() if not m and r['mcpu'][c] < 4.95), reverse=True)[:20]
    its = {sid: (path, hx, truth) for sid, path, hx, truth in AC16.items(scratch / 'w6')}
    out = []
    cache = {}
    for cpu0, sid, cell in tests:
        path, hx, truth = its[sid]
        raw = Path(path).read_bytes() if path else bytes.fromhex(hx)
        row = dict(id=sid, cell=cell, ac16_cpu=cpu0)
        for cap in (5.0, 60.0):
            key = (sid, cap)
            if key not in cache:
                cache[key] = AG2.one((sid, raw.hex(), truth, cap))
            r = cache[key]
            row[f'cap{int(cap)}'] = dict(status=r['member'][cell], cpu=r['mcpu'][cell])
        out.append(row)
        print(json.dumps(row), flush=True)
    res['S19-15'] = dict(tests=out, max_decline_cpu=max(max(r['cap5']['cpu'], r['cap60']['cpu']) for r in out),
                         new_caps=[r['id'] for r in out if 'cap' in (r['cap5']['status'], r['cap60']['status'])],
                         status_changes=[r['id'] for r in out if r['cap5']['status'] != r['cap60']['status']])
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ap4_nonogram as AP4
    import experiments.claude_ar1_costas_recognition as AR1
    import experiments.claude_ar8_nonogram_route as AR8
    out = []
    for n in range(5, 13):
        rng = random.Random(f's19-18:{n}')
        grid = [[int(rng.random() < 0.5) for _ in range(n)] for _ in range(n)]
        for r in range(n):
            u = rng.random()
            if u < 0.2:
                grid[r] = [1] * n
            elif u < 0.4:
                grid[r] = [0] * n
        for c in range(n):
            u = rng.random()
            if u < 0.2:
                for r in range(n):
                    grid[r][c] = 1
            elif u < 0.4:
                for r in range(n):
                    grid[r][c] = 0
        rows_c = [AP4.runs(r) for r in grid]
        cols_c = [AP4.runs([grid[r][j] for r in range(n)]) for j in range(n)]
        sizes = [len(AP4.placements(n, c)) for c in rows_c + cols_c]
        cnf = AP4.encode(n, rows_c, cols_c)
        seed = f's19-18:b:{n}'
        b = [tuple(c) for c in AC17.blind(cnf, seed)]
        back = AR1.blind_map(cnf, seed)
        lines, why = AR8.decode(b)
        true_groups, top = set(), n * n
        for s in sizes:
            true_groups.add(frozenset(range(top + 1, top + s + 1)))
            top += s
        dec = {frozenset(abs(back[l]) for l in g) for _, g, _ in lines} if lines else set()
        t = time.process_time()
        r = AR8.route(b)
        out.append(dict(n=n, single_placement_lines=sum(s == 1 for s in sizes), clauses=len(cnf), decoded=len(lines) if lines else 0, why=why,
                        exact=dec == true_groups, route=r[0], info=str(r[1])[:60], cpu=round(time.process_time() - t, 3)))
        print(json.dumps(out[-1]), flush=True)
    res['S19-18'] = out
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
