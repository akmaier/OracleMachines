"""AL4: an untouched family -- Golomb rulers -- against the frozen union.
GENERATOR, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN.

Family (no file in experiments/, research/ or verifier/ mentions Golomb rulers before this module): a ruler with m marks
and length L is a set 0 = a_1 < .. < a_m = L whose pairwise differences are distinct. Optimal lengths (known):
G(5) = 11, G(6) = 17, G(7) = 25, G(8) = 34, G(9) = 44. Instances: for each m, L = G(m) (SAT) and L = G(m) - 1 (UNSAT)
-- 10 sources.
Encoding: x_p (p = 0..L) "p is marked", units x_0, x_L; exactly m marks by a sequential counter (Sinz: registers
s(p, j) "at least j marks among 0..p", j = 1..m + 1, with s(p, m + 1) false and s(L, m) true); difference variables
z(p, d) <-> x_p and x_(p+d) (three clauses each), and pairwise at-most-one over p of z(p, d) for every d = 1..L.
Blinding as AC17 (seed 'al4:blind:' + canonical hash); AG6's uniqueness_check must pass; the manifest is read only by
the evaluator after all runs. Arm and clock: the frozen union v7k23, one 10 s CPU clock per source, v11 replay.
Reported: per instance the result, route, CPU, replay; the first miss per truth (by m).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_al4_golomb generate WORK
  python3 -m experiments.claude_al4_golomb evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task AL4.
"""
from itertools import combinations
import hashlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/al4-golomb')
G = {5: 11, 6: 17, 7: 25, 8: 34, 9: 44}


def golomb(m, L):
    x = lambda p: p + 1
    top = [L + 1]

    def new():
        top[0] += 1
        return top[0]
    cnf = [(x(0),), (x(L),)]
    s = {}
    for p in range(L + 1):
        for j in range(1, m + 2):
            s[(p, j)] = new()
    for p in range(L + 1):
        for j in range(1, m + 2):
            # s(p, j) <-> s(p-1, j) or (s(p-1, j-1) and x_p)
            prev = s.get((p - 1, j))
            prevm = s.get((p - 1, j - 1)) if j > 1 else None
            cur = s[(p, j)]
            if prev is not None:
                cnf.append((-prev, cur))
            if j == 1:
                cnf.append((-x(p), cur))
                cnf.append(tuple([-cur, x(p)] + ([prev] if prev is not None else [])))
            else:
                if prevm is not None:
                    cnf.append((-prevm, -x(p), cur))
                    cnf.append(tuple([-cur] + ([prev] if prev is not None else []) + [prevm]))
                    cnf.append(tuple([-cur] + ([prev] if prev is not None else []) + [x(p)]))
                else:
                    cnf.append((-cur,))
    cnf.append((-s[(L, m + 1)],))
    cnf.append((s[(L, m)],))
    z = {}
    for d in range(1, L + 1):
        for p in range(0, L - d + 1):
            v = new()
            z[(p, d)] = v
            cnf += [(-v, x(p)), (-v, x(p + d)), (v, -x(p), -x(p + d))]
        cnf += [(-z[(p, d)], -z[(q, d)]) for p, q in combinations(range(0, L - d + 1), 2)]
    return cnf


def instances():
    for m, g in G.items():
        for L, truth in ((g, True), (g - 1, False)):
            yield dict(marks=m, length=L, truth=truth), golomb(m, L)


def generate(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ag6_presentation_audit as AG6
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    items = list(instances())
    AG6.uniqueness_check(((m['marks'], m['length']), cnf) for m, cnf in items)
    man = []
    for m, cnf in items:
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        raw = AC17.dimacs(AC17.blind(cnf, f'al4:blind:{ch}'))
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
        r.update(marks=m['marks'], length=m['length'], truth=m['truth'], clauses=m['clauses'],
                 correct=(r['answer'] == m['truth']) if ok(r) else None)
    runs.sort(key=lambda r: (r['marks'], r['length']))
    s = dict(load=[load0, os.getloadavg()], sources=len(runs), decided=sum(ok(r) for r in runs), wrong=sum(ok(r) and not r['correct'] for r in runs),
             first_miss={str(t): min((r['marks'] for r in runs if r['truth'] is t and not ok(r)), default=None) for t in (True, False)},
             rows=[(r['marks'], r['length'], r['truth'], r['clauses'], r['result'], r['route'], r['cpu'], r.get('replay')) for r in runs])
    (OUT / 'eval.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in runs))
    (OUT / 'eval.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
