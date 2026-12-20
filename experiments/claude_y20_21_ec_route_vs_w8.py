"""Y20-21: on W20-02's 16 odd `ec` sources, is V20-12's NAE-block parity route (v22) faster than the union's w8?
Per source (W6 original bytes): (a) V20-12.route in its own process (CPU of reading + route), its certificate checked by
verify_certificate_v22.py in a separate process (wall); (b) v7k23 (experiments.claude_x257_cdcl_first) by AE6.call,
route and worker CPU, v11 replay. Larger generated members are not attempted: no `ec` generator exists in the
repository (W6's sources are its only instances) -- reported as such.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y20_21_ec_route_vs_w8 SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task Y20-21.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/y20-21-ec-route-vs-w8')


def route_child(path, work):
    sys.path.insert(0, 'verifier')
    t = time.process_time()
    import verify_model as VM
    import experiments.claude_v20_12_nae_parity as V12
    raw = Path(path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    cert, info = V12.route(cnf)
    cpu = round(time.process_time() - t, 3)
    name = Path(path).stem
    if cert:
        (Path(work) / f'{name}.cnf').write_bytes(raw)
        (Path(work) / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-22', kind='rup_xor', cnf_sha256=hashlib.sha256(raw).hexdigest(), **cert)))
    print(json.dumps(dict(route_cpu=cpu, built=bool(cert), blocks=info.get('blocks') if isinstance(info, dict) else info)), flush=True)


def main(scratch, work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    work = Path(work)
    (work / 'v22').mkdir(parents=True, exist_ok=True)
    (work / 'union').mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    ids = [r['id'] for r in json.loads(Path('experiments/results/w20-02-nae-scan/run.json').read_text())['rows']]
    rows = []
    for i in ids:
        p = Path(scratch) / 'w6' / 'src' / f'{i}.cnf'
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_y20_21_ec_route_vs_w8', 'child', str(p), str(work / 'v22')], capture_output=True, text=True)
        a = json.loads(pr.stdout.strip().splitlines()[-1])
        t = time.time()
        v = subprocess.run([sys.executable, 'verifier/verify_certificate_v22.py', str(work / 'v22' / f'{i}.cert.json')], capture_output=True, text=True)
        a.update(v22_rc=v.returncode, v22_wall=round(time.time() - t, 2))
        u = AE6.call('experiments.claude_x257_cdcl_first', p, work / 'union', i)
        u.pop('pre_cpu', None)
        if u['result'] == 'certified':
            u['replay'] = R.replay(work / 'union', i, verifier='verifier/verify_certificate_v11.py')
        rows.append(dict(id=i, load=round(os.getloadavg()[0], 1), route=a, union=u))
        print(json.dumps(rows[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(rows, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        route_child(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1], sys.argv[2])
