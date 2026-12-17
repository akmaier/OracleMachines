"""AT1: AS2's Latin route as a complete decision procedure for AR4's Futoshiki encoding (proof in the result doc), checked
on AR4's 20 blinded sources (WORK/src, named as AR4's manifest) and, when given, AS9's (WORK2/src): every SAT member
must get a checked model and every UNSAT member the verdict 'no solution'; run without a slice (600 s cap per source)
to report the exact verdicts and their CPU.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_at1_latin_complete WORK [WORK2]
Written by Opus (Claude Opus 5.5) for todo.md task AT1.
"""
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/at1-latin-complete')


def main(*works):
    import experiments.claude_as2_latin_route as AS2
    import experiments.claude_v93_cdcl_slice as V93
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for work, res in zip(works, ('ar4-futoshiki', 'as9-futoshiki-large')):
        man = {m['name']: m for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text())}
        for p in sorted(Path(work, 'src').glob('*.cnf')):
            m = man[p.stem]
            cnf = [tuple(c) for c in VM.read_dimacs(p.read_bytes())]
            t = time.process_time()
            try:
                r = V93.run_slice(lambda: AS2.route(cnf), 600.0)
            except V93.Slice:
                r = None
            r = r or ('timeout', None)
            verdict = 'SAT' if r[0] == 'SAT' else 'UNSAT' if isinstance(r[1], dict) and r[1].get('why') == 'no solution' else r[0]
            rows.append(dict(set=res, n=m['n'], k=m['k'], kind=m['kind'], truth=m['truth'], verdict=verdict,
                             nodes=r[1].get('nodes') if isinstance(r[1], dict) else None, cpu=round(time.process_time() - t, 2)))
            print(json.dumps(rows[-1]), flush=True)
    exact = lambda r: r['verdict'] == ('SAT' if r['truth'] else 'UNSAT')
    s = dict(load=os.getloadavg(), sources=len(rows), exact=sum(exact(r) for r in rows),
             wrong=[(r['set'], r['n'], r['k'], r['kind']) for r in rows if r['verdict'] in ('SAT', 'UNSAT') and not exact(r)],
             undecided=[(r['set'], r['n'], r['k'], r['kind'], r['verdict']) for r in rows if r['verdict'] not in ('SAT', 'UNSAT')],
             max_cpu=max(r['cpu'] for r in rows), over_10s=[(r['n'], r['k'], r['kind'], r['cpu']) for r in rows if r['cpu'] > 10])
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    main(*sys.argv[1:])
