"""Size-matched random 3-CNF control for the depth-2 probing refutations.

Design fixed before running (2026-12-05):
  * For each of the 15 required UNSAT leaves (refutation-splits.json), take its
    normalized variable count n and clause count m.
  * Draw SAMPLES = 200 random 3-CNFs per leaf: m distinct clauses, each on 3
    distinct variables from 1..n chosen uniformly, signs uniform; a duplicate
    clause is redrawn. Sample i of leaf h uses
    random.Random(f"claude-random-probe-v1:{h}:{i}") (string seeding is
    deterministic across Python runs).
  * SAT/UNSAT status: an independent DPLL (claude_overlap_frontier.dpll).
  * Each UNSAT sample is run at probing levels 0, 1 and 2 until first success
    (claude_nested_refutations.refute); every claimed refutation is replayed with
    the shared RUP checker (verify_cnf_frontier_certificates.rup_check).
  * Soundness control: level 2 is also run on every SAT sample and must not
    claim a refutation.
No budget is adapted after seeing results.

Run from the repository root: python3 -m experiments.claude_random_probe_control
Written by the Claude assistant; no existing file is modified.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random

from experiments.claude_nested_refutations import refute
from experiments.claude_overlap_frontier import dpll
from experiments.cnf_residual_dag import normalize
from experiments.verify_cnf_frontier_certificates import rup_check

SPLITS = Path('experiments/results/cnf-affine-overlap-tree/refutation-splits.json')
REPORT = Path('experiments/results/cnf-polarity-horn/report.json')
SAMPLES = 200
TAG = 'claude-random-probe-v1'


def sample(n, m, rng):
    clauses = set()
    while len(clauses) < m:
        variables = rng.sample(range(1, n + 1), 3)
        clauses.add(tuple(sorted((v if rng.random() < 0.5 else -v for v in variables), key=abs)))
    return sorted(clauses)


def main():
    splits = json.loads(SPLITS.read_bytes())
    data = REPORT.read_bytes()
    digest = sha256(data).hexdigest()
    assert digest == splits['archive_sha256']
    report = json.loads(data)
    frontier = {leaf['key_sha256']: leaf['cnf'] for leaf in report['frontiers']['polarity']}
    leaves = sorted({h for s in splits['sources'] for h in s['leaves']})
    assert len(leaves) == 15

    rows, totals = [], Counter()
    for h in leaves:
        norm, names = normalize(frontier[h])
        n, m = len(names), len(norm)
        widths = Counter(map(len, norm))
        row = dict(leaf=h, variables=n, clauses=m, ratio=round(m / n, 3),
                   leaf_width_histogram=dict(sorted(widths.items())),
                   samples=SAMPLES, sat=0, unsat=0,
                   refuted_at=Counter(), probe_work=Counter(), proof_lemmas=[],
                   unrefuted_samples=[])
        for i in range(SAMPLES):
            rng = random.Random(f'{TAG}:{h}:{i}')
            cnf = sample(n, m, rng)
            if dpll(cnf):
                row['sat'] += 1
                counts = Counter()
                ok, _ = refute(cnf, 2, counts)
                assert not ok, ('refuted a SAT sample', h, i)
                totals['sat_control_level2_up_calls'] += counts['up_calls']
                continue
            row['unsat'] += 1
            depth = None
            for level in (0, 1, 2):
                counts = Counter()
                ok, proof = refute(cnf, level, counts)
                for k, v in counts.items():
                    row['probe_work'][f'level{level}_{k}'] += v
                if ok:
                    assert rup_check(cnf, proof), ('proof fails replay', h, i, level)
                    totals['proofs_replayed'] += 1
                    depth = level
                    row['proof_lemmas'].append(len(proof))
                    break
            if depth is None:
                row['unrefuted_samples'].append(i)
            row['refuted_at'][str(depth) if depth is not None else 'not_by_level2'] += 1
        row['refuted_at'] = dict(sorted(row['refuted_at'].items()))
        row['probe_work'] = dict(sorted(row['probe_work'].items()))
        lem = row.pop('proof_lemmas')
        row['proof_lemmas_range'] = [min(lem), max(lem)] if lem else None
        rows.append(row)

    agg = Counter()
    for r in rows:
        agg['samples'] += r['samples']
        agg['sat'] += r['sat']
        agg['unsat'] += r['unsat']
        for k, v in r['refuted_at'].items():
            agg[f'refuted_at_{k}'] += v
    result = dict(design=dict(tag=TAG, samples_per_leaf=SAMPLES, leaves=len(rows),
                              model='uniform 3-CNF, distinct clauses, matched (n, m)'),
                  aggregate=dict(sorted(agg.items())), totals=dict(totals),
                  leaves=rows, archive_sha256=digest)
    print(json.dumps(result, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
