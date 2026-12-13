"""X166: v7k8 = v7k7 with verifier v6's RUP checker (X165) everywhere in the worker, against v7k7, on a fresh stream.

v7k8 worker: before anything else, verify_certificate.check_rup is replaced by verify_certificate_v6.check_rup (same
semantics, X165: identical verdicts on 98 certificates and 1,866 RUP decisions), so every v4 verification in the process
(the class-cache certificates and v7k6's own certificates) uses the faster checker; then X158's v7k7 worker runs
unchanged (7 s cache slice, eager disk cache, v7k6 fallback).
Stream (frozen in protocol.json before generation; hashes checked against earlier panels): two X58 mixes used nowhere
before, Q1 ('commander', 'adder', 'sinz', 'totalizer') and Q2 ('totalizer', 'order', 'bubble', 'sinz', 'adder');
k = 3; n = 32, 40, 48, 56; UNSAT; per (mix, n) base bytes + 5 X75 renamings (seeds 166166 + 10 b + t), then one unrelated
W6 source (seeded sample of 8) -> 56 queries. Both arms run sequentially over the stream, each with its own empty cache.
Reported: certified per arm by position and n, v7k8-only / v7k7-only, 0 wrong / rejected, CPU on both.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x166_v7k8_stream freeze
  python3 -m experiments.claude_x166_v7k8_stream run PANELDIR W6DIR
  python3 -m experiments.claude_x166_v7k8_stream one CNF TRUTH OUTDIR NAME   (worker; cache dir from env X158_CACHE)
Written by Opus (Claude Opus 5.5) for todo.md task X166.
"""
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import sys

OUT = Path('experiments/results/x166-v7k8-stream')
PROTOCOL = OUT / 'protocol.json'
MIXES = {'Q1': ('commander', 'adder', 'sinz', 'totalizer'), 'Q2': ('totalizer', 'order', 'bubble', 'sinz', 'adder')}
NS = (32, 40, 48, 56)
RULE = ('Adopt v7k8 over v7k7 iff 0 wrong / rejected in both arms and v7k8-only >= v7k7-only with v7k7-only = 0. '
        'Nothing is changed after generation.')
PRIOR = ['experiments/results/x102-untouched-mixes-policy/run.jsonl', 'experiments/results/x96-canon-binary/run.jsonl',
         'experiments/results/x13-locked-holdout/run.jsonl', 'experiments/results/x107-second-holdout/run.jsonl',
         'experiments/results/x127-third-holdout/run.jsonl', 'experiments/results/x133-v5-holdout/run.jsonl',
         'experiments/results/x145-v7j6/run.jsonl', 'experiments/results/x153-v7k6-portfolio/run.jsonl',
         'experiments/results/x157-class-cache-stream/run.jsonl', 'experiments/results/x158-v7k7-stream/run.jsonl']


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import verify_certificate as V1
    import verify_certificate_v6 as V6
    V1.check_rup = V6.check_rup
    import experiments.claude_x158_v7k7_stream as X158
    X158.worker(cnf_path, truth, outdir, name)


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    files = ['experiments/claude_x166_v7k8_stream.py', 'experiments/claude_x158_v7k7_stream.py', 'verifier/verify_certificate_v6.py',
             'verifier/verify_certificate_v4.py', 'verifier/verify_certificate.py']
    PROTOCOL.write_text(json.dumps(dict(task='X166', candidate='v7k8 = v7k7 with v6 check_rup', comparator='v7k7 (X158)',
                                        files={f: U.file_hash(f) for f in files}, mixes={k: list(v) for k, v in MIXES.items()}, k=3, n=list(NS),
                                        stream='per (mix, n): base + 5 renamings, then 1 W6 source; 56 queries; each arm sequential with its own cache',
                                        acceptance_rule=RULE), indent=1))
    print(PROTOCOL.read_text())


def run(panel, w6):
    import experiments.claude_u1_union as U
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x58_shape_refusal as X58
    import experiments.claude_x75_class_invariance as X75
    import experiments.claude_x125_policy_v7i as V7J
    proto = json.loads(PROTOCOL.read_text())
    for f, hh in proto['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after freezing'
    prior = {json.loads(l).get('sha256') for p in PRIOR for l in open(p)}
    panel = Path(panel)
    (panel / 'src').mkdir(parents=True, exist_ok=True)
    srcs = json.loads((Path(w6) / 'sources.json').read_text())
    w6ids = random.Random('x166:w6').sample(sorted(s['id'] for s in srcs), 8)
    truth = {s['id']: s.get('truth') for s in srcs}
    items, b = [], 0
    for fam, pat in MIXES.items():
        for n in NS:
            cnf = X58.php(3, n, [pat[j % len(pat)] for j in range(n)])
            for t in [None] + list(range(5)):
                c = cnf if t is None else X75.transform(cnf, 166166 + 10 * b + t)
                text = W6.dimacs([list(x) for x in c]).encode()
                h = hashlib.sha256(text).hexdigest()
                assert h not in prior
                sid = f'{fam}_k3_n{n}_{"base" if t is None else "t" + str(t)}'
                (panel / 'src' / f'{sid}.cnf').write_bytes(text)
                items.append(dict(id=sid, kind='mix', n=n, position=0 if t is None else t + 1, truth=False, sha256=h))
            wid = w6ids[b]
            shutil.copy(Path(w6) / 'src' / f'{wid}.cnf', panel / 'src' / f'w6_{wid}.cnf')
            items.append(dict(id=f'w6_{wid}', kind='w6', n=None, position=None, truth=truth[wid]))
            b += 1
    (panel / 'sources.json').write_text(json.dumps(items, indent=1))
    res = {}
    for arm, mod in (('v7k7', 'experiments.claude_x158_v7k7_stream'), ('v7k8', 'experiments.claude_x166_v7k8_stream')):
        cache = panel / f'cache_{arm}'
        if cache.exists():
            shutil.rmtree(cache)
        os.environ['X158_CACHE'] = str(cache)
        (panel / f'certs_{arm}').mkdir(exist_ok=True)
        res[arm] = []
        for it in items:
            r = V7J.call_full(mod, panel / 'src' / f"{it['id']}.cnf", 'None', panel / f'certs_{arm}', f"{it['id']}__{arm}")
            res[arm].append(r)
            print(arm, it['id'], json.dumps((r['result'], r['route'], r['cpu'])), flush=True)
    rows = [dict(it, v7k7=a, v7k8=b_) for it, a, b_ in zip(items, res['v7k7'], res['v7k8'])]
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r, a: r[a]['result'] == 'certified'
    wrong = lambda r, a: ok(r, a) and r['truth'] is not None and r[a].get('answer') is not None and bool(r[a]['answer']) != r['truth']
    mix = [r for r in rows if r['kind'] == 'mix']
    s = dict(n=len(rows), v7k8=sum(ok(r, 'v7k8') for r in rows), v7k7=sum(ok(r, 'v7k7') for r in rows),
             v7k8_only=[r['id'] for r in rows if ok(r, 'v7k8') and not ok(r, 'v7k7')], v7k7_only=[r['id'] for r in rows if ok(r, 'v7k7') and not ok(r, 'v7k8')],
             wrong={a: sum(wrong(r, a) for r in rows) for a in ('v7k8', 'v7k7')},
             rejected_or_error={a: sum(r[a]['result'] in ('rejected', 'error', 'wrong') for r in rows) for a in ('v7k8', 'v7k7')},
             by_n={n: dict(v7k8=sum(ok(r, 'v7k8') for r in mix if r['n'] == n), v7k7=sum(ok(r, 'v7k7') for r in mix if r['n'] == n), of=12) for n in NS},
             by_position={p: dict(v7k8=sum(ok(r, 'v7k8') for r in mix if r['position'] == p), v7k7=sum(ok(r, 'v7k7') for r in mix if r['position'] == p)) for p in range(6)},
             w6=dict(v7k8=sum(ok(r, 'v7k8') for r in rows if r['kind'] == 'w6'), v7k7=sum(ok(r, 'v7k7') for r in rows if r['kind'] == 'w6')),
             cpu_on_both={a: round(sum(r[a]['cpu'] for r in rows if ok(r, 'v7k8') and ok(r, 'v7k7')), 2) for a in ('v7k8', 'v7k7')})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    elif sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
