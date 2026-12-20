"""L20-20: Skyscrapers n = 10 (R19-08's generator, truth and blinding at n = 10: AQ4's seeds 'aq4:10:<k>', k = 0, 1; the
UNSAT member's changed clue found by checked V89 as in R19-08; blinding seed 'l20-20:blind:' + canonical hash).
GENERATOR, TRUTH, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN; manifest committed before evaluation.
Evaluation as K20-21: v7k23 via K20-22's call (10 s clock), three calls per member, order rotated, replay with checker
CPU; per call: load, result, route, worker CPU, checker CPU.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_l20_20_skyscrapers10 generate WORK | evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task L20-20 (from R19-08's module).
"""
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/l20-20-skyscrapers10')


def _r1908():
    s = Path('experiments/claude_r19_08_skyscrapers9.py').read_text()
    for a, b in (("OUT = Path('experiments/results/r19-08-skyscrapers9')", "OUT = Path('experiments/results/l20-20-skyscrapers10')"),
                 ("for n in (9,):", "for n in (10,):"), ("f'r19-08:blind:{ch}'", "f'l20-20:blind:{ch}'")):
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    g = {'__name__': 'r1908_for_l2020'}
    exec(compile(s, 'r1908_for_l2020', 'exec'), g)
    return g


def generate(work):
    sys.path.insert(0, 'verifier')
    _r1908()['generate'](work)


def evaluate(work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_k20_22_replay_cpu as K22
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(exist_ok=True)
    man = json.loads((OUT / 'manifest.json').read_text())
    rows = []
    for j in range(3):
        for m in (man[j % len(man):] + man[:j % len(man)]):
            tag = f"{m['name']}_{j}"
            load = round(os.getloadavg()[0], 1)
            r = K22.call('experiments.claude_x257_cdcl_first', work / 'src' / f"{m['name']}.cnf", certs, tag)
            for q in certs.glob(f'{tag}.*'):
                q.unlink()
            rows.append(dict(name=m['name'], k=m['k'], kind=m['kind'], truth=m['truth'], run=j, load=load, **r))
            print(json.dumps(rows[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
