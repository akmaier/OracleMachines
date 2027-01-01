"""Independent replay of all J01-06 table counts on supplied model records.
Run python3 -B -m experiments.results.cnf-opus-jan01-morning-review.replay.
"""
from collections import Counter
from importlib import import_module
from pathlib import Path
import json

from experiments import claude_j01_06_strict as sample

audit = import_module("experiments.results.cnf-opus-dec31-afternoon-review.audit")
base = Path(__file__).parent


def replay():
    data = json.loads((base.parent/'j01-06-strict/strict.json').read_text())
    trees = json.loads((base/'trees.json').read_text())
    seen, used = {}, set()
    counts = Counter()
    for i, d in enumerate(data['rows']):
        beta = d['beta']
        tail = sample.TAILS[d['tail']]
        context = dict(sample.contexts(tail, beta))[d['context']]
        strict = d['visibility']=='strict'
        counts[d['visibility']+'_pairs'] += 1
        for low in (False, True):
            rows = set(sample.typ(low, tail, beta)+sample.complete(context))
            # Normalize the boundary sign, including all its occurrences.
            rows = sorted(tuple(x*beta if abs(x)==1 else x for x in r) for r in rows)
            key = tuple(rows), strict
            if key not in seen:
                label = str(i)+('L' if low else 'H')
                if label in trees:
                    tree = trees[label]
                    if strict:
                        assert audit.morning.dawn.strict_ok(rows, tree) is not None
                    counts['partial_inputs'] += audit.mid.one(rows, tree)
                    counts['trees'] += 1
                    seen[key] = 1
                    used.add(label)
                else:
                    # Only necessary signatures. An empty root covers every grouping.
                    lower = audit.mid.morning.signature_check(rows, strict)
                    assert lower['root_states']==0
                    counts['subsets'] += lower['subsets']
                    counts['exclusions'] += 1
                    seen[key] = 2
            assert seen[key]==d['low' if low else 'high']
            counts['decisions'] += 1
    assert used==set(trees)
    assert len(seen)==54 and counts['decisions']==98
    separating = [d for d in data['rows'] if d['low']!=d['high']]
    assert separating==data['strict_separations'] and len(separating)==4
    assert all(d['visibility']=='local' and d['high']==2 for d in separating)
    return dict(counts=counts, distinct=len(seen), separations=separating)


if __name__ == '__main__':
    print(json.dumps(replay(), sort_keys=True, indent=2))
