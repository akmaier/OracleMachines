"""H22-09: repeat accounting of the X255 and X259 panel runs (X255's first grid run and X260's panels added), records only.
Each panels.jsonl holds one initial run per item (run '') and, for items whose verdict differed between the arms, two
repeats ('_r0', '_r1') of both arms (X240's pair(): ok = result 'certified'; changed = ok differs; repeated twice).
Checks per file: unique (set, id, run) keys; initial overlap cells (both / candidate only / reference only / neither);
repeat coverage by initial cell (which items got the two repeats); per repeated item the cell of each repeat and whether
the sign (candidate vs reference) changed; paired repeats (both repeats present) kept apart from unreplicated cells;
agreement with the summary panels.json (changed, stable gains / losses); wrong answers and replay failures (v11 replay
recorded in the row) over initial + repeats. X259's W6 run was stopped and its partial log deleted: recorded as
unverified (the directory is checked to be absent).
Output: experiments/results/h22-09-panel-repeats/repeats.json.
Run from the repository root: python3 -m experiments.claude_h22_09_panel_repeats
Written by Opus (Claude Opus 5.5) for todo.md task H22-09.
"""
from collections import Counter
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'h22-09-panel-repeats'
FILES = {'X255 grid run 2 + panels': (R / 'x255-canon-shape-first/panels.jsonl', R / 'x255-canon-shape-first/panels.json', 'v7k22c'),
         'X255 grid run 1': (R / 'x255-canon-shape-first/grid-run1/panels.jsonl', R / 'x255-canon-shape-first/grid-run1/panels.json', 'v7k22c'),
         'X259 grid + panels': (R / 'x259-split-gated/panels.jsonl', R / 'x259-split-gated/panels.json', 'v7k22d'),
         'X260 grid + panels': (R / 'x260-lazy-split/panels.jsonl', R / 'x260-lazy-split/panels.json', 'v7k22e')}
REF = 'v7k22g'


def audit(jl, js, cand):
    rows = [json.loads(l) for l in jl.read_text().splitlines() if l.strip()]
    keys = [(r['set'], r['id'], r['run']) for r in rows]
    ok = lambda r, a: r[a]['result'] == 'certified'
    cell = lambda r: 'both' if ok(r, cand) and ok(r, REF) else 'candidate only' if ok(r, cand) else 'reference only' if ok(r, REF) else 'neither'
    init = {(r['set'], r['id']): r for r in rows if r['run'] == ''}
    reps = {}
    for r in rows:
        if r['run']:
            reps.setdefault((r['set'], r['id']), {})[r['run']] = r
    cells = Counter(cell(r) for r in init.values())
    cover = {c: dict(items=n, repeated=sum(1 for k, r in init.items() if cell(r) == c and k in reps),
                     both_repeats=sum(1 for k, r in init.items() if cell(r) == c and set(reps.get(k, {})) == {'_r0', '_r1'}))
             for c, n in sorted(cells.items())}
    items, cls = [], Counter()
    for k, r in sorted(init.items()):
        c0 = cell(r)
        if k not in reps:
            kind = f'unreplicated {c0}'
        else:
            rc = [cell(reps[k][x]) for x in sorted(reps[k])]
            same = all(x == c0 for x in rc)
            kind = f'paired repeats, stable {c0}' if same and len(rc) == 2 else 'paired repeats, inconsistent' if len(rc) == 2 else 'incomplete repeats'
            items.append(dict(set=k[0], id=k[1], initial=c0, repeats=dict(zip(sorted(reps[k]), rc)),
                              cpu={x: {a: reps[k][x][a]['cpu'] for a in (cand, REF)} for x in sorted(reps[k])} | {'': {a: r[a]['cpu'] for a in (cand, REF)}},
                              sign_changes=sum(x != c0 for x in rc), kind=kind))
        cls[kind] += 1
    orphan_repeats = sorted(set(reps) - set(init))
    summ = json.loads(js.read_text())
    ch = summ.get('changed', {})
    agrees = sorted(ch) == sorted(f'{s}:{i}' for s, i in reps) and \
        sorted(summ.get('stable_gains', [])) == sorted(f"{x['set']}:{x['id']}" for x in items if x['kind'] == 'paired repeats, stable candidate only') and \
        sorted(summ.get('stable_losses', [])) == sorted(f"{x['set']}:{x['id']}" for x in items if x['kind'] == 'paired repeats, stable reference only')
    wrong = [(r['set'], r['id'], r['run'], a) for r in rows for a in (cand, REF)
             if ok(r, a) and r[a].get('answer') is not None and r.get('truth') is not None and bool(r[a]['answer']) != r['truth']]
    rfail = [(r['set'], r['id'], r['run'], a) for r in rows for a in (cand, REF) if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')]
    return dict(rows=len(rows), unique_keys=len(set(keys)) == len(keys), initial_items=len(init), repeat_rows=len(rows) - len(init),
                orphan_repeats=orphan_repeats, initial_cells=dict(sorted(cells.items())), repeat_coverage_by_initial_cell=cover,
                classes=dict(sorted(cls.items())), repeated_items=items, agrees_with_panels_json=agrees,
                wrong=wrong, replay_failures=rfail,
                per_set={s: dict(sorted(Counter(cell(r) for k, r in init.items() if k[0] == s).items())) for s in sorted({k[0] for k in init})})


def main():
    out = {name: audit(*cfg) for name, cfg in FILES.items()}
    # the reference arm v7k22g ran in every file: its initial verdict per item across runs (concordant cells are never
    # repeated inside a run, so this is the only evidence on their run-to-run variation)
    ref = {}
    for name, (jl, _, _) in FILES.items():
        for l in jl.read_text().splitlines():
            r = json.loads(l)
            if r['run'] == '':
                ref.setdefault((r['set'], r['id']), {})[name] = r[REF]['result'] == 'certified'
    full = {k: v for k, v in ref.items() if len(v) == 4 or (k[0] != 'x246' and len(v) == 3)}
    flips = sorted((f'{k[0]}:{k[1]}', v) for k, v in full.items() if len(set(v.values())) > 1)
    out['reference arm across runs'] = dict(items=len(full), runs_per_item='4 on the X246 grid (X255 runs 1 and 2, X259, X260), 3 on the panels',
                                            items_with_differing_reference_verdict=len(flips), flips=flips)
    out['X259 W6'] = dict(status='unverified: stopped after 1,120 of 3,500 sources; partial log deleted, no receipts retained',
                          results_directory_present=(R / 'x259-split-gated/w6').exists())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'repeats.json').write_text(json.dumps(out, indent=1) + '\n')
    for k, v in out.items():
        print(k, json.dumps({x: v[x] for x in v if x not in ('repeated_items', 'per_set')}, indent=None)[:1500])
        for it in v.get('repeated_items', []):
            print('   ', it['set'], it['id'], it['initial'], it['repeats'], it['kind'])


if __name__ == '__main__':
    main()
