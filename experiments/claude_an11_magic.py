"""AN11: an untouched family -- normal magic squares -- against the frozen union.
GENERATOR, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN.

Family (no file in experiments/, research/ or verifier/ mentions magic squares before this module): fill an n x n grid
with 1..n^2, each once, so that every row, column and both diagonals sum to M = n (n^2 + 1) / 2. None exists for n = 2;
squares exist for every n >= 3.
Encoding: x(cell, v) one-hot (exactly one value per cell, exactly one cell per value); per line (rows, columns, two
diagonals) partial-sum states s(k, t) "the first k cells of the line sum to t" (t = 0..M) with s(0, 0) true, forward
implications (-s(k, t) v -x(cell_(k+1), v) v s(k + 1, t + v)) for t + v <= M, (-s(k, t) v -x(cell_(k+1), v)) for
t + v > M (the sum would exceed M), and -s(n, t) for t != M. In a model the states reached by the actual values are
forced true, so every line sums to M; conversely a magic square extends to a model (set exactly the reached states).
Instances: n = 2 (UNSAT), 3, 4, 5 (SAT) -- 4 sources.
Blinding as AC17 (seed 'an11:blind:' + canonical hash); AG6's uniqueness check; manifest committed before evaluation.
Arm and clock: the frozen union v7k23, one 10 s CPU clock per source, v11 replay.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_an11_magic generate WORK | evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task AN11.
"""
from itertools import combinations
import hashlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/an11-magic')
NS = {2: False, 3: True, 4: True, 5: True}


def magic(n):
    N = n * n
    M = n * (N + 1) // 2
    x = lambda cell, v: cell * N + v                         # v = 1..N
    top = [N * N]

    def new():
        top[0] += 1
        return top[0]
    cnf = []
    for cell in range(N):
        cnf.append(tuple(x(cell, v) for v in range(1, N + 1)))
        cnf += [(-x(cell, a), -x(cell, b)) for a, b in combinations(range(1, N + 1), 2)]
    for v in range(1, N + 1):
        cnf.append(tuple(x(cell, v) for cell in range(N)))
        cnf += [(-x(a, v), -x(b, v)) for a, b in combinations(range(N), 2)]
    lines = [[r * n + c for c in range(n)] for r in range(n)] + [[r * n + c for r in range(n)] for c in range(n)]
    lines += [[i * n + i for i in range(n)], [i * n + (n - 1 - i) for i in range(n)]]
    for line in lines:
        s = {(0, 0): new()}
        cnf.append((s[(0, 0)],))
        for k in range(n):
            for t in range(M + 1):
                if (k, t) not in s:
                    continue
                for v in range(1, N + 1):
                    if t + v <= M:
                        if (k + 1, t + v) not in s:
                            s[(k + 1, t + v)] = new()
                        cnf.append((-s[(k, t)], -x(line[k], v), s[(k + 1, t + v)]))
                    else:
                        cnf.append((-s[(k, t)], -x(line[k], v)))
        cnf += [(-s[(n, t)],) for t in range(M + 1) if (n, t) in s and t != M]
    return cnf


def instances():
    for n, truth in NS.items():
        yield dict(n=n, truth=truth), magic(n)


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
        raw = AC17.dimacs(AC17.blind(cnf, f'an11:blind:{ch}'))
        h = hashlib.sha256(raw).hexdigest()
        (d / f'{h[:16]}.cnf').write_bytes(raw)
        man.append(dict(name=h[:16], sha256=h, canonical_sha256=ch, clauses=len(cnf), **m))
        print(m, len(cnf), flush=True)
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1))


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
