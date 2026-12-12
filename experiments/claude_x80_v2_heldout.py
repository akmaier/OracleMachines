"""X80: policy v2 (X79's frozen worker) on the held-out panels (test on untouched original inputs).

Panels (bytes unchanged): W24 (380), W94 (128), X26 (78), W114 (30). Arms,
paired and interleaved (order alternates), 3 jobs, cold RLIMIT_CPU = 10 s, in
venv2: x80 = X79's frozen worker; x59 = X59's frozen worker (both manifests
checked).

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x80_v2_heldout W24DIR W94DIR X26DIR W114DIR
Written by Opus (Claude Opus 5.5) for todo.md task X80.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from math import comb
from pathlib import Path
import sys

OUT = Path('experiments/results/x80-v2-heldout')
PANELS = ('w24', 'w94', 'x26', 'w114')


def main(*dirs):
    import experiments.claude_u1_union as U
    import experiments.claude_x59_combined_policy as X59
    import experiments.claude_x79_policy_v2 as X79
    for m in (X59.MANIFEST, X79.MANIFEST):
        for f, hh in json.loads(m.read_text())['files'].items():
            assert U.file_hash(f) == hh, f'{f} changed after freezing'
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    for panel, d in zip(PANELS, dirs):
        for s in json.loads((Path(d) / 'sources.json').read_text()):
            a = (s.get('aliases') or [{}])[0]
            items.append((panel, d, s['id'], a.get('group') or s.get('group'), a.get('name') or s.get('name'), s.get('truth')))

    def pair(t):
        i, (panel, d, sid, grp, name, truth) = t
        row = dict(id=sid, truth=str(truth), status=None, certified_by=None)
        res = {}
        for a in (('x80', 'x59') if i % 2 == 0 else ('x59', 'x80')):
            if a == 'x80':
                res[a] = X79.one_x79(d, row)
            else:
                r = X59.one_x59(d, row)
                res[a] = dict(result=r['result'], route=r.get('route'), cpu=r.get('cpu'))
        return dict(panel=panel, id=sid, group=grp, name=name, truth=truth, **res)
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(pair, enumerate(items)))
    with (OUT / 'run.jsonl').open('w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = {}
    for panel in PANELS:
        g = [r for r in rows if r['panel'] == panel]
        plus = sum(ok(r, 'x80') and not ok(r, 'x59') for r in g)
        minus = sum(ok(r, 'x59') and not ok(r, 'x80') for r in g)
        n = plus + minus
        p = min(1.0, 2 * sum(comb(n, i) for i in range(min(plus, minus) + 1)) / 2 ** n) if n else 1.0
        s[panel] = dict(n=len(g), x80=sum(ok(r, 'x80') for r in g), x59=sum(ok(r, 'x59') for r in g), x80_only=plus, x59_only=minus,
                        sign_test_p=p, x80_routes=dict(Counter(r['x80']['route'] for r in g if ok(r, 'x80'))),
                        gains=[r['name'] for r in g if ok(r, 'x80') and not ok(r, 'x59')],
                        losses=[r['name'] for r in g if ok(r, 'x59') and not ok(r, 'x80')],
                        wrong=sum(r[a]['result'] == 'wrong' for r in g for a in ('x59', 'x80')),
                        errors=sum(r[a]['result'] == 'error' for r in g for a in ('x59', 'x80')))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:5])
