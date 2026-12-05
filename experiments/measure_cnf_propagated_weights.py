"""Replay the remaining frontier with identical orders, hints, and unit closure."""
from collections import Counter
from functools import partial
from hashlib import sha256
import json
from pathlib import Path

from experiments.cnf_hinted_weights import first_model
from experiments.cnf_ordered_propagation import propagate_ordered
from experiments.cnf_propagated_weights import propagated_weights
from experiments.cnf_residual_dag import components, restrict
from experiments.measure_cnf_hinted_weights import MODES, REPORT, compare, signed_presentation
from experiments.verify_partial_plan_models import checked_model

PREVIOUS = Path('experiments/results/cnf-hinted-weights/frontier.json')


def resplit(raw):
    variables = sorted({abs(l) for c in raw for l in c})
    work = Counter()
    sizes = Counter()
    for v in variables:
        for value in (False, True):
            child = restrict(raw, {v: value}, work)
            fixed, _, conflict = propagate_ordered(child, work)
            if conflict is not None:
                work['conflicting_slices'] += 1
                continue
            rest = restrict(child, fixed, work) if fixed else child
            sizes[len(components(rest, work))] += 1
    return dict(pivots=len(variables), component_counts=dict(sizes), work=work)


def archive():
    data = REPORT.read_bytes()
    prior_data = PREVIOUS.read_bytes()
    prior = json.loads(prior_data)
    assert sha256(data).hexdigest() == prior['archive_sha256']
    cases = json.loads(data)['cases']
    rows = []
    search = partial(first_model, weights=propagated_weights)
    for old in prior['records']:
        case, seed = old['case'], old['seed']
        if str(case) in prior['original_witnesses']:
            continue
        raw = cases[case]['source']
        if seed is None:
            source, mapping = raw, {abs(l): abs(l) for c in raw for l in c}
        else:
            source, mapping = signed_presentation(raw, seed)
        assert old['union_true_labels'] is None
        run = compare(source, old['root'], search=search)
        result = dict(case=case, seed=seed, root=run['root'], archived_sat=old['archived_answer'],
                      resplit=resplit(source), arms={})
        for mode in MODES:
            arm = run['arms'][mode]
            assert old['arms'][mode]['true_labels'] is None
            result['arms'][mode] = dict(direct=arm['direct'], model=arm['true_labels'],
                                        direct_work=arm['direct_work'], search_work=arm['search_work'],
                                        plan_check_work=sum(arm['evaluation_work'].values()),
                                        plan_lift_work=sum(arm['lifting_work'].values()))
        if run['union_true_labels'] is not None:
            assert old['archived_answer']
            on = set(run['union_true_labels'])
            lifted = {v: (abs(t) in on) != (t < 0) for v, t in mapping.items()}
            assert all(any(lifted[abs(l)] == (l > 0) for l in c) for c in raw)
            result['original_true_labels'] = sorted(v for v,b in checked_model(raw, lifted, Counter()).items() if b)
        result['discovery_work_sum'] = sum(run['discovery_work'].values())
        result['additional_union_work_sum'] = sum(run['extra_union_work'].values())
        rows.append(result)
    assert len(rows) == 68 and len({r['case'] for r in rows}) == 17
    return dict(archive_sha256=prior['archive_sha256'], prior_sha256=sha256(prior_data).hexdigest(),
                records=rows)


if __name__ == '__main__':
    print(json.dumps(archive(), sort_keys=True, indent=1))
