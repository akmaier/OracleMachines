"""AI11: an independently reproducible audit of the headline totals reported this week -- every number recomputed from the
committed ledgers and compared with the figure written in the corresponding result doc (the 'hand count').

Each check reads one committed ledger, recomputes one total with the doc's stated rule (certified AND replay ok, or the
route's own 'certified' / 'model' status), and compares it with the doc's number. Also the AH6 table gets one column per
paired panel (AE6 v7k25a, AF12 v7k25, AH5 v7k23r, AI5 v7k23r2) so each arm's totals sit side by side.
Output: experiments/results/ai11-ledger-audit/audit.json -- per check: ledger, rule, recomputed, documented, difference.
Run from the repository root: python3 -m experiments.claude_ai11_ledger_audit
Written by Opus (Claude Opus 5.5) for todo.md task AI11.
"""
import json
from pathlib import Path

OUT = Path('experiments/results/ai11-ledger-audit')
R = Path('experiments/results')


def jl(p):
    return [json.loads(l) for l in open(R / p)]


def ok(r):
    return isinstance(r, dict) and r.get('result') == 'certified' and str(r.get('replay', '')).endswith('ok')


def paired(path, arm, st):
    return sum(ok(r[arm]) for r in jl(path) if r['set'] == st)


CHECKS = [
    # (name, documented value, function, doc)
    ('AE6 X253 v7k25a', 182, lambda: paired('ae6-v7k25a/run.jsonl', 'v7k25a', 'x253'), 'AE6'),
    ('AE6 X253 v7k23', 181, lambda: paired('ae6-v7k25a/run.jsonl', 'v7k23', 'x253'), 'AE6'),
    ('AE6 W6 v7k25a', 3472, lambda: paired('ae6-v7k25a/run.jsonl', 'v7k25a', 'w6'), 'AE6'),
    ('AE6 W6 v7k23', 3472, lambda: paired('ae6-v7k25a/run.jsonl', 'v7k23', 'w6'), 'AE6'),
    ('AF12 X253 v7k25', 185, lambda: paired('af12-v7k25/run.jsonl', 'v7k25', 'x253'), 'AF12'),
    ('AF12 X253 v7k23', 180, lambda: paired('af12-v7k25/run.jsonl', 'v7k23', 'x253'), 'AF12'),
    ('AF12 W6 v7k25', 3471, lambda: paired('af12-v7k25/run.jsonl', 'v7k25', 'w6'), 'AF12'),
    ('AF12 W6 v7k23', 3471, lambda: paired('af12-v7k25/run.jsonl', 'v7k23', 'w6'), 'AF12'),
    ('AH5 X253 v7k23r', 180, lambda: paired('ah5-v7k23r/run.jsonl', 'v7k23r', 'x253'), 'AH5'),
    ('AH5 X253 v7k23', 178, lambda: paired('ah5-v7k23r/run.jsonl', 'v7k23', 'x253'), 'AH5'),
    ('AH5 W6 v7k23r', 3474, lambda: paired('ah5-v7k23r/run.jsonl', 'v7k23r', 'w6'), 'AH5'),
    ('AH5 W6 v7k23', 3471, lambda: paired('ah5-v7k23r/run.jsonl', 'v7k23', 'w6'), 'AH5'),
    ('AI5 X253 v7k23r2', 179, lambda: paired('ai5-v7k23r2/run.jsonl', 'v7k23r2', 'x253'), 'AI5'),
    ('AI5 X253 v7k23', 181, lambda: paired('ai5-v7k23r2/run.jsonl', 'v7k23', 'x253'), 'AI5'),
    ('AI5 W6 v7k23r2', 3470, lambda: paired('ai5-v7k23r2/run.jsonl', 'v7k23r2', 'w6'), 'AI5'),
    ('AI5 W6 v7k23', 3470, lambda: paired('ai5-v7k23r2/run.jsonl', 'v7k23', 'w6'), 'AI5'),
    ('X253 frozen v7k23 (j3)', 180, lambda: sum(ok(r['v7k23']) for r in jl('x253-heldout13/j3/run.jsonl')), 'AH6'),
    ('W6 frozen (x251, v7k17 = v7k23)', 3459, lambda: sum(r['v7k17']['result'] == 'certified' for r in jl('x251-php-table/w6/run.jsonl')), 'AH6'),
    ('AG1 portfolio any arm (41)', 15, lambda: sum(bool(r['portfolio_arms']) for r in jl('ag1-complement-ledger/ledger.jsonl') if r['role'] == 'complement'), 'AG1'),
    ('AF3 02401 pm seeds solved', 6, lambda: sum(r.get('result') == 'model' for r in jl('af3-hall-seeds/run.jsonl') if r['id'] == 'w6:02401' and r['arm'] == 'pm'), 'AF3'),
    ('AF6 certified (6 capacity UNSAT)', 6, lambda: sum(r['result'] == 'certified' for r in json.load(open(R / 'af6-hall-fixes/run.json'))['rows']), 'AF6'),
    ('AG9 certified', 9, lambda: sum(r['result'] == 'certified' for r in jl('ag9-c6-certificates/run.jsonl')), 'AG9'),
    ('AH7 certified (of 8)', 6, lambda: sum(r['result'] == 'certified' for r in jl('ah7-hole-classes/run.jsonl')), 'AH7'),
    ('AH4 Mycielski decided (of 8)', 7, lambda: sum(r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok') for r in jl('ah4-mycielski/eval.jsonl')), 'AH4'),
    ('AI4 vdW decided (of 12)', 12, lambda: sum(r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok') for r in jl('ai4-van-der-waerden/eval.jsonl')), 'AI4'),
    ('AF4 Latin decided (of 22)', 22, lambda: sum(r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok') for r in jl('af4-latin-completion/eval.jsonl')), 'AF4'),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, doc_value, f, doc in CHECKS:
        try:
            v = f()
        except Exception as e:
            v = f'error {type(e).__name__}: {e}'
        rows.append(dict(check=name, doc=doc, documented=doc_value, recomputed=v, difference=(v - doc_value) if isinstance(v, int) else None))
    s = dict(checks=len(rows), matching=sum(r['difference'] == 0 for r in rows),
             mismatches=[r for r in rows if r['difference'] != 0], rows=rows)
    (OUT / 'audit.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'rows'}, indent=1))
    for r in rows:
        print(f"{r['check']:<38} doc {r['documented']:>5}  recomputed {r['recomputed']!s:>5}  diff {r['difference']}")


if __name__ == '__main__':
    main()
