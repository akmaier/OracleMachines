"""AT12: AS1's repair in AR8's decoding (claude_ar8_nonogram_route, AT12 lines): degenerate boards (all black, all white,
n = 3-8; blinded with seed 'at12:<kind>:<n>') decided; AS1's random boards n = 5-16 (same seeds) still decoded exactly;
AP4's 12 sources: firing unchanged (AR8's 6 solvable members).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_at12_nonogram_repair
Written by Opus (Claude Opus 5.5) for todo.md task AT12.
"""
import json
import os
from pathlib import Path
import random
import time

OUT = Path('experiments/results/at12-nonogram-repair')


def main():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_ap4_nonogram as AP4
    import experiments.claude_ar1_costas_recognition as AR1
    import experiments.claude_ar8_nonogram_route as AR8
    OUT.mkdir(parents=True, exist_ok=True)
    out = dict(degenerate=[], random=[], ap4=[])
    for kind, clue in (('black', lambda n: [n]), ('white', lambda n: [])):
        for n in range(3, 9):
            cnf = AP4.encode(n, [clue(n)] * n, [clue(n)] * n)
            b = AC17.blind(cnf, f'at12:{kind}:{n}')
            t = time.process_time()
            r = AR8.route(b)
            out['degenerate'].append(dict(kind=kind, n=n, result=r[0], info=str(r[1]), cpu=round(time.process_time() - t, 3)))
            print(json.dumps(out['degenerate'][-1]), flush=True)
    for n in range(5, 17):
        rng = random.Random(f'as1:grid:{n}')
        grid = [[int(rng.random() < 0.5) for _ in range(n)] for _ in range(n)]
        rows_c = [AP4.runs(r) for r in grid]
        cols_c = [AP4.runs([grid[r][j] for r in range(n)]) for j in range(n)]
        sizes = [len(AP4.placements(n, c)) for c in rows_c + cols_c]
        cnf = AP4.encode(n, rows_c, cols_c)
        seed = f'as1:{n}'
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
        out['random'].append(dict(n=n, exact=dec == true_groups, route=r[0], cpu=round(time.process_time() - t, 3)))
        print(json.dumps(out['random'][-1]), flush=True)
    for meta, _ in AP4.instances():
        item = dict(family='AP4', meta=meta, truth=meta['truth'], mod='experiments.claude_ap4_nonogram', tag='ap4', res='ap4-nonogram')
        b, name, truth = AM9.load(item)
        r = AR8.route(b)
        out['ap4'].append(dict(n=meta['n'], k=meta['k'], kind=meta['kind'], truth=truth, result=r[0]))
        print(json.dumps(out['ap4'][-1]), flush=True)
    out['summary'] = dict(degenerate_sat=sum(r['result'] == 'SAT' for r in out['degenerate']), degenerate=len(out['degenerate']),
                          random_exact=sum(r['exact'] for r in out['random']), random_sat=sum(r['route'] == 'SAT' for r in out['random']),
                          random=len(out['random']), ap4_fired=sum(r['result'] == 'SAT' for r in out['ap4']),
                          ap4_wrong=sum(r['result'] == 'SAT' and not r['truth'] for r in out['ap4']), load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out['summary']))


if __name__ == '__main__':
    main()
