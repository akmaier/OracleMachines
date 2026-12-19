"""S19-13: how many of AC16's 3,243 C7 sources does z3 (offline, 120 s) decide, and how many of those have checkable
artifacts? A seeded sample of 200 C7 sources (random.Random('s19-13')); each through AG1's offline child (z3, 120 s
wall; SAT models checked by verify_model in-process), run as a subprocess, 3 at a time; for every z3-UNSAT source V89
in a 120 s slice, its proof checked by verify_rup_array (certified UNSAT) or left unchecked.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_s19_13_c7_z3 SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task S19-13.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import subprocess
import sys

OUT = Path('experiments/results/s19-13-c7-z3')


def v89_check(path):
    code = ('import sys, json; sys.path.insert(0, "."); sys.path.insert(0, "verifier")\n'
            'from collections import Counter\n'
            'import verify_model as VM, verify_rup_array as VRA\n'
            'import experiments.claude_v89_fast_cdcl as V89, experiments.claude_v93_cdcl_slice as V93\n'
            'cnf = [list(c) for c in VM.read_dimacs(open(sys.argv[1], "rb").read())]\n'
            'try:\n    r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), 120.0)\nexcept V93.Slice:\n    r = None\n'
            'print(json.dumps(dict(v89=r[0] if r else "timeout", checked=bool(VRA.check_rup(cnf, r[1])[0]) if r and r[0] == "UNSAT" else None)))')
    pr = subprocess.run([sys.executable, '-c', code, str(path)], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    return ev[-1] if ev else dict(v89='error')


def one(item):
    sid, path = item
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_ag1_complement_ledger', 'offline', path], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    r = dict(id=sid, **(ev[-1] if ev else dict(result='error')))
    if str(r.get('result', '')).startswith('UNSAT'):
        r.update(v89_check(path))
    print(json.dumps(r), flush=True)
    return r


def main(scratch):
    OUT.mkdir(parents=True, exist_ok=True)
    led = [json.loads(l) for l in open('experiments/results/ac16-ordered-cells/run.jsonl')]
    c7 = sorted(r['id'] for r in led if r['cell'] == 'C7')
    sample = random.Random('s19-13').sample(c7, 200)
    items = [(sid, str(Path(scratch) / 'w6' / 'src' / f"{sid.split(':')[1]}.cnf")) for sid in sample if sid.startswith('w6:')]
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, items))
    res = Counter()
    for r in rows:
        k = r.get('result', 'error')
        if k == 'SAT':
            res['SAT, model checked'] += 1
        elif str(k).startswith('UNSAT'):
            res['UNSAT, V89 proof checked' if r.get('checked') else 'UNSAT, unchecked'] += 1
        else:
            res[str(k)] += 1
    s = dict(c7=len(c7), sample=len(sample), sampled_w6=len(items), sampled_non_w6=len(sample) - len(items), outcomes=dict(res))
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
