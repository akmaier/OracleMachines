"""X152: cheaper class proofs on the renamed k = 3 frontier: transport each class proof from a sibling instance.

X145: on X133's renamed k = 3, n = 32 / 40 UNSAT residual, per-class CDCL (3.4-8.5 s) and verification (1.6-3.4 s)
dominate the shape route. Here the class proofs are taken from the base (unrenamed) sibling of the same mix and n and
transported to the renamed instance; nothing is solved on the renamed instance, and its certificate is verified by v4
on its own bytes (so a wrong transport can only be rejected).
  base run (per sibling, X122's stage pipeline): holes, split, X103 ordering (first-largest, full canonical search, also
           when the split test does not fire, so that class forms are canonical and match the renamed sibling's),
           classes by canon_signed, X122's walk per class, per class CDCL (V89, 120 s) + X54 trim; stored per class:
           the walked representative's canon_signed form, its literal order, the proof and the totalizer top
  transport run (renamed input, timed per stage): holes, split, X103 ordering with the base's pre-walk forms as the
           known set (stops at the first matching leaf), classes, walk, then per class map the stored proof:
           representative variable -> canonical index (canon_signed's own numbering) -> renamed variable, and the
           verifier-built totalizer's fresh variables by position (base top + i -> renamed top + i); write the
           oracle-cert-4 certificate and verify it with verify_certificate_v4
Inputs: X133's 15 residual inputs and their 5 base siblings (K1 k3 n40, K2 k3 n32 / n40, K3 k3 n32 / n40 UNSAT).
Reported: per input the stage CPUs, transport CPU, verify result and CPU, total vs v7j's 8 s shape slice; per class
the base CDCL / trim CPU and lines (the cost the transport avoids).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x152_class_proof_transport X133PANEL WORK
Written by Opus (Claude Opus 5.5) for todo.md task X152.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/x152-class-proof-transport')


def canon_map(lits, local):
    """canon_signed's numbering: variable -> (index, sign)."""
    idx = {abs(l): i + 1 for i, l in enumerate(lits)}
    sign = {abs(l): (1 if l > 0 else -1) for l in lits}
    for c in local:
        for l in c:
            v = abs(l)
            if v not in idx:
                idx[v], sign[v] = len(idx) + 1, (1 if l > 0 else -1)
    return idx, sign


def pipeline(cnf_path, known=None):
    sys.path.insert(0, 'verifier')
    import experiments.claude_x103_target_cells as X103
    import experiments.claude_x122_canon_renumber as X122
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_y2_policy_v7b as Y2
    import verify_certificate_v4 as V4
    import verify_model as VM
    X103.RULE[0] = 'first_largest'
    st = {}
    raw = Path(cnf_path).read_bytes()
    t = time.process_time()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    st['parse'] = time.process_time() - t
    t = time.process_time()
    fam, holes = X60.holes_of(cnf)
    st['holes'] = time.process_time() - t
    t = time.process_time()
    split = Y2.artificial_split(holes, V4)
    st['split'] = time.process_time() - t
    pre = []
    if True:                                              # always canonical: forms must match across siblings
        t = time.process_time()
        kn = set(known) if known is not None else set()
        holes = [dict(zip(('lits', 'local'), X103.order_hole(h['lits'], h['local'], Counter(), kn))) for h in holes]
        st['order'] = time.process_time() - t
    t = time.process_time()
    cls = {}
    for i, h in enumerate(holes):
        f = V4.canon_signed(h['lits'], h['local'])
        cls.setdefault(f, []).append(i)
    pre = [repr(f) for f in cls]
    for members in cls.values():
        perm = X122.walk(holes[members[0]])
        for i in members:
            holes[i] = dict(lits=[holes[i]['lits'][j] for j in perm], local=holes[i]['local'])
    st['classes_walk'] = time.process_time() - t
    return raw, cnf, fam, holes, cls, pre, st


def base(cnf_path, out_json):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (900, 901))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x54_trimmed_hole_proof as X54
    import verify_certificate as V1
    import verify_certificate_v4 as V4
    raw, cnf, fam, holes, cls, pre, st = pipeline(cnf_path)
    k = (len(fam) - 1) // len(holes)
    store = dict(pre_forms=pre, classes={})
    for members in cls.values():
        h0 = holes[members[0]]
        top = max([abs(l) for c in h0['local'] for l in c] + [abs(l) for l in h0['lits']])
        p = [tuple(c) for c in V1.normalize(h0['local'] + V1.tree_at_least(list(h0['lits']), k + 1, top))]
        t = time.process_time()
        r = V93.run_slice(lambda: V89.cdcl(p, Counter()), 300)
        cd = time.process_time() - t
        if not r or r[0] != 'UNSAT':
            print(json.dumps(dict(error='base class not refuted')))
            return
        t = time.process_time()
        proof = X54.trim(p, [list(c) for c in r[1]])
        tr = time.process_time() - t
        store['classes'][repr(V4.canon_signed(h0['lits'], h0['local']))] = dict(lits=h0['lits'], local=[list(c) for c in h0['local']], top=top,
                                                                               proof=proof, cdcl_cpu=round(cd, 3), trim_cpu=round(tr, 3),
                                                                               raw_lines=len(r[1]), lines=len(proof), members=len(members))
    Path(out_json).write_text(json.dumps(store))
    print(json.dumps(dict(ok=True, stages={k_: round(v, 3) for k_, v in st.items()}, classes=len(store['classes']))))


def transport(cnf_path, base_json, outdir):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (300, 301))
    sys.path.insert(0, 'verifier')
    import verify_certificate_v4 as V4
    store = json.loads(Path(base_json).read_text())
    raw, cnf, fam, holes, cls, pre, st = pipeline(cnf_path, known=store['pre_forms'])
    k = (len(fam) - 1) // len(holes)
    t = time.process_time()
    out = [None] * len(holes)
    missing = 0
    for members in cls.values():
        h0 = holes[members[0]]
        f = repr(V4.canon_signed(h0['lits'], h0['local']))
        b = store['classes'].get(f)
        if b is None:
            missing += 1
            continue
        bi, bs = canon_map(b['lits'], b['local'])
        ri, rs = canon_map(h0['lits'], h0['local'])
        inv_r = {i: v for v, i in ri.items()}
        top = max([abs(l) for c in h0['local'] for l in c] + [abs(l) for l in h0['lits']])

        def mp(l):
            v = abs(l)
            if v > b['top']:
                return (top + (v - b['top'])) * (1 if l > 0 else -1)
            i = bi[v]
            s = bs[v] * (1 if l > 0 else -1)
            w = inv_r[i]
            return w * rs[w] * s
        proof = [[mp(l) for l in line] for line in b['proof']]
        out[members[0]] = dict(lits=h0['lits'], c=k, local=h0['local'], counter='tree', proof=proof)
        for i in members[1:]:
            out[i] = dict(lits=holes[i]['lits'], c=k, local=holes[i]['local'], counter='tree', ref=members[0], signed=True)
    st['transport'] = time.process_time() - t
    if missing:
        print(json.dumps(dict(result='missing_class', missing=missing, stages={k_: round(v, 3) for k_, v in st.items()})))
        return
    name = Path(cnf_path).stem
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    pth = Path(outdir) / f'{name}.cert.json'
    pth.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                   pigeons=[list(c) for c in fam], holes=out)))
    t = time.process_time()
    ok, why = V4.verify(pth)
    st['verify'] = time.process_time() - t
    tot = sum(st.values())
    print(json.dumps(dict(result='verified' if ok else 'rejected', reason=why, stages={k_: round(v, 3) for k_, v in st.items()},
                          total=round(tot, 3), within_8s=tot <= 8, classes=len(cls))))


def main(x133panel, work):
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    residual = json.loads(Path('experiments/results/x133-v5-holdout/run.json').read_text())['summary']['residual']
    bases = sorted({r.rsplit('_', 1)[0] for r in residual})
    run = lambda args: subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x152_class_proof_transport'] + args, capture_output=True, text=True)
    res = {}

    def do_base(b):
        pr = run(['base', str(Path(x133panel) / 'src' / f'{b}_base.cnf'), str(work / f'{b}.json')])
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        return b, (ev[-1] if ev else dict(error=pr.stderr[-300:]))
    with ThreadPoolExecutor(3) as ex:
        for b, r in ex.map(do_base, bases):
            store = json.loads((work / f'{b}.json').read_text()) if (work / f'{b}.json').exists() else {'classes': {}}
            res[b] = dict(base=r, classes=[dict(members=c['members'], cdcl_cpu=c['cdcl_cpu'], trim_cpu=c['trim_cpu'], raw_lines=c['raw_lines'], lines=c['lines'])
                                           for c in store['classes'].values()])
            print(b, json.dumps(res[b]), flush=True)
    (work / 'certs').mkdir(exist_ok=True)

    def do_tr(sid):
        b = sid.rsplit('_', 1)[0]
        pr = run(['transport', str(Path(x133panel) / 'src' / f'{sid}.cnf'), str(work / f'{b}.json'), str(work / 'certs')])
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        return sid, (ev[-1] if ev else dict(result='error', stderr=pr.stderr[-300:]))
    rows = {}
    with ThreadPoolExecutor(3) as ex:
        for sid, r in ex.map(do_tr, residual):
            rows[sid] = r
            print(sid, json.dumps(r), flush=True)
    s = dict(bases=res, transport=rows, verified=sum(r.get('result') == 'verified' for r in rows.values()),
             within_8s=sum(bool(r.get('within_8s')) and r.get('result') == 'verified' for r in rows.values()), n=len(rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k not in ('bases', 'transport')}))


if __name__ == '__main__':
    if sys.argv[1] == 'base':
        base(*sys.argv[2:4])
    elif sys.argv[1] == 'transport':
        transport(*sys.argv[2:5])
    else:
        main(*sys.argv[1:3])
