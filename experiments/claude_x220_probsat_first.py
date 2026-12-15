"""X220: a 0.3 s probSAT attempt before v67 on random-gate sources (v7k14p).

X219: planted 3-CNF up to n = 1000 is certified by v7k14 at 5.0-5.2 s only because X1's plan runs w8 (1.5 s) and v67
(4.5 s slice) before probSAT, which alone finds the model in <= 0.03 s.
v7k14p = v7k14 with X1.worker wrapped: whenever the plan it runs contains a 'probsat' step (X125's random-CNF gate put
it there), a ('probsat', 0.3) step is put in front of the plan. Everything else, including the later probSAT and CDCL
steps, is unchanged.
AA11: the random gate fires on 859 of W6's 3,500 sources (413 SAT, 446 UNSAT; v7j certifies 753 of them by v67, 98 by w8).
Paired v7k14p vs v7k14 (10 s CPU, X207's v8 replay; arms alternating; every changed verdict replayed twice):
  W6        all 859 random-gate sources
  planted   X219's 20 planted 3-CNF (n = 400-1000; bytes from X219's work directory, hashes checked)
  random    fresh uniform 3-CNF n = 150 / 175 / 200 at ratio 4.0, and n = 150 at 4.26 (5 each, 'x220:<n>:<r>:<i>')
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x220_probsat_first run W6DIR X219WORK WORK
  python3 -m experiments.claude_x220_probsat_first one CNF TRUTH OUTDIR NAME   (v7k14p worker)
Written by Opus (Claude Opus 5.5) for todo.md task X220.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/x220-probsat-first')
FIRST = 0.3
ARMS = {'v7k14p': 'experiments.claude_x220_probsat_first', 'v7k14': 'experiments.claude_x214_v7k14'}


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x1_one_clock as X1
    base = X1.worker

    def wrapped(policy, *a, **kw):
        plan = X1.PLANS.get(policy)
        if plan and any(r == 'probsat' for r, _ in plan) and plan[0][0] != 'probsat':
            X1.PLANS[policy] = [('probsat', FIRST)] + list(plan)
        return base(policy, *a, **kw)
    X1.worker = wrapped
    import experiments.claude_x214_v7k14 as X214
    X214.worker(cnf_path, truth, outdir, name)


def run(w6, x219work, work):
    import experiments.claude_x125_policy_v7i as V7J
    import experiments.claude_x172_transcript_kind as K
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    aa11 = {r['id']: r for r in map(json.loads, open('experiments/results/aa11-partition/run.jsonl'))}
    items = [dict(id=f"w6_{s['id']}", name=s['aliases'][0]['name'], truth=s.get('truth'), path=str(Path(w6) / 'src' / f"{s['id']}.cnf"), set='w6')
             for s in json.loads((Path(w6) / 'sources.json').read_text()) if aa11[s['id']]['random']]
    for r in map(json.loads, open('experiments/results/x219-planted-large/run.jsonl')):
        p = Path(x219work) / 'src' / f"{r['id']}.cnf"
        assert hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256']
        items.append(dict(id=f"x219_{r['id']}", name=r['id'], truth=True, path=str(p), set='planted'))
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    for n, ratio in ((150, 4.0), (175, 4.0), (200, 4.0), (150, 4.26)):
        for i in range(5):
            rr = random.Random(f'x220:{n}:{ratio}:{i}')
            cnf = [tuple(v if rr.random() < 0.5 else -v for v in rr.sample(range(1, n + 1), 3)) for _ in range(round(ratio * n))]
            p = d / f'random_{n}_{ratio}_{i}.cnf'
            p.write_bytes(K.dimacs(cnf))
            items.append(dict(id=f'fresh_{p.stem}', name=p.stem, truth=None, path=str(p), set='random'))
    certs = Path(work) / 'certs'
    certs.mkdir(parents=True, exist_ok=True)

    def one_pair(it, k, tag):
        row = {}
        for a in (('v7k14p', 'v7k14') if k % 2 == 0 else ('v7k14', 'v7k14p')):
            r = V7J.call_full(ARMS[a], Path(it['path']), 'None', certs, f"{it['id']}{tag}__{a}")
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, f"{it['id']}{tag}__{a}")
            r.pop('attempts', None)
            row[a] = r
        return row

    def pair(t):
        k, it = t
        return dict(it, **one_pair(it, k, ''))
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(pair, enumerate(items)))
    ok = lambda r, a: r[a]['result'] == 'certified'
    changed = [r for r in rows if ok(r, 'v7k14p') != ok(r, 'v7k14')]
    rep = {}
    for r in changed:
        rep[r['id']] = [one_pair(r, k, f'_r{k}') for k in range(2)]
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'replay.json').write_text(json.dumps(rep, indent=1))
    stable = {}
    for r in changed:
        w = 'v7k14p' if ok(r, 'v7k14p') else 'v7k14'
        l_ = 'v7k14' if w == 'v7k14p' else 'v7k14p'
        stable[r['name']] = dict(first_winner=w, stable=all(x[w]['result'] == 'certified' and x[l_]['result'] != 'certified' for x in rep[r['id']]))
    ans = lambda r, a: {'model': True, 'cert': False}.get(str(r[a].get('replay', '')).split(':')[0])
    grp = lambda s_: [r for r in rows if r['set'] == s_]
    s = dict(n=len(rows),
             by_set={s_: dict(n=len(grp(s_)), v7k14p=sum(ok(r, 'v7k14p') for r in grp(s_)), v7k14=sum(ok(r, 'v7k14') for r in grp(s_)),
                              cpu_shared={a: round(sum(r[a]['cpu'] for r in grp(s_) if ok(r, 'v7k14p') and ok(r, 'v7k14')), 1) for a in ARMS})
                     for s_ in ('w6', 'planted', 'random')},
             changed=stable, stable_gain=[k for k, v in stable.items() if v['stable'] and v['first_winner'] == 'v7k14p'],
             stable_loss=[k for k, v in stable.items() if v['stable'] and v['first_winner'] == 'v7k14'],
             wrong=sum(ok(r, a) and r['truth'] is not None and ans(r, a) is not None and ans(r, a) != r['truth'] for r in rows for a in ARMS),
             replay_failures=[(r['id'], a) for r in rows for a in ARMS if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')],
             planted_cpu={a: sorted(r[a]['cpu'] for r in grp('planted') if ok(r, a)) for a in ARMS},
             over_9_5={a: sorted((r['name'], r[a]['cpu']) for r in rows if ok(r, a) and r[a]['cpu'] > 9.5) for a in ARMS})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(*sys.argv[2:5])
    else:
        worker(*sys.argv[2:6])
