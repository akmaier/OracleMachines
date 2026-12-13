"""X159: the n = 48 wall with a full class-proof cache (growing-family bound, after X157 / X158).

X157 / X158: even with every class cached, renamed k = 3 queries at n = 48 take about 8.5 s (ordering against the cached
forms plus v4 verification) and some never fit the clock. Here, for mixes N2 ('order', 'sinz', 'commander', 'bubble')
and P1 ('bubble', 'commander', 'totalizer', 'adder') at k = 3, n = 32, 40, 48, 56, 64: the base sibling is solved
offline (X152's base run, CDCL up to 300 s per class), then two renamings (X75 seeds 159159 + 10 n + t) are certified
from the full cache; per renaming the stages are timed separately (parse, holes, split, ordering against cached forms,
classes and walk, transport) and the same certificate is verified by v4 and by v5 (X126's verifier, same accept set,
carrier canonical forms cached once per carrier).
Reported per (mix, n): stage CPU, verify v4 vs v5, totals with each, the largest n within 8 s; fitted exponents vs n.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x159_cache_wall WORK
  python3 -m experiments.claude_x159_cache_wall one CNF STORE OUTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X159.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time

import experiments.claude_x152_class_proof_transport as X152

OUT = Path('experiments/results/x159-cache-wall')
MIXES = {'N2': ('order', 'sinz', 'commander', 'bubble'), 'P1': ('bubble', 'commander', 'totalizer', 'adder')}
NS = (32, 40, 48, 56, 64)


def one(cnf_path, store_path, outdir):
    sys.path.insert(0, 'verifier')
    import verify_certificate_v4 as V4
    import verify_certificate_v5 as V5
    store = json.loads(Path(store_path).read_text())
    raw, cnf, fam, holes, cls, pre, st = X152.pipeline(cnf_path, known=store['pre_forms'])
    k = (len(fam) - 1) // len(holes)
    t = time.process_time()
    out = [None] * len(holes)
    for members in cls.values():
        h0 = holes[members[0]]
        b = store['classes'][repr(V4.canon_signed(h0['lits'], h0['local']))]
        bi, bs = X152.canon_map(b['lits'], b['local'])
        ri, rs = X152.canon_map(h0['lits'], h0['local'])
        inv_r = {i: v for v, i in ri.items()}
        top = max([abs(l) for c in h0['local'] for l in c] + [abs(l) for l in h0['lits']])

        def mp(l, b=b, bi=bi, bs=bs, inv_r=inv_r, rs=rs, top=top):
            v = abs(l)
            if v > b['top']:
                return (top + (v - b['top'])) * (1 if l > 0 else -1)
            w = inv_r[bi[v]]
            return w * rs[w] * bs[v] * (1 if l > 0 else -1)
        out[members[0]] = dict(lits=h0['lits'], c=k, local=h0['local'], counter='tree', proof=[[mp(l) for l in line] for line in b['proof']])
        for i in members[1:]:
            out[i] = dict(lits=holes[i]['lits'], c=k, local=holes[i]['local'], counter='tree', ref=members[0], signed=True)
    st['transport'] = time.process_time() - t
    name = Path(cnf_path).stem
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    pth = Path(outdir) / f'{name}.cert.json'
    pth.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                   pigeons=[list(c) for c in fam], holes=out)))
    t = time.process_time()
    ok4, why4 = V4.verify(pth)
    v4 = time.process_time() - t
    t = time.process_time()
    ok5, why5 = V5.verify(pth)
    v5 = time.process_time() - t
    pre_total = sum(st.values())
    print(json.dumps(dict(ok_v4=ok4, ok_v5=ok5, why=why4 or why5, stages={k_: round(v, 3) for k_, v in st.items()}, verify_v4=round(v4, 3),
                          verify_v5=round(v5, 3), total_v4=round(pre_total + v4, 3), total_v5=round(pre_total + v5, 3), classes=len(cls),
                          holes=len(holes), max_local=max(len(h['local']) for h in holes))))


def main(work):
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x58_shape_refusal as X58
    import experiments.claude_x75_class_invariance as X75
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'certs').mkdir(parents=True, exist_ok=True)
    py = [sys.executable, '-W', 'ignore', '-m']
    jobs = []
    for fam, pat in MIXES.items():
        for n in NS:
            cnf = X58.php(3, n, [pat[j % len(pat)] for j in range(n)])
            base = work / f'{fam}_n{n}_base.cnf'
            base.write_text(W6.dimacs([list(c) for c in cnf]))
            ren = []
            for t in range(2):
                p = work / f'{fam}_n{n}_t{t}.cnf'
                p.write_text(W6.dimacs([list(c) for c in X75.transform(cnf, 159159 + 10 * n + t)]))
                ren.append(p)
            jobs.append((fam, n, base, ren))

    def go(job):
        fam, n, base, ren = job
        store = work / f'{fam}_n{n}.json'
        t = time.time()
        pb = subprocess.run(py + ['experiments.claude_x152_class_proof_transport', 'base', str(base), str(store)], capture_output=True, text=True)
        evb = [json.loads(l) for l in pb.stdout.splitlines() if l.startswith('{')]
        if not store.exists():
            return dict(family=fam, n=n, error='base failed', base=evb[-1] if evb else pb.stderr[-200:])
        s = json.loads(store.read_text())
        res = []
        for p in ren:
            pr = subprocess.run(py + ['experiments.claude_x159_cache_wall', 'one', str(p), str(store), str(work / 'certs')], capture_output=True, text=True)
            ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
            res.append(ev[-1] if ev else dict(error=pr.stderr[-300:]))
        return dict(family=fam, n=n, base_classes=[dict(members=c['members'], cdcl=c['cdcl_cpu'], trim=c['trim_cpu'], lines=c['lines']) for c in s['classes'].values()],
                    base_wall=round(time.time() - t, 1), renamings=res)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(go, jobs):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(family=r['family'], n=r['n'], ren=[(x.get('ok_v4'), x.get('stages', {}).get('order'), x.get('verify_v4'), x.get('verify_v5'), x.get('total_v4'), x.get('total_v5')) for x in r.get('renamings', [])])), flush=True)
    fits = {}
    for fam in MIXES:
        g = [r for r in rows if r['family'] == fam and r.get('renamings')]
        for key in ('order', 'verify_v4', 'verify_v5', 'total_v4'):
            pts = []
            for r in g:
                vals = [(x['stages']['order'] if key == 'order' else x[key]) for x in r['renamings'] if 'stages' in x]
                if vals:
                    pts.append((math.log(r['n']), math.log(sum(vals) / len(vals))))
            if len(pts) >= 3:
                mx, my = sum(a for a, _ in pts) / len(pts), sum(b for _, b in pts) / len(pts)
                fits[f'{fam}:{key}'] = round(sum((a - mx) * (b - my) for a, b in pts) / sum((a - mx) ** 2 for a, _ in pts), 2)
    within = {fam: dict(v4=max([r['n'] for r in rows if r['family'] == fam and r.get('renamings') and all(x.get('ok_v4') and x['total_v4'] <= 8 for x in r['renamings'])] or [None]),
                        v5=max([r['n'] for r in rows if r['family'] == fam and r.get('renamings') and all(x.get('ok_v5') and x['total_v5'] <= 8 for x in r['renamings'])] or [None]))
              for fam in MIXES}
    s = dict(fits_vs_n=fits, largest_n_within_8s=within, all_verified=all(x.get('ok_v4') and x.get('ok_v5') for r in rows for x in r.get('renamings', [])))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        one(*sys.argv[2:5])
    else:
        main(sys.argv[1])
