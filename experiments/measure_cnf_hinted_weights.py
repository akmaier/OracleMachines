"""Cold, paired SAT witness searches on the open sources and signed relabelings."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from experiments.claude_overlap_frontier import REPORT
from experiments.cnf_hinted_weights import first_model
from experiments.cnf_polarity_horn import PolarityHornInventory
from experiments.compare_cnf_polarity_horn import OPTIONS, selected_nodes
from experiments.measure_cnf_affine_overlap import signed_presentation
from experiments.measure_cnf_affine_overlap_tree import PREVIOUS, positives
from experiments.verify_partial_plan_models import checked_model, overlap_model, selected_model, transport

TREE = Path('experiments/results/cnf-affine-overlap-tree/summary.json')
MODES = ('baseline', 'hint', 'quotient', 'rotate')


def compare(raw, expected_root, *, search=first_model):
    inv = PolarityHornInventory(':memory:', **OPTIONS)
    try:
        discovery = inv.inspect(raw)
        edge = discovery['root']
        digest = sha256(edge['key'].encode()).hexdigest()
        if expected_root is not None:
            assert digest == expected_root
        # Charge discovery once. Modes receive exactly the same selected DAG.
        leaf_count = sum(node['kind'] == 'unresolved' for _, node in selected_nodes(inv, edge['key']))
        record = dict(root=digest, unresolved_leaves=leaf_count, arms={},
                      discovery_work=discovery['metrics'])
        terminals = {}
        for mode in MODES:
            work = Counter()
            direct = search(raw, mode, work)
            direct_work = dict(work)
            evaluation = Counter()
            model = direct
            before = inv.counts.copy()
            if model is None:
                def terminal(cnf, counts):
                    candidate = search(cnf, mode, work)
                    if candidate is None:
                        candidate = overlap_model(cnf, 3, counts)
                    terminals[tuple(map(tuple, cnf)), mode] = candidate
                    return candidate
                candidate = selected_model(inv, edge['key'], terminal, {}, evaluation)
                if candidate is not None:
                    model = checked_model(raw, transport(edge, candidate), evaluation)
            record['arms'][mode] = dict(direct=direct is not None, true_labels=positives(model),
                                        direct_work=direct_work, search_work=dict(work),
                                        evaluation_work=evaluation, lifting_work=inv.counts-before)
        # A conjunction can use different policies on different children.
        summary = next((r['true_labels'] for r in record['arms'].values()
                        if r['true_labels'] is not None), None)
        union_work = Counter()
        if summary is None:
            def combined(cnf, counts):
                key = tuple(map(tuple, cnf))
                for mode in MODES:
                    if (key, mode) not in terminals:
                        terminals[key, mode] = search(cnf, mode, union_work)
                    candidate = terminals[key, mode]
                    if candidate is not None:
                        return candidate
                return overlap_model(cnf, 3, counts)
            before = inv.counts.copy()
            candidate = selected_model(inv, edge['key'], combined, {}, union_work)
            if candidate is not None:
                summary = positives(checked_model(raw, transport(edge, candidate), union_work))
            union_work.update(inv.counts-before)
        record.update(union_true_labels=summary, extra_union_work=union_work)
        return record
    finally:
        inv.close()


def archive():
    data = REPORT.read_bytes()
    report = json.loads(data)
    digest = sha256(data).hexdigest()
    previous = json.loads(PREVIOUS.read_bytes())
    tree = json.loads(TREE.read_bytes())['archive']
    assert previous['report_sha256'] == tree['report_sha256'] == digest
    assert sha256(PREVIOUS.read_bytes()).hexdigest() == tree['previous_sha256']
    gains = set(tree['gains_including_selected_leaves']['indexed'])
    remaining = {int(k): sat for k, sat in previous['cap_three_unknown_archived_answers'].items()
                 if k not in gains}
    assert len(remaining) == 28 and sum(remaining.values()) == 14
    expected = {r['case']: r['discovery']['root_hash'] for r in report['records'] if r['mode']=='polarity'}
    records = []
    for seed in (None, 42, 917, 2103):
        for case, sat in sorted(remaining.items()):
            source = report['cases'][case]['source']
            if seed is None:
                raw, mapping = source, {abs(l): abs(l) for c in source for l in c}
            else:
                raw, mapping = signed_presentation(source, seed)
            row = compare(raw, expected[case] if seed is None else None)
            row.update(case=case, seed=seed, archived_answer=sat)
            for arm in row['arms'].values():
                if arm['true_labels'] is not None:
                    true = set(arm['true_labels'])
                    assert sat and all(any((abs(l) in true) == (l > 0) for l in c) for c in raw)
            if row['union_true_labels'] is not None:
                true = set(row['union_true_labels'])
                assert sat and all(any((abs(l) in true) == (l > 0) for l in c) for c in raw)
                lifted = {v: (abs(t) in true) != (t < 0) for v, t in mapping.items()}
                row['original_true_labels'] = positives(checked_model(source, lifted, Counter()))
            if seed is None:
                assert row['arms']['baseline']['true_labels'] is None
            records.append(row)
    return summarize(rows=records, digest=digest)


def summarize(rows, digest):
    results = {}
    work = {}
    for row in rows:
        seed = str(row['seed'])
        totals = work.setdefault(seed, {})
        for field in ('discovery_work', 'extra_union_work'):
            totals.setdefault(field, Counter()).update(row.pop(field))
        for mode, arm in row['arms'].items():
            arm_totals = totals.setdefault(mode, {})
            for field in ('direct_work', 'search_work', 'evaluation_work', 'lifting_work'):
                metrics = arm.pop(field)
                arm_totals.setdefault(field, Counter()).update(metrics)
                arm[field + '_sum'] = sum(metrics.values())
        if row.get('original_true_labels') is not None:
            results.setdefault(row['case'], dict(seed=row['seed'], true_labels=row['original_true_labels']))
    return dict(archive_sha256=digest, tree_sha256=sha256(TREE.read_bytes()).hexdigest(),
                original_witnesses=results, work_sums_by_presentation=work, records=rows)


if __name__ == '__main__':
    print(json.dumps(archive(), sort_keys=True, indent=1))
