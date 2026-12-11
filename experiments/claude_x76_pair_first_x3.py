"""X76: pair-first on X3's untouched panel (test on untouched original inputs, after X57 / X61).

X3's 356 sources (W24 / W6 / X26-style SAT-side sources; truth not recorded
in X3's sources.json) have never been run through pair-first. Each source,
bytes unchanged, gets X57's first two stages only (sat-shape, then X53
pair-first: seed 'pair' 5.5 s, 'any' 1.0 s) in a cold process with
RLIMIT_CPU = 10 s (X63's stage worker); every model is checked by
verify_model on the bytes. Comparator: X3's four arms (lift, match, cdcl,
dispatch) per source -- certified by any of them or not.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x76_pair_first_x3 X3DIR
Written by Opus (Claude Opus 5.5) for todo.md task X76.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/x76-pair-first-x3')


def main(x3dir):
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(x3dir) / 'models_x76'
    d.mkdir(exist_ok=True)
    srcs = json.loads((Path(x3dir) / 'sources.json').read_text())
    x3 = defaultdict(dict)
    for l in open('experiments/results/x3-sat-structure/run.jsonl'):
        r = json.loads(l)
        x3[r['id']][r['arm']] = r['result']

    def one(s):
        cnf = d / f'{s["id"]}.cnf'                     # the model checker reads the source next to the model
        cnf.write_bytes((Path(x3dir) / 'src' / f'{s["id"]}.cnf').read_bytes())
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-c',
                             'import sys, experiments.claude_x63_pair_first_silent as X; X.stage(*sys.argv[1:])',
                             str(cnf), str(d)], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        shape = next((e['result'] for e in ev if e.get('attempt') == 'sat_shape'), None)
        res = next((e for e in ev if e.get('result') in ('model_checked', 'model_rejected')), None)
        row = dict(id=s['id'], group=s.get('group'), name=s.get('name'), sat_shape=shape,
                   result=res['result'] if res else ('timeout' if pr.returncode in (-24, -9) else 'error' if pr.returncode else 'none'),
                   mode=res['attempt'] if res else None, cpu=ev[-1]['cpu'] if ev else None,
                   x3_any=any(v == 'certified' for v in x3[s['id']].values()), x3=x3[s['id']])
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, srcs))
    with (OUT / 'run.jsonl').open('w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    ok = lambda r: r['result'] == 'model_checked'
    shaped = [r for r in rows if r['sat_shape'] == 'passed']
    s = dict(n=len(rows), sat_shaped=len(shaped), models_checked=sum(ok(r) for r in rows),
             models_rejected=sum(r['result'] == 'model_rejected' for r in rows), errors=sum(r['result'] == 'error' for r in rows),
             by_mode=dict(Counter(r['mode'] for r in rows if ok(r))),
             new_vs_x3=[r['name'] for r in rows if ok(r) and not r['x3_any']],
             x3_certified_shaped_missed=sum(1 for r in shaped if r['x3_any'] and not ok(r)),
             by_group={g: dict(shaped=sum(1 for r in shaped if r['group'] == g), models=sum(ok(r) for r in rows if r['group'] == g))
                       for g in sorted({str(r['group']) for r in rows})},
             cpu_max=max((r['cpu'] or 0) for r in rows if ok(r)) if any(ok(r) for r in rows) else None)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
