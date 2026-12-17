"""AQ7: AM10's graceful K6 (UNSAT) refuted within 60 s by Golomb's ruler argument as guarded RUP cases.
Argument: the edge labelled q = 15 must join the labels 0 and 15, so both labels are used; then for every placement of
label 0 on vertex i and label 15 on vertex j (i != j) the residual K6 labelling is impossible.
Certificate (plain RUP over the canonical source, checked by verify_certificate.check_rup):
  lemmas    per edge e = (u, v) and label a >= 1: (-y(e, 15) v -x(u, a) v x(v, 0)); then (-y(e, 15) v x(u, 0) v x(v, 0));
            likewise for label 15 (a <= 14); then (OR_v x(v, 0)) and (OR_v x(v, 15)) from at-least-one per label 15
  cases     for each i != j: V89's refutation of source + units x(i, 0), x(j, 15), every line with the guard
            (-x(i, 0) v -x(j, 15)) appended (RUP under the guard's negation = the case's units)
  closing   per vertex i: (-x(i, 0)) from (OR_j x(j, 15)), the case guards and at-most-one per vertex; then the empty clause
            from (OR_i x(i, 0))
(The row named a verifier-v3 'split'; v3 re-normalizes the source for each of the 2^12 sign combinations, which alone
exceeds the budget, so the same case analysis is written as guarded RUP blocks over the 30 consistent cases.)
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aq7_k6_cases
Written by Opus (Claude Opus 5.5) for todo.md task AQ7.
"""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate as V1   # noqa: E402

OUT = Path('experiments/results/aq7-k6-cases')


def certificate():
    import experiments.claude_am10_graceful_complete as AM10
    import experiments.claude_v89_fast_cdcl as V89
    nv, E = AM10.complete(6)
    cnf, x, y = AM10.graceful_graph(nv, E)
    q = len(E)
    proof = []
    for e, (u, v) in enumerate(E):
        for lab, rng in ((0, range(1, q + 1)), (q, range(0, q))):
            for a in rng:
                proof.append([-y(e, q), -x(u, a), x(v, lab)])
            proof.append([-y(e, q), x(u, lab), x(v, lab)])
    proof.append([x(w, 0) for w in range(nv)])
    proof.append([x(w, q) for w in range(nv)])
    n_lemma = len(proof)
    cases = []
    for i in range(nv):
        for j in range(nv):
            if i == j:
                continue
            t = time.process_time()
            st, pr = V89.cdcl([list(c) for c in cnf] + [[x(i, 0)], [x(j, q)]], Counter())
            assert st == 'UNSAT'
            g = [-x(i, 0), -x(j, q)]
            proof.extend(list(line) + g for line in pr)
            cases.append(dict(i=i, j=j, lines=len(pr), cpu=round(time.process_time() - t, 2)))
    for i in range(nv):
        proof.append([-x(i, 0)])
    proof.append([])
    return cnf, proof, dict(lemma_lines=n_lemma, cases=cases)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.process_time()
    cnf, proof, info = certificate()
    t1 = time.process_time()
    ok, why = V1.check_rup(V1.normalize([list(c) for c in cnf]), proof)
    t2 = time.process_time()
    out = dict(clauses=len(cnf), lines=len(proof), lemma_lines=info['lemma_lines'], cases=len(info['cases']),
               case_lines_max=max(c['lines'] for c in info['cases']), case_cpu_max=max(c['cpu'] for c in info['cases']),
               build_cpu=round(t1 - t0, 2), check_cpu=round(t2 - t1, 2), total_cpu=round(t2 - t0, 2), verified=ok, reason=why,
               within_60s=(t2 - t0) <= 60, load=os.getloadavg(), case_detail=info['cases'])
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'case_detail'}, indent=1))


if __name__ == '__main__':
    main()
