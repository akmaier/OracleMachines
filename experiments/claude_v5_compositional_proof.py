"""V5: can the split's representative refutations be exported as an original-clause RUP proof?

Source: f3_g6_10 (V2's one source certified within the deadline). The split's
soundness argument (F13, F15) has three parts; each is tested as a RUP
derivation from the ORIGINAL clauses, checked by F45's independent checker:
  (a) clash -> single-orientation enabling: for every listed clash pair, the
      binary clause (-p v -m) must be RUP from the source;
  (b) covering: per group, the port clauses UP-derivable from the source
      (pairs and units over the group's ports) plus "every minimal cover has
      an enabled port" must be UNSAT; a RUP proof over those port clauses is
      produced by F45's prover and checked. Forgery: one cover omitted from
      the case split (an omitted branch) must make the covering formula SAT;
  (c) the case: for a joint cover X, source + (-p for p in ports(X)) must be
      refuted. Measured: UP refutation for every joint cover; RUP-derivability
      of each clause of X's strong kernel under the case; and (--slow) the
      DPLL time for one case.
Sibling equivalence (V6): siblings mapped to a representative have kernels
with the identical hash (identity renaming); a cover mapped to a
representative of a different signature has a different kernel hash
(forged equivalence rejected).

Run from the repository root: python3 -m experiments.claude_v5_compositional_proof [--slow]
Written by Opus (Claude Opus 5.5) for todo.md task V5.
"""
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path
import sys
import time

import experiments.claude_f17_split_certificates as C17
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f45_rup_proofs as F45
import experiments.claude_f67_pruned_certificates as F67
import experiments.claude_f74_collapse_certificates as F74
import experiments.claude_v2_charged_proofs as V2
import experiments.cnf_two_center_router as R
from experiments.claude_b2_separator_decide import dpll_model

OUT = Path('experiments/results/claude-v5-compositional-proof')
NAME = 'f3_g6_10'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if not V2.SOURCES.exists():
        V2.prepare()
    raw, cnf = V2.load(NAME)
    cl = [tuple(c) for c in cnf]
    cert = json.loads((V2.OUT / 'proofs' / f'{NAME}.split.json').read_text())
    out = dict(source=NAME, variables=len({abs(l) for c in cl for l in c}), clauses=len(cl))
    # (a) clash clauses.
    t0 = time.process_time()
    soe = {(-p, -m) for g in cert['groups'] for pr in g for p in pr['plus'] for m in pr['minus']}
    ok = sum(F45.propagate(cl, {-a: True, -b: True}) is None for a, b in soe)
    out['a_clash_clauses'] = dict(clauses=len(soe), rup_from_source=ok, cpu=round(time.process_time() - t0, 2))
    # (b) covering, per group.
    with F42.both_sides():
        groups, sts, covs, group_of, tables = F67.structure(cnf)
    out['b_covering'] = []
    for gi, c in enumerate(covs):
        t0 = time.process_time()
        gp = sorted({p for x in c for p in x})
        derived = [(-a, -b) for a, b in combinations(gp, 2) if F45.propagate(cl, {a: True, b: True}) is None]
        derived += [(-a,) for a in gp if F45.propagate(cl, {a: True}) is None]
        f = derived + [tuple(x) for x in c]
        proof = F45.prove(f)
        checked = proof is not None and F45.check(f, proof)
        omitted = dpll_model(derived + [tuple(x) for x in c[1:]]) is not None
        out['b_covering'].append(dict(group=gi, ports=len(gp), covers=len(c), derived_port_clauses=len(derived),
                                      rup_proof_lines=len(proof or []), proof_checked=checked,
                                      omitted_branch_rejected=omitted, cpu=round(time.process_time() - t0, 3)))
    # (c) the cases.
    joint = list(product(*covs))
    t0 = time.process_time()
    up = sum(F45.propagate(cl, {p: False for x in X for p in x}) is None for X in joint)
    with F42.both_sides():
        ports = [p for x in joint[0] for p in x]
        kernel = C17.strong_kernel(cnf, ports)
    base = {p: False for p in ports}
    nonrup = []
    for c in kernel:
        a = dict(base)
        if any(abs(l) in a and a[abs(l)] == (l > 0) for l in c):
            continue
        a.update({abs(l): l < 0 for l in c})
        if F45.propagate(cl, a) is not None:
            nonrup.append(list(c))
    out['c_cases'] = dict(joint_covers=len(joint), up_refuted=up, kernel_clauses=len(kernel),
                          kernel_up_refuted=F45.propagate([tuple(c) for c in kernel], {}) is None,
                          kernel_clauses_not_rup_under_case=len(nonrup), examples=nonrup[:11],
                          kernel_variables=len({abs(l) for c in kernel for l in c}),
                          kernel_variables_that_are_ports=len({abs(l) for c in kernel for l in c} &
                                                              {p for x in joint[0] for p in x}),
                          cpu=round(time.process_time() - t0, 2))
    if '--slow' in sys.argv:
        t0 = time.process_time()
        m = dpll_model(cl + [(-p,) for p in ports])
        out['c_cases']['dpll_one_case'] = dict(unsat=m is None, cpu=round(time.process_time() - t0, 1))
    # Sibling equivalence: kernel hashes of siblings equal the representative's.
    with F42.both_sides():
        sig, ncov = F74.signatures(cnf)
        same = diff = forged_rejected = 0
        for gi, n in enumerate(ncov):
            for cj in range(n):
                rep = cert['rep'][gi][cj]
                if rep == cj:
                    continue
                X = [list(x[0]) for x in covs]
                Y = [list(x[0]) for x in covs]
                X[gi], Y[gi] = covs[gi][cj], covs[gi][rep]
                kx = C17.khash(C17.strong_kernel(cnf, [p for x in X for p in x]))
                ky = C17.khash(C17.strong_kernel(cnf, [p for x in Y for p in x]))
                same += kx == ky
                diff += kx != ky
            other = [cj for cj in range(n) if sig[(gi, cj)] != sig[(gi, 0)]]
            if other:
                X = [list(x[0]) for x in covs]
                Y = [list(x[0]) for x in covs]
                Y[gi] = covs[gi][other[0]]
                forged_rejected += C17.khash(C17.strong_kernel(cnf, [p for x in X for p in x])) != \
                    C17.khash(C17.strong_kernel(cnf, [p for x in Y for p in x]))
    out['siblings'] = dict(sibling_kernels_identical=same, sibling_kernels_differ=diff,
                           forged_equivalences_rejected=forged_rejected)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
