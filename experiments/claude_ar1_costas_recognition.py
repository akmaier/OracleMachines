"""AR1: AQ9's Costas recognition is complete for every order n >= 4 on AN4's encoding (proof in the result doc); checked
here on fresh blindings (seed 'ar1:<n>') of AN4's plain sources n = 4-20: the recovered row order and column order, mapped
back through the blinding, must be the true rows 0..n-1 and columns 0..n-1, each up to reversal; where AQ9 has a
construction, the full route's model is checked as well.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ar1_costas_recognition
Written by Opus (Claude Opus 5.5) for todo.md task AR1.
"""
import json
import os
from pathlib import Path
import random
import time

OUT = Path('experiments/results/ar1-costas-recognition')


def blind_map(cnf, seed):
    nv = max(abs(l) for c in cnf for l in c)
    r = random.Random(seed)
    perm = list(range(1, nv + 1))
    r.shuffle(perm)
    sg = {v: r.choice((1, -1)) for v in range(1, nv + 1)}
    back = {}
    for v in range(1, nv + 1):
        b = sg[v] * perm[v - 1]
        back[b], back[-b] = v, -v
    return back


def main():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_an4_costas as AN4
    import experiments.claude_aq9_costas_route as AQ9
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in range(4, 21):
        cnf = AN4.costas(n)
        seed = f'ar1:{n}'
        b = [tuple(c) for c in AC17.blind(cnf, seed)]
        back = blind_map(cnf, seed)
        t = time.process_time()
        rec = AQ9.recognize(b)
        rcpu = time.process_time() - t
        row = dict(n=n, clauses=len(cnf), recognize_cpu=round(rcpu, 3))
        if rec[0] == 'declined':
            row.update(recognized=False, why=rec[1])
        else:
            _, owner, pairs_of, rowg, colg, ri, corder = rec
            groups = [c for c in b if len(c) == n]

            def label(g):                       # canonical (kind, index) of a blinded group
                vs = [back[l] - 1 for l in groups[g]]
                rs, cs = {v // n for v in vs}, {v % n for v in vs}
                return ('row', rs.pop()) if len(rs) == 1 else ('col', cs.pop())
            rorder = sorted(ri, key=ri.get)
            rl = [label(g) for g in rorder]
            cl = [label(g) for g in corder]
            fwd = lambda kind: [(kind, i) for i in range(n)]
            row.update(recognized=True,
                       rows_ok=rl in (fwd('row'), fwd('row')[::-1]),
                       cols_ok=cl in (fwd('col'), fwd('col')[::-1]))
            if AQ9.costas_of(n) is not None:
                t = time.process_time()
                res = AQ9.route(b)
                row.update(route=res[0], route_cpu=round(time.process_time() - t, 3))
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(load=os.getloadavg(), orders=len(rows), recognized=sum(r['recognized'] for r in rows),
             orders_correct=sum(r.get('rows_ok', False) and r.get('cols_ok', False) for r in rows),
             routes_sat=[r['n'] for r in rows if r.get('route') == 'SAT'])
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
