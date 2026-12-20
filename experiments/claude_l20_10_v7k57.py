"""L20-10: the tolerant Mycielski repair (K20-12 + L20-09) as a union front gate (v7k57). PROTOCOL FROZEN HERE BEFORE ANY
RUN. v7k57 = v7k23 (experiments.claude_x257_cdcl_first) with an UNSAT front gate (8 s CPU slice): AK6.colouring_structure;
if it finds a colouring structure, L20-09's repair (apex with m + j neighbours, j <= 2; shadow-internal edges deleted;
copies matched by minimal symmetric difference; <= 8 deletions; exact peel chain to K2 on the reduced graph); then
V20-07's merged-lift certificate on the ORIGINAL clauses with the reduced adjacency, written as oracle-cert-13h and
checked in-process by verify_certificate_v13_hints.verify before 'certified' (route 'mycielski_repair', answer False);
otherwise v7k23 runs unchanged.
Smoke before the freeze: M7 add5 certified by mycielski_repair (gate 0.76 s, final 1.44 s); 02399 declined in 0.001 s.
Panels: (1) Y20-20's 15 + L20-09's 16 fresh add-k sources (31), v7k57 vs v7k23, one call each, alternating, v13_hints
replay (delegates others); (2) AQ6's 134 with AR6's protocol, v7k57 vs v7k23 (no-loss check). 0 wrong required.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_l20_10_v7k57 run Y2020WORK WORK AQ6_WORK
  python3 -m experiments.claude_l20_10_v7k57 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task L20-10.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/l20-10-v7k57')
ARMS = {'v7k57': 'experiments.claude_l20_10_v7k57', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def gate(cnf_path, outdir, name):
    import verify_certificate_v13_hints as V13H
    import verify_model as VM
    import experiments.claude_ak6_mycielski_route as AK6
    import experiments.claude_v20_07_constructive_hints as V07
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_z20_08_myc_subgraph as Z08
    import experiments.claude_l20_09_myc_apex as L09
    raw = Path(cnf_path).read_bytes()
    b = [tuple(c) for c in VM.read_dimacs(raw)]
    t0 = time.process_time()

    def attempt():
        st, why = AK6.colouring_structure(b)
        if st is None:
            return None
        lits, adj0, k = st
        n = len(lits)
        adj, removed, why = L09.repair(adj0, n)
        if adj is None:
            return None
        levels, okc = Z08.chain(adj, n)
        if not okc:
            return None
        depth = len(levels) + 2
        if k > depth - 1:
            return None
        rec = dict(lits=lits, levels=levels[depth - (k + 1):], k=k)
        return V07.certificate(b, rec, adj, max(abs(l) for c in b for l in c))
    try:
        r = V93.run_slice(attempt, 8.0)
    except (V93.Slice, Exception):
        r = None
    print(json.dumps(dict(attempt='mycielski_repair', result='built' if r else 'declined', route_cpu=round(time.process_time() - t0, 3),
                          cpu=round(time.process_time(), 3))), flush=True)
    if not r:
        return False
    defs, hp = r
    h = hashlib.sha256(raw).hexdigest()
    out = Path(outdir)
    (out / f'{name}.cnf').write_bytes(raw)
    p = out / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-13h', kind='extended_lrat', cnf_sha256=h, defs=defs, proof=hp)))
    ok, _ = V13H.verify(p)
    if ok:
        print(json.dumps(dict(final='certified', route='mycielski_repair', answer=False, sha256=h, cpu=round(time.process_time(), 3))), flush=True)
        return True
    for q in out.glob(f'{name}.*'):
        q.unlink()
    return False


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    if gate(cnf_path, outdir, name):
        return
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def run(y2020, work, aq6_work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ah4_mycielski as AH4
    import random
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    certs = work / 'certs'
    certs.mkdir(exist_ok=True)
    srcs = [(m['tag'], Path(y2020) / 'src' / f"{m['name']}.cnf", m['truth']) for m in json.loads(Path('experiments/results/y20-20-myc-perturbed/manifest.json').read_text())]
    for i in (6, 7):
        n0, E0 = AH4.mycielski(i)
        Es = {tuple(sorted(e)) for e in E0}
        non = [(a, b) for a in range(n0) for b in range(a + 1, n0) if (a, b) not in Es]
        for kk in range(1, 9):
            rng = random.Random(f'l20-09:{i}:{kk}')
            cnf = AH4.colouring(n0, sorted(Es | set(rng.sample(non, kk))), i - 1)
            ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
            p = work / 'src' / f'{ch[:16]}.cnf'
            p.write_bytes(AC17.dimacs(AC17.blind(cnf, f'l20-09:blind:{ch}')))
            srcs.append((f'M{i}:fresh_add{kk}', p, False))
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    rows = []
    for k, (tag, p, truth) in enumerate(srcs):
        row = dict(tag=tag, truth=truth)
        for a in (('v7k57', 'v7k23') if k % 2 == 0 else ('v7k23', 'v7k57')):
            nm = f"{tag.replace(':', '_')}__{a}"
            r = AE6.call(ARMS[a], p, certs, nm)
            r.pop('pre_cpu', None)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v13_hints.py')
            row[a] = dict(load=round(os.getloadavg()[0], 1), **r)
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(sources=len(rows), decided={a: sum(ok(r[a]) for r in rows) for a in ARMS},
             wrong=[(r['tag'], a) for r in rows for a in ARMS if ok(r[a]) and r['truth'] is not None and r[a].get('answer') != r['truth']])
    (OUT / 'panel.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s), flush=True)
    src = Path('experiments/claude_ar6_v7k24.py').read_text()
    src = src.replace("'v7k24'", "'v7k57'").replace("experiments/results/ar6-v7k24", "experiments/results/l20-10-v7k57/aq6")
    src = src.replace("ARMS = {'v7k57': 'experiments.claude_ar6_v7k24'", "ARMS = {'v7k57': 'experiments.claude_l20_10_v7k57'")
    src = src.replace("verifier/verify_certificate_v11.py", "verifier/verify_certificate_v13_hints.py")
    g = {'__name__': 'ar6_for_l2010'}
    exec(compile(src, 'ar6_for_l2010', 'exec'), g)
    assert g['ARMS']['v7k57'] == 'experiments.claude_l20_10_v7k57', g['ARMS']
    Path('experiments/results/l20-10-v7k57/aq6').mkdir(parents=True, exist_ok=True)
    g['run'](aq6_work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        worker(*sys.argv[2:6])
