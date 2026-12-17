"""AK4: an untouched family -- queens-graph colouring -- against the frozen union.
GENERATOR, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN.

Family (no file in experiments/, research/ or verifier/ mentions queens graphs before this module):
  graph     Q_n: the n x n board's cells, two cells adjacent iff a queen moves between them (same row, column or
            diagonal); chromatic numbers chi(Q_5) = 5, chi(Q_6) = 7, chi(Q_7) = 7, chi(Q_8) = 9 (the DIMACS colouring
            benchmarks queen5_5 .. queen8_8)
  encoding  AH4's k-colouring (experiments.claude_ah4_mycielski.colouring): per cell at-least-one and pairwise
            at-most-one colour, per edge and colour a conflict clause
  instances for n = 5 .. 8: k = chi - 1 (UNSAT) and k = chi (SAT) -- 8 sources
Blinding as AC17 (seed 'ak4:blind:' + canonical hash); AG6's uniqueness_check must pass; the manifest is read only by
the evaluator after all runs. Arm and clock: the frozen union v7k23, one 10 s CPU clock per source, v11 replay.
Reported: per instance the result, route, CPU, replay; the first miss per truth (by n).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ak4_queens_colouring generate WORK
  python3 -m experiments.claude_ak4_queens_colouring evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task AK4.
"""
import hashlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/ak4-queens-colouring')
CHI = {5: 5, 6: 7, 7: 7, 8: 9}


def queens(n):
    cells = [(r, c) for r in range(n) for c in range(n)]
    E = [(i, j) for i, (r1, c1) in enumerate(cells) for j, (r2, c2) in enumerate(cells)
         if i < j and (r1 == r2 or c1 == c2 or abs(r1 - r2) == abs(c1 - c2))]
    return n * n, E


def instances():
    from experiments.claude_ah4_mycielski import colouring
    for n, chi in CHI.items():
        V, E = queens(n)
        for k, truth in ((chi - 1, False), (chi, True)):
            yield dict(graph=f'Q{n}', n=n, vertices=V, edges=len(E), colours=k, truth=truth), colouring(V, E, k)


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
        raw = AC17.dimacs(AC17.blind(cnf, f'ak4:blind:{ch}'))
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
        r.update(graph=m['graph'], n=m['n'], colours=m['colours'], truth=m['truth'], clauses=m['clauses'],
                 correct=(r['answer'] == m['truth']) if ok(r) else None)
    runs.sort(key=lambda r: (r['n'], r['colours']))
    s = dict(load=[load0, os.getloadavg()], n=len(runs), decided=sum(ok(r) for r in runs), wrong=sum(ok(r) and not r['correct'] for r in runs),
             first_miss={str(t): min((r['graph'] for r in runs if r['truth'] is t and not ok(r)), default=None, key=lambda g: int(g[1:])) for t in (True, False)},
             rows=[(r['graph'], r['colours'], r['truth'], r['clauses'], r['result'], r['route'], r['cpu'], r.get('replay')) for r in runs])
    (OUT / 'eval.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in runs))
    (OUT / 'eval.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
