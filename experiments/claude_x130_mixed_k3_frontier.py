"""X130: the mixed k = 3 frontier at n >= 32 (growing-family bound, after X122 / X124 / X127).

X124 / X127: with v7g / v7j, renamed mixed k = 3 instances certify up to n = 24 but not at n = 32 (the 8 s shape-first
slice expires), and unrenamed k = 3, n = 48 also fails. Here X122's stage profile (X118's worker with X122's pigeon
walk; RLIMIT_CPU = 300 s, each class's CDCL capped at 120 s) runs on G1 sinz/adder, G2 order/commander/totalizer and
G3 bubble/sinz/commander at k = 3, n = 24, 32, 40, 48, base bytes and X75's transform at seed 130130. Reported per
input: per-stage CPU, per-class proof lines and CPU, the stage whose cumulative CPU first passes 8 s (v7g's shape slice)
and 10 s; per family: fitted exponents of total route CPU and of the largest class's proof lines vs n.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x130_mixed_k3_frontier WORKDIR
Written by Opus (Claude Opus 5.5) for todo.md task X130.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
from pathlib import Path

import experiments.claude_x118_mixed_frontier as X118
import experiments.claude_x122_canon_renumber as X122

OUT = Path('experiments/results/x130-mixed-k3-frontier')
NS = (24, 32, 40, 48)


def main(work):
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x58_shape_refusal as X58
    import experiments.claude_x75_class_invariance as X75
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'certs').mkdir(exist_ok=True)
    items = []
    for g, fs in X118.FAMILIES.items():
        for n in NS:
            cnf = X58.php(3, n, [fs[j % len(fs)] for j in range(n)])
            for pres, c in (('base', cnf), ('t0', X75.transform(cnf, 130130))):
                text = W6.dimacs([list(x) for x in c]).encode()
                p = work / 'src' / f'{g}_k3_n{n}_{pres}.cnf'
                p.write_bytes(text)
                items.append(dict(id=p.stem, family=g, n=n, presentation=pres, sha256=hashlib.sha256(text).hexdigest(), path=str(p)))
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for it, r in zip(items, ex.map(lambda it: X122.call(it['path'], work / 'certs'), items)):
            st = r['stages']
            cum, over8 = 0.0, None
            for e in st:
                cum += e['cpu'] + e.get('trim_cpu', 0)
                if over8 is None and cum > 8:
                    over8 = e['stage']
            cd = [e for e in st if e['stage'] == 'cdcl']
            row = dict({k: v for k, v in it.items() if k != 'path'}, result=r['result'], total_cpu=r['total_cpu'], first_over_8s=over8,
                       first_over_10s=r['first_stage_over_10s'], stages={e['stage']: round(sum(x['cpu'] + x.get('trim_cpu', 0) for x in st if x['stage'] == e['stage']), 3) for e in st},
                       classes=[dict(local=e.get('local'), members=e.get('members'), lines=e.get('lines'), cpu=round(e['cpu'] + e.get('trim_cpu', 0), 3), result=e.get('result')) for e in cd],
                       max_class_lines=max([e.get('lines') or 0 for e in cd] or [0]))
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps({k: row[k] for k in ('id', 'result', 'total_cpu', 'first_over_8s', 'first_over_10s', 'max_class_lines')}), flush=True)
    fit = lambda xs, ys: round(sum((math.log(x) - sum(map(math.log, xs)) / len(xs)) * (math.log(y) - sum(map(math.log, ys)) / len(ys)) for x, y in zip(xs, ys))
                               / sum((math.log(x) - sum(map(math.log, xs)) / len(xs)) ** 2 for x in xs), 2)
    s = {}
    for g in X118.FAMILIES:
        for pres in ('base', 't0'):
            gr = [r for r in rows if r['family'] == g and r['presentation'] == pres and r['result'] == 'verified']
            s[f'{g}_{pres}'] = dict(verified=len(gr), n=[r['n'] for r in gr], total_cpu=[r['total_cpu'] for r in gr], max_class_lines=[r['max_class_lines'] for r in gr],
                                    cpu_exponent=fit([r['n'] for r in gr], [r['total_cpu'] for r in gr]) if len(gr) >= 2 else None,
                                    lines_exponent=fit([r['n'] for r in gr], [r['max_class_lines'] for r in gr]) if len(gr) >= 2 else None)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    import sys
    main(sys.argv[1])
