"""X168: v7k10 = v7k9 with early cache seeding (forms after ordering, raw class proofs before trimming).

X167: at n = 48 no query completes a class (full ordering 4-6 s, then CDCL + trim 2-4 s per class), so nothing is
stored and every renaming starts cold. v7k10's cache route (otherwise X157's cached query with X164's write-through
cache, v6's RUP checker in the worker, the whole clock on split inputs as v7k9):
  (a) right after the X152 pipeline (ordering against known forms), the ordered pre-walk forms are written to the
      cache, so the next query's ordering stops at the first matching leaf
  (b) for a missing class, its untrimmed CDCL refutation is written to the cache as soon as CDCL returns UNSAT; X54's
      trim then runs and, if it finishes, replaces the stored proof by the trimmed one
Soundness is unchanged: a stored proof (raw or trimmed) is used only in a certificate that v4 (with v6's RUP checker)
verifies on the using query's bytes.
Stream (frozen in protocol.json before generation; hashes checked against earlier panels): two X58 mixes used nowhere
before, S1 ('bubble', 'totalizer', 'sinz', 'commander') and S2 ('adder', 'order', 'commander', 'sinz', 'bubble');
k = 3; n = 48, 56; UNSAT; per (mix, n) base bytes + 9 X75 renamings (seeds 168168 + 10 b + t), then one W6 source (4) ->
44 queries; each arm (v7k10, v7k9) runs sequentially with its own empty cache.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x168_v7k10_seed freeze
  python3 -m experiments.claude_x168_v7k10_seed run PANELDIR W6DIR
  python3 -m experiments.claude_x168_v7k10_seed one CNF TRUTH OUTDIR NAME   (worker; cache dir from env X158_CACHE)
Written by Opus (Claude Opus 5.5) for todo.md task X168.
"""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import sys
import time

OUT = Path('experiments/results/x168-v7k10-seed')
PROTOCOL = OUT / 'protocol.json'
MIXES = {'S1': ('bubble', 'totalizer', 'sinz', 'commander'), 'S2': ('adder', 'order', 'commander', 'sinz', 'bubble')}
NS = (48, 56)
RULE = ('Adopt v7k10 over v7k9 iff 0 wrong / rejected in both arms, v7k9-only = 0 and v7k10-only >= 0. '
        'Nothing is changed after generation.')
PRIOR = ['experiments/results/x102-untouched-mixes-policy/run.jsonl', 'experiments/results/x96-canon-binary/run.jsonl',
         'experiments/results/x13-locked-holdout/run.jsonl', 'experiments/results/x107-second-holdout/run.jsonl',
         'experiments/results/x127-third-holdout/run.jsonl', 'experiments/results/x133-v5-holdout/run.jsonl',
         'experiments/results/x145-v7j6/run.jsonl', 'experiments/results/x153-v7k6-portfolio/run.jsonl',
         'experiments/results/x157-class-cache-stream/run.jsonl', 'experiments/results/x158-v7k7-stream/run.jsonl',
         'experiments/results/x166-v7k8-stream/run.jsonl', 'experiments/results/x167-v7k9-fill/run.jsonl']


def seeded_query(path, cache, outdir, cd):
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x152_class_proof_transport as X152
    import experiments.claude_x54_trimmed_hole_proof as X54
    import verify_certificate as V1
    import verify_certificate_v4 as V4
    info = dict(hits=0, misses=0, raw_stored=0, trimmed=0)
    raw, cnf, fam, holes, cls, pre, st = X152.pipeline(path, known=cache['pre_forms'])
    cache['pre_forms'] |= set(pre)
    (cd / 'pre_forms.json').write_text(json.dumps(sorted(cache['pre_forms'])))          # (a) forms right after ordering
    k = (len(fam) - 1) // len(holes)
    out = [None] * len(holes)
    for members in cls.values():
        h0 = holes[members[0]]
        f = repr(V4.canon_signed(h0['lits'], h0['local']))
        top = max([abs(l) for c in h0['local'] for l in c] + [abs(l) for l in h0['lits']])
        b = cache['classes'].get(f)
        if b is None:
            info['misses'] += 1
            p = [tuple(c) for c in V1.normalize(h0['local'] + V1.tree_at_least(list(h0['lits']), k + 1, top))]
            r = V89.cdcl(p, Counter())
            if r[0] != 'UNSAT':
                return 'declined', info
            rawproof = [list(c) for c in r[1]]
            entry = dict(lits=list(h0['lits']), local=[list(c) for c in h0['local']], top=top, proof=rawproof, trimmed=False)
            cache['classes'][f] = entry                                                 # (b) raw proof stored now
            info['raw_stored'] += 1
            proof = X54.trim(p, rawproof)
            entry = dict(entry, proof=proof, trimmed=True)
            cache['classes'][f] = entry
            info['trimmed'] += 1
            b = entry
        else:
            info['hits'] += 1
        bi, bs = X152.canon_map(b['lits'], b['local'])
        ri, rs = X152.canon_map(h0['lits'], h0['local'])
        inv_r = {i: v for v, i in ri.items()}

        def mp(l, b=b, bi=bi, bs=bs, inv_r=inv_r, rs=rs, top=top):
            v = abs(l)
            if v > b['top']:
                return (top + (v - b['top'])) * (1 if l > 0 else -1)
            w = inv_r[bi[v]]
            return w * rs[w] * bs[v] * (1 if l > 0 else -1)
        out[members[0]] = dict(lits=h0['lits'], c=k, local=h0['local'], counter='tree', proof=[[mp(l) for l in line] for line in b['proof']])
        for i in members[1:]:
            out[i] = dict(lits=holes[i]['lits'], c=k, local=holes[i]['local'], counter='tree', ref=members[0], signed=True)
    name = Path(path).stem
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    pth = Path(outdir) / f'{name}.cert.json'
    pth.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                   pigeons=[list(c) for c in fam], holes=out)))
    ok, why = V4.verify(pth)
    return ('verified' if ok else 'rejected'), info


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
            res = V93.run_slice(lambda: seeded_query(cnf_path, cache, outdir, cd), budget)
        except (V93.Slice, TimeoutError):
            res = None
        if res is not None and res[0] == 'verified':
            print(json.dumps(dict(final='certified', route='class_cache', answer=False, cpu=round(time.process_time() - t0, 3), **res[1])), flush=True)
            return
        print(json.dumps(dict(attempt='class_cache', result='slice' if res is None else res[0], route_cpu=round(time.process_time() - t0, 3))), flush=True)
    import experiments.claude_x153_v7k6_portfolio as X153
    X153.worker(cnf_path, truth, outdir, name)


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    files = ['experiments/claude_x168_v7k10_seed.py', 'experiments/claude_x167_v7k9_fill.py', 'experiments/claude_x164_disk_cache_eager.py',
             'experiments/claude_x152_class_proof_transport.py', 'verifier/verify_certificate_v6.py', 'verifier/verify_certificate_v4.py']
    PROTOCOL.write_text(json.dumps(dict(task='X168', candidate='v7k10 (forms after ordering, raw proofs before trimming)', comparator='v7k9 (X167)',
                                        files={f: U.file_hash(f) for f in files}, mixes={k: list(v) for k, v in MIXES.items()}, k=3, n=list(NS),
                                        stream='per (mix, n): base + 9 renamings, then 1 W6 source; 44 queries; each arm sequential with its own cache',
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
    w6ids = random.Random('x168:w6').sample(sorted(s['id'] for s in srcs), 4)
    truth = {s['id']: s.get('truth') for s in srcs}
    items, b = [], 0
    for fam, pat in MIXES.items():
        for n in NS:
            cnf = X58.php(3, n, [pat[j % len(pat)] for j in range(n)])
            for t in [None] + list(range(9)):
                c = cnf if t is None else X75.transform(cnf, 168168 + 10 * b + t)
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
    for arm, mod in (('v7k9', 'experiments.claude_x167_v7k9_fill'), ('v7k10', 'experiments.claude_x168_v7k10_seed')):
        cache = panel / f'cache_{arm}'
        if cache.exists():
            shutil.rmtree(cache)
        os.environ['X158_CACHE'] = str(cache)
        (panel / f'certs_{arm}').mkdir(exist_ok=True)
        res[arm] = []
        for it in items:
            before = len(list(cache.glob('class_*.json'))) if cache.exists() else 0
            r = V7J.call_full(mod, panel / 'src' / f"{it['id']}.cnf", 'None', panel / f'certs_{arm}', f"{it['id']}__{arm}")
            r['class_files'] = len(list(cache.glob('class_*.json'))) if cache.exists() else 0
            r['files_added'] = r['class_files'] - before
            res[arm].append(r)
            print(arm, it['id'], json.dumps((r['result'], r['route'], r['cpu'], r['class_files'])), flush=True)
    rows = [dict(it, v7k9=a, v7k10=b_) for it, a, b_ in zip(items, res['v7k9'], res['v7k10'])]
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r, a: r[a]['result'] == 'certified'
    wrong = lambda r, a: ok(r, a) and r['truth'] is not None and r[a].get('answer') is not None and bool(r[a]['answer']) != r['truth']
    mix = [r for r in rows if r['kind'] == 'mix']
    s = dict(n=len(rows), v7k10=sum(ok(r, 'v7k10') for r in rows), v7k9=sum(ok(r, 'v7k9') for r in rows),
             v7k10_only=[r['id'] for r in rows if ok(r, 'v7k10') and not ok(r, 'v7k9')], v7k9_only=[r['id'] for r in rows if ok(r, 'v7k9') and not ok(r, 'v7k10')],
             wrong={a: sum(wrong(r, a) for r in rows) for a in ('v7k10', 'v7k9')},
             rejected_or_error={a: sum(r[a]['result'] in ('rejected', 'error', 'wrong') for r in rows) for a in ('v7k10', 'v7k9')},
             by_n={n: dict(v7k10=sum(ok(r, 'v7k10') for r in mix if r['n'] == n), v7k9=sum(ok(r, 'v7k9') for r in mix if r['n'] == n), of=20) for n in NS},
             by_position={p: dict(v7k10=sum(ok(r, 'v7k10') for r in mix if r['position'] == p), v7k9=sum(ok(r, 'v7k9') for r in mix if r['position'] == p)) for p in range(10)},
             w6=dict(v7k10=sum(ok(r, 'v7k10') for r in rows if r['kind'] == 'w6'), v7k9=sum(ok(r, 'v7k9') for r in rows if r['kind'] == 'w6')),
             class_files_end={a: rows[-1][a]['class_files'] for a in ('v7k10', 'v7k9')})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    elif sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
