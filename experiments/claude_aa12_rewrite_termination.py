"""AA12: can two sound rewrite routes alternate forever or repeatedly expand a subproblem?

Routes on their common domain (binary-only selector twins): matching_copy instances of measure_cnf_two_centers (holes
1..4; only M fires there, the copies are not twins) and protected_selectors of measure_cnf_occurrence_elimination
(twins 5, 7; both M and T fire), SAT seed [] and the UNSAT cube, as in research/claude-matching-cover.md and
research/claude-signed-twins.md:
  M  matching-cover rewrite (claude_matching_cover): a group of binary-only twins whose conflict graph is a biclique
     minus a matching is replaced by t = bc centres c_j with clauses (-a v c_j), a in A_j, and (-b v -c_j), b in B_j
     (explicit half-size cover); the centres are again binary-only variables
  T  signed-twin elimination (claude_signed_twins): a binary-only variable dominated by a signed twin is deleted with
     its clauses (F' subset of F)
Measure: mu = number of binary-only variables. T lowers mu by exactly 1. M replaces |group| binary-only variables by t
binary-only centres, so mu changes by t - |group|.
  guarded   M only if t < |group|: every step lowers mu by >= 1, so any alternation stops after <= mu_0 steps
  unguarded M whenever the group is recognised: after M, the centres form a group with the same conflict graph and
            t = |group|, so M applies again forever (a cycle up to renaming); measured for 5 rounds on the smallest input
Per input and schedule (5 seeded random alternations of the applicable steps): steps, mu after each step (checked to
decrease strictly), final verdict against the original's (V89), SAT reconstruction (the reduced model's values on the
variables shared with the original fixed as units, the original completed by V89 and checked against every clause),
UNSAT (the original refuted by V89 and the refutation RUP-checked; T alone needs no translation since F' is a subset of F).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aa12_rewrite_termination
Written by Opus (Claude Opus 5.5) for todo.md task AA12.
"""
from collections import Counter
import json
from pathlib import Path
import random
import time

import experiments.claude_matching_cover as MC
import experiments.claude_selector_conflicts as SC
import experiments.claude_signed_twins as ST
import experiments.claude_v89_fast_cdcl as V89
from experiments.measure_cnf_two_centers import matching_copy

import sys
sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/aa12-rewrite-termination')


def mu(cnf):
    return len(ST.binary_only(cnf))


def m_steps(cnf, guarded):
    out = []
    for group, nbhd in SC.groups(cnf):
        edges = SC.conflict_graph(nbhd)
        sh = MC.shape(edges)
        if sh is None:
            continue
        ls, rs, lu, ru, L, R = sh
        t = MC.formula(len(ls), len(lu), len(ru))
        if guarded and t >= len(group):
            continue
        cover = MC.explicit(ls, rs, lu, ru, t)
        oriented = {(l, r) for l in L for r in R if frozenset((l, r)) in edges}
        if not MC.covers_exactly(cover, oriented):
            continue
        out.append((group, cover, t))
    return out


def apply_m(cnf, group, cover):
    members = set(group)
    rest = [c for c in cnf if not members & {abs(l) for l in c}]
    top = max(abs(l) for c in cnf for l in c)
    new = []
    for j, (A, B) in enumerate(cover):
        c = top + 1 + j
        new += [tuple(sorted((-a, c), key=lambda l: (abs(l), l))) for a in A] + [tuple(sorted((-b, -c), key=lambda l: (abs(l), l))) for b in B]
    return SC.normalize(rest + new)


def t_steps(cnf):
    out = []
    for g in ST.twin_classes(cnf):
        (rep, rs), rest = g[0], g[1:]
        for y, ys in rest:
            if ST.dominated(cnf, y, rep, rs * ys):
                out.append(y)
                break
    return out


def run_schedule(cnf, rng, guarded, cap=200):
    trace, steps = [mu(cnf)], []
    for _ in range(cap):
        ms, ts = m_steps(cnf, guarded), t_steps(cnf)
        opts = [('M', x) for x in ms] + [('T', y) for y in ts]
        if not opts:
            break
        kind, x = rng.choice(opts)
        cnf = apply_m(cnf, x[0], x[1]) if kind == 'M' else ST.delete_variable(cnf, x)
        steps.append(kind)
        trace.append(mu(cnf))
    return cnf, steps, trace


def verdict(cnf):
    st, res = V89.cdcl([tuple(c) for c in cnf], Counter())
    return st, res


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    from experiments.measure_cnf_occurrence_elimination import protected_selectors
    insts = [('matching_copy', sat, holes, SC.normalize(matching_copy(seed, holes))) for sat, seed in ((True, []), (False, MC.CUBE)) for holes in (1, 2, 3, 4)]
    for sat, seed in ((True, []), (False, MC.CUBE)):
        for tw in (5, 7):
            raw = protected_selectors(seed, tw)
            insts.append(('protected_selectors', sat, tw, SC.normalize(raw if isinstance(raw, list) else raw[0])))
    for domain, sat, holes, orig in insts:
        if True:
            ov = {abs(l) for c in orig for l in c}
            st0, res0 = verdict(orig)
            for sch in range(5):
                t0 = time.process_time()
                red, steps, trace = run_schedule(orig, random.Random(f'aa12:{sat}:{holes}:{sch}'), guarded=True)
                cpu = time.process_time() - t0
                strict = all(b < a for a, b in zip(trace, trace[1:]))
                st1, res1 = verdict(red)
                rec = None
                if st1 == 'SAT':
                    shared = {v for v in ov if v in {abs(l) for c in red for l in c}}
                    units = [(v if res1.get(v) else -v,) for v in sorted(shared)]
                    st2, res2 = V89.cdcl([tuple(c) for c in orig] + units, Counter())
                    rec = st2 == 'SAT' and all(any(res2.get(abs(l), False) == (l > 0) for l in c) for c in orig)
                else:
                    ok, _ = VC.check_rup(VC.normalize([list(c) for c in orig]), [list(c) for c in res0]) if st0 == 'UNSAT' else (False, None)
                    rec = ok
                rows.append(dict(domain=domain, sat=sat, size=holes, schedule=sch, clauses=len(orig), reduced_clauses=len(red), steps=len(steps),
                                 step_kinds=dict(Counter(steps)), mu0=trace[0], mu_final=trace[-1], strictly_decreasing=strict,
                                 bound_ok=len(steps) <= trace[0], verdict_same=(st0 == st1), truth=st0, reconstruction_checked=rec, cpu=round(cpu, 3)))
                print(json.dumps(rows[-1]), flush=True)
    # unguarded: M re-fires on its own centres on the smallest input
    small = SC.normalize(matching_copy([], 1))
    cyc, cnf = [], small
    for r in range(5):
        ms = m_steps(cnf, guarded=False)
        g = next(((group, cover, t) for group, cover, t in ms if len(group) <= 8 or r == 0), None) if ms else None
        if g is None:
            cyc.append(dict(round=r, applied=False))
            break
        before_edges = SC.conflict_graph(dict(SC.groups(cnf))[g[0][0]] if False else {y: n for grp, nb in SC.groups(cnf) if grp == g[0] for y, n in nb.items()})
        cnf = apply_m(cnf, g[0], g[1])
        cyc.append(dict(round=r, applied=True, group_size=len(g[0]), centres=g[2], mu=mu(cnf), clauses=len(cnf), conflict_edges=len(before_edges)))
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, unguarded_cycle=cyc), indent=1))
    print(json.dumps(cyc, indent=1))


if __name__ == '__main__':
    main()
