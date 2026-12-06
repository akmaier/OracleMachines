"""Replay the four original-source cycle-repair witnesses without running discovery."""
from collections import Counter
import gzip
from itertools import product
import json
from pathlib import Path

from experiments.claude_cycle_repair import patched
from experiments.cnf_residual_dag import holds
import experiments.cnf_two_center_router as router
from experiments.measure_cnf_completed_templates import HELD_OUT, conflicting_source
from experiments.measure_cnf_one_bit_bounds import presentation, source_hash

WITNESSES = Path('experiments/results/cnf-opus-cycle-repair/control-witnesses.json.gz')


def verify(path=WITNESSES):
    with gzip.open(path, 'rt') as f:
        rows = json.load(f)
    assert len(rows) == 4 and {(r['sat'], r['shuffle']) for r in rows} == set(product((True, False), (None, HELD_OUT)))
    for row in rows:
        base, *_ = conflicting_source(row['sat'])
        raw, _ = presentation(base, row['shuffle'])
        cnf = router.physical_normalize(raw, Counter())
        assert source_hash(cnf) == row['source_sha256']
        with patched():
            layer = router.replay(cnf, row['certificate'], Counter(), completion=True)
        assert source_hash(layer.weak) == row['weak_sha256']
        if row['sat']:
            names = {abs(l) for c in raw for l in c}
            true = set(row['true_source_labels'])
            assert true <= names and holds(raw, {v: v in true for v in names})
        else:
            names = sorted({abs(l) for c in layer.weak for l in c})
            assert 1 << len(names) == row['assignments_checked'] == 2048
            assert all(not holds(layer.weak, dict(zip(names, a))) for a in product((False, True), repeat=len(names)))
    return len(rows)


if __name__ == '__main__':
    print(f'Replayed {verify()} stored source certificates, including two models and two refutations.')
