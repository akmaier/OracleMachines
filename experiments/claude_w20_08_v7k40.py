"""W20-08: a Mycielski UNSAT front gate in the union, extended to k < chi - 1 colours (V20-23's sub-chain selection).
GENERATOR, PANEL AND PROTOCOL FROZEN HERE BEFORE ANY RUN; manifest committed before evaluation.
v7k40 = v7k23 (experiments.claude_x257_cdcl_first) with an UNSAT front gate (8 s CPU slice): V20-23's recognize_any
(AK6's colouring structure and Mycielski peels, the embedded M_(k+1) for k colours), V20-07's merged-lift certificate
with hints by construction, written as oracle-cert-13h ('extended_lrat') and checked in-process by
verify_certificate_v13_hints.verify before 'certified' (route 'mycielski', answer False) is reported; otherwise v7k23
runs unchanged.
Panel (generate): AH4.mycielski(i) coloured with k = i - 1, i - 2, i - 3 colours (all UNSAT: chi(M_i) = i), i = 5..9 where
k >= 2, blinded with seed 'w20-08:blind:' + canonical hash; manifest committed first.
Evaluate: v7k40 vs v7k23, one AE6.call each (10 s clock), order alternating, replay by verify_certificate_v13_hints.py
(13h certificates; every other format delegated by it to v13 and down to v11);
changed rows repeated twice more per arm. Prediction: the gate decides every member up to M8 and the k <= 6 members of
M9 (V20-23: M9 at 6 colours 0.9 + 0.6 s); M9 at 8 colours (20 s generation) falls through; 0 wrong.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_w20_08_v7k40 generate WORK | evaluate WORK
  python3 -m experiments.claude_w20_08_v7k40 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task W20-08.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/w20-08-v7k40')
ARMS = {'v7k40': 'experiments.claude_w20_08_v7k40', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def myc_gate(cnf_path, outdir, tag, slice_s=8.0):
    import verify_certificate_v13_hints as V13H
    import verify_model as VM
    import experiments.claude_v20_07_constructive_hints as V07
    import experiments.claude_v20_23_m9_six as V23
    import experiments.claude_v93_cdcl_slice as V93
    raw = Path(cnf_path).read_bytes()
    b = [tuple(c) for c in VM.read_dimacs(raw)]

    def attempt():
        rec, adj = V23.recognize_any(b)
        if rec is None:
            return None
        return V07.certificate(b, rec, adj, max(abs(l) for c in b for l in c))
    try:
        r = V93.run_slice(attempt, slice_s)
    except (V93.Slice, Exception):
        r = None
    print(json.dumps(dict(attempt='mycielski', result='built' if r else 'declined', cpu=round(time.process_time(), 3))), flush=True)
    if not r:
        return False
    defs, hp = r
    h = hashlib.sha256(raw).hexdigest()
    out = Path(outdir)
    (out / f'{tag}.cnf').write_bytes(raw)
    p = out / f'{tag}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-13h', kind='extended_lrat', cnf_sha256=h, defs=defs, proof=hp)))
    ok, _ = V13H.verify(p)
    if ok:
        print(json.dumps(dict(final='certified', route='mycielski', answer=False, sha256=h, cpu=round(time.process_time(), 3))), flush=True)
        return True
    for q in out.glob(f'{tag}.*'):
        q.unlink()
    return False


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    if myc_gate(cnf_path, outdir, name):
        return
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def generate(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ah4_mycielski as AH4
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    man = []
    for i in range(5, 10):
        n, E = AH4.mycielski(i)
        for k in (i - 1, i - 2, i - 3):
            if k < 2:
                continue
            cnf = AH4.colouring(n, E, k)
            ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
            raw = AC17.dimacs(AC17.blind(cnf, f'w20-08:blind:{ch}'))
            hh = hashlib.sha256(raw).hexdigest()
            (d / f'{hh[:16]}.cnf').write_bytes(raw)
            man.append(dict(name=hh[:16], sha256=hh, canonical_sha256=ch, i=i, k=k, chi=i, truth=False, n_clauses=len(cnf)))
            print(man[-1], flush=True)
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1))


def evaluate(work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    rows = []
    for k_, m in enumerate(json.loads((OUT / 'manifest.json').read_text())):
        p = work / 'src' / f"{m['name']}.cnf"
        for j in range(3):
            row = dict(name=m['name'], i=m['i'], k=m['k'], truth=m['truth'], run=j)
            for a in (('v7k40', 'v7k23') if (k_ + j) % 2 == 0 else ('v7k23', 'v7k40')):
                tag = f"{m['name']}_{j}__{a}"
                load = round(os.getloadavg()[0], 2)
                r = AE6.call(ARMS[a], p, certs, tag)
                r.pop('pre_cpu', None)
                if r['result'] == 'certified':
                    r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v13_hints.py')
                row[a] = dict(load=load, **r)
            rows.append(row)
            print(json.dumps(row), flush=True)
            if j == 0 and ok(row['v7k40']) == ok(row['v7k23']):
                break
    first = [r for r in rows if r['run'] == 0]
    wrong = [(r['name'], a) for r in rows for a in ARMS if ok(r[a]) and r[a].get('answer') is not False]
    s = dict(sources=len(first), decided={a: sum(ok(r[a]) for r in first) for a in ARMS},
             gate_fired=sum(r['v7k40'].get('route') == 'mycielski' for r in first), wrong=wrong, load_end=os.getloadavg())
    (OUT / 'eval.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] in ('generate', 'evaluate'):
        sys.path.insert(0, 'verifier')
        {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
    else:
        worker(*sys.argv[2:6])
