"""T19-02: S19-21's graceful K7 certificate with a fifth fixed label, as in Golomb's argument for 7 marks.
With labels 0, q fixed (i, j) and label 1 on k, the edge labelled q - 2 joins labels (0, q - 2), (1, q - 1) or (2, q);
q - 1 and 2 would repeat difference 1, so label q - 2 must be used. Mirror: with q - 1 on k, label 2 must be used.
Certificate (plain RUP over the canonical source AM10.graceful_graph(K7), q = 21), S19-21's with each case split again:
  lemmas A, B  as S19-21.
  lemmas C     per edge e = (u, v) and endpoint w: (-y(e, q-2) v -x(w, a)) for a outside {0, 1, 2, q-2, q-1, q}, then
               (-y(e, q-2) v OR_{a in that set} x(w, a)).
  per (i, j): guard G = (-x(i, 0) v -x(j, q)); cover G v OR_k (x(k, 1) v x(k, q-1)) as S19-21;
    per k != i, j and lab in {1, q-1} with lab2 = q-2 (lab = 1) or 2 (lab = q-1), guard H = G v -x(k, lab):
      cover2   H v OR_k' x(k', lab2)
      cases    for k' not in {i, j, k}: V89's refutation of source + x(i, 0), x(j, q), x(k, lab), x(k', lab2), every
               line with H v -x(k', lab2) appended; for k' in {i, j, k}: H v -x(k', lab2) (RUP by at-most-one label)
      closing  H
    closing  G;  final as S19-21.
Checked by verify_rup_array and, with AN6's hints, by verify_certificate_v13_hints.check_hinted; compared with S19-21.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_t19_02_k7_five [quick]
Written by Opus (Claude Opus 5.5) for todo.md task T19-02.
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

OUT = Path('experiments/results/t19-02-k7-five')
N = 7


def certificate(cases=True):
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
    for d, keep in ((q - 1, (0, 1, q - 1, q)), (q - 2, (0, 1, 2, q - 2, q - 1, q))):   # lemmas B, C
        for e, (u, v) in enumerate(E):
            for w in (u, v):
                for a in range(q + 1):
                    if a not in keep:
                        proof.append([-y(e, d), -x(w, a)])
                proof.append([-y(e, d)] + [x(w, a) for a in keep])
    n_lemma = len(proof)
    info = dict(cases=0, case_lines=0, cover_lines=0, case_cpu=0.0, case_lines_max=0)
    structural = []
    for i in range(nv):
        for j in range(nv):
            if i == j:
                continue
            G = [-x(i, 0), -x(j, q)]
            proof.append(G + [x(k, lab) for k in range(nv) for lab in (1, q - 1)])
            info['cover_lines'] += 1
            for k in range(nv):
                for lab, lab2 in ((1, q - 2), (q - 1, 2)):
                    if k in (i, j):
                        proof.append(G + [-x(k, lab)])
                        continue
                    H = G + [-x(k, lab)]
                    proof.append(H + [x(k2, lab2) for k2 in range(nv)])
                    structural.append(len(proof) - 1)
                    info['cover_lines'] += 1
                    for k2 in range(nv):
                        if k2 in (i, j, k):
                            proof.append(H + [-x(k2, lab2)])
                            continue
                        if not cases:
                            continue
                        t = time.process_time()
                        st, pr = V89.cdcl([list(c) for c in cnf] + [[x(i, 0)], [x(j, q)], [x(k, lab)], [x(k2, lab2)]], Counter())
                        assert st == 'UNSAT'
                        info['case_cpu'] += time.process_time() - t
                        info['cases'] += 1
                        info['case_lines'] += len(pr)
                        info['case_lines_max'] = max(info['case_lines_max'], len(pr))
                        proof.extend(list(line) + H + [-x(k2, lab2)] for line in pr)
                    proof.append(H)
            proof.append(G)
    for i in range(nv):
        proof.append([-x(i, 0)])
    proof.append([])
    info['lemma_lines'] = n_lemma
    info['case_cpu'] = round(info['case_cpu'], 1)
    return cnf, proof, info, n_lemma, structural


def quick():
    """RUP check of lemmas A-C and the first cover2 line (no cases) with v16's incremental state."""
    import verify_certificate as V1
    import verify_certificate_v16 as V16
    cnf, proof, info, n_lemma, structural = certificate(cases=False)
    st = V16.State(max(abs(l) for c in cnf for l in c))
    for c in V1.normalize([list(c) for c in cnf]):
        st.add(c)
    bad = 0
    for c in proof[:n_lemma]:
        if not st.implied(c):
            bad += 1
        st.add(c)
    m = st.mark()
    i0 = structural[0]
    print(json.dumps(dict(lemmas=n_lemma, lemma_not_rup=bad, cover2=proof[i0][:6], cover2_rup=st.implied(proof[i0]))))
    st.undo(m)


def main():
    import experiments.claude_an6_fast_hints as AN6
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.process_time()
    cnf, proof, info, _, _ = certificate()
    t1 = time.process_time()
    print(json.dumps(dict(info, lines=len(proof), build_cpu=round(t1 - t0, 1))), flush=True)
    cl = [tuple(c) for c in cnf]
    hp = AN6.hint_fast(cl, [], proof)
    t2 = time.process_time()
    hk = V13H.check_hinted(cl, dict(defs=[], proof=hp))
    t3 = time.process_time()
    print(json.dumps(dict(hint_gen_cpu=round(t2 - t1, 1), hinted=hk, hinted_cpu=round(t3 - t2, 2))), flush=True)
    ok, why, _ = VRA.check_rup([list(c) for c in cnf], proof)
    t4 = time.process_time()
    out = dict(info, clauses=len(cnf), lines=len(proof), build_cpu=round(t1 - t0, 1), hint_gen_cpu=round(t2 - t1, 1), hinted_check=hk,
               hinted_check_cpu=round(t3 - t2, 2), array_check=[bool(ok), why], array_check_cpu=round(t4 - t3, 1), load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, default=str))


if __name__ == '__main__':
    quick() if sys.argv[1:] == ['quick'] else main()
