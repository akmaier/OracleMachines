"""D17-03: does AG1's 15 / 41 union describe an executable frozen policy? Reconstructs the three per-arm accepted sets
from AG1's ledger (a decision counts when the arm certified and verifier v11 / verify_model replayed it ok), publishes
all eight intersection cells of (v7k23, v7k23t, v7k25), the measured count of each existing policy, and the sources
that need two policies to reproduce the union. No solver is run.
Run from the repository root: python3 -m experiments.claude_d17_03_ag1_union
Written by Opus (Claude Opus 5.5) for todo.md task D17-03.
"""
from itertools import product
import json
from pathlib import Path

OUT = Path('experiments/results/d17-03-ag1-union')
ARMS = ('v7k23', 'v7k23t', 'v7k25')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')]
    audit = {u['id'] for u in json.load(open('experiments/results/cnf-opus-dec16-noon/audit.json'))['partition']['w6_unresolved']}
    rows = [r for r in rows if r['id'] in audit]
    assert len(rows) == 41
    ok = lambda v: v['result'] == 'certified' and str(v.get('replay', '')).endswith('ok')
    acc = {a: sorted(r['id'] for r in rows if ok(r['portfolio'][a])) for a in ARMS}
    cells = {}
    for bits in product((1, 0), repeat=3):
        key = ''.join(f"{'+' if b else '-'}{a}" for a, b in zip(ARMS, bits))
        cells[key] = sorted(r['id'] for r in rows if all((r['id'] in acc[a]) == bool(b) for a, b in zip(ARMS, bits)))
    union = sorted(set().union(*map(set, acc.values())))
    need_two = {a: sorted(set(union) - set(acc[a])) for a in ARMS}
    names = {r['id']: r['name'] for r in rows}
    out = dict(sources=41, per_arm={a: dict(count=len(v), ids=v) for a, v in acc.items()}, union=dict(count=len(union), ids=union),
               cells={k: dict(count=len(v), ids=v, names=[names[i] for i in v]) for k, v in cells.items()},
               missing_from_each_policy={a: dict(count=len(v), ids=v, names=[names[i] for i in v]) for a, v in need_two.items()},
               best_single_policy=max(len(v) for v in acc.values()))
    (OUT / 'summary.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: (v if k != 'cells' else {c: x['count'] for c, x in v.items()}) for k, v in out.items() if k not in ('per_arm',)}, indent=1))


if __name__ == '__main__':
    main()
