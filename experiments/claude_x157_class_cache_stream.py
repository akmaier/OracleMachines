"""X157: a class-proof cache across a stream of presentations (after X152), against v7k6 run cold per query.

Stream (frozen here): two X58 mixes used nowhere before, N1 ('totalizer', 'bubble', 'adder', 'order') and
N2 ('order', 'sinz', 'commander', 'bubble'); k = 3; n = 24, 32, 40, 48; UNSAT; per (mix, n) the base bytes followed by 5
X75 renamings (seeds 157157 + 10 b + t): 48 queries in that order. Byte hashes checked against earlier panels.
Arms:
  cached  one persistent process; per query, with a 10 s CPU slice (V93.run_slice): X152's pipeline (holes, split,
          X103 ordering with the cache's forms as the known set, classes, walk); per class: a cached proof (keyed by the
          walked representative's canon_signed form) is transported (X152's mapping), otherwise V89 CDCL + X54 trim on
          the class and the proof is stored; then the oracle-cert-4 certificate is verified by v4 on the query's bytes.
          Proofs solved during a query are stored even if that query's slice expires (a later query may use them; they
          are verified only on use, inside v4 on the using query)
  cold    v7k6 (X153), one cold process per query, RLIMIT_CPU = 10 s
Reported: certified per query position (base, renaming 1..5) and n, cache hits / misses, CPU per query, 0 wrong.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x157_class_cache_stream PANELDIR
Written by Opus (Claude Opus 5.5) for todo.md task X157.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time

import experiments.claude_x152_class_proof_transport as X152

OUT = Path('experiments/results/x157-class-cache-stream')
MIXES = {'N1': ('totalizer', 'bubble', 'adder', 'order'), 'N2': ('order', 'sinz', 'commander', 'bubble')}
PRIOR = ['experiments/results/x102-untouched-mixes-policy/run.jsonl', 'experiments/results/x96-canon-binary/run.jsonl',
         'experiments/results/x13-locked-holdout/run.jsonl', 'experiments/results/x107-second-holdout/run.jsonl',
         'experiments/results/x127-third-holdout/run.jsonl', 'experiments/results/x133-v5-holdout/run.jsonl',
         'experiments/results/x145-v7j6/run.jsonl', 'experiments/results/x153-v7k6-portfolio/run.jsonl']


def stream():
    import experiments.claude_x58_shape_refusal as X58
    import experiments.claude_x75_class_invariance as X75
    out, b = [], 0
    for fam, pat in MIXES.items():
        for n in (24, 32, 40, 48):
            cnf = X58.php(3, n, [pat[j % len(pat)] for j in range(n)])
            out.append((f'{fam}_k3_n{n}_base', fam, n, 0, cnf))
            for t in range(5):
                out.append((f'{fam}_k3_n{n}_t{t}', fam, n, t + 1, X75.transform(cnf, 157157 + 10 * b + t)))
            b += 1
    return out


def cached_query(path, cache, outdir):
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x54_trimmed_hole_proof as X54
    import verify_certificate as V1
    import verify_certificate_v4 as V4
    info = dict(hits=0, misses=0)
    raw, cnf, fam, holes, cls, pre, st = X152.pipeline(path, known=cache['pre_forms'])
    cache['pre_forms'] |= set(pre)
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
            proof = X54.trim(p, [list(c) for c in r[1]])
            cache['classes'][f] = b = dict(lits=list(h0['lits']), local=[list(c) for c in h0['local']], top=top, proof=proof)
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


def main(panel):
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x125_policy_v7i as V7J
    OUT.mkdir(parents=True, exist_ok=True)
    prior = {json.loads(l).get('sha256') for p in PRIOR for l in open(p)}
    panel = Path(panel)
    for d in ('src', 'certs_cached', 'certs_cold'):
        (panel / d).mkdir(parents=True, exist_ok=True)
    items = []
    for sid, fam, n, pos, cnf in stream():
        text = W6.dimacs([list(c) for c in cnf]).encode()
        h = hashlib.sha256(text).hexdigest()
        assert h not in prior, f'{sid} already used'
        (panel / 'src' / f'{sid}.cnf').write_bytes(text)
        items.append(dict(id=sid, family=fam, n=n, position=pos, sha256=h))
    cache = dict(pre_forms=set(), classes={})
    rows = []
    with (OUT / 'run.jsonl').open('w') as f:
        for it in items:
            p = panel / 'src' / f"{it['id']}.cnf"
            t = time.process_time()
            info = dict(hits=0, misses=0)
            try:
                res = V93.run_slice(lambda: cached_query(p, cache, panel / 'certs_cached'), 10)
            except (V93.Slice, TimeoutError):
                res = None
            cpu = time.process_time() - t
            if res is None:
                cached = dict(result='timeout', cpu=10.0)
            else:
                cached = dict(result=res[0], cpu=round(cpu, 3), **res[1])
            cold = V7J.call_full('experiments.claude_x153_v7k6_portfolio', p, 'False', panel / 'certs_cold', f"{it['id']}__cold")
            r = dict(it, cached=cached, cold=dict(result=cold['result'], route=cold['route'], cpu=cold['cpu']), cache_classes=len(cache['classes']))
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(id=r['id'], cached=cached, cold=r['cold'], cache=r['cache_classes'])), flush=True)
    ok = lambda r, a: r[a]['result'] in ('verified', 'certified')
    s = dict(n=len(rows), cached=sum(ok(r, 'cached') for r in rows), cold=sum(ok(r, 'cold') for r in rows),
             cached_only=[r['id'] for r in rows if ok(r, 'cached') and not ok(r, 'cold')], cold_only=[r['id'] for r in rows if ok(r, 'cold') and not ok(r, 'cached')],
             rejected=sum(r['cached']['result'] == 'rejected' for r in rows),
             by_position={pos: dict(cached=sum(ok(r, 'cached') for r in rows if r['position'] == pos), cold=sum(ok(r, 'cold') for r in rows if r['position'] == pos),
                                    n=sum(r['position'] == pos for r in rows)) for pos in range(6)},
             by_n={n: dict(cached=sum(ok(r, 'cached') for r in rows if r['n'] == n), cold=sum(ok(r, 'cold') for r in rows if r['n'] == n)) for n in (24, 32, 40, 48)},
             cpu_on_both=dict(cached=round(sum(r['cached']['cpu'] for r in rows if ok(r, 'cached') and ok(r, 'cold')), 2),
                              cold=round(sum(r['cold']['cpu'] for r in rows if ok(r, 'cached') and ok(r, 'cold')), 2)),
             hits=sum(r['cached'].get('hits', 0) for r in rows), misses=sum(r['cached'].get('misses', 0) for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
