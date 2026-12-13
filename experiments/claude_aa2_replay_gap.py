"""AA2 (diagnostic part): why X127's six renamed H2 / H3 k = 3, n = 32 refutations timed out in the locked run and passed
in the reviewer's replay (5.26-6.09 CPU s).

Inputs: X127's H2 / H3 k = 3, n = 32 UNSAT transforms 0-2 (six) and their two base-byte controls, from X127's panel
(sha256 checked against X127's ledger). Arm: the frozen v7j worker (experiments/claude_x125_policy_v7i.py, manifest
checked), cold, RLIMIT_CPU = 10 s, truth withheld. Conditions: PYTHONHASHSEED = 0, 1, 2 and unset (random), three
repetitions each, run sequentially (one job at a time) so that machine load is the only other process load; per run the
1-minute load before start, the interpreter, the result, total CPU and every attempt's route CPU are recorded.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aa2_replay_gap X127PANEL WORKDIR
Written by Opus (Claude Opus 5.5) for todo.md task AA2.
"""
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

OUT = Path('experiments/results/aa2-replay-gap')
IDS = [f'{h}_k3_n32_unsat_{t}' for h in ('H2', 'H3') for t in ('0', '1', '2', 'base')]
SEEDS = ['0', '1', '2', None]
REPS = 3


def run_one(cnf, d, name, seed):
    env = dict(os.environ)
    env.pop('PYTHONHASHSEED', None)
    if seed is not None:
        env['PYTHONHASHSEED'] = seed
    load = os.getloadavg()[0]
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x125_policy_v7i', 'one', str(cnf), 'None', str(d), name],
                        capture_output=True, text=True, env=env)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    att = [(e['attempt'], e.get('result'), e.get('route_cpu')) for e in ev if 'attempt' in e]
    to = pr.returncode in (-24, -9, 152, 137)
    return dict(result=fin['final'] if fin else ('timeout' if to else 'error'), route=(fin or {}).get('route'), cpu=fin['cpu'] if fin else 10.0,
                attempts=att, load=round(load, 2), seed=seed)


def main(panel, work):
    import experiments.claude_u1_union as U
    import experiments.claude_x125_policy_v7i as X125
    for f, hh in json.loads(X125.MANIFEST.read_text())['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after freezing'
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    ledger = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/x127-third-holdout/run.jsonl')}
    env = dict(python=sys.version.split()[0], implementation=platform.python_implementation(), machine=platform.machine(), system=platform.system())
    rows = []
    with (OUT / 'run.jsonl').open('w') as f:
        for rep in range(REPS):
            for seed in SEEDS:
                for sid in IDS:
                    p = Path(panel) / 'src' / f'{sid}.cnf'
                    assert hashlib.sha256(p.read_bytes()).hexdigest() == ledger[sid]['sha256'], sid
                    r = dict(id=sid, rep=rep, **run_one(p, work, f'{sid}_{rep}_{seed}', seed))
                    rows.append(r)
                    f.write(json.dumps(r) + '\n')
                    f.flush()
                    print(json.dumps({k: r[k] for k in ('id', 'rep', 'seed', 'result', 'cpu', 'load')}), flush=True)
    s = dict(environment=env, locked_run={sid: ledger[sid]['v7j']['result'] for sid in IDS})
    for sid in IDS:
        g = [r for r in rows if r['id'] == sid]
        s[sid] = dict(certified=sum(r['result'] == 'certified' for r in g), runs=len(g),
                      by_seed={str(sd): [(r['result'], r['cpu']) for r in g if r['seed'] == sd] for sd in SEEDS},
                      load_range=[min(r['load'] for r in g), max(r['load'] for r in g)])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:3])
