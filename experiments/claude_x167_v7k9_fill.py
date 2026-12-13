"""X167: v7k9 = v7k8 where the class-cache route gets the whole clock on split inputs (filling the cache at n >= 48).

X166: with v7k8's 7 s cache slice no renamed k = 3, n >= 48 query certifies, because no query can solve and store all
classes in 7 s; v7k6 (the fallback) certifies no renamed k = 3, n >= 40 query anyway (X158 / X166).
v7k9 worker: verify_certificate.check_rup := v6's (as v7k8); parse, holes, Y2's split test; no split -> v7k6 unchanged;
split -> X157's cached query with X164's write-through disk cache in a slice of 9.5 s minus the CPU already used; if it
verifies, report it; if it declines (e.g. a class is not refuted: SAT siblings), run v7k6 in the remaining clock; if the
slice expires, the solved classes stay stored and v7k6 runs in what is left (usually nothing).
Stream (frozen in protocol.json before generation; hashes checked against earlier panels): two X58 mixes used nowhere
before, R1 ('adder', 'bubble', 'order', 'totalizer') and R2 ('sinz', 'commander', 'order', 'adder', 'totalizer');
k = 3; n = 40, 48, 56; UNSAT; per (mix, n) base bytes + 7 X75 renamings (seeds 167167 + 10 b + t), then one W6 source
(seeded sample of 6) -> 54 queries; each arm (v7k9, v7k8) runs sequentially with its own empty cache.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x167_v7k9_fill freeze
  python3 -m experiments.claude_x167_v7k9_fill run PANELDIR W6DIR
  python3 -m experiments.claude_x167_v7k9_fill one CNF TRUTH OUTDIR NAME   (worker; cache dir from env X158_CACHE)
Written by Opus (Claude Opus 5.5) for todo.md task X167.
"""
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import sys
import time

OUT = Path('experiments/results/x167-v7k9-fill')
PROTOCOL = OUT / 'protocol.json'
MIXES = {'R1': ('adder', 'bubble', 'order', 'totalizer'), 'R2': ('sinz', 'commander', 'order', 'adder', 'totalizer')}
NS = (40, 48, 56)
RULE = ('Adopt v7k9 over v7k8 iff 0 wrong / rejected in both arms, v7k8-only = 0 and v7k9-only >= 0; report per n and '
        'position. Nothing is changed after generation.')
PRIOR = ['experiments/results/x102-untouched-mixes-policy/run.jsonl', 'experiments/results/x96-canon-binary/run.jsonl',
         'experiments/results/x13-locked-holdout/run.jsonl', 'experiments/results/x107-second-holdout/run.jsonl',
         'experiments/results/x127-third-holdout/run.jsonl', 'experiments/results/x133-v5-holdout/run.jsonl',
         'experiments/results/x145-v7j6/run.jsonl', 'experiments/results/x153-v7k6-portfolio/run.jsonl',
         'experiments/results/x157-class-cache-stream/run.jsonl', 'experiments/results/x158-v7k7-stream/run.jsonl',
         'experiments/results/x166-v7k8-stream/run.jsonl']


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    t0 = time.process_time()
    sys.path.insert(0, 'verifier')
    import verify_certificate as V1
    import verify_certificate_v6 as V6
    V1.check_rup = V6.check_rup
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_y2_policy_v7b as Y2
    import verify_certificate_v4 as V4
    import verify_model as VM
    cnf = [tuple(c) for c in VM.read_dimacs(Path(cnf_path).read_bytes())]
    try:
        fam, holes = X60.holes_of(cnf)
        split = bool(holes) and Y2.artificial_split(holes, V4)
    except Exception:
        split = False
    if split:
        import experiments.claude_x157_class_cache_stream as X157
        import experiments.claude_x164_disk_cache_eager as X164
        cd = Path(os.environ['X158_CACHE'])
        cd.mkdir(parents=True, exist_ok=True)
        pf = cd / 'pre_forms.json'
        pre = set(json.loads(pf.read_text())) if pf.exists() else set()
        classes = X164.WriteThrough(cd, pre)
        for p in cd.glob('class_*.json'):
            e = json.loads(p.read_text())
            classes.store(e['form'], e['entry'])
        cache = dict(pre_forms=pre, classes=classes)
        budget = max(0.5, 9.5 - (time.process_time() - t0))
        try:
            res = V93.run_slice(lambda: X157.cached_query(cnf_path, cache, outdir), budget)
        except (V93.Slice, TimeoutError):
            res = None
        if res is not None and res[0] == 'verified':
            print(json.dumps(dict(final='certified', route='class_cache', answer=False, hits=res[1]['hits'], misses=res[1]['misses'],
                                  cpu=round(time.process_time() - t0, 3))), flush=True)
            return
        print(json.dumps(dict(attempt='class_cache', result='slice' if res is None else res[0], route_cpu=round(time.process_time() - t0, 3))), flush=True)
    import experiments.claude_x153_v7k6_portfolio as X153
    X153.worker(cnf_path, truth, outdir, name)


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    files = ['experiments/claude_x167_v7k9_fill.py', 'experiments/claude_x166_v7k8_stream.py', 'experiments/claude_x158_v7k7_stream.py',
             'verifier/verify_certificate_v6.py', 'verifier/verify_certificate_v4.py', 'verifier/verify_certificate.py']
    PROTOCOL.write_text(json.dumps(dict(task='X167', candidate='v7k9 (cache route gets the whole clock on split inputs)', comparator='v7k8 (X166)',
                                        files={f: U.file_hash(f) for f in files}, mixes={k: list(v) for k, v in MIXES.items()}, k=3, n=list(NS),
                                        stream='per (mix, n): base + 7 renamings, then 1 W6 source; 54 queries; each arm sequential with its own cache',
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
    w6ids = random.Random('x167:w6').sample(sorted(s['id'] for s in srcs), 6)
    truth = {s['id']: s.get('truth') for s in srcs}
    items, b = [], 0
    for fam, pat in MIXES.items():
        for n in NS:
            cnf = X58.php(3, n, [pat[j % len(pat)] for j in range(n)])
            for t in [None] + list(range(7)):
                c = cnf if t is None else X75.transform(cnf, 167167 + 10 * b + t)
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
    for arm, mod in (('v7k8', 'experiments.claude_x166_v7k8_stream'), ('v7k9', 'experiments.claude_x167_v7k9_fill')):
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
        res[arm + '_cache_files'] = len(list(cache.glob('class_*.json')))
    rows = [dict(it, v7k8=a, v7k9=b_) for it, a, b_ in zip(items, res['v7k8'], res['v7k9'])]
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r, a: r[a]['result'] == 'certified'
    wrong = lambda r, a: ok(r, a) and r['truth'] is not None and r[a].get('answer') is not None and bool(r[a]['answer']) != r['truth']
    mix = [r for r in rows if r['kind'] == 'mix']
    s = dict(n=len(rows), v7k9=sum(ok(r, 'v7k9') for r in rows), v7k8=sum(ok(r, 'v7k8') for r in rows),
             v7k9_only=[r['id'] for r in rows if ok(r, 'v7k9') and not ok(r, 'v7k8')], v7k8_only=[r['id'] for r in rows if ok(r, 'v7k8') and not ok(r, 'v7k9')],
             wrong={a: sum(wrong(r, a) for r in rows) for a in ('v7k9', 'v7k8')},
             rejected_or_error={a: sum(r[a]['result'] in ('rejected', 'error', 'wrong') for r in rows) for a in ('v7k9', 'v7k8')},
             by_n={n: dict(v7k9=sum(ok(r, 'v7k9') for r in mix if r['n'] == n), v7k8=sum(ok(r, 'v7k8') for r in mix if r['n'] == n), of=16) for n in NS},
             by_position={p: dict(v7k9=sum(ok(r, 'v7k9') for r in mix if r['position'] == p), v7k8=sum(ok(r, 'v7k8') for r in mix if r['position'] == p)) for p in range(8)},
             w6=dict(v7k9=sum(ok(r, 'v7k9') for r in rows if r['kind'] == 'w6'), v7k8=sum(ok(r, 'v7k8') for r in rows if r['kind'] == 'w6')),
             cache_files={a: res[a + '_cache_files'] for a in ('v7k8', 'v7k9')})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    elif sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
