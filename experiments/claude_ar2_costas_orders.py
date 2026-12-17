"""AR2: AQ9's declines at orders 7, 8 and 13 closed by a backtracking Costas search (AQ9.search, used by costas_of for
n <= 13 without an algebraic construction): AQ9's route on the same 22 blinded sources (AN4 n = 6-12, AO11 n = 13-16,
plain and prefix), 10 s slice each; AN4 n = 7, 8 and AO11 n = 13 plain must now be decided with checked models, prefix
members still declined, 0 wrong.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ar2_costas_orders
Written by Opus (Claude Opus 5.5) for todo.md task AR2.
"""
import hashlib
import importlib
import json
import os
from pathlib import Path
import time

OUT = Path('experiments/results/ar2-costas-orders')


def main():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_aq9_costas_route as AQ9
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    search_cpu = {}
    for n in (7, 8, 13):
        t = time.process_time()
        pi = AQ9.search(n)
        search_cpu[n] = dict(perm=pi, cpu=round(time.process_time() - t, 4))
    rows = []
    for fam, mod, tag, res in (('AN4', 'experiments.claude_an4_costas', 'an4', 'an4-costas'), ('AO11', 'experiments.claude_ao11_costas', 'ao11', 'ao11-costas')):
        M = importlib.import_module(mod)
        man = {m['canonical_sha256']: m for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text())}
        for meta, cnf in M.instances():
            ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
            b = AC17.blind(cnf, f'{tag}:blind:{ch}')
            t = time.process_time()
            try:
                r = V93.run_slice(lambda: AQ9.route(b), 10.0)
            except V93.Slice:
                r = None
            r = r or ('timeout', None)
            rows.append(dict(family=fam, n=meta['n'], kind=meta['kind'], truth=meta['truth'], source=man[ch]['name'], result=r[0],
                             info=str(r[1]), cpu=round(time.process_time() - t, 3)))
            print(json.dumps(rows[-1]), flush=True)
    s = dict(load=os.getloadavg(), search=search_cpu, sources=len(rows), fired=sum(r['result'] == 'SAT' for r in rows),
             wrong=sum(r['result'] == 'SAT' and not r['truth'] for r in rows),
             sat_missed=[(r['family'], r['n']) for r in rows if r['truth'] and r['result'] != 'SAT'])
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
