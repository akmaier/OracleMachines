"""X68: a stronger sat-shape guard for X59's pair-first route (measured alternative).

X59's single loss: sched_adder_4_400 (SAT, a scheduling instance) passed
sat-shape, pair-first spent 6.5 s for nothing and v67 lacked the clock.
Guard (one pass, added on top of sat-shape): take the candidate pigeon
class (longest frequent clause length L); if its clauses are
variable-disjoint, require that they cover at least COVER = 5 % of all
variables (a PHP sibling's pigeon literals are a sizeable share of its
variables; sched_adder_4_400's class covers 1.9 %); classes that are not
variable-disjoint keep X57's behaviour (21 of X59's pair-first
certificates come from such sources).
Step 1 (panel scan): which sat-shaped sources the guard declines on every
prepared panel (W6 3,500; W24 380; W94 128; X26 78; W114 30).
Step 2 (paired): every declined source, X59's frozen worker against the
same worker with X57.sat_shape wrapped by the guard (in-process, frozen
files unchanged), interleaved, REPS = 5.

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x68_sat_shape_guard SCRATCH
  python3 -m experiments.claude_x68_sat_shape_guard one CNF TRUTH OUTDIR NAME   (guarded worker)
Written by Opus (Claude Opus 5.5) for todo.md task X68.
"""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/x68-sat-shape-guard')
COVER = 0.05
REPS = 5
PANELS = ('w6', 'w24', 'w94', 'x26', 'w114')


def guard(cnf):
    cnt = Counter(len(c) for c in cnf)
    cand = [L for L, c in cnt.items() if L >= 2 and c >= L + 1]
    if not cand:
        return False
    L = max(cand)
    vs = [abs(l) for c in cnf if len(c) == L for l in c]
    if len(vs) != len(set(vs)):
        return True
    return len(set(vs)) / len({abs(l) for c in cnf for l in c}) >= COVER


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x57_pair_first_route as X57
    import experiments.claude_x59_combined_policy as X59
    base = X57.sat_shape
    X57.sat_shape = lambda cnf: base(cnf) and guard(cnf)
    X59.worker(cnf_path, truth, outdir, name)


def one(arm, pdir, sid, truth):
    import experiments.claude_x59_combined_policy as X59
    row = dict(id=sid, truth=str(truth))
    if arm == 'x59':
        r = X59.one_x59(pdir, row)
        return dict(result=r['result'], route=r.get('route'), cpu=r.get('cpu'))
    d = Path(pdir) / 'certs_x68'
    d.mkdir(exist_ok=True)
    name = f'{sid}__x68'
    for p in d.glob(f'{name}.*'):
        p.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x68_sat_shape_guard', 'one',
                         str(Path(pdir) / 'src' / f'{sid}.cnf'), str(truth), str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu']) if fin else \
        dict(result='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error', route=None, cpu=10.0)


def main(scratch):
    import experiments.claude_u1_union as U
    import experiments.claude_x57_pair_first_route as X57
    import experiments.claude_x59_combined_policy as X59
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    man = json.loads(X59.MANIFEST.read_text())
    for f, hh in man['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after X59 was frozen'
    OUT.mkdir(parents=True, exist_ok=True)
    scan, flips = {}, []
    for panel in PANELS:
        pdir = Path(scratch) / panel
        n = 0
        for s in json.loads((pdir / 'sources.json').read_text()):
            cnf = VM.read_dimacs((pdir / 'src' / f'{s["id"]}.cnf').read_bytes())
            if X57.sat_shape(cnf):
                n += 1
                if not guard(cnf):
                    flips.append((panel, str(pdir), s['id'], (s.get('aliases') or [{}])[0].get('name') or s.get('name'), s.get('truth')))
        scan[panel] = dict(sat_shaped=n, declined=[f[3] for f in flips if f[0] == panel])
    print(json.dumps(scan), flush=True)
    rows = []
    for panel, pdir, sid, name, truth in flips:
        row = dict(panel=panel, id=sid, name=name, truth=truth, x59=[], guarded=[])
        for i in range(REPS):
            for a in (('x59', 'guarded') if i % 2 == 0 else ('guarded', 'x59')):
                row[a].append(one(a, pdir, sid, truth))
        rows.append(row)
        print(json.dumps(dict(name=name, x59=[x['result'][:4] for x in row['x59']], guarded=[x['result'][:4] for x in row['guarded']])), flush=True)
    rate = lambda r, a: sum(x['result'] == 'certified' for x in r[a])
    s = dict(scan=scan, paired={r['name']: dict(x59=rate(r, 'x59'), guarded=rate(r, 'guarded'), reps=REPS) for r in rows},
             wrong=sum(x['result'] == 'wrong' for r in rows for a in ('x59', 'guarded') for x in r[a]))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    else:
        main(sys.argv[1])
