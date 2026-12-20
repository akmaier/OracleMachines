"""K20-24: which of the 24 sources still undecided in Z20-19's audit are decided by the frozen union given 60 s instead
of 10 s? FROZEN HERE BEFORE THE RUN.
Arm: v7k23 (experiments.claude_x257_cdcl_first) with X1's one-clock LIMIT raised from 10 to 60 s (the module constant
X1.LIMIT, used for RLIMIT_CPU = (LIMIT, LIMIT + 1)); everything else unchanged (plan slices as in v7k23; the final
unbounded step -- cdcl -- gets the rest of the clock). One call per source via AE6.call (W6 original bytes), three at a
time; certified artifacts replayed by v11 with checker CPU (K20-22's helper). Truth from Z20-19's run (W6 labels; z3-only
labels marked). Harness fix after the first run (all calls ended in errors or fast timeouts): an earlier module in v7k23's
chain sets RLIMIT_CPU = (10, 11) before X1 runs, so X1 could not raise it; the worker now rewrites every RLIMIT_CPU it
sets to at least (60, 61). Reported: route, worker CPU, checker CPU, verdict per source; the residual list.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_k20_24_sixty run W6DIR WORK
  python3 -m experiments.claude_k20_24_sixty one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task K20-24.
"""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/k20-24-sixty')


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import resource
    real = resource.setrlimit

    def lift(kind, lim):                    # every 10 / 11 s CPU limit set in this process becomes 60 / 61 s
        if kind == resource.RLIMIT_CPU:
            lim = (max(lim[0], 60), max(lim[1], 61))
        return real(kind, lim)
    resource.setrlimit = lift
    import experiments.claude_x1_one_clock as X1
    X1.LIMIT = 60
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def run(w6, work):
    import experiments.claude_k20_22_replay_cpu as K22
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    z = json.loads(Path('experiments/results/z20-19-audit/run.json').read_text())
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    und = [r for r in z['rows'] if not any(ok(r[a]) for a in ('v7k47', 'v7k46', 'v7k23'))]

    def one(r):
        out = K22.call('experiments.claude_k20_24_sixty', Path(w6) / 'src' / f"{r['id']}.cnf", work, r['id'])
        row = dict(id=r['id'], name=r['name'], truth=r['truth'], label=r.get('label'), **out)
        print(json.dumps(row), flush=True)
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, und))
    s = dict(sources=len(rows), decided=sum(r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok') for r in rows),
             residual=[r['id'] for r in rows if r['result'] != 'certified'],
             wrong=[r['id'] for r in rows if r['result'] == 'certified' and str(r['truth']) in ('True', 'False') and r.get('answer') != (str(r['truth']) == 'True')])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
