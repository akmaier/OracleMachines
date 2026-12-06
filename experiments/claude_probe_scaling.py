"""Depth-2 versus depth-3 probing as uniform 3-CNF grows at four clauses per variable.

Design fixed before running (2026-12-06):
  * Sizes n = 40, 60, 80, 100; m = 4n; 200 draws per size. Draw i of size n
    uses random.Random("claude-scaling-v1:<n>:<i>") with the sampler of
    claude_random_probe_control (distinct clauses, 3 distinct variables,
    uniform signs).
  * Classification, independent of probing: Z3. Every SAT model is checked
    against the clauses. UNSAT verdicts are cross-checked by the Python DPLL
    for n <= 60 in the original design, extended to all sizes in the audit; at every size
    each replayed refutation certifies UNSAT independently.
  * On every UNSAT draw, depth 2 and depth 3 are run SEPARATELY, each with a
    budget of 100,000 unit-propagation calls counted across all nesting
    levels. Outcome: refuted / fixed_point / budget. Every refutation is
    replayed with verify_cnf_frontier_certificates.rup_check.
  * The probing algorithm is the guarded-lemma loop of claude_depth3_probing
    (variables ascending, positive literal first). Unit propagation uses
    occurrence lists; it computes the same closure and conflict verdict as the
    clause-scanning version, so UP-call counts and proofs are identical.
    `--validate` checks this on the 16 saved depth-3 cases.

Run from the repository root:
    python3 -m experiments.claude_probe_scaling [--validate] [--workers 10]
    python3 -m experiments.claude_probe_scaling --verify
The saved report includes the refutations and an equal-total-budget routing comparison.
"""
import argparse
from collections import Counter, defaultdict
import json
from multiprocessing import Pool
from pathlib import Path
import random
from statistics import median

import z3

from experiments.claude_depth3_probing import BudgetExhausted, RESULT as PRIOR_RESULT
from experiments.claude_nested_refutations import Conflict, probe_loop
from experiments.claude_overlap_frontier import dpll
from experiments.claude_random_probe_control import TAG, sample
from experiments.verify_cnf_frontier_certificates import rup_check

SIZES = (40, 60, 80, 100)
RATIO = 4
DRAWS = 200
BUDGET = 100_000
SCALE_TAG = 'claude-scaling-v1'


RESULT = Path('experiments/results/cnf-probe-scaling/summary.json')


class Prober:
    def __init__(self, clauses, budget=BUDGET):
        self.clauses = [tuple(c) for c in clauses]
        self.occ = defaultdict(list)  # literal -> clauses containing its negation
        for c in self.clauses:
            for lit in c:
                self.occ[-lit].append(c)
        self.units_or_empty = [c for c in self.clauses if len(c) <= 1]
        self.variables = sorted({abs(l) for c in self.clauses for l in c})
        self.budget = budget
        self.counts = Counter()

    def up(self, assignment):
        if self.counts['up_calls'] >= self.budget:
            raise BudgetExhausted
        self.counts['up_calls'] += 1
        assign = set(assignment)
        queue = list(assign)
        # Clauses already unit or empty without any assignment (none in 3-CNF,
        # kept for generality).
        for c in self.units_or_empty:
            self.counts['clause_visits'] += 1
            if not any(l in assign for l in c):
                free = [l for l in c if -l not in assign]
                if not free:
                    raise Conflict
                if free[0] not in assign:
                    assign.add(free[0])
                    queue.append(free[0])
        while queue:
            lit = queue.pop()
            for c in self.occ[lit]:
                self.counts['clause_visits'] += 1
                if any(l in assign for l in c):
                    continue
                free = [l for l in c if -l not in assign]
                if not free:
                    raise Conflict
                if len(free) == 1:
                    assign.add(free[0])
                    queue.append(free[0])
        return assign

    def probe(self, assumptions, level, lemmas):
        def propagate(_clauses, assignment, _counts):
            return self.up(assignment)

        return probe_loop(self.clauses, assumptions, level, self.counts, lemmas,
                          propagate, variables=self.variables)

    def run(self, depth):
        lemmas = []
        try:
            self.probe([], depth, lemmas)
        except Conflict:
            lemmas.append(())
            return 'refuted', lemmas
        except BudgetExhausted:
            return 'budget', None
        return 'fixed_point', None


def classify(clauses):
    xs = {v: z3.Bool(f'x{v}') for v in {abs(l) for c in clauses for l in c}}
    solver = z3.Solver()
    for c in clauses:
        solver.add(z3.Or([xs[abs(l)] if l > 0 else z3.Not(xs[abs(l)]) for l in c]))
    result = solver.check()
    if result == z3.sat:
        model = solver.model()
        value = {v: z3.is_true(model.eval(x, model_completion=True)) for v, x in xs.items()}
        if not all(any(value[abs(l)] == (l > 0) for l in c) for c in clauses):
            raise ValueError('SAT model failed validation')
        return True
    if result != z3.unsat:
        raise ValueError(f'Undecided Z3 classification: {result}')
    return False


def source(n, i):
    return sample(n, RATIO * n, random.Random(f'{SCALE_TAG}:{n}:{i}'))


def run_depth(clauses, depth, budget):
    prober = Prober(clauses, budget)
    outcome, proof = prober.run(depth)
    entry = dict(outcome=outcome, up_calls=prober.counts['up_calls'],
                 clause_visits=prober.counts['clause_visits'],
                 probes=sum(v for k, v in prober.counts.items() if k.startswith('probes')))
    if proof is not None:
        if not rup_check(clauses, proof):
            raise ValueError(f'Depth-{depth} proof failed replay')
        entry.update(proof_lemmas=len(proof), proof=proof)
    return entry


def staged_route(clauses, shallow, deep, *, budget=BUDGET):
    """Stop at a shallow refutation or run a fresh deep search on the remaining budget."""
    if shallow['outcome'] == 'refuted':
        return dict(outcome='refuted', up_calls=shallow['up_calls'], proof_depth=2)
    remaining = budget - shallow['up_calls']
    # The integer cap only stops the deterministic search. Reuse an already
    # completed run that fits. Actually run the smaller cap for censored draws.
    if deep['up_calls'] <= remaining and deep['outcome'] != 'budget':
        second = deep
    else:
        second = run_depth(clauses, 3, remaining)
        if second['outcome'] != 'budget':
            raise ValueError('Shorter budget disagrees with the standalone depth-3 run')
    entry = dict(outcome=second['outcome'], up_calls=shallow['up_calls'] + second['up_calls'])
    if second['outcome'] == 'refuted':
        entry['proof_depth'] = 3
    return entry


def work(task):
    n, i = task
    clauses = source(n, i)
    sat = classify(clauses)
    row = dict(n=n, draw=i, sat=sat)
    if sat:
        return row
    if dpll(clauses):
        raise ValueError(f'DPLL disagrees with Z3 on {task}')
    row['depth2'] = run_depth(clauses, 2, BUDGET)
    row['depth3'] = run_depth(clauses, 3, BUDGET)
    row['staged'] = staged_route(clauses, row['depth2'], row['depth3'])
    return row


def validate():
    """Compare fast propagation directly with the published reference proofs and costs."""
    saved = json.loads(PRIOR_RESULT.read_bytes())
    for case in saved['cases']:
        rng = random.Random(f"{TAG}:{case['leaf']}:{case['sample']}")
        cnf = sample(case['variables'], case['clauses'], rng)
        current = run_depth(cnf, 3, saved['budget_up_calls'])
        if (current['outcome'] != case['outcome'] or current['up_calls'] != case['up_calls']
                or [list(c) for c in current['proof']] != case['proof']):
            raise ValueError(f"Different result for sample {case['sample']} of {case['leaf']}")
    print(f"{len(saved['cases'])} archived refutations and propagation-call counts reproduced exactly.")


def summarize(rows):
    result = {}
    for n in SIZES:
        group = [r for r in rows if r['n'] == n]
        unsat = [r for r in group if not r['sat']]
        entry = dict(draws=len(group), sat=len(group) - len(unsat), unsat=len(unsat))
        for d in (2, 3):
            runs = [r[f'depth{d}'] for r in unsat]
            refuted = [e['up_calls'] for e in runs if e['outcome'] == 'refuted']
            entry[f'depth{d}'] = dict(
                outcomes=dict(Counter(e['outcome'] for e in runs)),
                up_calls_refuted_median=median(refuted) if refuted else None,
                up_calls_refuted_max=max(refuted) if refuted else None,
                up_calls_total=sum(e['up_calls'] for e in runs),
                proof_lemmas_max=max((e.get('proof_lemmas', 0) for e in runs), default=0))
        staged = [r['staged'] for r in unsat]
        entry['staged'] = dict(outcomes=dict(Counter(r['outcome'] for r in staged)),
                               up_calls_median=median(r['up_calls'] for r in staged),
                               up_calls_total=sum(r['up_calls'] for r in staged))
        entry['depth3_median_all_unsat'] = median(r['depth3']['up_calls'] for r in unsat)
        entry['direct_only_draws'] = [r['draw'] for r in unsat if r['depth3']['outcome'] == 'refuted'
                                      and r['staged']['outcome'] != 'refuted']
        both = [r for r in unsat if r['depth2']['outcome'] == r['depth3']['outcome'] == 'refuted']
        entry['both_refuted'] = len(both)
        entry['depth3_cheaper_when_both'] = sum(r['depth3']['up_calls'] < r['depth2']['up_calls'] for r in both)
        entry['depth2_cheaper_when_both'] = sum(r['depth2']['up_calls'] < r['depth3']['up_calls'] for r in both)
        entry['only_depth3_refutes'] = sum(r['depth2']['outcome'] != 'refuted' and r['depth3']['outcome'] == 'refuted'
                                           for r in unsat)
        entry['only_depth2_refutes'] = sum(r['depth2']['outcome'] == 'refuted' and r['depth3']['outcome'] != 'refuted'
                                           for r in unsat)
        entry['neither_refutes'] = sum(r['depth2']['outcome'] != 'refuted' and r['depth3']['outcome'] != 'refuted'
                                       for r in unsat)
        result[n] = entry
    return result


def verify(saved):
    """Check all labels independently and replay the proof of every claimed refutation."""
    design = dict(tag=SCALE_TAG, sizes=list(SIZES), ratio=RATIO, draws=DRAWS, budget_up_calls=BUDGET)
    if saved['design'] != design:
        raise ValueError('Saved sampling design or call budget differs')
    expected = {(n, i) for n in SIZES for i in range(DRAWS)}
    proofs = 0
    for row in saved['rows']:
        key = row['n'], row['draw']
        if key not in expected:
            raise ValueError(f'Unexpected or duplicated draw {key}')
        expected.remove(key)
        cnf = source(*key)
        if dpll(cnf) != row['sat']:
            raise ValueError(f'Incorrect classification for {key}')
        if row['sat']:
            continue
        for depth in (2, 3):
            run = row[f'depth{depth}']
            if run['outcome'] not in ('refuted', 'fixed_point', 'budget') or not 0 <= run['up_calls'] <= BUDGET:
                raise ValueError(f'Invalid depth-{depth} outcome or cost for {key}')
            if run['outcome'] == 'budget' and run['up_calls'] != BUDGET:
                raise ValueError(f'Incomplete budget charge for {key}')
            if run['outcome'] == 'refuted':
                if len(run['proof']) != run['proof_lemmas'] or not rup_check(cnf, run['proof']):
                    raise ValueError(f'Invalid depth-{depth} proof for {key}')
                proofs += 1
        shallow, deep = row['depth2'], row['depth3']
        if shallow['outcome'] == 'refuted':
            expected_route = dict(outcome='refuted', up_calls=shallow['up_calls'], proof_depth=2)
        else:
            total = shallow['up_calls'] + deep['up_calls']
            expected_route = dict(outcome=deep['outcome'] if total <= BUDGET else 'budget',
                                  up_calls=min(total, BUDGET))
            if expected_route['outcome'] == 'refuted':
                expected_route['proof_depth'] = 3
        if row['staged'] != expected_route:
            raise ValueError(f'Incorrect shared-budget route for {key}')
    if expected or {str(k): v for k, v in summarize(saved['rows']).items()} != saved['summary']:
        raise ValueError('Saved draws or summary disagree')
    print(f'Checked all {len(saved["rows"])} classifications and replayed {proofs} refutations.')


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--validate', action='store_true')
    modes.add_argument('--verify', action='store_true')
    parser.add_argument('--workers', type=int, default=10)
    args = parser.parse_args()
    if args.validate:
        validate()
        return
    if args.verify:
        verify(json.loads(RESULT.read_bytes()))
        return
    tasks = [(n, i) for n in SIZES for i in range(DRAWS)]
    with Pool(args.workers) as pool:
        rows = pool.map(work, tasks, chunksize=1)
    report = dict(design=dict(tag=SCALE_TAG, sizes=SIZES, ratio=RATIO, draws=DRAWS,
                              budget_up_calls=BUDGET), summary=summarize(rows), rows=rows)
    print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
