"""S19-17 / S19-22.
  S19-17  AT2's generalised Graeco-Latin route on AT9's four order-8 / 9 sources (SCRATCH/at9/src, names from AT9's
          manifest), 600 s cap each; models written as oracle-model-1 and replayed by verify_model.
  S19-22  v7k26 and v7k27 on AG1's 41 complement sources (regenerated W6 bytes, sha256 checked), each paired with v7k23
          (one AE6.call per arm, order alternating, v11 replay, load recorded); changed decisions listed.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_s19_17_22 {17|22} SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md tasks S19-17, S19-22.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/s19-17-22')


def s17(scratch, work):
    import verify_model as VM
    import experiments.claude_at2_graeco_route as AT2
    import experiments.claude_v93_cdcl_slice as V93
    from experiments.claude_r19_batch1 import vm
    out = []
    for m in json.loads(Path('experiments/results/at9-graeco-large/manifest.json').read_text()):
        p = scratch / 'at9' / 'src' / f"{m['name']}.cnf"
        raw = p.read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: AT2.route(cnf), 600.0)
        except V93.Slice:
            r = None
        row = dict(n=m['n'], k=m['k'], name=m['name'], result=r[0] if r else 'timeout', info=str(r[1])[:80] if r else None, cpu=round(time.process_time() - t, 1))
        out.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 's19-17.json').write_text(json.dumps(out, indent=1))


def s22(scratch, work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    mods = {'v7k26': 'experiments.claude_as6_v7k26', 'v7k27': 'experiments.claude_at6_v7k27', 'v7k23': 'experiments.claude_x257_cdcl_first'}
    audit = {u['id'] for u in json.load(open('experiments/results/cnf-opus-dec16-noon/audit.json'))['partition']['w6_unresolved']}
    led = [json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')]
    led = [r for r in led if r['id'] in audit]
    out = []
    for k, r in enumerate(led):
        p = scratch / 'w6' / 'src' / f"{r['id']}.cnf"
        assert hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256']
        order = ['v7k26', 'v7k27', 'v7k23']
        row = dict(id=r['id'], name=r['name'])
        for a in order[k % 3:] + order[:k % 3]:
            load = round(os.getloadavg()[0], 2)
            x = AE6.call(mods[a], p, certs, f"{r['id']}__{a}")
            x.pop('pre_cpu', None)
            if x['result'] == 'certified':
                x['replay'] = R.replay(certs, f"{r['id']}__{a}", verifier='verifier/verify_certificate_v11.py')
            row[a] = dict(load=load, **x)
        out.append(row)
        print(json.dumps(row), flush=True)
    ok = lambda x: x['result'] == 'certified' and str(x.get('replay', '')).endswith('ok')
    s = dict(sources=len(out), decided={a: sum(ok(r[a]) for r in out) for a in mods},
             changed={a: [r['id'] for r in out if ok(r[a]) != ok(r['v7k23'])] for a in ('v7k26', 'v7k27')})
    (OUT / 's19-22.json').write_text(json.dumps(dict(s, rows=out), indent=1))
    print(json.dumps(s))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    OUT.mkdir(parents=True, exist_ok=True)
    w = Path(sys.argv[3])
    w.mkdir(parents=True, exist_ok=True)
    {'17': s17, '22': s22}[sys.argv[1]](Path(sys.argv[2]), w)
