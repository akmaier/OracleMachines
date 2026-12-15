"""X223: planted 3-CNF above the threshold density (SAT witness).

X219 used X120's planted generator at its default ratio (X120.RATIO) for n = 400-1000: probSAT finds every model in
<= 0.03 s. Here the same planting rule (a hidden assignment; random 3-clauses kept iff the hidden assignment satisfies
them, X120.planted with q = False) at clause ratios 4.5, 5, 6, 8 and n = 200, 400, 600, 3 seeds each
('x223:<n>:<r>:<i>'), all SAT by construction. Arms: v7k14 (one cold process, 10 s CPU, X207's v8 replay) and, outside
the policy, X219's solo workers: adaptive probSAT and raw V89 CDCL, 60 s cap each, every model checked.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x223_planted_dense run WORK
Written by Opus (Claude Opus 5.5) for todo.md task X223.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/x223-planted-dense')


def run(work):
    import experiments.claude_x120_planted_nearmiss as X120
    import experiments.claude_x125_policy_v7i as V7J
    import experiments.claude_x172_transcript_kind as K
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'certs').mkdir(exist_ok=True)
    items = []
    base_ratio = X120.RATIO
    for n in (200, 400, 600):
        for r in (4.5, 5, 6, 8):
            X120.RATIO = r
            for i in range(3):
                p = work / 'src' / f'planted_{n}_{r}_{i}.cnf'
                p.write_bytes(K.dimacs([tuple(c) for c in X120.planted(n, f'x223:{n}:{r}:{i}')]))
                items.append(dict(id=p.stem, n=n, ratio=r, path=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    X120.RATIO = base_ratio

    def go(it):
        r = V7J.call_full('experiments.claude_x214_v7k14', Path(it['path']), 'True', work / 'certs', it['id'])
        if r['result'] == 'certified':
            r['replay'] = R.replay(work / 'certs', it['id'])
        r.pop('attempts', None)
        row = dict(it, policy=r)
        for m in ('probsat', 'cdcl'):
            pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x219_planted_large', 'solo', m, it['path']], capture_output=True, text=True)
            ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
            row[m] = ev[-1] if ev else dict(result='error')
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(go, items))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    s = dict(base_ratio=base_ratio, cells={f"{n}/{r}": dict(policy=[(x['policy']['result'], x['policy']['route'], x['policy']['cpu']) for x in rows if x['n'] == n and x['ratio'] == r],
                                                              probsat=[(x['probsat']['result'], x['probsat']['cpu']) for x in rows if x['n'] == n and x['ratio'] == r],
                                                              cdcl=[(x['cdcl']['result'], x['cdcl']['cpu']) for x in rows if x['n'] == n and x['ratio'] == r])
                                           for n in (200, 400, 600) for r in (4.5, 5, 6, 8)},
             policy_certified=sum(x['policy']['result'] == 'certified' for x in rows), n=len(rows),
             replay_failures=[x['id'] for x in rows if x['policy']['result'] == 'certified' and not str(x['policy'].get('replay', '')).endswith('ok')],
             bad_models=sum(x[m]['result'] == 'bad_model' for x in rows for m in ('probsat', 'cdcl')))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    run(sys.argv[2])
