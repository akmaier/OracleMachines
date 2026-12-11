"""X62: X59's frozen combined policy on untouched W24 (test on untouched inputs).

W24's 380 sources (226 SAT, 154 UNSAT), unchanged bytes from W24's prepared
directory. Arms, paired and interleaved (order alternates), 3 jobs, cold
RLIMIT_CPU = 10 s each:
  x59  X59's frozen worker (sat-shape / pair-first -> P0 -> pre-filter ->
       construct -> shape -> X1 w6order); X59's manifest hashes are checked
  x1   X1's w6order worker
Comparator also: W106's cold v3 status per source (337 certified; a
multi-process union, not one clock).

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x62_combined_w24 W24DIR
Written by Opus (Claude Opus 5.5) for todo.md task X62.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from math import comb
from pathlib import Path
import sys

OUT = Path('experiments/results/x62-combined-w24')


def main(w24dir):
    import experiments.claude_u1_union as U
    import experiments.claude_x1_one_clock as X1
    import experiments.claude_x59_combined_policy as X59
    man = json.loads(X59.MANIFEST.read_text())
    for f, hh in man['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after X59 was frozen'
    OUT.mkdir(parents=True, exist_ok=True)
    w106 = {r['id']: r for r in map(json.loads, open('experiments/results/w106-cold-v3/run.jsonl')) if r['panel'] == 'w24'}
    srcs = json.loads((Path(w24dir) / 'sources.json').read_text())

    def pair(t):
        i, s = t
        row = dict(id=s['id'], truth=str(s['truth']), status=w106.get(s['id'], {}).get('status'), certified_by=None)
        grp = s['aliases'][0]['group']
        res = {}
        for a in (('x59', 'x1') if i % 2 == 0 else ('x1', 'x59')):
            r = X59.one_x59(w24dir, row) if a == 'x59' else X1.one(w24dir, grp, row, 'w6order')
            res[a] = dict(result=r['result'], route=r.get('route'), cpu=r.get('cpu'))
        return dict(id=s['id'], group=grp, name=s['aliases'][0]['name'], truth=s['truth'], w106=row['status'], **res)
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(pair, enumerate(srcs)))
    with (OUT / 'run.jsonl').open('w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    ok = lambda r, a: r[a]['result'] == 'certified'
    plus = sum(ok(r, 'x59') and not ok(r, 'x1') for r in rows)
    minus = sum(ok(r, 'x1') and not ok(r, 'x59') for r in rows)
    n = plus + minus
    p = min(1.0, 2 * sum(comb(n, i) for i in range(min(plus, minus) + 1)) / 2 ** n) if n else 1.0
    s = dict(n=len(rows), x59=sum(ok(r, 'x59') for r in rows), x1=sum(ok(r, 'x1') for r in rows), w106=sum(r['w106'] == 'certified' for r in rows),
             x59_only=plus, x1_only=minus, sign_test_p=p,
             x59_vs_w106=dict(gained=sum(ok(r, 'x59') and r['w106'] != 'certified' for r in rows),
                              lost=sum(not ok(r, 'x59') and r['w106'] == 'certified' for r in rows)),
             x59_by_route=dict(Counter(r['x59']['route'] for r in rows if ok(r, 'x59'))),
             gains_vs_x1_by_route=dict(Counter(r['x59']['route'] for r in rows if ok(r, 'x59') and not ok(r, 'x1'))),
             sat_routes=dict(Counter(r['x59']['route'] for r in rows if ok(r, 'x59') and r['truth'] is True)),
             by_group={g: dict(x59=sum(ok(r, 'x59') for r in rows if r['group'] == g), x1=sum(ok(r, 'x1') for r in rows if r['group'] == g),
                               n=sum(r['group'] == g for r in rows)) for g in sorted({r['group'] for r in rows})},
             wrong=sum(r[a]['result'] == 'wrong' for r in rows for a in ('x1', 'x59')),
             errors=sum(r[a]['result'] == 'error' for r in rows for a in ('x1', 'x59')))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
