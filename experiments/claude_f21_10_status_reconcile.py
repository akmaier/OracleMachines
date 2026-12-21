"""F21-10: decision, checker and timeout status of the four deposits reconciled per deposit and by original, from F21-04's
per-original inventory and F21-01's call-level timing join (no rerun).
Per deposit: calls; successes split SAT / UNSAT (by the witness kind of the successful call); timeouts with leftover
files; timeouts without files; and four separate timing columns -- combined fit (worker + same-receipt checker <= 10 s),
over budget (same-receipt total > 10 s), exposed readings (K20-22's threaded timer, kept apart, never a fit), checker
reading unavailable for a success (the run did not measure it), and
timeout (no total). Per original: which deposits hold a success, overlap counts, and originals whose only success is in
one deposit. Combined fits are counted per call and per original separately and never mixed across deposits or trials.
Run from the repository root: python3 -m experiments.claude_f21_10_status_reconcile
Written by Opus (Claude Opus 5.5) for todo.md task F21-10.
"""
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'f21-10-status-reconcile'
DEPS = ('D20', 'Y20-18', 'K20-22', 'K20-21')


def main():
    inv = json.loads((R / 'f21-04-original-inventory/inventory.json').read_text())['originals']
    tj = {(r['run'], r['call']): r for r in json.loads((R / 'f21-01-timing-join/run.json').read_text())['rows']}
    # K20-21 (serial timer: valid) and K20-22 (three threads: exposed, D21-04 / E21-09) receipts, joined by their own keys
    for r in json.loads((R / 'k20-21-r1908-fresh/run.json').read_text())['rows']:
        if r.get('checker_cpu') is not None:
            tj[('K20-21', f"{r['name']}_{r['run']}")] = dict(reading='number', fit=round(r['cpu'] + r['checker_cpu'], 3) <= 10.0, exposed=False)
    for r in json.loads((R / 'k20-22-replay-cpu/run.json').read_text())['y2018']['rows']:
        if r.get('checker_cpu') is not None:
            tj[('K20-22', r['id'])] = dict(reading='number', fit=round(r['cpu'] + r['checker_cpu'], 3) <= 10.0, exposed=True)
    per = {d: Counter() for d in DEPS}
    fit_orig = {d: set() for d in DEPS}
    succ_deps = defaultdict(set)
    for o in inv:
        for t in o['trials']:
            d, st = t['deposit'], t['status']
            c = per[d]
            c['calls'] += 1
            if st == 'success':
                c['success'] += 1
                c[f"success_{t['label']}"] += 1
                succ_deps[o['source']].add(d)
                j = tj.get((t['run'], t['call']))
                if j and j.get('reading') == 'number' and j.get('exposed'):
                    c['exposed_reading_fit' if j['fit'] else 'exposed_reading_over'] += 1
                elif j and j.get('reading') == 'number':
                    if j['fit']:
                        c['combined_fit'] += 1
                        fit_orig[d].add(o['source'])
                    else:
                        c['over_budget'] += 1
                else:
                    c['checker_unavailable'] += 1
            elif st == 'timeout artifact':
                c['timeout_with_files'] += 1
            else:
                c['timeout_without_files'] += 1
    for d in DEPS:
        per[d]['originals_with_success'] = sum(1 for s, ds in succ_deps.items() if d in ds)
        per[d]['originals_with_combined_fit'] = len(fit_orig[d])
    lab = {o['source']: (o['labels'][0] if o['labels'] else None) for o in inv}
    overlap = {f'{a} & {b}': sum(1 for ds in succ_deps.values() if a in ds and b in ds) for a, b in combinations(DEPS, 2)}
    only = {d: sum(1 for ds in succ_deps.values() if ds == {d}) for d in DEPS}
    union = dict(originals=len(succ_deps), SAT=sum(lab[s] == 'SAT' for s in succ_deps), UNSAT=sum(lab[s] == 'UNSAT' for s in succ_deps))
    fits_union = set().union(*fit_orig.values())
    out = dict(per_deposit={d: dict(per[d]) for d in DEPS}, success_overlap=overlap, success_only_in=only, union_of_successes=union,
               combined_fit_originals=dict(n=len(fits_union), SAT=sum(lab[s] == 'SAT' for s in fits_union), UNSAT=sum(lab[s] == 'UNSAT' for s in fits_union),
                                           deposits=sorted({d for d in DEPS if fit_orig[d]})),
               note='combined fit = worker + checker from the same receipt with a serial (unexposed) timer: D20 (D17-01 / D17-02 / S19-02 / '
                    'R19-02) and K20-21; K20-22 readings come from the threaded K20-22 timer (exposed, D21-04 / E21-09) and are kept in '
                    'separate exposed_reading_* columns, never counted as fits; Y20-18 recorded no checker CPU')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
