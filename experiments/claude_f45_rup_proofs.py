"""F45: RUP certificates for F29's 4 conflict-refuted cycle-repair-router UNSAT verdicts.

F38 found 4 UNSAT verdicts (two R2 random 3-CNF negative controls, two B4
holdout inputs) decided by selector_route's conflict search on the original
CNF with no saved certificate. Here each source gets a reverse-unit-
propagation (RUP) proof:
  * prover: DPLL with unit propagation and a fixed branching order
    (most occurrences); every failed node contributes the clause that negates
    its decision path, in post-order, ending with the empty clause. Each such
    clause is RUP with respect to the original clauses plus the clauses
    already emitted for its two children (or directly, when propagation alone
    conflicts), so the list is a valid RUP refutation.
  * checker (independent code path): for each proof clause C, assert the
    negation of C, unit-propagate over original + accepted clauses, and
    require a conflict; then accept C. The proof must end with the empty clause.
The checker shares nothing with the router, Z3 or the prover.

Run from the repository root: python3 -m experiments.claude_f45_rup_proofs
Written by Opus (Claude Opus 5.5) for todo.md task F45.
"""
from collections import Counter
import json
from pathlib import Path
import sys
from time import process_time

import experiments.claude_f29_union as F29
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-f45-rup-proofs')


def propagate(clauses, assignment):
    """Unit propagation; returns the extended assignment, or None on conflict."""
    a = dict(assignment)
    changed = True
    while changed:
        changed = False
        for c in clauses:
            unassigned, sat = [], False
            for l in c:
                v = a.get(abs(l))
                if v is None:
                    unassigned.append(l)
                elif v == (l > 0):
                    sat = True
                    break
            if sat:
                continue
            if not unassigned:
                return None
            if len(unassigned) == 1:
                l = unassigned[0]
                a[abs(l)] = l > 0
                changed = True
    return a


def prove(clauses):
    order = [v for v, _ in Counter(abs(l) for c in clauses for l in c).most_common()]
    proof = []

    def node(decisions):
        a = propagate(clauses, {abs(l): l > 0 for l in decisions})
        if a is None:
            proof.append(tuple(-l for l in decisions))
            return True
        v = next((v for v in order if v not in a), None)
        if v is None:
            return False                          # model found: not a refutation
        for lit in (v, -v):
            if not node(decisions + [lit]):
                return False
        proof.append(tuple(-l for l in decisions))
        return True

    sys.setrecursionlimit(10000)
    return proof if node([]) else None


def check(clauses, proof):
    db = [tuple(c) for c in clauses]
    for c in proof:
        if propagate(db, {abs(l): l < 0 for l in c}) is not None:
            return False, f'clause {c} is not RUP'
        db.append(tuple(c))
    return (True, 'accepted') if proof and proof[-1] == () else (False, 'no empty clause')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    want = set()
    for line in (F29.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            if r['new'] and not r['truth'] and r['new_step'] == 'cycle_repair_router':
                want.add((r['panel'], r['name']))
    assert len(want) == 4
    rows = []
    for x in F29.inputs():
        if (x['panel'], x['name']) not in want:
            continue
        cnf = [tuple(c) for c in R.physical_normalize(tuple(map(tuple, x['raw'])), Counter())]
        t0 = process_time()
        proof = prove(cnf)
        t1 = process_time()
        ok, why = check(cnf, proof) if proof is not None else (False, 'prover found a model')
        t2 = process_time()
        # Forgeries must be rejected: the empty clause alone, and the first half of the proof + the empty clause.
        forged = dict(empty_only=check(cnf, [()])[1],
                      half=check(cnf, proof[:len(proof) // 2] + [()])[1] if proof and len(proof) > 2 else None)
        rows.append(dict(panel=x['panel'], name=x['name'], variables=len({abs(l) for c in cnf for l in c}),
                         clauses=len(cnf), proof_clauses=len(proof or []), verdict=why,
                         prove_cpu=round(t1 - t0, 3), check_cpu=round(t2 - t1, 3), forged=forged))
        (OUT / f"{x['panel']}__{x['name']}.rup").write_text(
            '\n'.join(' '.join(map(str, c + (0,))) for c in proof or []) + '\n')
        print(json.dumps(rows[-1]), flush=True)
    summary = dict(accepted=sum(r['verdict'] == 'accepted' for r in rows), inputs=len(rows),
                   forgeries_rejected=sum(v not in (None, 'accepted') for r in rows for v in r['forged'].values()),
                   forgeries=sum(v is not None for r in rows for v in r['forged'].values()))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
