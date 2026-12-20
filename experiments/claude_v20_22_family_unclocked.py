"""V20-22: do the union's existing at-most-k structure routes find the pigeon / hole split of U19-13's wphp C6 misses
when run without the 10 s clock? (U19-13: AG1's isolated recognisers report 'no pigeon / hole split'; S19-02 then saw
v7k23's family_shape / construct certify 02582, 02798, 02830, 02870 at load ~8.)
Per source (U19-13's 12 misses, W6 original bytes): X60.holes_of (pigeons = the family clauses, holes = recovered
at-most-k groups with their local encodings), then X208.construct_f(cnf, 'tree', allow_cdcl=True) -- the family
classifier with per-class CDCL fallback, the route v7k23's family_shape / construct stages use -- under a 300 s CPU
slice in its own process; the 'capacity_hall' certificate written as oracle-cert-4 and checked by
verifier/verify_certificate_v4_fast.py (separate process). Reported: pigeons, holes, k, stage reached, CPU, verdict.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_v20_22_family_unclocked W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task V20-22.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/v20-22-family-unclocked')


def child(path, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x208_family_proof as X208
    import experiments.claude_x60_shape_classes as X60
    raw = Path(path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    t = time.process_time()
    fam, holes = X60.holes_of(cnf)
    out = dict(pigeons=len(fam), holes=len(holes), holes_cpu=round(time.process_time() - t, 2))
    if len(holes) >= 2 and (len(fam) - 1) % len(holes) == 0:
        out['k'] = (len(fam) - 1) // len(holes)
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: X208.construct_f(cnf, 'tree', allow_cdcl=True), 300.0)
    except V93.Slice:
        r = ('slice', None)
    except Exception as e:
        r = (None, dict(stage=f'error {type(e).__name__}: {str(e)[:80]}'))
    out['construct_cpu'] = round(time.process_time() - t, 1)
    cert, info = r if isinstance(r, tuple) else (r, None)
    if cert == 'slice':
        out['result'] = 'timeout (300 s)'
    elif not cert:
        out['result'] = f"declined: {info}"
    else:
        name = Path(path).stem
        (Path(work) / f'{name}.cnf').write_bytes(raw)
        p = Path(work) / f'{name}.cert.json'
        p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), **cert)))
        t = time.time()
        v = subprocess.run([sys.executable, 'verifier/verify_certificate_v4_fast.py', str(p)], capture_output=True, text=True)
        out.update(result='certificate', info=info, v4_fast=v.stdout.strip()[-160:], v4_rc=v.returncode, v4_wall=round(time.time() - t, 2))
    print(json.dumps(out), flush=True)


def main(w6, work):
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    rows = json.loads(Path('experiments/results/u19-13-c6-misses/run.json').read_text())['rows']

    def one(r):
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_v20_22_family_unclocked', 'child', str(Path(w6) / 'src' / f"{r['id']}.cnf"), work],
                            capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        row = dict(id=r['id'], name=r['name'], **(ev[-1] if ev else dict(result='error', err=pr.stderr[-300:])))
        print(json.dumps(row), flush=True)
        return row
    with ThreadPoolExecutor(3) as ex:
        out = list(ex.map(one, rows))
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        child(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1], sys.argv[2])
