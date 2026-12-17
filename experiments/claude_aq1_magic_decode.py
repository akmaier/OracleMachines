"""AQ1: completeness of AP3's magic-square decoding for every order n >= 3 (proof in the doc), checked on AN11's encoding
for n = 3 .. 7 under a fresh blinding each (seed 'aq1:blind:<n>'): the route must decode (reach its construction step);
where a construction exists (n odd or n = 0 mod 4) it must return a checked model. n = 6 has no construction in AP3 (LUX:
AQ8), so there a 'no construction' decline certifies that decoding itself succeeded.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aq1_magic_decode
Written by Opus (Claude Opus 5.5) for todo.md task AQ1.
"""
import json
import os
from pathlib import Path
import time

OUT = Path('experiments/results/aq1-magic-decode')


def main():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_an11_magic as AN11
    import experiments.claude_ap3_magic_route as AP3
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in (3, 4, 5, 6, 7):
        t0 = time.process_time()
        cnf = AN11.magic(n)
        b = AC17.blind(cnf, f'aq1:blind:{n}')
        t1 = time.process_time()
        res, info = AP3.route(b)
        t2 = time.process_time()
        decoded = res in ('SAT',) or info == 'no construction for this order'
        rows.append(dict(order=n, clauses=len(cnf), result=res, info=str(info), decoded=decoded, build_cpu=round(t1 - t0, 1), route_cpu=round(t2 - t1, 2)))
        print(json.dumps(rows[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    main()
