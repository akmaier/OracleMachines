"""AA13: can a checker detect an omitted symmetry case?

Instance: AA3's rows (a, b, c, d; (a v b), (-a v -b), (-a v c), (-a v d)) on Y9's path interface (a_0), (-a_j v a_(j+1));
'unsat' adds (-c_(r-1)) (so a_(r-1) = 1 forces c = 1: contradiction), 'sat' does not. r = 1 .. 5 rows, then a signed
global shuffle (seed 'aa13:kind:r'). c_j, d_j are twins: swapping them is an automorphism of the unsat instance except in
row r - 1 (where (-c) breaks it) and of the sat instance in every row.
Case split: all 4^r assignments of the twin variables (c_j, d_j). A symmetry-reduced certificate claims UNSAT by
  generators     signed variable permutations claimed to be automorphisms of the CNF
  representatives one case per orbit with its multiplicity (orbit size)
  refutations    per representative, a RUP refutation of the CNF plus the case's units
Checker (independent of the certificate producer):
  1 automorphism   every generator maps the clause set onto itself (checked clause by clause on the presentation)
  2 orbits         the orbit partition of the 4^r cases under the generated group, enumerated by BFS; every orbit must
                   contain exactly one claimed representative, each claimed multiplicity must equal its orbit's size,
                   and the multiplicities must sum to 4^r
  3 refutations    each representative's RUP trace checked by verify_certificate.check_rup on CNF + case units
Producer: the valid twin swaps as generators, the lexicographically least case per orbit, and RUP traces from V89 CDCL.
Controls: (A) the honest certificate on 'unsat'; (B) one orbit deleted; (C) an invalid generator added (negate c_0, not
an automorphism); (D) on 'sat', a false UNSAT certificate built with that invalid generator, whose orbits merge the
satisfying case (all twins true) with a refutable one; checked with and without step 1.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aa13_symmetry_cases
Written by Opus (Claude Opus 5.5) for todo.md task AA13.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import time

import experiments.claude_aa3_row_transposition as AA3
import experiments.claude_v89_fast_cdcl as V89

import sys
sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/aa13-symmetry-cases')


def instance(kind, r):
    v = AA3.var
    cl = [tuple(AA3.lit(t, j) for t in c) for j in range(r) for c in AA3.ROW]
    cl.append((v('a', 0),))
    cl += [(-v('a', j), v('a', j + 1)) for j in range(r - 1)]
    if kind == 'unsat':
        cl.append((-v('c', r - 1),))
    import random
    rng = random.Random(f'aa13:{kind}:{r}')
    vs = sorted({abs(l) for c in cl for l in c})
    new = list(range(1, len(vs) + 1))
    rng.shuffle(new)
    ren = {x: new[i] * (1 if rng.random() < 0.5 else -1) for i, x in enumerate(vs)}
    cnf = [tuple((1 if l > 0 else -1) * ren[abs(l)] for l in c) for c in cl]
    twins = [(ren[v('c', j)], ren[v('d', j)]) for j in range(r)]      # presentation literals of c_j, d_j
    return cnf, twins


def apply_perm(g, lit):
    return (1 if lit > 0 else -1) * g.get(abs(lit), abs(lit)) if abs(lit) in g or -abs(lit) in g or True else lit


def image(g, l):
    m = g.get(abs(l))
    if m is None:
        return l
    return m if l > 0 else -m


def is_automorphism(g, cset):
    return all(frozenset(image(g, l) for l in c) in cset for c in cset)


def case_lits(twins, case):
    return [l if bit else -l for (c, d), (bc, bd) in zip(twins, case) for l, bit in ((c, bc), (d, bd))]


def case_of(twins, lits):
    s = set(lits)
    return tuple((c in s, d in s) for c, d in twins)


def orbits(twins, gens):
    cases = list(product(product((False, True), repeat=2), repeat=len(twins)))
    seen, out = {}, []
    for c in cases:
        if c in seen:
            continue
        orb, todo = {c}, [c]
        while todo:
            x = todo.pop()
            for g in gens:
                y = case_of(twins, [image(g, l) for l in case_lits(twins, x)])
                if y not in orb:
                    orb.add(y)
                    todo.append(y)
        for y in orb:
            seen[y] = len(out)
        out.append(orb)
    return out, len(cases)


def produce(cnf, twins, gens):
    orbs, total = orbits(twins, gens)
    reps = []
    for orb in orbs:
        rep = min(orb)
        units = [(l,) for l in case_lits(twins, rep)]
        st, res = V89.cdcl([tuple(c) for c in cnf] + units, Counter())
        reps.append(dict(case=[list(x) for x in rep], multiplicity=len(orb), sat=st == 'SAT', proof=None if st == 'SAT' else [list(c) for c in res]))
    return dict(generators=[{str(k): v for k, v in g.items()} for g in gens], representatives=reps), total


def check(cnf, twins, cert, skip_automorphism=False):
    t0 = time.process_time()
    cset = {frozenset(c) for c in cnf}
    gens = [{int(k): v for k, v in g.items()} for g in cert['generators']]
    if not skip_automorphism and not all(is_automorphism(g, cset) for g in gens):
        return False, 'generator is not an automorphism', time.process_time() - t0
    orbs, total = orbits(twins, gens)
    reps = {tuple(tuple(x) for x in r['case']): r for r in cert['representatives']}
    if sum(r['multiplicity'] for r in cert['representatives']) != total:
        return False, f'multiplicities sum to {sum(r["multiplicity"] for r in cert["representatives"])}, not {total}', time.process_time() - t0
    for orb in orbs:
        here = [c for c in reps if c in orb]
        if len(here) != 1:
            return False, f'orbit of size {len(orb)} has {len(here)} representatives', time.process_time() - t0
        if reps[here[0]]['multiplicity'] != len(orb):
            return False, 'multiplicity differs from orbit size', time.process_time() - t0
    norm = VC.normalize([list(c) for c in cnf])
    for c, r in reps.items():
        if r['proof'] is None:
            return False, 'a representative is satisfiable', time.process_time() - t0
        ok, why = VC.check_rup(VC.normalize([list(x) for x in norm] + [[l] for l in case_lits(twins, c)]), r['proof'])
        if not ok:
            return False, f'refutation rejected: {why}', time.process_time() - t0
    return True, None, time.process_time() - t0


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for r in range(1, 6):
        cnf, twins = instance('unsat', r)
        cset = {frozenset(c) for c in cnf}
        swaps = [{abs(c): abs(d) * (1 if (c > 0) == (d > 0) else -1), abs(d): abs(c) * (1 if (c > 0) == (d > 0) else -1)} for c, d in twins]
        valid = [g for g in swaps if is_automorphism(g, cset)]
        cert, total = produce(cnf, twins, valid)
        res = {}
        res['A_honest'] = check(cnf, twins, cert)
        if len(cert['representatives']) > 1:
            cB = dict(cert, representatives=cert['representatives'][1:])
            res['B_orbit_deleted'] = check(cnf, twins, cB)
        c0 = twins[0][0]
        bad = {abs(c0): -abs(c0)}                                 # negate c_0: not an automorphism
        cC = dict(cert, generators=cert['generators'] + [{str(k): v for k, v in bad.items()}])
        res['C_invalid_generator'] = check(cnf, twins, cC)
        cnf_s, twins_s = instance('sat', r)
        cset_s = {frozenset(c) for c in cnf_s}
        swaps_s = [{abs(c): abs(d) * (1 if (c > 0) == (d > 0) else -1), abs(d): abs(c) * (1 if (c > 0) == (d > 0) else -1)} for c, d in twins_s]
        # false certificate: orbits under valid swaps plus 'negate c_j' for every row; representatives chosen refutable
        gens_f = swaps_s + [{abs(c): -abs(c)} for c, d in twins_s]
        orbs, total_s = orbits(twins_s, gens_f)
        reps, forged = [], True
        for orb in orbs:
            refutable = None
            for case in sorted(orb):
                st, res_ = V89.cdcl([tuple(c) for c in cnf_s] + [(l,) for l in case_lits(twins_s, case)], Counter())
                if st != 'SAT':
                    refutable = (case, res_)
                    break
            if refutable is None:
                forged = False
                break
            reps.append(dict(case=[list(x) for x in refutable[0]], multiplicity=len(orb), sat=False, proof=[list(c) for c in refutable[1]]))
        if forged:
            cF = dict(generators=[{str(k): v for k, v in g.items()} for g in gens_f], representatives=reps)
            res['D_false_unsat_full_check'] = check(cnf_s, twins_s, cF)
            res['D_false_unsat_without_step1'] = check(cnf_s, twins_s, cF, skip_automorphism=True)
        row = dict(r=r, cases=total, orbits=len(cert['representatives']), valid_generators=len(valid), twin_pairs=len(twins),
                   results={k: dict(accepted=v[0], reason=v[1], cpu=round(v[2], 4)) for k, v in res.items()}, false_cert_built=forged)
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
