"""AJ4: the next known two-colour van der Waerden numbers against the frozen union (AI4 continued to its first miss).
GENERATOR, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN.

Formulas vdW(a, b; n) exactly as AI4 (experiments.claude_ai4_van_der_waerden.vdw): colour 1 .. n with two colours so that
no a-term AP is all colour 1 and no b-term AP all colour 2. Known numbers (SAT iff n < W(a, b)):
W(3, 7) = 46, W(4, 6) = 73, W(5, 5) = 178. Instances: n = W - 1 (SAT) and n = W (UNSAT) for each -- 6 sources.
Blinding as AC17 with seed 'aj4:blind:' + canonical hash; AG6's uniqueness_check must pass; the manifest is read by the
evaluator only after all runs. Arm and clock: the frozen union v7k23, one 10 s CPU clock per source, v11 replay.
Reported: per instance the result, route, CPU, replay; the first miss per truth (by n).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_aj4_van_der_waerden generate WORK
  python3 -m experiments.claude_aj4_van_der_waerden evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task AJ4.
"""
import hashlib
import json
from pathlib import Path
import sys

from experiments.claude_ai4_van_der_waerden import vdw

OUT = Path('experiments/results/aj4-van-der-waerden')
W = {(3, 7): 46, (4, 6): 73, (5, 5): 178}


def instances():
    for (a, b), w in W.items():
        for n, truth in ((w - 1, True), (w, False)):
            yield dict(a=a, b=b, n=n, truth=truth), vdw(a, b, n)


def generate(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ag6_presentation_audit as AG6
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    items = list(instances())
    AG6.uniqueness_check(((m['a'], m['b'], m['n']), cnf) for m, cnf in items)
    man = []
    for m, cnf in items:
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        raw = AC17.dimacs(AC17.blind(cnf, f'aj4:blind:{ch}'))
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
        r.update(a=m['a'], b=m['b'], n=m['n'], truth=m['truth'], clauses=m['clauses'], correct=(r['answer'] == m['truth']) if ok(r) else None)
    runs.sort(key=lambda r: (r['a'], r['b'], r['n']))
    s = dict(load=[load0, os.getloadavg()], n=len(runs), decided=sum(ok(r) for r in runs), wrong=sum(ok(r) and not r['correct'] for r in runs),
             first_miss={str(t): min(((r['a'], r['b'], r['n']) for r in runs if r['truth'] is t and not ok(r)), default=None, key=lambda x: x[2]) for t in (True, False)},
             rows=[(r['a'], r['b'], r['n'], r['truth'], r['clauses'], r['result'], r['route'], r['cpu'], r.get('replay')) for r in runs])
    (OUT / 'eval.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in runs))
    (OUT / 'eval.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
