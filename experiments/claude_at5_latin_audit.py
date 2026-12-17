"""AT5: complement audit -- AS2's Latin route on all panel sources (AN8's 220 + AO4, AO11, AN11, AP4, AQ4, AR4, AS4),
one 10 s slice each (AN8.slice_); prediction: fires only on AR4's SAT members, 0 wrong (AQ4's 3n^2 width-n groups must
fail the model check; AO4's and AS4's group counts fail the decoding). (The summary's decline fields keep AS5's names.)
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_at5_latin_audit
Written by Opus (Claude Opus 5.5) for todo.md task AT5.
"""
from collections import Counter, defaultdict
import importlib
import json
from multiprocessing import Pool
import os
from pathlib import Path

OUT = Path('experiments/results/at5-latin-audit')
EXTRA = [('AO4', 'experiments.claude_ao4_sudoku', 'ao4', 'ao4-sudoku'),
         ('AO11', 'experiments.claude_ao11_costas', 'ao11', 'ao11-costas'),
         ('AN11', 'experiments.claude_an11_magic', 'an11', 'an11-magic'),
         ('AP4', 'experiments.claude_ap4_nonogram', 'ap4', 'ap4-nonogram'),
         ('AQ4', 'experiments.claude_aq4_skyscrapers', 'aq4', 'aq4-skyscrapers'),
         ('AR4', 'experiments.claude_ar4_futoshiki', 'ar4', 'ar4-futoshiki'),
         ('AS4', 'experiments.claude_as4_graeco_latin', 'as4', 'as4-graeco-latin')]


def one(item):
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_an8_portfolio as AN8
    import experiments.claude_as2_latin_route as AS2
    cnf, name, truth = AM9.load(item)
    res, cpu = AN8.slice_(AS2.route, cnf)
    return dict(family=item['family'], name=name, truth=bool(truth), clauses=len(cnf), result=res, cpu=round(cpu, 4))


def main():
    import experiments.claude_an8_portfolio as AN8
    OUT.mkdir(parents=True, exist_ok=True)
    items = AN8.items()
    for fam, mod, tag, res in EXTRA:
        for meta, _ in importlib.import_module(mod).instances():
            items.append(dict(family=fam, meta=meta, truth=meta['truth'], mod=mod, tag=tag, res=res))
    with Pool(3) as pool:
        rows = pool.map(one, items, chunksize=2)
    fired = [r for r in rows if r['result'] in ('SAT', 'UNSAT')]
    dec = [r for r in rows if r not in fired]
    s = dict(load=os.getloadavg(), sources=len(rows), fired=dict(Counter(f"{r['family']}:{r['result']}" for r in fired)),
             wrong=sum((r['result'] == 'SAT') != r['truth'] for r in fired),
             decline_max_small=max(r['cpu'] for r in dec if r['clauses'] <= 100_000),
             declines_over_0_1s_small=[(r['family'], r['clauses'], r['cpu']) for r in dec if r['clauses'] <= 100_000 and r['cpu'] > 0.1],
             declines_large=[(r['family'], r['clauses'], r['cpu']) for r in dec if r['clauses'] > 100_000],
             by_family={f: dict(c) for f, c in sorted(((f, Counter(r['result'] for r in rows if r['family'] == f)) for f in {r['family'] for r in rows}))})
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
