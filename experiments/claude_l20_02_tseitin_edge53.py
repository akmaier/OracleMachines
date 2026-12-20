"""L20-02: where is the Z3 Tseitin clock edge under v7k53 (K20-26: 6.97 s at 1,600 vertices, about 0.42 s per 100 vertices)?
FROZEN HERE BEFORE THE RUN. Generator: Y20-10's tseitin3(n, 0) unchanged (blinded with 'y20-10:blind:' + hash, as
Z20-11), n = 1,800, 2,000, 2,200, 2,400 vertices. v7k53 via AE6.call (10 s clock), one call each; replay with checker CPU
(K20-22's helper, verifier v26). Reported: route, worker CPU, checker CPU, total, first miss.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_l20_02_tseitin_edge53 WORK
Written by Opus (Claude Opus 5.5) for todo.md task L20-02.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/l20-02-tseitin-edge53')


def main(work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_y20_10_tseitin3_family as Y10
    import experiments.claude_k20_22_replay_cpu as K22
    import experiments.claude_ae6_v7k25a as AE6
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    certs = work / 'certs'
    certs.mkdir(exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in (1800, 2000, 2200, 2400):
        cnf = [tuple(c) for c in Y10.tseitin3(n, 0)]
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        raw = AC17.dimacs(AC17.blind(cnf, f'y20-10:blind:{ch}'))
        h = hashlib.sha256(raw).hexdigest()
        p = work / 'src' / f'{h[:16]}.cnf'
        p.write_bytes(raw)
        load = round(os.getloadavg()[0], 1)
        r = AE6.call('experiments.claude_k20_26_v7k53', p, certs, h[:16])
        r.pop('pre_cpu', None)
        if r['result'] == 'certified':
            r['replay'], r['checker_cpu'], _ = K22.replay(certs, h[:16], verifier='verifier/verify_certificate_v26.py')
            r['total'] = round(r['cpu'] + r['checker_cpu'], 3)
        rows.append(dict(n=n, name=h[:16], sha256=h, clauses=len(cnf), load=load, **r))
        print(json.dumps(rows[-1]), flush=True)
    miss = [r['n'] for r in rows if r['result'] != 'certified']
    (OUT / 'run.json').write_text(json.dumps(dict(first_miss=miss[0] if miss else None, rows=rows), indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
