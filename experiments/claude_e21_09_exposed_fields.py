"""E21-09: the shared-timer fields of the exposed paths (D21-04: K20-24, L20-24, L20-25, L20-26, L20-05, besides K20-22's
y2018 stage), and every downstream summary that accepts them as budget evidence. Read-only: raw measurements untouched.
Per path: the results files; per record, which timing fields exist -- checker_cpu (the shared-timer reading itself),
total (worker + checker_cpu) and fits_10s (total <= 10) are AFFECTED; worker cpu (the worker's own process_time) is
NOT affected; the counts of records carrying each; summary keys derived from affected fields.
Downstream: lines in research/opus-results/*.md and todo.md that cite these paths' fit / checker / total numbers
(by path ID and the summary values), classified as 'budget claim' (a fit count or total stated as evidence) or 'mention'.
Serial control: K20-21 (serial, same helper) -- fields present but not exposed; listed with the same columns.
Run from the repository root: python3 -m experiments.claude_e21_09_exposed_fields
Written by Opus (Claude Opus 5.5) for todo.md task E21-09.
"""
import json
from pathlib import Path
import re

R = Path('experiments/results')
OUT = R / 'e21-09-exposed-fields'
PATHS = {
    'K20-22 y2018': ('k20-22-replay-cpu/run.json', 'ThreadPoolExecutor(3)', lambda d: d['y2018']['rows'], lambda d: d['y2018']['summary']),
    'K20-24': ('k20-24-sixty/run.json', 'ThreadPoolExecutor(3)', lambda d: d['rows'], lambda d: d['summary']),
    'L20-24': ('l20-24-v7k54-w6/run.jsonl', 'ThreadPoolExecutor(3)', None, lambda d: json.loads((R / 'l20-24-v7k54-w6/run.json').read_text())),
    'L20-25': ('l20-25-v7k55-w6/run.jsonl', 'ThreadPoolExecutor(3)', None, lambda d: json.loads((R / 'l20-25-v7k55-w6/run.json').read_text())),
    'L20-26': ('l20-26-v7k55-paired/run.json', 'ThreadPoolExecutor(3)', lambda d: [x for r in d['rows'] for a, x in r.items() if isinstance(x, dict)], lambda d: d['summary']),
    'L20-05': ('l20-05-v7k56/run.json', 'ThreadPoolExecutor(3)', lambda d: [x for r in d['rows'] for a, x in r.items() if isinstance(x, dict)], lambda d: d['summary']),
    'K20-21 (serial control)': ('k20-21-r1908-fresh/run.json', 'serial', lambda d: d['rows'], lambda d: {}),
}
AFFECTED = ('checker_cpu', 'total', 'fits_10s')
WORDS = re.compile(r'fit|checker|total|budget|ten-second|10 s', re.I)


def main():
    res = {}
    for name, (p, use, rows_f, summ_f) in PATHS.items():
        f = R / p
        if p.endswith('.jsonl'):
            rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
            d = None
        else:
            d = json.loads(f.read_text())
            rows = rows_f(d)
        summ = summ_f(d) if d is not None else summ_f(None)
        has = {k: sum(k in r for r in rows) for k in AFFECTED + ('cpu', 'worker_cpu')}
        derived = sorted(k for k in summ if re.search(r'fit|checker|total', k))
        res[name] = dict(results=str(f), use=use, exposed=use != 'serial', records=len(rows),
                         affected_fields={k: has[k] for k in AFFECTED}, unaffected_worker_cpu=has['cpu'] + has['worker_cpu'],
                         summary_fields_from_affected={k: summ[k] for k in derived},
                         checker_cpu_range=[min(r['checker_cpu'] for r in rows if r.get('checker_cpu') is not None),
                                            max(r['checker_cpu'] for r in rows if r.get('checker_cpu') is not None)] if has['checker_cpu'] else None)
    # downstream
    ids = {'K20-22': 'K20-22', 'K20-24': 'K20-24', 'L20-24': 'L20-24', 'L20-25': 'L20-25', 'L20-26': 'L20-26', 'L20-05': 'L20-05'}
    docs = sorted(Path('research/opus-results').glob('*.md')) + [Path('todo.md')]
    down = []
    for p in docs:
        for n, ln in enumerate(p.read_text().splitlines(), 1):
            cited = [i for i in ids if i in ln]
            if not cited or not WORDS.search(ln):
                continue
            claim = bool(re.search(r'\b(3,?427|3,?407|199)\b', ln)) and re.search(r'fit|ten|10 s|budget', ln, re.I)
            withdrawn = bool(re.search(r'withdraw|diagnostic|flag|exposed|not a budget|mixed', ln, re.I))
            down.append(dict(file=str(p), line=n, cites=cited, kind='budget claim' if claim and not withdrawn else
                             'budget claim (marked withdrawn / diagnostic)' if claim else 'mention', text=ln.strip()[:220]))
    out = dict(paths=res, downstream=dict(lines=len(down), budget_claims_unmarked=[x for x in down if x['kind'] == 'budget claim'],
                                          budget_claims_marked=sum(x['kind'].startswith('budget claim (') for x in down),
                                          mentions=sum(x['kind'] == 'mention' for x in down)), downstream_lines=down)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(dict(paths=res, downstream=out['downstream']), indent=1))


if __name__ == '__main__':
    main()
