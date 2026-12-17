"""AK12: an untouched family -- graceful labellings of cycles -- against the frozen union.
GENERATOR, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN.

Family (no file in experiments/, research/ or verifier/ mentions graceful labellings before this module): C_n
(vertices 0..n-1, edges e_i = (i, i+1 mod n)) is graceful iff its vertices get distinct labels in 0..n whose edge
differences |f(u) - f(v)| are exactly 1..n. Rosa: C_n is graceful iff n = 0 or 3 mod 4 (parity: the sum of the edge
labels is even since every vertex is on two edges, and 1 + .. + n = n(n+1)/2 is even iff n = 0, 3 mod 4).
Encoding: x(v, a) (a in 0..n) with at-least-one and pairwise at-most-one per vertex and pairwise at-most-one per label
(injective); y(e, d) (d in 1..n) with at-least-one and pairwise at-most-one per edge and per label (edge labels form a
bijection onto 1..n); channel (-x(u, a) v -x(v, b) v y(e, |a - b|)) for a != b.
Instances: n = 5 .. 16 (12 sources; SAT for n = 7, 8, 11, 12, 15, 16, UNSAT for n = 5, 6, 9, 10, 13, 14).
Blinding as AC17 (seed 'ak12:blind:' + canonical hash); AG6's uniqueness_check must pass; the manifest is read only by
the evaluator after all runs. Arm and clock: the frozen union v7k23, one 10 s CPU clock per source, v11 replay.
Reported: per n the result, route, CPU, replay; the first miss per truth (by n).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ak12_graceful_cycles generate WORK
  python3 -m experiments.claude_ak12_graceful_cycles evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task AK12.
"""
from itertools import combinations
import hashlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/ak12-graceful-cycles')
NS = range(5, 17)


def graceful_cycle(n):
    L = n + 1
    x = lambda v, a: v * L + a + 1
    y = lambda e, d: n * L + e * n + d
    cnf = []
    for v in range(n):
        cnf.append(tuple(x(v, a) for a in range(L)))
        cnf += [(-x(v, a), -x(v, b)) for a, b in combinations(range(L), 2)]
    for a in range(L):
        cnf += [(-x(u, a), -x(v, a)) for u, v in combinations(range(n), 2)]
    for e in range(n):
        cnf.append(tuple(y(e, d) for d in range(1, n + 1)))
        cnf += [(-y(e, d), -y(e, d2)) for d, d2 in combinations(range(1, n + 1), 2)]
    for d in range(1, n + 1):
        cnf.append(tuple(y(e, d) for e in range(n)))
        cnf += [(-y(e, d), -y(e2, d)) for e, e2 in combinations(range(n), 2)]
    for e in range(n):
        u, v = e, (e + 1) % n
        for a in range(L):
            for b in range(L):
                if a != b:
                    cnf.append((-x(u, a), -x(v, b), y(e, abs(a - b))))
    return cnf


def instances():
    for n in NS:
        yield dict(n=n, truth=n % 4 in (0, 3)), graceful_cycle(n)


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
        raw = AC17.dimacs(AC17.blind(cnf, f'ak12:blind:{ch}'))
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
