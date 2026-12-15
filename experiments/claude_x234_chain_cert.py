"""X234: a compact certificate for UNSAT adder chains (verifier v11's 'adder_chain' kind) instead of X150's RUP proof.

X229: for UNSAT chains the adder route's bound is X150's RUP certificate (lines ~ t^2 s: 305 k at s = 8, t = 200) and its
generic check (57-227 us per line). verifier/verify_certificate_v11.py checks a layered reachability certificate: the
chain's value literals X[0..t], one branch literal per layer, and clause index lists (init / per layer / final); it
recomputes the reachable sets by unit propagation and branching, using only clauses of F (sound for any lists).
`build_cert`: from X198's recognition (s, t, R, lit) and the source clauses: X[j][b] = lit[('x', j, b)], C[j] =
lit[('c', j)]; every clause goes to the layer max over (the X layers of its variables, the C layer, the layer of its
auxiliary variables' connected component); clauses over X[0] only go to init, clauses over X[t] only to final (and to
layer t). Run: X229's grid restricted to UNSAT (ripple / CLA / carry-select, s = 7-14, t = 72 / 120 / 200, plain and
renamed), each config in a fresh process: recognition (60 s slice), building the certificate, writing it, and v11's
standalone check (subprocess, 300 s), against X229's measured RUP check CPU for the same config (same bytes: hashes
compared). Tamper suite on 6 configs. Must be rejected: the SAT sibling (one R value removed) with a certificate built
the same way from its own recognition; the R clauses removed from final and from layer t; a middle layer's clause list
emptied; an index out of range; a wrong hash. Sound either way (reported, not required to fail, since v11 accepts any
lists that still refute): final emptied only (the R clauses also sit in layer t), two X bits swapped in a middle layer.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x234_chain_cert run WORK
  python3 -m experiments.claude_x234_chain_cert summarize   (run.json from run.jsonl)
Written by Opus (Claude Opus 5.5) for todo.md task X234.
"""
from collections import defaultdict
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/x234-chain-cert')
MUST_REJECT = ('sat_sibling_own_cert', 'r_clauses_dropped', 'layer_empty', 'index_range', 'wrong_hash')


def build_cert(clauses, rec, h):
    s, t, R, lit = rec
    X = [[lit[('x', j, b)] for b in range(s)] for j in range(t + 1)]
    C = [lit[('c', j)] for j in range(1, t + 1)]
    xl = {abs(l): j for j in range(t + 1) for l in X[j]}
    cl = {abs(C[j - 1]): j for j in range(1, t + 1)}
    parent = {}

    def find(v):
        while parent.get(v, v) != v:
            parent[v] = parent.get(parent[v], parent[v])
            v = parent[v]
        return v
    for c in clauses:
        aux = [abs(l) for l in c if abs(l) not in xl and abs(l) not in cl]
        for v in aux:
            parent.setdefault(v, v)
        for v in aux[1:]:
            a, b = find(aux[0]), find(v)
            if a != b:
                parent[a] = b
    comp = defaultdict(int)
    for c in clauses:
        js = [xl[abs(l)] for l in c if abs(l) in xl] + [cl[abs(l)] for l in c if abs(l) in cl]
        aux = [abs(l) for l in c if abs(l) not in xl and abs(l) not in cl]
        if aux and js:
            r = find(aux[0])
            comp[r] = max(comp[r], max(js))
    init, final, layer = [], [], [[] for _ in range(t)]
    for i, c in enumerate(clauses):
        js = [xl[abs(l)] for l in c if abs(l) in xl] + [cl[abs(l)] for l in c if abs(l) in cl]
        aux = [abs(l) for l in c if abs(l) not in xl and abs(l) not in cl]
        if aux:
            js.append(comp[find(aux[0])])
        if not js:
            continue
        j = max(js)
        only_x = not aux and all(abs(l) in xl for l in c)
        if only_x and j == 0:
            init.append(i)
            continue
        if only_x and min(js) == t:
            final.append(i)
        if j >= 1:
            layer[j - 1].append(i)
    return dict(format='oracle-cert-11', kind='adder_chain', cnf_sha256=h, s=s, t=t, X=X, C=C, init=init, layer=layer, final=final)


def v11(path):
    t0 = time.time()
    r = subprocess.run([sys.executable, '-c', 'import resource, sys, time; sys.path.insert(0, "verifier"); import verify_certificate_v11 as V; '
                        'ok, why = V.verify(sys.argv[1]); print(ok, why); print(resource.getrusage(resource.RUSAGE_SELF).ru_utime)', str(path)],
                       capture_output=True, text=True, timeout=300)
    lines = r.stdout.strip().split('\n')
    return lines[0].startswith('True'), lines[0], float(lines[1]) if len(lines) > 1 else round(time.time() - t0, 3)


def one(cfg):
    kind, s, t, form, work, tamper = cfg
    sys.path.insert(0, 'verifier')
    import experiments.claude_x225_v7k15 as X225
    X225.install()
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x198_local_probing as X198
    import experiments.claude_x229_adder_bound as X229
    import verify_model as VM
    cnf0 = X229.build(kind, s, t, 'unsat', form)
    nv = max(abs(l) for c in cnf0 for l in c)
    raw = (f'p cnf {nv} {len(cnf0)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf0)).encode()
    h = hashlib.sha256(raw).hexdigest()
    row = dict(kind=kind, s=s, t=t, form=form, sha256=h, clauses=len(cnf0))
    clauses = [tuple(c) for c in VM.read_dimacs(raw)]
    t0 = time.process_time()
    try:
        rec = V93.run_slice(lambda: X198.recover_x198(clauses), 60)
    except (V93.Slice, TimeoutError):
        rec = 'slice'
    row['recognize'] = round(time.process_time() - t0, 3)
    if rec in (None, 'slice'):
        row['recognized'] = rec is None and 'declined' or 'slice'
        return row
    t0 = time.process_time()
    cert = build_cert(clauses, rec, h)
    row['build'] = round(time.process_time() - t0, 3)
    name = f'{kind}_{s}_{t}_{form}'
    d = Path(work)
    (d / f'{name}.cnf').write_bytes(raw)
    p = d / f'{name}.cert.json'
    t0 = time.process_time()
    p.write_text(json.dumps(cert))
    row['write'] = round(time.process_time() - t0, 3)
    row['cert_bytes'] = p.stat().st_size
    ok, msg, cpu = v11(p)
    row.update(accepted=ok, msg=msg, check=round(cpu, 3))
    if tamper:
        res = {}
        sat = X229.build(kind, s, t, 'sat', form)
        nv2 = max(abs(l) for c in sat for l in c)
        raw2 = (f'p cnf {nv2} {len(sat)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in sat)).encode()
        variants = {}
        sc = [tuple(c) for c in VM.read_dimacs(raw2)]
        rec2 = X198.recover_x198(sc)
        if rec2:
            variants['sat_sibling_own_cert'] = (raw2, build_cert(sc, rec2, hashlib.sha256(raw2).hexdigest()))
        fin = set(cert['final'])
        L0 = [list(r) for r in cert['layer']]
        L0[-1] = [i for i in L0[-1] if i not in fin]
        variants['r_clauses_dropped'] = (raw, dict(cert, final=[], layer=L0))
        variants['final_empty_only'] = (raw, dict(cert, final=[]))
        X = [list(r) for r in cert['X']]
        X[t // 2][0], X[t // 2][1] = X[t // 2][1], X[t // 2][0]
        variants['swap_bits'] = (raw, dict(cert, X=X))
        L = [list(r) for r in cert['layer']]
        L[t // 2] = []
        variants['layer_empty'] = (raw, dict(cert, layer=L))
        variants['index_range'] = (raw, dict(cert, init=cert['init'] + [len(clauses)]))
        variants['wrong_hash'] = (raw, dict(cert, cnf_sha256='0' * 64))
        for k, (rb, c) in variants.items():
            (d / f'{name}_{k}.cnf').write_bytes(rb)
            q = d / f'{name}_{k}.cert.json'
            q.write_text(json.dumps(c))
            okk, m, _ = v11(q)
            res[k] = 'ACCEPTED' if okk else m[:80]
            for f in d.glob(f'{name}_{k}.*'):
                f.unlink()
        row['tamper'] = res
    for f in d.glob(f'{name}.*'):
        f.unlink()
    return row


def run(work):
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    rup = {(r['kind'], r['s'], r['t'], r['form']): r for r in map(json.loads, open('experiments/results/x229-adder-bound/run.jsonl')) if r['tag'] == 'unsat'}
    tam = {('ripple', 8, 72, 'renamed'), ('cla', 10, 120, 'plain'), ('csel', 10, 72, 'renamed'), ('csel', 8, 200, 'renamed'),
           ('ripple', 14, 200, 'plain'), ('cla', 7, 120, 'renamed')}
    cfgs = [(k, s, t, f, work, (k, s, t, f) in tam) for (k, s, t, f) in sorted(rup)]
    rows = []
    with Pool(3, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(one, cfgs):
            x = rup[(r['kind'], r['s'], r['t'], r['form'])]
            r['same_bytes_as_x229'] = r['sha256'] == x['sha256']
            r['x229'] = dict(recognize=x['recognize'], decide=x.get('decide'), lines=x.get('lines'), check=x.get('check'), sum=x.get('sum'))
            if r.get('accepted'):
                r['sum'] = round(r['recognize'] + r['build'] + r['write'] + r['check'], 3)
            rows.append(r)
            print(json.dumps(r), flush=True)
    rows.sort(key=lambda r: (r['kind'], r['s'], r['t'], r['form']))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    summarize(rows)


def summarize(rows):
    acc = [r for r in rows if r.get('accepted')]
    fits = lambda r: bool(r.get('accepted')) and r['sum'] <= 10
    fits_rup = lambda r: r['x229']['sum'] is not None and r['x229']['sum'] <= 10
    s = dict(configs=len(rows), recognized=sum('build' in r for r in rows), accepted=len(acc),
             not_accepted=[(r['kind'], r['s'], r['t'], r['form'], r.get('msg')) for r in rows if 'build' in r and not r.get('accepted')],
             same_bytes=all(r['same_bytes_as_x229'] for r in rows),
             check_cpu={'max': max(r['check'] for r in acc), 'by_t': {t: max(r['check'] for r in acc if r['t'] == t) for t in (72, 120, 200)}},
             speedup_median=sorted(r['x229']['check'] / r['check'] for r in acc if r['x229']['check'])[len(acc) // 2],
             fits_clock=dict(v11=sum(fits(r) for r in rows), rup=sum(fits_rup(r) for r in rows),
                             new=[(r['kind'], r['s'], r['t'], r['form'], r['sum']) for r in rows if fits(r) and not fits_rup(r)],
                             lost=[(r['kind'], r['s'], r['t'], r['form']) for r in rows if fits_rup(r) and not fits(r)]),
             tamper={f"{r['kind']}_{r['s']}_{r['t']}_{r['form']}": r['tamper'] for r in rows if 'tamper' in r},
             must_reject_accepted=sum(v == 'ACCEPTED' for r in rows if 'tamper' in r for k, v in r['tamper'].items() if k in MUST_REJECT),
             sound_either_way_accepted=sum(v == 'ACCEPTED' for r in rows if 'tamper' in r for k, v in r['tamper'].items() if k not in MUST_REJECT))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    elif sys.argv[1] == 'summarize':
        summarize([json.loads(l) for l in open(OUT / 'run.jsonl')])
    else:
        print(json.dumps(one((sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6], sys.argv[7] == '1'))))
