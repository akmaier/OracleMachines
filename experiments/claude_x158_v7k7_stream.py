"""X158: v7k7 = v7k6 plus an eager on-disk class-proof cache (X164), on a fresh stream of presentations.

v7k7 worker (one cold process, RLIMIT_CPU = 10 s set first, one clock):
  1. parse, holes (X60), Y2's artificial-split test
  2. no split (e.g. base bytes): run v7k6's worker unchanged (X153), so every v7k6 route and slice is kept
  3. split (a renamed presentation): X157's cached query with X164's write-through disk cache (ordering against the
     cache's forms, transport of cached classes, CDCL + trim of missing classes stored as soon as solved,
     oracle-cert-4 certificate verified by v4 on the query's bytes) in a slice of 7 s; if it verifies, report it;
     otherwise run v7k6's worker in the remaining clock
Stream (frozen in protocol.json before generation; hashes checked against earlier panels): two X58 mixes used nowhere
before, P1 ('bubble', 'commander', 'totalizer', 'adder') and P2 ('sinz', 'order', 'adder', 'bubble', 'commander');
k = 2, 3; n = 24, 32, 40, 48; UNSAT; per (mix, k, n): base bytes, then 5 X75 renamings (seeds 158158 + 10 b + t); after
each (mix, k, n) group one unrelated W6 source (seeded sample of 16 W6 sources) -> 112 queries in a fixed order.
Arms: v7k7 run sequentially over the stream with one shared cache directory (empty at start); v7k6 cold per query.
Reported: certified per arm by position / k / n and on W6, v7k7-only / v7k6-only, 0 wrong / rejected, cache files,
and whether every v7k6 certification is kept.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x158_v7k7_stream freeze
  python3 -m experiments.claude_x158_v7k7_stream run PANELDIR W6DIR
  python3 -m experiments.claude_x158_v7k7_stream one CNF TRUTH OUTDIR NAME   (worker; cache dir from env X158_CACHE)
Written by Opus (Claude Opus 5.5) for todo.md task X158.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import sys
import time

OUT = Path('experiments/results/x158-v7k7-stream')
PROTOCOL = OUT / 'protocol.json'
MIXES = {'P1': ('bubble', 'commander', 'totalizer', 'adder'), 'P2': ('sinz', 'order', 'adder', 'bubble', 'commander')}
RULE = ('Adopt v7k7 iff 0 wrong / rejected in both arms and v7k7 keeps every v7k6 certification (v7k6-only = 0) while '
        'v7k7-only >= 0; report per position, k, n and the W6 interleave. Nothing is changed after generation.')
PRIOR = ['experiments/results/x102-untouched-mixes-policy/run.jsonl', 'experiments/results/x96-canon-binary/run.jsonl',
         'experiments/results/x13-locked-holdout/run.jsonl', 'experiments/results/x107-second-holdout/run.jsonl',
         'experiments/results/x127-third-holdout/run.jsonl', 'experiments/results/x133-v5-holdout/run.jsonl',
         'experiments/results/x145-v7j6/run.jsonl', 'experiments/results/x153-v7k6-portfolio/run.jsonl',
         'experiments/results/x157-class-cache-stream/run.jsonl']


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    t0 = time.process_time()
    sys.path.insert(0, 'verifier')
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
        try:
            res = V93.run_slice(lambda: X157.cached_query(cnf_path, cache, outdir), 7.0)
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
    import experiments.claude_aa17_cost_gate as AA17
    import experiments.claude_x125_policy_v7i as V7J
    OUT.mkdir(parents=True, exist_ok=True)
    files = ['experiments/claude_x158_v7k7_stream.py', 'experiments/claude_x153_v7k6_portfolio.py', 'experiments/claude_x145_v7j6.py',
             'experiments/claude_x157_class_cache_stream.py', 'experiments/claude_x164_disk_cache_eager.py',
             'experiments/claude_x152_class_proof_transport.py', 'experiments/claude_x103_target_cells.py']
    PROTOCOL.write_text(json.dumps(dict(task='X158', candidate='v7k7 = v7k6 + eager disk class-proof cache on split inputs', comparator='v7k6 cold',
                                        manifests={str(m): U.file_hash(str(m)) for m in (AA17.MANIFEST, V7J.MANIFEST)},
                                        files={f: U.file_hash(f) for f in files}, mixes={k: list(v) for k, v in MIXES.items()},
                                        stream='per (mix, k in 2,3, n in 24..48): base + 5 renamings, then 1 W6 source; 112 queries',
                                        acceptance_rule=RULE), indent=1))
    print(PROTOCOL.read_text())


def stream(w6):
    import experiments.claude_x58_shape_refusal as X58
    import experiments.claude_x75_class_invariance as X75
    srcs = json.loads((Path(w6) / 'sources.json').read_text())
    w6ids = random.Random('x158:w6').sample(sorted(s['id'] for s in srcs), 16)
    truth = {s['id']: s.get('truth') for s in srcs}
    out, b = [], 0
    for fam, pat in MIXES.items():
        for k in (2, 3):
            for n in (24, 32, 40, 48):
                cnf = X58.php(k, n, [pat[j % len(pat)] for j in range(n)])
                out.append((f'{fam}_k{k}_n{n}_base', 'mix', fam, k, n, 0, False, cnf))
                for t in range(5):
                    out.append((f'{fam}_k{k}_n{n}_t{t}', 'mix', fam, k, n, t + 1, False, X75.transform(cnf, 158158 + 10 * b + t)))
                wid = w6ids[b]
                out.append((f'w6_{wid}', 'w6', None, None, None, None, truth[wid], Path(w6) / 'src' / f'{wid}.cnf'))
                b += 1
    return out


def run(panel, w6):
    import experiments.claude_u1_union as U
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x125_policy_v7i as V7J
    proto = json.loads(PROTOCOL.read_text())
    for f, hh in proto['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after freezing'
    for mf, hh in proto['manifests'].items():
        assert U.file_hash(mf) == hh
    prior = {json.loads(l).get('sha256') for p in PRIOR for l in open(p)}
    panel = Path(panel)
    for d in ('src', 'certs_k7', 'certs_k6'):
        (panel / d).mkdir(parents=True, exist_ok=True)
    cache = panel / 'cache'
    if cache.exists():
        shutil.rmtree(cache)
    os.environ['X158_CACHE'] = str(cache)
    items = []
    for sid, kind, fam, k, n, pos, truth, src in stream(w6):
        p = panel / 'src' / f'{sid}.cnf'
        if kind == 'mix':
            text = W6.dimacs([list(c) for c in src]).encode()
            h = hashlib.sha256(text).hexdigest()
            assert h not in prior, f'{sid} already used'
            p.write_bytes(text)
        else:
            shutil.copy(src, p)
            h = hashlib.sha256(p.read_bytes()).hexdigest()
        items.append(dict(id=sid, kind=kind, family=fam, k=k, n=n, position=pos, truth=truth, sha256=h))
    (panel / 'sources.json').write_text(json.dumps(items, indent=1))
    rows = []
    with (OUT / 'run.jsonl').open('w') as f:
        for it in items:                                   # v7k7 sequential: the cache order is the stream order
            r7 = V7J.call_full('experiments.claude_x158_v7k7_stream', panel / 'src' / f"{it['id']}.cnf", 'None', panel / 'certs_k7', f"{it['id']}__k7")
            rows.append(dict(it, v7k7=r7))
            f.write(json.dumps(rows[-1]) + '\n')
            f.flush()
            print(json.dumps(dict(id=it['id'], v7k7=(r7['result'], r7['route'], r7['cpu']))), flush=True)

    def cold(t):
        return V7J.call_full('experiments.claude_x153_v7k6_portfolio', panel / 'src' / f"{t['id']}.cnf", 'None', panel / 'certs_k6', f"{t['id']}__k6")
    with ThreadPoolExecutor(3) as ex:
        for r, r6 in zip(rows, ex.map(cold, rows)):
            r['v7k6'] = r6
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r, a: r[a]['result'] == 'certified'
    wrong = lambda r, a: ok(r, a) and r['truth'] is not None and r[a].get('answer') is not None and bool(r[a]['answer']) != r['truth']
    mix = [r for r in rows if r['kind'] == 'mix']
    s = dict(n=len(rows), v7k7=sum(ok(r, 'v7k7') for r in rows), v7k6=sum(ok(r, 'v7k6') for r in rows),
             v7k7_only=[r['id'] for r in rows if ok(r, 'v7k7') and not ok(r, 'v7k6')], v7k6_only=[r['id'] for r in rows if ok(r, 'v7k6') and not ok(r, 'v7k7')],
             wrong={a: sum(wrong(r, a) for r in rows) for a in ('v7k7', 'v7k6')},
             rejected_or_error={a: sum(r[a]['result'] in ('rejected', 'error', 'wrong') for r in rows) for a in ('v7k7', 'v7k6')},
             w6=dict(n=sum(r['kind'] == 'w6' for r in rows), v7k7=sum(ok(r, 'v7k7') for r in rows if r['kind'] == 'w6'), v7k6=sum(ok(r, 'v7k6') for r in rows if r['kind'] == 'w6')),
             by_position={p: dict(v7k7=sum(ok(r, 'v7k7') for r in mix if r['position'] == p), v7k6=sum(ok(r, 'v7k6') for r in mix if r['position'] == p)) for p in range(6)},
             by_k_n={f'k{k} n{n}': dict(v7k7=sum(ok(r, 'v7k7') for r in mix if r['k'] == k and r['n'] == n), v7k6=sum(ok(r, 'v7k6') for r in mix if r['k'] == k and r['n'] == n), of=12)
                     for k in (2, 3) for n in (24, 32, 40, 48)},
             routes_v7k7={x: sum(r['v7k7']['route'] == x for r in rows if ok(r, 'v7k7')) for x in {r['v7k7']['route'] for r in rows if ok(r, 'v7k7')}},
             cache_files=len(list(cache.glob('class_*.json'))))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    elif sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
