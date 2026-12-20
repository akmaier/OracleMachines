"""W20-14: where does v7k23's 10 s go on AS9 n = 11, k = 1 (01a1c56c61c8b698; V89 alone refutes it in 3.84 s, U19-15),
and on Langford n = 36 (W20-12: V89 alone 0.59 s; v7k23 times out)?
v7k23's worker ('one' entry of experiments.claude_x257_cdcl_first) run on each source three times in its own process
under the union's 10 s CPU clock (RLIMIT as AE6.call), its event stream kept: every 'attempt' event with its route_cpu
and the cumulative CPU at which it was emitted. Reported per source: the stage sequence, CPU per stage (mean of three),
CPU before the first CDCL stage, and the CDCL stages' own CPU.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_w20_14_union_profile AS9_SRC LANGFORD_SRC
Written by Opus (Claude Opus 5.5) for todo.md task W20-14.
"""
import json
import os
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/w20-14-union-profile')


def run_once(src, tmp):
    import resource

    def lim():
        resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x257_cdcl_first', 'one', str(src), 'None', str(tmp), 'p'],
                        capture_output=True, text=True, preexec_fn=lim)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    return [dict(stage=e.get('attempt') or ('final:' + str(e.get('final'))), result=e.get('result', e.get('route')), route_cpu=e.get('route_cpu'), at=e.get('cpu')) for e in ev], pr.returncode


def main(*srcs):
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(os.environ.get('TMPDIR', '/tmp')) / 'w2014'
    tmp.mkdir(parents=True, exist_ok=True)
    res = {}
    for s in srcs:
        runs = []
        for _ in range(3):
            ev, rc = run_once(s, tmp)
            runs.append(dict(events=ev, returncode=rc, load=round(os.getloadavg()[0], 1)))
        res[Path(s).stem] = runs
        print(json.dumps({Path(s).stem: [[(e['stage'], e['result'], e['route_cpu'], e['at']) for e in r['events']] for r in runs[:1]]}), flush=True)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
