"""S19-21: AR3's graceful K7 certificate with four fixed labels (0, q, and then q - 1 or 1) as in Golomb's argument.
Certificate (plain RUP over the canonical source AM10.graceful_graph(K7), q = 21):
  lemmas A   AR3 / AQ7's lemmas: the edge labelled q joins labels 0 and q; labels 0 and q are used.
  lemmas B   per edge e = (u, v) and endpoint w in {u, v}: (-y(e, q-1) v -x(w, a)) for every label a outside {0, 1, q-1, q}
             (RUP), then (-y(e, q-1) v x(w, 0) v x(w, 1) v x(w, q-1) v x(w, q)) (RUP via w's at-least-one clause).
  per (i, j), guard G = (-x(i, 0) v -x(j, q)):
    cover    G v OR_k (x(k, 1) v x(k, q-1))  (RUP: with labels 0, q taken by i, j and labels 1, q-1 unused, every edge's
             label q-1 is excluded by lemmas B and injectivity; the edge carrying label q-1 then has no place)
    cases    for k != i, j and lab in {1, q-1}: V89's refutation of source + x(i, 0), x(j, q), x(k, lab), every line with
             G v -x(k, lab) appended; for k in {i, j}: the line G v -x(k, lab) (RUP by k's at-most-one label)
    closing  G (RUP from cover and the case lines)
  final      AQ7's closing: (-x(i, 0)) per i, then the empty clause.
Checked by verify_rup_array (v1's acceptance) and, with AN6's hints, by verify_certificate_v13_hints.check_hinted.
Compared with AR3 (781,459 lines; array check 47,567 s; hints 61,952 s; hinted check 24.7 s).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_s19_21_k7_four
Written by Opus (Claude Opus 5.5) for todo.md task S19-21.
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

OUT = Path('experiments/results/s19-21-k7-four')
N = 7


def certificate():
    import experiments.claude_am10_graceful_complete as AM10
    import experiments.claude_v89_fast_cdcl as V89
    nv, E = AM10.complete(N)
    cnf, x, y = AM10.graceful_graph(nv, E)
    q = len(E)
    proof = []
    for e, (u, v) in enumerate(E):                                   # lemmas A (AQ7)
        for lab, rng in ((0, range(1, q + 1)), (q, range(0, q))):
            for a in rng:
                proof.append([-y(e, q), -x(u, a), x(v, lab)])
            proof.append([-y(e, q), x(u, lab), x(v, lab)])
    proof.append([x(w, 0) for w in range(nv)])
    proof.append([x(w, q) for w in range(nv)])
    keep = (0, 1, q - 1, q)
    for e, (u, v) in enumerate(E):                                   # lemmas B
        for w in (u, v):
            for a in range(q + 1):
                if a not in keep:
                    proof.append([-y(e, q - 1), -x(w, a)])
            proof.append([-y(e, q - 1)] + [x(w, a) for a in keep])
    n_lemma = len(proof)
    info = dict(cases=0, case_lines=0, cover_lines=0, case_cpu=0.0)
    for i in range(nv):
        for j in range(nv):
            if i == j:
                continue
            G = [-x(i, 0), -x(j, q)]
            proof.append(G + [x(k, lab) for k in range(nv) for lab in (1, q - 1)])
            info['cover_lines'] += 1
            for k in range(nv):
                for lab in (1, q - 1):
                    if k in (i, j):
                        proof.append(G + [-x(k, lab)])
                        continue
                    t = time.process_time()
                    st, pr = V89.cdcl([list(c) for c in cnf] + [[x(i, 0)], [x(j, q)], [x(k, lab)]], Counter())
                    assert st == 'UNSAT'
                    info['case_cpu'] += time.process_time() - t
                    info['cases'] += 1
                    info['case_lines'] += len(pr)
                    proof.extend(list(line) + G + [-x(k, lab)] for line in pr)
            proof.append(G)
    for i in range(nv):
        proof.append([-x(i, 0)])
    proof.append([])
    info['lemma_lines'] = n_lemma
    info['case_cpu'] = round(info['case_cpu'], 1)
    return cnf, proof, info


def main():
    import experiments.claude_an6_fast_hints as AN6
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.process_time()
    cnf, proof, info = certificate()
    t1 = time.process_time()
    print(json.dumps(dict(info, lines=len(proof), build_cpu=round(t1 - t0, 1))), flush=True)
    ok, why, _ = VRA.check_rup([list(c) for c in cnf], proof)
    t2 = time.process_time()
    print(json.dumps(dict(array=[bool(ok), why], cpu=round(t2 - t1, 1))), flush=True)
    cl = [tuple(c) for c in cnf]
    hp = AN6.hint_fast(cl, [], proof)
    t3 = time.process_time()
    hk = V13H.check_hinted(cl, dict(defs=[], proof=hp))
    t4 = time.process_time()
    out = dict(info, clauses=len(cnf), lines=len(proof), build_cpu=round(t1 - t0, 1), array_check=[bool(ok), why], array_check_cpu=round(t2 - t1, 1),
               hint_gen_cpu=round(t3 - t2, 1), hinted_check=hk, hinted_check_cpu=round(t4 - t3, 2), load=os.getloadavg(),
               ar3=dict(lines=781459, build_cpu=1265.6, array_check_cpu=47567.1, hint_gen_cpu=61952.4, hinted_check_cpu=24.69))
    (OUT / 'run.json').write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, default=str))


if __name__ == '__main__':
    main()
