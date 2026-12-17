"""AJ7: is the transcript route's run-to-run variation (AI5: mod5_onehot__98_3 decided in some runs, not in others,
under both arms) caused by Python's per-process hash randomisation?

The frozen v7k23 worker (X257) runs on X253's mod5_onehot__98_0 .. _4 under PYTHONHASHSEED = 0 .. 9, twice per seed,
each in a fresh process under its own 10 s clock. Recorded per run: the transcript gate's and route's results, the final
verdict, CPU. The hypothesis predicts: identical outcomes for equal seeds, differing outcomes across some seeds; a
clock-edge cause would instead give differing outcomes within the same seed.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aj7_transcript_seed X253WORK WORK
Written by Opus (Claude Opus 5.5) for todo.md task AJ7.
"""
from collections import defaultdict
import json
import os
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/aj7-transcript-seed')


def run(src, work, name, seed):
    env = dict(os.environ, PYTHONHASHSEED=str(seed))
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x257_cdcl_first', 'one', str(src), 'None', str(work), name],
                        capture_output=True, text=True, env=env)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    gate = next((e.get('result') for e in ev if e.get('attempt') == 'transcript_gate'), None)
    tr = next((e for e in ev if e.get('attempt') == 'transcript'), None)
    fin = next((e for e in ev if 'final' in e), None)
    return dict(gate=gate, transcript=(tr or {}).get('result'), transcript_cpu=(tr or {}).get('route_cpu'),
                final=(fin or {}).get('final', 'timeout' if pr.returncode in (-24, -9, 152, 137) else 'none'),
                route=(fin or {}).get('route'), cpu=(fin or {}).get('cpu'))


def main(x253, work):
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    rows = []
    for k in range(5):
        sid = f'mod5_onehot__98_{k}'
        for seed in range(10):
            for rep in range(2):
                r = run(Path(x253) / 'src' / f'{sid}.cnf', work, f'{sid}_{seed}_{rep}', seed)
                rows.append(dict(id=sid, seed=seed, rep=rep, **r))
                print(json.dumps(rows[-1]), flush=True)
    by = defaultdict(list)
    for r in rows:
        by[(r['id'], r['seed'])].append(r['final'])
    s = dict(runs=len(rows), load=os.getloadavg(),
             within_seed_disagreements=[f'{i}:{sd}' for (i, sd), v in by.items() if len(set(v)) > 1],
             per_source={i: {str(sd): by[(i, sd)] for sd in range(10)} for i in sorted({r['id'] for r in rows})},
             certified_share={i: sum(r['final'] == 'certified' for r in rows if r['id'] == i) for i in sorted({r['id'] for r in rows})},
             transcript_results=dict(__import__('collections').Counter(str(r['transcript']) for r in rows)))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'per_source'}, indent=1))


if __name__ == '__main__' and sys.argv[1] not in ('budget', 'fix'):
    main(*sys.argv[1:3])


def budget_worker(cnf_path, truth, outdir, name):
    """The frozen v7k23 worker with X187's gate budget raised from 0.25 s to 1.0 s (the fix tested in AJ7)."""
    import experiments.claude_x187_gate_budget as X187
    X187.BUDGET = 1.0
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def fix_check(x253, work):
    rows = []
    for k in range(5):
        sid = f'mod5_onehot__98_{k}'
        for rep in range(3):
            pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_aj7_transcript_seed', 'budget', str(Path(x253) / 'src' / f'{sid}.cnf'), 'None', work, f'fix_{sid}_{rep}'],
                                capture_output=True, text=True)
            ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
            fin = next((e for e in ev if 'final' in e), {})
            gate = next((e.get('result') for e in ev if e.get('attempt') == 'transcript_gate'), None)
            rows.append(dict(id=sid, rep=rep, gate=gate, final=fin.get('final', 'timeout'), route=fin.get('route'), cpu=fin.get('cpu')))
            print(json.dumps(rows[-1]), flush=True)
    (OUT / 'fix_check.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    print(json.dumps(dict(runs=len(rows), certified=sum(r['final'] == 'certified' for r in rows), load=os.getloadavg())))


if __name__ == '__main__' and sys.argv[1] == 'budget':
    budget_worker(*sys.argv[2:6])
elif __name__ == '__main__' and sys.argv[1] == 'fix':
    fix_check(*sys.argv[2:4])
