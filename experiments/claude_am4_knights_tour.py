"""AM4: an untouched family -- open knight's tours -- against the frozen union.
GENERATOR, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN.

Family (no file in experiments/, research/ or verifier/ mentions knight's tours before this module): an open knight's
tour of the n x n board visits every cell once by knight moves. It exists for n = 1 and n >= 5, not for n = 2, 3, 4.
Encoding (Hamiltonian path in the knight graph, position-time): p(v, t) "cell v is visited at step t" (t = 0..n^2-1);
exactly one cell per step and exactly one step per cell (at-least-one + pairwise at-most-one); successor
(-p(v, t) v OR_{w knight-adjacent to v} p(w, t + 1)) for t < n^2 - 1.
Instances: n = 3, 4 (UNSAT), 5, 6, 7 (SAT) -- 5 sources.
Blinding as AC17 (seed 'am4:blind:' + canonical hash); AG6's uniqueness_check must pass; the manifest is read only by
the evaluator after all runs. Arm and clock: the frozen union v7k23, one 10 s CPU clock per source, v11 replay.
Reported: per n the result, route, CPU, replay; the first miss per truth.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_am4_knights_tour generate WORK
  python3 -m experiments.claude_am4_knights_tour evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task AM4.
"""
from itertools import combinations
import hashlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/am4-knights-tour')
NS = {3: False, 4: False, 5: True, 6: True, 7: True}


def tour(n):
    N = n * n
    p = lambda v, t: v * N + t + 1
    nb = {}
    for r in range(n):
        for c in range(n):
            nb[r * n + c] = [(r + dr) * n + (c + dc) for dr, dc in ((1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1))
                             if 0 <= r + dr < n and 0 <= c + dc < n]
    cnf = []
    for t in range(N):
        cnf.append(tuple(p(v, t) for v in range(N)))
        cnf += [(-p(u, t), -p(v, t)) for u, v in combinations(range(N), 2)]
    for v in range(N):
        cnf.append(tuple(p(v, t) for t in range(N)))
        cnf += [(-p(v, s), -p(v, t)) for s, t in combinations(range(N), 2)]
    for v in range(N):
        for t in range(N - 1):
            cnf.append(tuple([-p(v, t)] + [p(w, t + 1) for w in nb[v]]))
    return cnf


def instances():
    for n, truth in NS.items():
        yield dict(n=n, truth=truth), tour(n)


def generate(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ag6_presentation_audit as AG6
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    items = list(instances())
    AG6.uniqueness_check(((m['n'],), cnf) for m, cnf in items)
    man = []
    for m, cnf in items:
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        raw = AC17.dimacs(AC17.blind(cnf, f'am4:blind:{ch}'))
        h = hashlib.sha256(raw).hexdigest()
        (d / f'{h[:16]}.cnf').write_bytes(raw)
        man.append(dict(name=h[:16], sha256=h, canonical_sha256=ch, clauses=len(cnf), **m))
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1))
    print(len(man), 'sources')


def evaluate(work):
    import os
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    d = Path(work)
    certs = d / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    load0 = os.getloadavg()
    runs = []
    for p in sorted((d / 'src').glob('*.cnf')):
        r = AE6.call('experiments.claude_x257_cdcl_first', p, certs, p.stem)
        r.pop('pre_cpu', None)
        if r['result'] == 'certified':
            r['replay'] = R.replay(certs, p.stem, verifier='verifier/verify_certificate_v11.py')
        runs.append(dict(name=p.stem, **r))
    man = {m['name']: m for m in json.loads((OUT / 'manifest.json').read_text())}
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    for r in runs:
        m = man[r['name']]
        r.update(n=m['n'], truth=m['truth'], clauses=m['clauses'], correct=(r['answer'] == m['truth']) if ok(r) else None)
    runs.sort(key=lambda r: r['n'])
    s = dict(load=[load0, os.getloadavg()], sources=len(runs), decided=sum(ok(r) for r in runs), wrong=sum(ok(r) and not r['correct'] for r in runs),
             first_miss={str(t): min((r['n'] for r in runs if r['truth'] is t and not ok(r)), default=None) for t in (True, False)},
             rows=[(r['n'], r['truth'], r['clauses'], r['result'], r['route'], r['cpu'], r.get('replay')) for r in runs])
    (OUT / 'eval.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in runs))
    (OUT / 'eval.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
