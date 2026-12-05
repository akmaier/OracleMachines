"""Collect checked SAT models and derive RUP proofs on the original archive sources."""
from collections import Counter
from hashlib import sha256
import json

from experiments.claude_nested_refutations import refute
from experiments.cnf_residual_dag import normalize
from experiments.verify_cnf_frontier_certificates import REPORT, RESULTS, verify


def archived_models():
    def read(path):
        return json.loads((RESULTS / path).read_bytes())

    partial = read('cnf-overlap-frontier/partial-plan-models.json')
    tree = read('cnf-affine-overlap-tree/summary.json')['archive']
    hinted = read('cnf-hinted-weights/frontier.json')
    propagated = read('cnf-propagated-weights/frontier.json')
    models = {int(i): labels for i, labels in partial['cap_three_true_labels'].items()}
    for i, labels in tree['gains_including_selected_leaves']['indexed'].items():
        models[int(i)] = labels
    for i, row in hinted['original_witnesses'].items():
        models[int(i)] = row['true_labels']
    for row in propagated['records']:
        if row['seed'] is None and 'original_true_labels' in row:
            models[row['case']] = row['original_true_labels']
    return models


def source_refutation(raw):
    cnf, names = normalize(raw)
    work = Counter()
    ok, proof = refute(cnf, 2, work)
    pivot = None
    if not ok:
        for v in range(1, len(names)+1):
            combined = []
            for lit in (v, -v):
                work['split_branch_calls'] += 1
                ok, branch = refute(cnf + ((lit,),), 2, work)
                if not ok:
                    break
                # Discharge the assumption on every RUP addition, including the empty clause.
                combined.extend(tuple(dict.fromkeys((-lit, *clause))) for clause in branch)
            else:
                pivot = names[v-1]
                proof = combined + [()]
                break
    if proof is None:
        raise ValueError('Nested probes and one variable split left the source open')
    physical = [[names[abs(l)-1] if l > 0 else -names[-l-1] for l in c] for c in proof]
    return dict(split_variable=pivot, work=dict(work), proof=physical)


def build():
    raw = REPORT.read_bytes()
    report = json.loads(raw)
    models = archived_models()
    rows = []
    for r in report['records']:
        if r['mode'] != 'polarity' or r['discovery']['summary']['closed']:
            continue
        i = r['case']
        if i in models:
            rows.append(dict(case=i, true_labels=models[i]))
        else:
            rows.append(dict(case=i, **source_refutation(report['cases'][i]['source'])))
    bundle = dict(format='cnf-frontier-source-certificates-v1',
                  archive_sha256=sha256(raw).hexdigest(), sources=sorted(rows, key=lambda row: row['case']))
    assert verify(raw, bundle) == {'SAT': 73, 'UNSAT': 14}
    return bundle


if __name__ == '__main__':
    bundle = build()
    rows = bundle.pop('sources')
    print(json.dumps(bundle)[:-1] + ', "sources": [')
    print(',\n'.join(json.dumps(row, separators=(',', ':')) for row in rows))
    print(']}')
