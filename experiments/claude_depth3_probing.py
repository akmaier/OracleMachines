"""Budgeted depth-3 failed-literal probing on the 16 depth-2 misses of the random control.

Inputs: the 16 UNSAT samples listed as `unrefuted_samples` in
experiments/results/cnf-random-probe-control/summary.json, regenerated from their
saved seeds random.Random("claude-random-probe-v1:<leaf>:<i>") with the
control's sampler. The formulas are the original, unshortened 3-CNFs.

Procedure: the probing loop of claude_nested_refutations generalized to any
nesting level. Level k probes every unassigned literal l; the probe runs
level k-1 under the assumption l (level 1 runs unit propagation). A failed
probe asserts -l, propagates and the loop repeats to a fixed point. Lemmas
follow the same scheme (guarded by the negated assumptions), so a refutation
is a DRUP derivation; it is replayed with
verify_cnf_frontier_certificates.rup_check against the original clauses.

Budget: 100,000 unit-propagation calls per case, counted across all nesting
levels. Outcomes: `refuted`, `fixed_point` (level 3 finishes without a
conflict, so depth 3 cannot refute it with this order), or `budget`.
Before the depth-3 run each case is re-checked UNSAT by the independent DPLL
and confirmed unrefuted at depth 2.

Run from the repository root: python3 -m experiments.claude_depth3_probing
Use --verify to replay the saved proofs without running the search.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random

from experiments.claude_nested_refutations import Conflict, probe_loop, refute, unit_propagate
from experiments.claude_overlap_frontier import dpll
from experiments.claude_random_probe_control import TAG, sample
from experiments.verify_cnf_frontier_certificates import rup_check

SUMMARY = Path('experiments/results/cnf-random-probe-control/summary.json')
RESULT = Path('experiments/results/cnf-depth3-probing/summary.json')
BUDGET = 100_000


class BudgetExhausted(Exception):
    pass


def depth3(clauses, counts, budget=BUDGET):
    def bounded_up(clauses, assignment, counts):
        if counts['up_calls'] >= budget:
            raise BudgetExhausted
        return unit_propagate(clauses, assignment, counts)

    proof = []
    try:
        probe_loop(clauses, [], 3, counts, proof, bounded_up)
    except Conflict:
        proof.append(())
        return 'refuted', proof
    except BudgetExhausted:
        return 'budget', None
    return 'fixed_point', None


def source_cases(summary):
    assert summary['design']['tag'] == TAG
    for group in summary['leaves']:
        for index in group['unrefuted_samples']:
            seed = f"{TAG}:{group['leaf']}:{index}"
            cnf = sample(group['variables'], group['clauses'], random.Random(seed))
            yield group, index, cnf


def run(summary_bytes):
    summary = json.loads(summary_bytes)
    rows = []
    outcomes = Counter()
    for group, index, cnf in source_cases(summary):
        if dpll(cnf):
            raise ValueError('Saved miss is satisfiable')
        earlier_work = Counter()
        if refute(cnf, 2, earlier_work)[0]:
            raise ValueError('Saved miss is refuted at depth 2')
        work = Counter()
        outcome, proof = depth3(cnf, work)
        row = dict(leaf=group['leaf'], sample=index, variables=group['variables'],
                   clauses=len(cnf), depth2_up_calls=earlier_work['up_calls'],
                   outcome=outcome, **work)
        if proof is not None:
            if not rup_check(cnf, proof):
                raise ValueError(f'Invalid proof for {group["leaf"]} sample {index}')
            row.update(proof=proof, proof_lemmas=len(proof), proof_literals=sum(map(len, proof)))
        outcomes[outcome] += 1
        rows.append(row)
    assert len({(r['leaf'], r['sample']) for r in rows}) == len(rows) == 16
    assert len(rows) == summary['aggregate']['refuted_at_not_by_level2']
    return dict(base_result_sha256=sha256(summary_bytes).hexdigest(),
                budget_up_calls=BUDGET, outcomes=outcomes, cases=rows)


def verify(summary_bytes, saved):
    """Bind each proof to its original random draw and replay without the prover."""
    if saved['base_result_sha256'] != sha256(summary_bytes).hexdigest():
        raise ValueError('Random-control summary has changed')
    expected = {(g['leaf'], i): cnf for g, i, cnf in source_cases(json.loads(summary_bytes))}
    for row in saved['cases']:
        key = row['leaf'], row['sample']
        cnf = expected.pop(key)
        if row['outcome'] != 'refuted' or not rup_check(cnf, row['proof']):
            raise ValueError(f'Missing or invalid refutation for {key}')
    if expected:
        raise ValueError('Missing depth-2 misses in the saved result')
    return len(saved['cases'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true', help='replay the published proofs')
    args = parser.parse_args()
    source = SUMMARY.read_bytes()
    if args.verify:
        count = verify(source, json.loads(RESULT.read_bytes()))
        print(f'{count} saved proofs replayed against the original unshortened samples.')
    else:
        print(json.dumps(run(source), indent=1, sort_keys=True))
