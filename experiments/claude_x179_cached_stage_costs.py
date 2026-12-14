"""X179: stage costs of a fully cached class-cache query.

X174: with every class cached (sidecar-filled), X168's seeded query still costs 9-18 s at n = 48 / 56. Here one query per
case is timed stage by stage on a full cache, with v6's RUP checker installed (as v7k10's worker):
  X152 pipeline: parse, holes, split, order (X103 canonical search against the cached forms), classes_walk
  transport (proof mapping per class), write (certificate JSON), verify (v4) split into rup (time inside
  V1.check_rup) and verify_rest (everything else in V4.verify: parsing, Hall / pigeon checks, totalizer rebuild,
  ref / canon_signed checks)
Cases: renaming t3 of each X168 group (S1 / S2, n = 48 / 56) with X174's final cache; and S1 / S2 n = 64 (X58 k = 3,
X75 renamings, seeds 179179 + t): the cache is first filled by X174's sidecar on renaming t0 (no clock), then t3 is timed.
Every timed query must verify; a miss is reported, not solved.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x179_cached_stage_costs run X168PANEL WORK
  python3 -m experiments.claude_x179_cached_stage_costs time CNF CACHEDIR CERTDIR   (one timed query)
Written by Opus (Claude Opus 5.5) for todo.md task X179.
"""
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import time

OUT = Path('experiments/results/x179-cached-stage-costs')
MIXES = {'S1': ('bubble', 'totalizer', 'sinz', 'commander'), 'S2': ('adder', 'order', 'commander', 'sinz', 'bubble')}


def timed(cnf_path, cache_dir, certdir):
    sys.path.insert(0, 'verifier')
    import verify_certificate as V1
    import verify_certificate_v6 as V6
    rup = [0.0]
    inner = V6.check_rup

    def check_rup(*a, **k):
        t = time.process_time()
        try:
            return inner(*a, **k)
        finally:
            rup[0] += time.process_time() - t
    V1.check_rup = check_rup
    import experiments.claude_x152_class_proof_transport as X152
    import verify_certificate_v4 as V4
    cd = Path(cache_dir)
    pre = set(json.loads((cd / 'pre_forms.json').read_text()))
    classes = {}
    for p in cd.glob('class_*.json'):
        e = json.loads(p.read_text())
        classes[e['form']] = e['entry']
    raw, cnf, fam, holes, cls, pref, st = X152.pipeline(cnf_path, known=pre)
    k = (len(fam) - 1) // len(holes)
    t = time.process_time()
    out = [None] * len(holes)
    missing = 0
    for members in cls.values():
        h0 = holes[members[0]]
        b = classes.get(repr(V4.canon_signed(h0['lits'], h0['local'])))
        if b is None:
            missing += 1
            continue
        top = max([abs(l) for c in h0['local'] for l in c] + [abs(l) for l in h0['lits']])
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
    st['transport'] = time.process_time() - t
    info = dict(holes=len(holes), classes=len(cls), missing=missing, local_max=max(len(h['local']) for h in holes),
                proof_lines=sum(len(o['proof']) for o in out if o and 'proof' in o))
    if missing:
        print(json.dumps(dict(result='missing', stages={a: round(b_, 3) for a, b_ in st.items()}, **info)))
        return
    t = time.process_time()
    name = Path(cnf_path).stem
    (Path(certdir) / f'{name}.cnf').write_bytes(raw)
    pth = Path(certdir) / f'{name}.cert.json'
    pth.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                   pigeons=[list(c) for c in fam], holes=out)))
    st['write'] = time.process_time() - t
    t = time.process_time()
    ok, why = V4.verify(pth)
    v = time.process_time() - t
    st['verify_rup'] = rup[0]
    st['verify_rest'] = v - rup[0]
    print(json.dumps(dict(result='verified' if ok else 'rejected', reason=why, total=round(sum(st.values()), 3),
                          stages={a: round(b_, 3) for a, b_ in st.items()}, **info)))


def run(panel, work):
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x58_shape_refusal as X58
    import experiments.claude_x75_class_invariance as X75
    OUT.mkdir(parents=True, exist_ok=True)
    panel, work = Path(panel), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    (work / 'certs').mkdir(exist_ok=True)
    py = [sys.executable, '-W', 'ignore', '-m']
    rows = []
    cases = [(g, n, panel / 'src' / f'{g}_k3_n{n}_t3.cnf', panel / 'cache_x174') for n in (48, 56) for g in MIXES]
    for g, pat in MIXES.items():
        cnf = X58.php(3, 64, [pat[j % len(pat)] for j in range(64)])
        for t in (0, 3):
            (work / f'{g}_k3_n64_t{t}.cnf').write_bytes(W6.dimacs([list(x) for x in X75.transform(cnf, 179179 + t)]).encode())
        cache = work / f'cache_{g}_n64'
        if cache.exists():
            shutil.rmtree(cache)
        tt = time.time()
        pr = subprocess.run(py + ['experiments.claude_x174_sidecar', 'fill', str(work / f'{g}_k3_n64_t0.cnf'), str(cache), str(work / 'fill')], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        fillr = dict(ev[-1] if ev else dict(result='error', stderr=pr.stderr[-300:]), wall=round(time.time() - tt, 1))
        print(g, 64, 'fill', json.dumps(fillr), flush=True)
        cases.append((g, 64, work / f'{g}_k3_n64_t3.cnf', cache, fillr))
    for c in cases:
        g, n, src, cache = c[:4]
        pr = subprocess.run(py + ['experiments.claude_x179_cached_stage_costs', 'time', str(src), str(cache), str(work / 'certs')], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        r = dict(group=g, n=n, input=src.name, input_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
                 **(ev[-1] if ev else dict(result='error', stderr=pr.stderr[-300:])))
        if len(c) > 4:
            r['fill'] = c[4]
        if 'stages' in r:
            r['dominant'] = max(r['stages'], key=r['stages'].get)
        rows.append(r)
        print(json.dumps(r), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    growth = {}
    for g in MIXES:
        rs = {r['n']: r for r in rows if r['group'] == g and 'stages' in r}
        if 48 in rs and 64 in rs:
            growth[g] = {s: (round(math.log(rs[64]['stages'][s] / rs[48]['stages'][s]) / math.log(64 / 48), 2) if rs[48]['stages'].get(s, 0) > 0.01 and rs[64]['stages'].get(s, 0) > 0 else None)
                         for s in rs[64]['stages']}
            growth[g]['total'] = round(math.log(rs[64]['total'] / rs[48]['total']) / math.log(64 / 48), 2)
    s = dict(rows=[{k: r.get(k) for k in ('group', 'n', 'result', 'total', 'dominant', 'stages', 'local_max', 'classes', 'proof_lines')} for r in rows],
             growth_exponent_48_to_64=growth)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    else:
        timed(*sys.argv[2:5])
