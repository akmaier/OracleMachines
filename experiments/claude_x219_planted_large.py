"""X219: planted 3-CNF beyond n = 300 (SAT witness): where does v7k13h leave the clock?

Every panel so far certifies its planted 3-CNF (X120's generator, n <= 300) under both arms. Here: X120.planted at
n = 400, 600, 800, 1000, 5 seeds each ('x219:<n>:<i>'), run under v7k13h (X212's worker; one cold process, 10 s CPU, model
replayed by X207's v8 replay), and, outside the policy, raw V89 CDCL and X160's adaptive probSAT with a 60 s cap each
(own processes; models checked), to see how far beyond the clock the family is.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x219_planted_large run WORK
  python3 -m experiments.claude_x219_planted_large solo METHOD CNF   (worker: cdcl | probsat, 60 s)
Written by Opus (Claude Opus 5.5) for todo.md task X219.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import time

OUT = Path('experiments/results/x219-planted-large')
CAP = 60.0


def solo(method, path):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (int(CAP) + 20, int(CAP) + 21))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x160_weighted_probsat as X160
    import verify_model as VM
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    t0 = time.process_time()
    model = None
    if method == 'cdcl':
        try:
            r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), CAP)
            model = r[1] if r and r[0] == 'SAT' else None
        except (V93.Slice, TimeoutError):
            model = None
    else:
        model, _ = X160.wprobsat(cnf, [1] * len(cnf), random.Random('x219'), t0 + CAP, True)
    cpu = round(time.process_time() - t0, 2)
    if model is not None:
        ok = all(any(model.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
        print(json.dumps(dict(result='model' if ok else 'bad_model', cpu=cpu)))
    else:
        print(json.dumps(dict(result='none', cpu=cpu)))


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
    for n in (400, 600, 800, 1000):
        for i in range(5):
            p = work / 'src' / f'planted_{n}_{i}.cnf'
            p.write_bytes(K.dimacs([tuple(c) for c in X120.planted(n, f'x219:{n}:{i}')]))
            items.append(dict(id=p.stem, n=n, path=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest()))

    def go(it):
        r = V7J.call_full('experiments.claude_x212_tight_gate', Path(it['path']), 'True', work / 'certs', it['id'])
        if r['result'] == 'certified':
            r['replay'] = R.replay(work / 'certs', it['id'])
        r['stages'] = r.pop('attempts')
        row = dict(it, policy=r)
        for m in ('cdcl', 'probsat'):
            pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x219_planted_large', 'solo', m, it['path']], capture_output=True, text=True)
            ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
            row[m] = ev[-1] if ev else dict(result='error')
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(go, items))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    s = dict(n=len(rows),
             by_n={n: dict(policy=[(r['policy']['result'], r['policy']['route'], r['policy']['cpu']) for r in rows if r['n'] == n],
                           cdcl=[(r['cdcl']['result'], r['cdcl']['cpu']) for r in rows if r['n'] == n],
                           probsat=[(r['probsat']['result'], r['probsat']['cpu']) for r in rows if r['n'] == n]) for n in (400, 600, 800, 1000)},
             replay_failures=[r['id'] for r in rows if r['policy']['result'] == 'certified' and not str(r['policy'].get('replay', '')).endswith('ok')],
             bad_models=sum(r[m]['result'] == 'bad_model' for r in rows for m in ('cdcl', 'probsat')))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        solo(sys.argv[2], sys.argv[3])
