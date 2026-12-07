"""F8: depth <= 2 backdoors to RENAMABLE Horn (and Krom) on the 61 misses (follow-up to R3).

Same inputs, frozen ordering, unit propagation and ten-second budget per arm
as claude_r3_backdoor_depth_two. The terminal test per connected component of
the residual is extended:
  * Krom (width <= 2): 2-SAT, model or implication contradiction (as R3);
  * renamable Horn (Lewis 1978): flip variables r_v such that every clause has
    at most one positive literal after renaming; for every clause and every
    pair of its literals a, b: not(pos(a)) or not(pos(b)), pos(l) = (l > 0) xor
    r_|l| -- a 2-CNF over r, solved by the same 2-SAT routine. If satisfiable,
    rename, take the Horn minimal model (or a Horn refutation by propagation)
    and rename back.
Arms: depth1 and depth2 with renamable-Horn terminals (decomposed), and
weak_sat (first SAT leaf within depth 2). Every SAT model is checked on all
original clauses; every UNSAT leaf is Z3-checked with its assumptions.

Run from the repository root: python3 -m experiments.claude_f8_renamable_horn
Written by Opus (Claude Opus 5.5) for todo.md task F8.
"""
from collections import Counter
import json
import time

import experiments.claude_r3_backdoor_depth_two as M
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import oracle, source_hash


def renaming(cnf):
    """Return the set of flipped variables making cnf Horn, or None."""
    vs = sorted({abs(l) for c in cnf for l in c})
    # "l is positive after renaming" as a literal over r: l > 0 -> -v (r_v false); l < 0 -> v (r_v true)
    lit = lambda l: -abs(l) if l > 0 else abs(l)
    clauses = []
    for c in cnf:
        for i in range(len(c)):
            for j in range(i + 1, len(c)):
                clauses.append((-lit(c[i]), -lit(c[j])))
    if not clauses:
        return set()
    model, _ = M.two_sat(clauses)
    if model is None:
        return None
    return {v for v in vs if model.get(v, False)}


def terminal(residual, decompose):
    parts = M.components(residual) if decompose else [residual]
    plan = []
    for part in parts:
        if all(len(c) <= 2 for c in part):
            plan.append(('krom', part, None))
            continue
        flips = renaming(part)
        if flips is None:
            return None
        plan.append(('rhorn', part, flips))
    model = {}
    for kind, part, flips in plan:
        if kind == 'krom':
            m, ref = M.two_sat(part)
            if m is None:
                return 'unsat', dict(kind='krom', variable=ref[0], forward=ref[1], backward=ref[2])
        else:
            renamed = [tuple(-l if abs(l) in flips else l for l in c) for c in part]
            m = M.horn_model(renamed)
            if m is None:
                return 'unsat', dict(kind='renamable_horn')
            m = {v: (not m.get(v, False)) if v in flips else m.get(v, False)
                 for v in {abs(l) for c in part for l in c}}
        model.update(m)
    return 'sat', model


def main():
    M.terminal = terminal                                # the R3 search calls M.terminal through leaf()
    rows, summary = [], Counter()
    for panel, i, sat, raw in M.load_inputs():
        cnf = R.physical_normalize(raw, Counter())
        F = M.Formula(cnf)
        row = dict(panel=panel, id=i, sat=sat, sha256=source_hash(cnf), variables=len(F.order))
        for arm, depth, weak in (('depth1', 1, False), ('depth2', 2, False), ('weak_sat', 2, True)):
            meter = Counter()
            t0 = time.process_time()
            verdict, ev = M.search(F, depth, True, t0 + M.BUDGET, meter, weak=weak)
            cpu = time.process_time() - t0
            if verdict == 'sat':
                assert sat and all(any(ev.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
            elif verdict == 'unsat':
                assert not sat
                for lf in ev:
                    assert not oracle(list(cnf) + [(l,) for l in lf['assumptions']])
            row[arm] = dict(verdict=verdict, cpu=round(cpu, 3), leaves=meter['leaves'])
            summary[f'{arm}|{verdict}'] += 1
            summary[f'{arm}|max_leaves'] = max(summary[f'{arm}|max_leaves'], meter['leaves'])
        rows.append(row)
        print(json.dumps(row), flush=True)
    print(json.dumps(dict(summary=dict(sorted(summary.items())), rows=rows), indent=1))


if __name__ == '__main__':
    main()
