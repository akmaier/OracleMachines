"""AD5: complement audit of AC16's remainder on W6 -- which search fallbacks decide it, and what stays undecided?

Inputs (no new solver runs): AC16's cell per W6 source (experiments/results/ac16-ordered-cells/run.jsonl) and the frozen
union v7k23's decision per W6 source from X251's W6 run (experiments/results/x251-php-table/w6/run.jsonl, arm label
'v7k17' = v7k23, 10 s CPU, certificates replayed there). Claim tested: the frozen union decides >= 95 % of the
remainder (cell C7) through at most three routes.
Reported: per cell, decided / timeout by SAT / UNSAT truth; for C7 the route distribution, the smallest set of routes
covering >= 95 % of its decided sources, duplicated byte hashes (same bytes under two IDs) flagged, and the explicit
undecided list with sizes (clauses, bytes) and truth.
Run from the repository root: python3 -m experiments.claude_ad5_complement_audit
Written by Opus (Claude Opus 5.5) for todo.md task AD5.
"""
from collections import Counter
import json
from pathlib import Path

OUT = Path('experiments/results/ad5-complement-audit')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cells = {r['id'][3:]: r for r in map(json.loads, open('experiments/results/ac16-ordered-cells/run.jsonl')) if r['id'].startswith('w6:')}
    union = {r['id']: r for r in map(json.loads, open('experiments/results/x251-php-table/w6/run.jsonl'))}
    hashes = Counter(r['bytes_sha256'] for r in union.values())
    dec = lambda u: u['v7k17']['result'] == 'certified'
    per_cell = {}
    for cid in sorted({c['cell'] for c in cells.values()}):
        ids = [i for i, c in cells.items() if c['cell'] == cid]
        per_cell[cid] = {t: dict(n=sum(1 for i in ids if union[i]['truth'] is t), decided=sum(1 for i in ids if union[i]['truth'] is t and dec(union[i])))
                         for t in (True, False)}
        per_cell[cid] = {('SAT' if t else 'UNSAT'): v for t, v in per_cell[cid].items()}
    rem = [i for i, c in cells.items() if c['cell'] == 'C7']
    routes = Counter(union[i]['v7k17']['route'] for i in rem if dec(union[i]))
    total_dec = sum(routes.values())
    cover, acc = [], 0
    for r, n in routes.most_common():
        if acc >= 0.95 * len(rem):
            break
        cover.append(r)
        acc += n
    undecided = sorted(({'id': i, 'name': union[i]['name'], 'truth': {True: 'SAT', False: 'UNSAT'}.get(union[i]['truth'], union[i]['truth']),
                         'result': union[i]['v7k17']['result'], 'clauses': cells[i]['clauses'], 'bytes': cells[i]['bytes'],
                         'duplicate_bytes': hashes[union[i]['bytes_sha256']] > 1} for i in rem if not dec(union[i])), key=lambda x: x['bytes'])
    s = dict(per_cell=per_cell, remainder=len(rem), remainder_decided=total_dec, remainder_decided_share=round(total_dec / len(rem), 4),
             routes=dict(routes.most_common()), routes_for_95pct_of_remainder=cover, share_by_top3=round(sum(n for _, n in routes.most_common(3)) / len(rem), 4),
             duplicate_hash_sources=sum(1 for i in rem if hashes[union[i]['bytes_sha256']] > 1),
             undecided=len(undecided), undecided_by_truth=dict(Counter(u['truth'] for u in undecided)),
             undecided_by_result=dict(Counter(u['result'] for u in undecided)), undecided_list=undecided)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'undecided_list'}, indent=1))
    print(undecided[:5], undecided[-3:])


if __name__ == '__main__':
    main()
