"""X72: protect v67's clock after pair-first instead of filtering (SAT witness, after X59 / X68).

X68's coverage guard (decline pair-first when the candidate pigeon class is
variable-disjoint and covers < 5 % of the variables) fixed X59's one loss
(sched_adder_4_400) but lost net_sorting_3_32_renamed, which pair-first
solves in 2.6 s. Here such low-coverage sources are not declined; their
pair-first slice is cut from 5.5 s to LOW = 3.0 s (seed 'any' unchanged at
1.0 s), leaving v67 / CDCL enough clock. Every other source runs exactly as
in X59 (the rule only touches sources X68's scan flagged: 1 of 246
sat-shaped W6 sources, 2 of 36 X26 sources, none elsewhere).
In-process patch of X59's worker (X59's files unchanged, hashes checked):
the 5.5 s slice is replaced by LOW when the guard would have declined.
Paired with X59's worker on the three flagged sources, interleaved,
REPS = 5 (the same sources and repetitions as X68), in venv2.

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x72_protected_clock SCRATCH
  python3 -m experiments.claude_x72_protected_clock one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X72.
"""
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/x72-protected-clock')
LOW = 3.0
REPS = 5


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x59_combined_policy as X59
    import experiments.claude_x68_sat_shape_guard as X68
    low = not X68.guard([tuple(c) for c in VM.read_dimacs(Path(cnf_path).read_bytes())])
    run_slice = V93.run_slice
    V93.run_slice = lambda fn, s: run_slice(fn, LOW if (low and s == 5.5) else s)   # X59's only 5.5 s slice is pair-first 'pair'
    print(json.dumps(dict(attempt='low_coverage', result=str(low))), flush=True)
    X59.worker(cnf_path, truth, outdir, name)


def one(arm, pdir, sid, truth):
    import experiments.claude_x59_combined_policy as X59
    row = dict(id=sid, truth=str(truth))
    if arm == 'x59':
        r = X59.one_x59(pdir, row)
        return dict(result=r['result'], route=r.get('route'), cpu=r.get('cpu'))
    d = Path(pdir) / 'certs_x72'
    d.mkdir(exist_ok=True)
    name = f'{sid}__x72'
    for p in d.glob(f'{name}.*'):
        p.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x72_protected_clock', 'one',
                         str(Path(pdir) / 'src' / f'{sid}.cnf'), str(truth), str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu']) if fin else \
        dict(result='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error', route=None, cpu=10.0)


def main(scratch):
    import experiments.claude_u1_union as U
    import experiments.claude_x59_combined_policy as X59
    man = json.loads(X59.MANIFEST.read_text())
    for f, hh in man['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after X59 was frozen'
    OUT.mkdir(parents=True, exist_ok=True)
    x68 = json.load(open('experiments/results/x68-sat-shape-guard/run.json'))['rows']
    rows = []
    for r in x68:
        pdir = str(Path(scratch) / r['panel'])
        row = dict(panel=r['panel'], id=r['id'], name=r['name'], truth=r['truth'], x59=[], x72=[],
                   x68=dict(x59=sum(x['result'] == 'certified' for x in r['x59']), guarded=sum(x['result'] == 'certified' for x in r['guarded'])))
        for i in range(REPS):
            for a in (('x59', 'x72') if i % 2 == 0 else ('x72', 'x59')):
                row[a].append(one(a, pdir, r['id'], r['truth']))
        rows.append(row)
        print(json.dumps(dict(name=r['name'], x59=[x['result'][:4] for x in row['x59']], x72=[(x['result'][:4], x['route']) for x in row['x72']])), flush=True)
    rate = lambda r, a: sum(x['result'] == 'certified' for x in r[a])
    s = dict(paired={r['name']: dict(x59=rate(r, 'x59'), x72=rate(r, 'x72'), reps=REPS, x68=r['x68']) for r in rows},
             wrong=sum(x['result'] == 'wrong' for r in rows for a in ('x59', 'x72') for x in r[a]))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    else:
        main(sys.argv[1])
