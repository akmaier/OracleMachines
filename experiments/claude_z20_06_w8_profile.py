"""Z20-06: where does w8 spend its CPU on complete_n / exact4_n as n grows (Y20-22 first misses n = 16 / 641; Z20-21:
w8 alone decides complete n <= 17 by eo_modq, declines n = 19 / 20 after 6.6-7.6 s; exact4 by eo_xor)?
Per source (Y20-22's frozen plain sources, complete_n n = 14-20, exact4_n n = 321-1281), each of w8's six steps
(experiments.claude_w8_blind_modular.steps(), with w8.route's V105 / V118 substitution) is run on its own with its w8
budget removed (60 s CPU cap instead), in a fresh process per (source, step): CPU, verdict. For eo_modq also each modulus
q = 3, 5, 7, 4 on its own. The growth term is the step whose CPU crosses its w8 budget first.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_z20_06_w8_profile SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task Z20-06.
"""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/z20-06-w8-profile')
STEPS = ['ordering', 'eo_xor', 'ek_xor', 'eo_modq', 'linear_modq', 'eo_xor_rup', 'modq3', 'modq5', 'modq7', 'modq4']


def child(path, step):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_w8_blind_modular as W8
    import experiments.claude_v105_tseitin_mod3 as V105
    import experiments.claude_v118_fast_local as V118
    import experiments.claude_v104_countq as V104
    V105.allowed_tuples = V118.fast_allowed
    raw = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    fns = {n: r for n, r, _ in W8.steps()}
    for q in (3, 5, 7, 4):
        fns[f'modq{q}'] = V104.make_route(q)
    work = Counter()
    t = time.process_time()
    try:
        res = V93.run_slice(lambda: fns[step](raw, work), 60.0)
        ans = 'None' if res is None or res[0] is None else str(res[0])
    except V93.Slice:
        ans = 'cap'
    print(json.dumps(dict(answer=ans, cpu=round(time.process_time() - t, 2))), flush=True)


def main(scratch):
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for m in json.loads(Path('experiments/results/y20-22-eo-scaling/manifest.json').read_text()):
        if m['family'] not in ('complete', 'exact4'):
            continue
        p = Path(scratch) / 'y2022' / 'src' / f"{m['name']}.cnf"
        row = dict(family=m['family'], n=m['n'], clauses=m['n_clauses'], load=round(os.getloadavg()[0], 1))
        for st in STEPS:
            pr = subprocess.run([sys.executable, '-m', 'experiments.claude_z20_06_w8_profile', 'child', str(p), st], capture_output=True, text=True)
            ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
            row[st] = ev[-1] if ev else dict(error=pr.stderr[-200:])
        rows.append(row)
        print(json.dumps(row), flush=True)
    rows.sort(key=lambda r: (r['family'], r['n']))
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, load_end=os.getloadavg()), indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        child(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1])
