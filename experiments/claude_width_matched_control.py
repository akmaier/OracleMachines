"""Width-matched random control: does matching binary-clause counts reproduce 9/15 at depth 1?

Design fixed before running (2026-12-06):
  * Base formulas: exactly the 3,000 samples of claude_random_probe_control
    (same TAG, same seeds random.Random("claude-random-probe-v1:<h>:<i>"),
    same sampler), matched to the 15 leaves by (n, m).
  * Shortening: leaf h has b_h binary and m - b_h ternary normalized clauses
    (no other widths). A second stream random.Random("claude-width-match-v1:<h>:<i>")
    shuffles the clause indices and, per clause, its literal order. Clauses are
    shortened in that order by dropping the first literal whose removal does
    not duplicate a clause already present, until b_h clauses are binary.
    The result has exactly m distinct clauses: b_h binary, m - b_h ternary.
    Shortening strengthens a clause, so every originally UNSAT sample stays
    UNSAT and some SAT samples may become UNSAT.
  * Status: independent DPLL on the base and on the shortened formula.
  * Every UNSAT shortened formula runs levels 0, 1 and 2 of
    claude_nested_refutations.refute (first success). Every claimed refutation
    is replayed with verify_cnf_frontier_certificates.rup_check.
  * Soundness control: level 1 on every SAT shortened formula must not refute.
No budget is adapted after seeing results.

Run from the repository root: python3 -m experiments.claude_width_matched_control
Written by the Claude assistant; no existing file is modified.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random

from experiments.claude_nested_refutations import refute
from experiments.claude_overlap_frontier import dpll
from experiments.claude_random_probe_control import REPORT, SAMPLES, SPLITS, TAG, sample
from experiments.cnf_residual_dag import normalize
from experiments.verify_cnf_frontier_certificates import rup_check

BASE_RESULT = Path('experiments/results/cnf-random-probe-control/summary.json')
ARCHIVE_PROBES = Path('experiments/results/cnf-nested-refutations/leaves.json')
SHORTEN_TAG = 'claude-width-match-v1'


def shorten(clauses, binaries, rng):
    current = list(clauses)
    present = set(current)
    order = list(range(len(current)))
    rng.shuffle(order)
    done = 0
    for idx in order:
        if done == binaries:
            break
        clause = current[idx]
        literals = list(clause)
        rng.shuffle(literals)
        for lit in literals:
            candidate = tuple(sorted((l for l in clause if l != lit), key=abs))
            if candidate not in present:
                present.discard(clause)
                present.add(candidate)
                current[idx] = candidate
                done += 1
                break
    assert done == binaries, 'could not reach the binary target'
    assert len(set(current)) == len(current)
    return sorted(current)


def main():
    splits = json.loads(SPLITS.read_bytes())
    data = REPORT.read_bytes()
    digest = sha256(data).hexdigest()
    report = json.loads(data)
    base_data = BASE_RESULT.read_bytes()
    base_result = json.loads(base_data)
    archive = json.loads(ARCHIVE_PROBES.read_bytes())
    assert digest == splits['archive_sha256'] == base_result['archive_sha256'] == archive['archive_sha256']
    assert base_result['design']['tag'] == TAG and base_result['design']['samples_per_leaf'] == SAMPLES
    controls = {r['leaf']: r for r in base_result['leaves']}
    archive_depth_one = {r['leaf']: r['level1']['refuted'] for r in archive['leaves']}
    frontier = {leaf['key_sha256']: leaf['cnf'] for leaf in report['frontiers']['polarity']}
    leaves = sorted({h for s in splits['sources'] for h in s['leaves']})
    assert len(leaves) == 15 and set(leaves) == controls.keys() == archive_depth_one.keys()

    rows, totals = [], Counter()
    for h in leaves:
        norm, names = normalize(frontier[h])
        n, m = len(names), len(norm)
        widths = Counter(map(len, norm))
        assert set(widths) <= {2, 3}
        b = widths.get(2, 0)
        prior = controls[h]
        assert (n, m, b) == (prior['variables'], prior['clauses'], prior['leaf_width_histogram']['2'])
        misses = set(prior['unrefuted_samples'])
        row = dict(leaf=h, variables=n, clauses=m, binary=b, ternary=m - b,
                   archive_level1=archive_depth_one[h], prior_miss_outcomes=[],
                   base_unsat=0, shortened_unsat=0, newly_unsat=0,
                   orig_unsat_refuted_at=Counter(), new_unsat_refuted_at=Counter(),
                   work=Counter())
        for i in range(SAMPLES):
            base = sample(n, m, random.Random(f'{TAG}:{h}:{i}'))
            cnf = shorten(base, b, random.Random(f'{SHORTEN_TAG}:{h}:{i}'))
            assert Counter(map(len, cnf)) == Counter({2: b, 3: m - b}) - Counter()
            base_sat = dpll(base)
            sat = dpll(cnf)
            assert base_sat or not sat, 'shortening cannot make an UNSAT formula SAT'
            if i in misses:
                assert not base_sat
            if sat:
                counts = Counter()
                ok, _ = refute(cnf, 1, counts)
                assert not ok, ('refuted a SAT formula', h, i)
                totals['sat_control_level1_up_calls'] += counts['up_calls']
                continue
            row['shortened_unsat'] += 1
            if base_sat:
                row['newly_unsat'] += 1
                bucket = row['new_unsat_refuted_at']
            else:
                row['base_unsat'] += 1
                bucket = row['orig_unsat_refuted_at']
            depth = None
            for level in (0, 1, 2):
                counts = Counter()
                ok, proof = refute(cnf, level, counts)
                for k, v in counts.items():
                    row['work'][f'level{level}_{k}'] += v
                if ok:
                    assert rup_check(cnf, proof), ('proof fails replay', h, i, level)
                    totals['proofs_replayed'] += 1
                    depth = level
                    break
            bucket[str(depth) if depth is not None else 'not_by_level2'] += 1
            if i in misses:
                row['prior_miss_outcomes'].append(dict(sample=i, first_refutation_level=depth))
        assert row['base_unsat'] == prior['unsat']
        assert {entry['sample'] for entry in row['prior_miss_outcomes']} == misses
        for key in ('orig_unsat_refuted_at', 'new_unsat_refuted_at', 'work'):
            row[key] = dict(sorted(row[key].items()))
        rows.append(row)

    def agg(key):
        c = Counter()
        for r in rows:
            c.update(r[key])
        return dict(sorted(c.items()))

    result = dict(
        design=dict(base_tag=TAG, shorten_tag=SHORTEN_TAG, samples_per_leaf=SAMPLES),
        aggregate=dict(base_unsat=sum(r['base_unsat'] for r in rows),
                       newly_unsat=sum(r['newly_unsat'] for r in rows),
                       shortened_unsat=sum(r['shortened_unsat'] for r in rows),
                       orig_unsat_refuted_at=agg('orig_unsat_refuted_at'),
                       new_unsat_refuted_at=agg('new_unsat_refuted_at')),
        totals=dict(totals), leaves=rows, archive_sha256=digest, base_result_sha256=sha256(base_data).hexdigest())
    print(json.dumps(result, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
