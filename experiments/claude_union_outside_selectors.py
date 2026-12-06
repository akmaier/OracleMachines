"""The frozen repair rule on non-selector inputs: 87 historical sources and 4 random 3-CNFs.

Frozen rule: iterated cycle repair with reverse-delete over completed
templates (claude_repair_compose.iterated_route); its fallback is the router's
previous portfolio. Ten CPU seconds per input.

Baseline: the archived rows of measure_cnf_complementary_bounds.HISTORICAL_ROWS
(87 archive ids, 4 random 100-variable 3-CNFs at ratio 4 from
claude_probe_scaling via scaling_source), with their recorded `union` verdicts.
The archive file hash and baseline-row hash are verified first.

Per input:
  * direct = the new rule's root certificate exists and decides (no fallback),
  * fallback = decided only after falling back,
  * decline reason of the new recognizer = the first check of discover() that
    fails, re-derived independently on the physically normalized input:
      unit_clause, overlapping_wide_scopes, binary_without_selector,
      binary_between_selectors, selector_both_signs, table_row_pattern,
      no_wide_clause, or `passed_layer_checks` if the structural pass succeeds;
  * combined = baseline union OR new route; overlap and unknowns, by verdict.
Every decision is checked: SAT by a model on the original clauses (trial),
UNSAT against the archived truth.

A structural hypothesis is tested on the uncovered inputs: "no wide-clause
scope is private: every variable of every clause of width >= 3 also occurs in
another clause of width >= 3 (scope overlap), so no selector table exists in
any subset that keeps all wide clauses". Prediction for random 3-CNF at ratio
4 with n = 100: the fraction of wide clauses whose scope is disjoint from all
other wide scopes is 0. The script reports this fraction for every uncovered
input; any positive value falsifies the hypothesis for that input.

Run from the repository root: python3 -m experiments.claude_union_outside_selectors
Written by Opus (Claude Opus 5.5) for todo.md task "Measure the union outside selectors".
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json

import experiments.cnf_two_center_router as R
import experiments.claude_repair_compose as X
from experiments.measure_cnf_complementary_bounds import HISTORICAL_ROWS, PRIOR
from experiments.measure_cnf_one_bit_bounds import REPORT, scaling_source, source_hash
from experiments.measure_cnf_one_type_repair import trial


def decline_reason(cnf):
    owner, scopes = {}, defaultdict(list)
    for c in cnf:
        if len(c) < 2:
            return 'unit_clause'
        if len(c) > 2:
            scope = tuple(sorted(abs(l) for l in c))
            for v in scope:
                if owner.setdefault(v, scope) != scope:
                    return 'overlapping_wide_scopes'
            scopes[scope].append(c)
    if not scopes:
        return 'no_wide_clause'
    orientation = {}
    for c in cnf:
        if len(c) != 2:
            continue
        a, t = c
        if abs(a) not in owner:
            a, t = t, a
        if abs(a) not in owner:
            return 'binary_without_selector'
        if abs(t) in owner:
            return 'binary_between_selectors'
        if orientation.setdefault(abs(a), -a) != -a:
            return 'selector_both_signs'
    if orientation.keys() != owner.keys():
        return 'selector_without_binary'
    for scope, rows in scopes.items():
        enabled = {orientation[v] for v in scope}
        forbidden = {sum(l not in enabled for l in row) for row in rows}
        if 0 in forbidden and 1 in forbidden:
            return 'table_row_pattern'
    return 'passed_layer_checks'


def private_scope_fraction(cnf):
    wide = [tuple(sorted({abs(l) for l in c})) for c in cnf if len(c) >= 3]
    if not wide:
        return None
    count = Counter(v for s in set(wide) for v in s)
    multiplicity = Counter(wide)
    private = sum(1 for s in wide if multiplicity[s] >= 1 and all(count[v] == 1 for v in s))
    return private / len(wide)


def main():
    data = REPORT.read_bytes()
    base_bytes = HISTORICAL_ROWS.read_bytes()
    baseline = json.loads(base_bytes)['historical']
    prior = json.loads(PRIOR.read_bytes())['historical']
    assert sha256(data).hexdigest() == baseline['archive_sha256'] == prior['archive_sha256']
    assert sha256(base_bytes).hexdigest() == prior['previous_sha256']
    cases = json.loads(data)['cases']
    out = dict(archive_sha256=baseline['archive_sha256'], baseline_rows_sha256=prior['previous_sha256'])
    for panel in ('archive', 'random'):
        rows = []
        for row in baseline[panel]:
            i, sat = row['id'], row['sat']
            raw = cases[i]['source'] if panel == 'archive' else scaling_source(100, i)
            cnf = R.physical_normalize(raw, Counter())
            reason = decline_reason(cnf)
            result = trial(raw, sat, X.iterated_route, cutoff=True)
            w = result['work']
            decided = result['answer'] is not None
            assert not decided or result['answer'] == sat
            with X.patched():
                root_cert = R.discover(cnf, Counter(), completion=True)
            # `previous_fallbacks` only counts fallbacks after a root certificate;
            # a root decline hands over to the previous portfolio directly.
            direct = decided and root_cert is not None and not w['previous_fallbacks']
            new_kind = 'direct' if direct else 'fallback' if decided else result['status']
            rows.append(dict(id=i, sat=sat, sha256=source_hash(cnf), clauses=len(cnf),
                             variables=len({abs(l) for c in cnf for l in c}),
                             baseline_union=row['union'], new=new_kind, new_answer=result['answer'],
                             cpu_seconds=result['cpu_seconds'], decline_reason=reason,
                             private_scope_fraction=private_scope_fraction(cnf),
                             width_histogram=dict(sorted(Counter(map(len, cnf)).items()))))
            print(json.dumps({k: rows[-1][k] for k in ('id', 'sat', 'baseline_union', 'new',
                                                       'decline_reason', 'cpu_seconds')}), flush=True)
        summary = Counter()
        for r in rows:
            v = 'SAT' if r['sat'] else 'UNSAT'
            old = r['baseline_union'] is not None
            new = r['new'] in ('direct', 'fallback')
            summary[f'{v}|inputs'] += 1
            summary[f'{v}|baseline'] += old
            summary[f'{v}|new_direct'] += r['new'] == 'direct'
            summary[f'{v}|new_fallback'] += r['new'] == 'fallback'
            summary[f'{v}|new_budget'] += r['new'] == 'budget'
            summary[f'{v}|new_declined'] += r['new'] == 'declined'
            summary[f'{v}|overlap'] += old and new
            summary[f'{v}|combined'] += old or new
            summary[f'{v}|unknown'] += not (old or new)
        uncovered = [r for r in rows if r['baseline_union'] is None and r['new'] not in ('direct', 'fallback')]
        out[panel] = dict(summary=dict(sorted(summary.items())),
                          decline_reasons=dict(Counter(r['decline_reason'] for r in rows)),
                          hypothesis_private_scope_zero=dict(
                              tested=len(uncovered),
                              falsified=[r['id'] for r in uncovered if (r['private_scope_fraction'] or 0) > 0],
                              max_fraction=max((r['private_scope_fraction'] or 0) for r in uncovered) if uncovered else None),
                          rows=rows)
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
