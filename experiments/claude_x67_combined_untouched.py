"""X67: X59's frozen combined policy on untouched W94, X26 and W114 panels.

Prepared panels none of this week's routes was tuned on (bytes unchanged):
  W94   128 UNSAT encoded / presented PHP-like sources (W66-binary etc.)
  X26    78 held-out SAT encodings (truth not recorded; models are checked)
  W114   30 UNSAT modulo-totalizer tree sources
Arms, paired and interleaved (order alternates), 3 jobs, cold RLIMIT_CPU =
10 s: x59 (X59's frozen worker; manifest hashes checked) and x1 (X1 w6order).

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x67_combined_untouched W94DIR X26DIR W114DIR
Written by Opus (Claude Opus 5.5) for todo.md task X67.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from math import comb
from pathlib import Path
import sys

OUT = Path('experiments/results/x67-combined-untouched')


def main(*dirs):
    import experiments.claude_u1_union as U
    import experiments.claude_x1_one_clock as X1
    import experiments.claude_x59_combined_policy as X59
    man = json.loads(X59.MANIFEST.read_text())
    for f, hh in man['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after X59 was frozen'
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    for panel, d in zip(('w94', 'x26', 'w114'), dirs):
        for s in json.loads((Path(d) / 'sources.json').read_text()):
            a = (s.get('aliases') or [{}])[0]
            items.append((panel, d, s['id'], a.get('group') or s.get('group'), a.get('name') or s.get('name'), s.get('truth')))

    def pair(t):
        i, (panel, d, sid, grp, name, truth) = t
        row = dict(id=sid, truth=str(truth), status=None, certified_by=None)
        res = {}
        for a in (('x59', 'x1') if i % 2 == 0 else ('x1', 'x59')):
            r = X59.one_x59(d, row) if a == 'x59' else X1.one(d, grp, row, 'w6order')
            res[a] = dict(result=r['result'], route=r.get('route'), cpu=r.get('cpu'), answer=r.get('answer'))
        return dict(panel=panel, id=sid, group=grp, name=name, truth=truth, **res)
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(pair, enumerate(items)))
    with (OUT / 'run.jsonl').open('w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = {}
    for panel in ('w94', 'x26', 'w114'):
        g = [r for r in rows if r['panel'] == panel]
        plus = sum(ok(r, 'x59') and not ok(r, 'x1') for r in g)
        minus = sum(ok(r, 'x1') and not ok(r, 'x59') for r in g)
        n = plus + minus
        p = min(1.0, 2 * sum(comb(n, i) for i in range(min(plus, minus) + 1)) / 2 ** n) if n else 1.0
        s[panel] = dict(n=len(g), x59=sum(ok(r, 'x59') for r in g), x1=sum(ok(r, 'x1') for r in g), x59_only=plus, x1_only=minus,
                        sign_test_p=p, x59_routes=dict(Counter(r['x59']['route'] for r in g if ok(r, 'x59'))),
                        gains_by_route=dict(Counter(r['x59']['route'] for r in g if ok(r, 'x59') and not ok(r, 'x1'))),
                        wrong=sum(r[a]['result'] == 'wrong' for r in g for a in ('x1', 'x59')),
                        errors=sum(r[a]['result'] == 'error' for r in g for a in ('x1', 'x59')))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:4])
