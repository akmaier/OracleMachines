"""AR3: AM10's graceful K7 (UNSAT, q = 21) refuted by AQ7's guarded-case argument -- the edge labelled q joins labels 0
and q, so both are used; for every placement of label 0 on vertex i and label q on vertex j (i != j, 42 cases) V89
refutes the residual -- written as plain RUP over the canonical source (AQ7's lemmas, guarded case blocks, closing
lines) and checked by verify_rup_array (v1's acceptance) and, with AN6's hint_fast hints, by
verify_certificate_v13_hints.check_hinted (no definitions).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ar3_k7_cases
Written by Opus (Claude Opus 5.5) for todo.md task AR3.
"""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_rup_array as VRA                 # noqa: E402
import verify_certificate_v13_hints as V13H    # noqa: E402

OUT = Path('experiments/results/ar3-k7-cases')
N = 7


def certificate():
    import experiments.claude_am10_graceful_complete as AM10
    import experiments.claude_v89_fast_cdcl as V89
    nv, E = AM10.complete(N)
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
            print(json.dumps(cases[-1]), flush=True)
    for i in range(nv):
        proof.append([-x(i, 0)])
    proof.append([])
    return cnf, proof, dict(lemma_lines=n_lemma, cases=cases)


def main():
    import experiments.claude_an6_fast_hints as AN6
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.process_time()
    cnf, proof, info = certificate()
    t1 = time.process_time()
    cl = [tuple(c) for c in cnf]
    ok, why, _ = VRA.check_rup([list(c) for c in cnf], proof)
    t2 = time.process_time()
    hp = AN6.hint_fast(cl, [], proof)
    t3 = time.process_time()
    hok = V13H.check_hinted(cl, dict(defs=[], proof=hp))
    t4 = time.process_time()
    out = dict(clauses=len(cnf), lines=len(proof), lemma_lines=info['lemma_lines'], cases=len(info['cases']),
               case_cpu_total=round(sum(c['cpu'] for c in info['cases']), 1), case_cpu_max=max(c['cpu'] for c in info['cases']),
               build_cpu=round(t1 - t0, 1), array_check=[bool(ok), why], array_check_cpu=round(t2 - t1, 1),
               hint_gen_cpu=round(t3 - t2, 1), hinted_check=hok, hinted_check_cpu=round(t4 - t3, 2),
               load=os.getloadavg(), case_detail=info['cases'])
    (OUT / 'run.json').write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: v for k, v in out.items() if k != 'case_detail'}, default=str))


if __name__ == '__main__':
    main()
