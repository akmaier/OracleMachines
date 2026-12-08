"""V38: V36's proof-logging CDCL alone against the union, on every frozen panel.

CDCL route: V36.route (UNSAT only with a V18-checked RUP proof inside the
budget; SAT models checked by trial()), 10 CPU-second budget.
Union comparator per input (decided + CPU):
  * F114's 1,489, V13's 248 and V16's 36 chains: V24's run rows;
  * V3's 232: V3's F114 rows; V31's 96: V31's best of F114 / V16 / V21 rows.
Also V8's families (PHP, Tseitin, chains, random) against V8's F114 rows.
Reported per panel: both / union only / CDCL only / neither, by truth; CPU
ratio where both decide; CDCL proof lines.

Run from the repository root: python3 -m experiments.claude_v38_cdcl_vs_union
Written by Opus (Claude Opus 5.5) for todo.md task V38.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_v36_cdcl_rup as V36
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v38-cdcl-vs-union')
RES = Path('experiments/results')


def items():
    import experiments.claude_f114_union as F114
    import experiments.claude_v13_tuned_panel as V13
    import experiments.claude_v16_recursive_separators as V16
    import experiments.claude_v3_transfer_panel as V3
    import experiments.claude_v31_clique_chains as V31
    import experiments.claude_v8_growing_families as V8
    v24 = {r['name']: r for r in map(json.loads, (RES / 'claude-v24-union/run.jsonl').read_text().splitlines())}
    out = []
    for x in F114.inputs():
        r = v24[x['name']]
        out.append(('f114', x['panel'], x['name'], x['raw'], r['truth'], r['new'], r['cpu']))
    for x in V13.inputs()[0]:
        r = v24[x['name']]
        out.append(('v13', x['family'], x['name'], x['raw'], r['truth'], r['new'], r['cpu']))
    for x in V16.inputs():
        if x['family'].startswith('chain'):
            r = v24[x['name']]
            out.append(('chains', x['family'], x['name'], x['raw'], r['truth'], r['new'], r['cpu']))
    v3 = {r['name']: r for r in json.loads((V3.OUT / 'run.json').read_text())['rows']}
    for x in V3.inputs()[0]:
        r = v3[x['name']]
        out.append(('v3', x['family'], x['name'], x['raw'], r['truth'], r['f114'], r['f114_cpu']))
    v31 = {r['name']: r for r in json.loads((V31.OUT / 'run.json').read_text())['rows']}
    for x in V31.inputs()[0]:
        r = v31[x['name']]
        best = [r[f'{t}_cpu'] for t in ('f114', 'v16', 'v21') if r[t]]
        out.append(('v31', x['family'], x['name'], x['raw'], r['truth'], bool(best), min(best) if best else None))
    v8 = {(r['family'], r['size'], r['seed']): r for r in json.loads((V8.OUT / 'run.json').read_text())['rows']}
    for fam, size, seed, raw in V8.inputs():
        r = v8[(fam, size, seed)]
        out.append(('v8', fam, f'{fam}_{size}_{seed}', raw, r['truth'], r['status'] == 'decided', r['cpu']))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for grp, panel, name, raw, truth, union, ucpu in items():
            t = trial([tuple(c) for c in raw], truth, V36.route, cutoff=True)
            row = dict(group=grp, panel=panel, name=name, truth=truth, union=union, union_cpu=ucpu,
                       cdcl=t['answer'] is not None, cdcl_cpu=round(t['cpu_seconds'], 3),
                       status=t['status'], lines=t['work']['v36_proof_lines'],
                       clauses=len(raw))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for grp in ('f114', 'v13', 'chains', 'v3', 'v31', 'v8'):
        g = [r for r in rows if r['group'] == grp]
        c = Counter()
        for r in g:
            v = 'SAT' if r['truth'] else 'UNSAT'
            k = 'both' if r['union'] and r['cdcl'] else 'union_only' if r['union'] else \
                'cdcl_only' if r['cdcl'] else 'neither'
            c[f'{v}|{k}'] += 1
        both = [r for r in g if r['union'] and r['cdcl'] and r['union_cpu']]
        c['cdcl_faster'] = sum(r['cdcl_cpu'] < r['union_cpu'] for r in both)
        c['union_faster'] = sum(r['cdcl_cpu'] >= r['union_cpu'] for r in both)
        s[grp] = dict(sorted(c.items()))
    s['union_only_examples'] = [{k: r[k] for k in ('group', 'panel', 'name', 'truth', 'union_cpu', 'status')}
                                for r in rows if r['union'] and not r['cdcl']][:40]
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
