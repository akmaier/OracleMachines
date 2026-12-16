"""AH4: an untouched family -- graph colouring of Mycielski graphs -- against the frozen union.
GENERATOR, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN.

Family (no file in experiments/, research/ or verifier/ mentions Mycielski graphs before this module):
  graphs    the Mycielski sequence M_2 = K_2, M_(i+1) = mu(M_i) (vertices v_j, shadows u_j, apex w; u_j adjacent to the
            neighbours of v_j, w adjacent to every u_j); chi(M_i) = i (Mycielski's theorem); M_3 = C_5 (5 vertices),
            M_4 (11), M_5 (23), M_6 (47)
  encoding  k-colouring: x(v, c) for c < k; per vertex at-least-one and pairwise at-most-one; per edge and colour
            (-x(u, c) v -x(v, c))
  instances for i = 3 .. 6: k = i - 1 (UNSAT by the theorem) and k = i (SAT) -- 8 sources, colours 2 .. 6
Blinding as AC17 (signed variable permutation, literal and clause shuffle, seed 'ah4:blind:' + canonical hash), named
by sha256[:16]; AG6's uniqueness_check must pass; the manifest is read only by the evaluator after all runs.
Arm and clock: the frozen union v7k23 (experiments.claude_x257_cdcl_first), one 10 s CPU clock per source, every
certificate replayed by verifier v11. Reported: per instance the result, route, CPU, replay; the first miss per truth.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ah4_mycielski generate WORK
  python3 -m experiments.claude_ah4_mycielski evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task AH4.
"""
from itertools import combinations
import hashlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/ah4-mycielski')


def mycielski(i):
    n, E = 2, {(0, 1)}
    for _ in range(i - 2):
        E2 = set(E)
        for a, b in E:
            E2.add((a, n + b))
            E2.add((b, n + a))
        w = 2 * n
        for j in range(n):
            E2.add((n + j, w))
        n, E = 2 * n + 1, {(min(a, b), max(a, b)) for a, b in E2}
    return n, sorted(E)


def colouring(n, E, k):
    x = lambda v, c: v * k + c + 1
    cnf = [tuple(x(v, c) for c in range(k)) for v in range(n)]
    cnf += [(-x(v, a), -x(v, b)) for v in range(n) for a, b in combinations(range(k), 2)]
    cnf += [(-x(u, c), -x(v, c)) for u, v in E for c in range(k)]
    return cnf


def instances():
    for i in range(3, 7):
        n, E = mycielski(i)
        for k, truth in ((i - 1, False), (i, True)):
            yield dict(graph=f'M{i}', vertices=n, edges=len(E), colours=k, truth=truth), colouring(n, E, k)


def generate(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ag6_presentation_audit as AG6
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    items = list(instances())
    AG6.uniqueness_check(((m['graph'], m['colours']), cnf) for m, cnf in items)
    man = []
    for m, cnf in items:
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        raw = AC17.dimacs(AC17.blind(cnf, f'ah4:blind:{ch}'))
        h = hashlib.sha256(raw).hexdigest()
        (d / f'{h[:16]}.cnf').write_bytes(raw)
        man.append(dict(name=h[:16], sha256=h, canonical_sha256=ch, clauses=len(cnf), **m))
        print(json.dumps({k: v for k, v in man[-1].items() if 'sha' not in k}))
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
        r.update(graph=m['graph'], colours=m['colours'], truth=m['truth'], clauses=m['clauses'], correct=(r['answer'] == m['truth']) if ok(r) else None)
    runs.sort(key=lambda r: (r['graph'], r['colours']))
    s = dict(load=[load0, os.getloadavg()], decided=sum(ok(r) for r in runs), n=len(runs), wrong=sum(ok(r) and not r['correct'] for r in runs),
             first_miss={str(t): min((r['graph'] for r in runs if r['truth'] is t and not ok(r)), default=None) for t in (True, False)},
             rows=[(r['graph'], r['colours'], r['truth'], r['clauses'], r['result'], r['route'], r['cpu'], r.get('replay')) for r in runs])
    (OUT / 'eval.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in runs))
    (OUT / 'eval.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
