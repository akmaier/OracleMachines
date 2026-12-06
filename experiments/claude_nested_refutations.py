"""Do unit propagation, failed-literal probing or nested probing refute the 15 UNSAT leaves?

Leaves: the full hashes listed per source in
experiments/results/cnf-affine-overlap-tree/refutation-splits.json; their clauses
are the `polarity` frontier entries of the cnf-polarity-horn report. Three
procedures are compared on each normalized leaf:

  level 0  unit propagation (UP) from the empty assignment;
  level 1  repeated failed-literal probing: probe every unassigned literal l
           with UP; if it conflicts, assert -l and propagate; repeat to a
           fixpoint; refute when UP or both polarities fail;
  level 2  the same loop, but each probe runs level-1 probing under the
           assumption l (one further nesting level).

Every learned fact is emitted as a lemma clause (unit -l at top level, guarded
clause for a failure nested under an outer probe). Each lemma is a RUP
consequence (reverse unit propagation) of the leaf clauses plus earlier
lemmas, so the lemma list ending in the empty clause is a replayable DRUP
derivation. An independent RUP checker replays every successful proof
from the leaf clauses alone. Work counters: probes, UP calls, clause visits.

A source counts as closed only if all of its required leaves are refuted.

Run from the repository root: python3 -m experiments.claude_nested_refutations
The deterministic report contains the proofs and negative controls.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path

from experiments.claude_overlap_frontier import dpll
from experiments.cnf_residual_dag import normalize
from experiments.verify_cnf_frontier_certificates import rup_check

SPLITS = Path('experiments/results/cnf-affine-overlap-tree/refutation-splits.json')
REPORT = Path('experiments/results/cnf-polarity-horn/report.json')


class Conflict(Exception):
    pass


def unit_propagate(clauses, assignment, counts):
    """Extend `assignment` (set of true literals) to the UP fixpoint; raise on conflict."""
    counts['up_calls'] += 1
    assignment = set(assignment)
    changed = True
    while changed:
        changed = False
        for clause in clauses:
            counts['clause_visits'] += 1
            if any(l in assignment for l in clause):
                continue
            free = [l for l in clause if -l not in assignment]
            if not free:
                raise Conflict
            if len(free) == 1:
                assignment.add(free[0])
                changed = True
    return assignment


def probe_loop(clauses, assumptions, level, counts, lemmas, propagate=unit_propagate, *, variables=None):
    """Failed-literal probing to a fixpoint under `assumptions`.

    Returns the final assignment, or raises Conflict when the context is
    refuted. Lemmas learned here are appended as clauses (negated assumptions
    plus the learned literal).
    """
    guard = [-a for a in assumptions]
    state = propagate(clauses, set(assumptions), counts)
    if variables is None:
        variables = sorted({abs(l) for c in clauses for l in c})
    progress = True
    while progress:
        progress = False
        for v in variables:
            for lit in (v, -v):
                if lit in state or -lit in state:
                    continue
                counts[f'probes_level{level}'] += 1
                sub_lemmas = []
                try:
                    if level == 1:
                        propagate(clauses, state | {lit}, counts)
                    else:
                        probe_loop(clauses, sorted(state | {lit}, key=abs),
                                   level - 1, counts, sub_lemmas, propagate, variables=variables)
                except Conflict:
                    counts[f'failed_level{level}'] += 1
                    # Retain the full outer-state guards for the independent replay.
                    lemmas.extend(sub_lemmas)
                    lemmas.append(tuple(sorted(set(guard + [-lit]), key=abs)))
                    state = propagate(clauses, state | {-lit}, counts)
                    progress = True
    return state


def refute(clauses, level, counts):
    if level not in (0, 1, 2):
        raise ValueError('Supported probing levels are 0, 1 and 2')
    lemmas = []
    try:
        if level == 0:
            unit_propagate(clauses, set(), counts)
        else:
            probe_loop(clauses, [], level, counts, lemmas)
    except Conflict:
        lemmas.append(())
        return True, lemmas
    return False, None


def main():
    splits = json.loads(SPLITS.read_bytes())
    report = json.loads(REPORT.read_bytes())
    assert hashlib.sha256(REPORT.read_bytes()).hexdigest() == splits['archive_sha256']
    frontier = {leaf['key_sha256']: leaf['cnf'] for leaf in report['frontiers']['polarity']}
    required = {s['case']: sorted(s['leaves']) for s in splits['sources']}
    leaves = sorted({h for hs in required.values() for h in hs})
    assert len(required) == 14 and len(leaves) == 15

    rows = {}
    for h in leaves:
        norm, names = normalize(frontier[h])
        clauses = [tuple(c) for c in norm]
        row = dict(leaf=h, variables=len(names), clauses=len(clauses))
        for level in (0, 1, 2):
            counts = Counter()
            ok, proof = refute(clauses, level, counts)
            row[f'level{level}'] = dict(refuted=ok,
                                        **dict(sorted(counts.items())))
            if ok:
                assert rup_check(clauses, proof), ('proof fails replay', h, level)
                row[f'level{level}'].update(proof_lemmas=len(proof),
                                            proof_literals=sum(map(len, proof)),
                                            proof=[list(l) for l in proof])
        rows[h] = row

    def closed(level):
        return sorted(c for c, hs in required.items()
                      if all(rows[h][f'level{level}']['refuted'] for h in hs))

    summary = {f'level{k}': dict(leaves_refuted=sum(r[f'level{k}']['refuted'] for r in rows.values()),
                                 sources_closed=closed(k),
                                 up_calls=sum(r[f'level{k}'].get('up_calls', 0) for r in rows.values()),
                                 clause_visits=sum(r[f'level{k}'].get('clause_visits', 0) for r in rows.values()))
               for k in (0, 1, 2)}
    sat_controls = 0
    for raw in frontier.values():
        clauses, _ = normalize(raw)
        if dpll(clauses):
            assert not refute(clauses, 2, Counter())[0]
            assert not rup_check(clauses, [()])
            sat_controls += 1
    assert sat_controls == 81
    rejected_prefix = next((h for h in leaves if not rup_check(
        normalize(frontier[h])[0], rows[h]['level2']['proof'][1:])), None)
    assert rejected_prefix is not None
    result = dict(archive_sha256=splits['archive_sha256'], sat_controls=sat_controls,
                  rejected_first_lemma_omission=rejected_prefix, splits_sha256=hashlib.sha256(SPLITS.read_bytes()).hexdigest(),
                  summary=summary, required=required, leaves=list(rows.values()))
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
