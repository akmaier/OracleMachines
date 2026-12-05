"""Three-valued replay of the 87 open polarity plans, with and without overlap.

Each unresolved source's selected plan is replayed with the saved options and
evaluated in {SAT, UNSAT, UNKNOWN}:
  * family leaf      -> its SAT value (recognized families are polynomially
                        decidable; the value is computed here by DPLL);
  * unresolved leaf  -> UNKNOWN in the baseline; in the overlap mode the value
                        given by the overlap rule (order 2, else order <= 5 via
                        exact clique number), UNKNOWN if the rule declines;
  * and (components) -> UNSAT if some child is UNSAT, SAT if all are SAT;
  * or (selected split x=F | x=T) -> SAT if some edge is SAT, UNSAT if both are;
  * project/simplify/probe/subsumption/polarity -> value of the single child
                        (all are satisfiability-preserving rewrites).
A source is decided when its root is not UNKNOWN. Every decided root value is
checked against the archived answer. The gain of the overlap rule is the set
of sources decided with overlap but not in the baseline.

Run from the repository root: python3 -m experiments.claude_overlap_three_valued
Written by the Claude assistant; the archive is not modified.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import time

from experiments.claude_clause_overlap import overlap_rule
from experiments.claude_overlap_frontier import dpll
from experiments.claude_overlap_order_five import analyse
from experiments.cnf_polarity_horn import PolarityHornInventory
from experiments.cnf_residual_dag import normalize
from experiments.compare_cnf_polarity_horn import OPTIONS, UNARY

REPORT = Path('experiments/results/cnf-polarity-horn/report.json')
SAT, UNSAT, UNKNOWN = 'SAT', 'UNSAT', 'UNKNOWN'


def overlap_value(cnf, key_sha, counts):
    norm, names = normalize(cnf)
    rec, count, _ = overlap_rule(cnf, len(names))
    if rec:
        counts['order2_accepts'] += 1
        return SAT if count > 0 else UNSAT
    if max(sum(all(l > 0 for l in c) for c in norm),
           sum(all(l < 0 for l in c) for c in norm)) >= 6:
        counts['uniform_six_declines'] += 1
        return UNKNOWN
    row = analyse(dict(cnf=cnf, key_sha256=key_sha))
    if 'accepted_cap' in row:
        counts[f'order{row["accepted_cap"]}_accepts'] += 1
        return SAT if row['model_count'] > 0 else UNSAT
    counts['clique_six_declines'] += 1
    return UNKNOWN


def evaluate(inventory, key, use_overlap, memo, leaf_values, counts):
    if key in memo:
        return memo[key]
    node = inventory._load(key)
    kind = node['kind']
    sub = lambda k: evaluate(inventory, k, use_overlap, memo, leaf_values, counts)
    if kind == 'family':
        if key not in leaf_values:
            leaf_values[key] = SAT if dpll([tuple(c) for c in node['cnf']]) else UNSAT
        value = leaf_values[key]
    elif kind == 'unresolved':
        if not use_overlap:
            value = UNKNOWN
        else:
            tag = ('overlap', key)
            if tag not in leaf_values:
                leaf_values[tag] = overlap_value(node['cnf'], hashlib.sha256(key.encode()).hexdigest(), counts)
            value = leaf_values[tag]
    elif kind == 'and':
        values = [sub(e['key']) for e in node['edges']]
        value = UNSAT if UNSAT in values else SAT if all(v == SAT for v in values) else UNKNOWN
    elif kind == 'or':
        values = [sub(e['key']) for e in node['alternatives'][node['selected']]['edges']]
        value = SAT if SAT in values else UNSAT if all(v == UNSAT for v in values) else UNKNOWN
    elif kind in UNARY:
        value = sub(node['edge']['key'])
    else:
        raise ValueError(f'unknown node kind {kind}')
    counts[f'{kind}_{value}'] += 1
    memo[key] = value
    return value


def main():
    raw = REPORT.read_bytes()
    report = json.loads(raw)
    sources = [rec for rec in report['records']
               if rec['mode'] == 'polarity' and not rec['discovery']['summary']['closed']]
    assert len(sources) == 87
    rows, leaf_values = [], {}
    counts = {False: Counter(), True: Counter()}
    t0 = time.perf_counter()
    inventory = PolarityHornInventory(':memory:', **OPTIONS)
    try:
        for rec in sources:
            root = inventory.inspect(report['cases'][rec['case']]['source'])['root']['key']
            assert hashlib.sha256(root.encode()).hexdigest() == rec['discovery']['root_hash']
            row = dict(case=rec['case'], group=report['cases'][rec['case']]['group'],
                       archived=SAT if rec['answer'] else UNSAT)
            for use in (False, True):
                value = evaluate(inventory, root, use, {}, leaf_values, counts[use])
                assert value in (UNKNOWN, row['archived']), ('wrong verdict', rec['case'], use)
                row['overlap' if use else 'baseline'] = value
            rows.append(row)
    finally:
        inventory.close()
    seconds = time.perf_counter() - t0

    def tally(mode):
        return dict(Counter(f"{r[mode]}" for r in rows))

    base = {r['case'] for r in rows if r['baseline'] != UNKNOWN}
    over = {r['case'] for r in rows if r['overlap'] != UNKNOWN}
    assert base <= over
    result = dict(
        report_sha256=hashlib.sha256(raw).hexdigest(),
        sources=len(rows),
        baseline=tally('baseline'),
        overlap=tally('overlap'),
        baseline_decided=sorted(base),
        overlap_additional=[dict(case=r['case'], group=r['group'], value=r['overlap'])
                            for r in rows if r['case'] in over - base],
        still_unknown=dict(Counter(r['archived'] for r in rows if r['overlap'] == UNKNOWN)),
        overlap_leaf_work=dict(counts[True]),
        node_values_baseline=dict(counts[False]),
        seconds_total=round(seconds, 2),
    )
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
