"""X74: shape classes inside the combined one-clock policy, on untouched panels (after X66 / X67 / X73).

Arm 'x74': X59's frozen worker with, in-process (X59's files unchanged,
hashes checked):
  - step 4 (X48's single-class shape construct) replaced by X73's 'tree'
    construct: X60 shape classes, one tree-counter CDCL proof per class,
    X54 trimming, signed refs (oracle-cert-4, checked by v4);
  - deviation 1: sources that X47's pre-filter declines only for P3 (holes
    with unequal clause counts, i.e. mixed encodings) are admitted to steps
    3-4 -- otherwise the shape step never sees w76_mixed (checked: P3
    decline, then v67 timeout);
  - deviation 2: step 4's slice 3.0 s -> 5.0 s (X73's tree build on the mto
    k = 3, n = 64 sources is 3.9-5.2 s; with 3.0 s the step slices).
Arm 'x59': X59's frozen worker unchanged.
Panels (bytes unchanged): W94 (128), X26 (78), W114 (30); paired and
interleaved (arm order alternates), 3 jobs, cold RLIMIT_CPU = 10 s.
Both arms run in the rebuilt scratch venv (venv2: networkx 3.7, z3 5.5.0).

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x74_classes_in_policy W94DIR X26DIR W114DIR
  python3 -m experiments.claude_x74_classes_in_policy one CNF TRUTH OUTDIR NAME   (x74 worker)
Written by Opus (Claude Opus 5.5) for todo.md task X74.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from math import comb
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/x74-classes-in-policy')
SHAPE_SLICE = 5.0


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_x48_shape_construct as X48
    import experiments.claude_x59_combined_policy as X59
    import experiments.claude_x73_counter_choice as X73
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x47_prefiltered_construct as X47
    X48.construct = lambda cnf: X73.construct(cnf, 'tree')
    pre = X47.prefilter
    X47.prefilter = lambda cnf: (lambda r: (True, 'P3 (unequal holes) admitted for shape classes') if r == (False, 'P3') else r)(pre(cnf))
    run_slice = V93.run_slice
    V93.run_slice = lambda fn, s: run_slice(fn, SHAPE_SLICE if s == 3.0 else s)   # X59's only 3.0 s slice is step 4
    X59.worker(cnf_path, truth, outdir, name)


def one_x74(pdir, row):
    d = Path(pdir) / 'certs_x74'
    d.mkdir(exist_ok=True)
    name = f'{row["id"]}__x74'
    for p in d.glob(f'{name}.*'):
        p.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x74_classes_in_policy', 'one',
                         str(Path(pdir) / 'src' / f'{row["id"]}.cnf'), str(row['truth']), str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    if fin:
        return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'])
    to = pr.returncode in (-24, -9, 152, 137)
    return dict(result='timeout' if to else 'error', route=None, cpu=10.0 if to else None, stderr=None if to else pr.stderr[-300:])


def main(*dirs):
    import experiments.claude_u1_union as U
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
        row = dict(id=sid, truth=str(truth))
        res = {}
        for a in (('x74', 'x59') if i % 2 == 0 else ('x59', 'x74')):
            if a == 'x74':
                res[a] = one_x74(d, row)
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
    for panel in ('w94', 'x26', 'w114'):
        g = [r for r in rows if r['panel'] == panel]
        plus = sum(ok(r, 'x74') and not ok(r, 'x59') for r in g)
        minus = sum(ok(r, 'x59') and not ok(r, 'x74') for r in g)
        n = plus + minus
        p = min(1.0, 2 * sum(comb(n, i) for i in range(min(plus, minus) + 1)) / 2 ** n) if n else 1.0
        s[panel] = dict(n=len(g), x74=sum(ok(r, 'x74') for r in g), x59=sum(ok(r, 'x59') for r in g), x74_only=plus, x59_only=minus,
                        sign_test_p=p, x74_routes=dict(Counter(r['x74']['route'] for r in g if ok(r, 'x74'))),
                        gains=[r['name'] for r in g if ok(r, 'x74') and not ok(r, 'x59')],
                        losses=[r['name'] for r in g if ok(r, 'x59') and not ok(r, 'x74')],
                        wrong=sum(r[a]['result'] == 'wrong' for r in g for a in ('x59', 'x74')),
                        errors=sum(r[a]['result'] == 'error' for r in g for a in ('x59', 'x74')))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    else:
        main(*sys.argv[1:4])
