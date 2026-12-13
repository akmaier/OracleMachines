"""Y9: correspondence under ambiguous rows: two equally cheap local matches, only one extends at the interface.

Template with r rows. Row j has role variables a_j, b_j and the row clauses (a_j v b_j), (-a_j v -b_j). Under the
presentation's sign flips this xor gadget has 4 local matches to the template (swap a and b, negate both), all with
equal local clause images, so the rows are locally indistinguishable (ambiguity a = 4 per row; counted per row). Rows are joined at a shared interface:
  asym      (a_0), (-a_j v a_(j+1)) for j < r - 1: only one match per row extends (the model is a_j = 1 for all j)
  asym_un   asym plus (-a_(r-1)): UNSAT; the refutation is the chain of unit resolutions
  sym       (a_0 v b_0), (-a_j v a_(j+1) v b_(j+1)), (-b_j v a_(j+1) v b_(j+1)): symmetric, so both matches of every
            row extend (a control where ambiguity is harmless)
Presentation (map withheld from the matchers): per row a hidden swap a_j <-> b_j, then a random relabelling of all
variables, random signs and a clause shuffle (seed 'y9:variant:r:s').
Matchers, both must output a role map (template variable -> literal of the presentation), then a transported
original-clause model (SAT) or a transported RUP refutation (UNSAT) checked against the presentation's clauses:
  naive        recognise rows locally (variable pairs carrying two complementary binary clauses), order them along
               the interface path (both directions), then try every combination of local matches until the
               transported witness checks; worst case 2 a^r checks
  propagate    the same rows and order; fix row 0 by the interface unit (asym), then fix each next row by the
               interface clause it shares with the fixed one, backtracking over a row's candidates when the next row
               has none (a first version without backtracking failed on 4 / 18 symmetric chains: a negate-both match of
               row 0 does not occur in the interface); work counted in local decisions and witness checks
Comparator: V89 CDCL on the presentation (these chains are easy for unit propagation; reported for honesty).
Sizes r = 4, 8, 12, 16, 20, 24, three seeds; the naive matcher stops at 10 s CPU.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y9_ambiguous_rows
Written by Opus (Claude Opus 5.5) for todo.md task Y9.
"""
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v89_fast_cdcl as V89

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/y9-ambiguous-rows')
RS = (4, 8, 12, 16, 20, 24)
SEEDS = 3
NAIVE_CAP = 10.0


def template(variant, r):
    a = lambda j: 2 * j + 1
    b = lambda j: 2 * j + 2
    rows = [(a(j), b(j)) for j in range(r)]
    cl = [c for j in range(r) for c in ((a(j), b(j)), (-a(j), -b(j)))]
    if variant in ('asym', 'asym_un'):
        cl += [(a(0),)] + [(-a(j), a(j + 1)) for j in range(r - 1)]
        if variant == 'asym_un':
            cl.append((-a(r - 1),))
    else:
        cl += [(a(0), b(0))] + [(-x, a(j + 1), b(j + 1)) for j in range(r - 1) for x in (a(j), b(j))]
    return rows, cl


def present(cl, rows, seed):
    rng = random.Random(seed)
    swap = {}
    for a, b in rows:
        if rng.random() < 0.5:
            swap[a], swap[b] = b, a
    vs = sorted({abs(l) for c in cl for l in c})
    perm = dict(zip(vs, rng.sample(vs, len(vs))))
    sign = {v: rng.choice((1, -1)) for v in vs}
    f = lambda l: (1 if l > 0 else -1) * sign[swap.get(abs(l), abs(l))] * perm[swap.get(abs(l), abs(l))]
    out = [tuple(f(l) for l in c) for c in cl]
    rng.shuffle(out)
    return out


def local_rows(cnf):
    """Rows are the variable pairs {x, y} carrying two complementary binary clauses (an exactly-one / xor pair)."""
    two = defaultdict(set)
    for c in cnf:
        if len(c) == 2:
            two[frozenset(abs(l) for l in c)].add(frozenset(c))
    return [tuple(sorted(pair)) for pair, cs in two.items() if any(frozenset(-l for l in c) in cs for c in cs)]


def candidates(cnf_set, pair):
    """Every local match of the template row ((a v b), (-a v -b)) onto this pair: role literals (A, B) with both
    images present. The xor gadget has 4 (swap x and y, and negate both)."""
    x, y = pair
    out = []
    for A in (x, -x, y, -y):
        for B in ((y, -y) if abs(A) == x else (x, -x)):
            if frozenset((A, B)) in cnf_set and frozenset((-A, -B)) in cnf_set:
                out.append((A, B))
    return out


def chains(cnf, rows):
    """The row order along the interface: the rows form a path; returns both directions (template row 0 at either end)."""
    of = {}
    for i, (x, y) in enumerate(rows):
        of[x] = of[y] = i
    nbr = defaultdict(set)
    for c in cnf:
        rs = {of[abs(l)] for l in c if abs(l) in of}
        if len(rs) == 2:
            u, v = rs
            nbr[u].add(v)
            nbr[v].add(u)
    ends = [i for i in range(len(rows)) if len(nbr[i]) <= 1] or [0]
    out = []
    for st in ends[:2]:
        order, seen = [st], {st}
        while len(order) < len(rows):
            order.append(next(v for v in nbr[order[-1]] if v not in seen))
            seen.add(order[-1])
        out.append([rows[i] for i in order])
    return out


def witness_check(cnf, role, r, unsat):
    """role: template variable -> presentation literal. Transport the template witness (a_j = 1, b_j = 0; or the unit
    chain a_0, a_1, ..., empty clause) and check it against every clause of the presentation."""
    mp = lambda l: role[abs(l)] if l > 0 else -role[abs(l)]
    if not unsat:
        model = {}
        for j in range(r):
            A, B = mp(2 * j + 1), mp(-(2 * j + 2))
            model[abs(A)], model[abs(B)] = A > 0, B > 0
        return all(any(model.get(abs(l)) == (l > 0) for l in c) for c in cnf)
    proof = [[mp(2 * j + 1)] for j in range(r)] + [[]]
    ok, _ = VC.check_rup(VC.normalize([list(c) for c in cnf]), proof)
    return ok


def role_map(order, picks):
    role = {}
    for j, (A, B) in enumerate(picks):
        role[2 * j + 1], role[2 * j + 2] = A, B
    return role


def naive(cnf, r, unsat):
    t0 = time.process_time()
    cs = {frozenset(c) for c in cnf}
    checks = 0
    for order in chains(cnf, local_rows(cnf)):
        cands = [candidates(cs, pair) for pair in order]
        for picks in product(*cands):
            checks += 1
            if witness_check(cnf, role_map(order, picks), r, unsat):
                return dict(result='certified', checks=checks, matches_per_row=len(cands[0]), cpu=round(time.process_time() - t0, 4))
            if time.process_time() - t0 > NAIVE_CAP:
                return dict(result='timeout', checks=checks, matches_per_row=len(cands[0]), cpu=round(time.process_time() - t0, 4))
    return dict(result='no match', checks=checks, cpu=round(time.process_time() - t0, 4))


def propagate(cnf, r, unsat):
    """Fix row 0 by the interface start (a unit if there is one), then each next row by the interface clause it shares
    with the fixed previous row, backtracking over a row's candidates when the next row has none (needed when row 0 has
    no unit: in the symmetric chain only the matches whose literals occur in the interface extend); one witness check
    per completed assignment. Work is counted in local decisions."""
    t0 = time.process_time()
    cs = {frozenset(c) for c in cnf}
    st = dict(decisions=0, checks=0)

    def ext(order, picks, j):
        if j == len(order):
            st['checks'] += 1
            return witness_check(cnf, role_map(order, picks), r, unsat)
        cands = candidates(cs, order[j])
        if j == 0:
            unit = next((c[0] for c in cnf if len(c) == 1 and abs(c[0]) in order[0]), None)
            good = [ab for ab in cands if unit is None or ab[0] == unit]
        else:
            pa, pb = picks[-1]
            good = [ab for ab in cands if frozenset((-pa, ab[0])) in cs                    # asym interface (-a_(j-1) v a_j)
                    or (frozenset((-pa, ab[0], ab[1])) in cs and frozenset((-pb, ab[0], ab[1])) in cs)]   # sym interface
        for ab in good:
            st['decisions'] += 1
            if ext(order, picks + [ab], j + 1):
                return True
        return False
    for order in chains(cnf, local_rows(cnf)):
        if ext(order, [], 0):
            return dict(result='certified', cpu=round(time.process_time() - t0, 4), **st)
    return dict(result='no match', cpu=round(time.process_time() - t0, 4), **st)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows_out = []
    for variant in ('asym', 'asym_un', 'sym'):
        for r in RS:
            for s in range(SEEDS):
                rows, cl = template(variant, r)
                cnf = present(cl, rows, f'y9:{variant}:{r}:{s}')
                unsat = variant == 'asym_un'
                loc = local_rows(cnf)
                t0 = time.process_time()
                st, _ = V89.cdcl(cnf, Counter())
                cd = round(time.process_time() - t0, 4)
                csx = {frozenset(c) for c in cnf}
                row = dict(variant=variant, r=r, seed=s, clauses=len(cnf), local_rows=len(loc),
                           local_matches_per_row=sorted({len(candidates(csx, p)) for p in loc}),
                           naive=naive(cnf, r, unsat), propagate=propagate(cnf, r, unsat), cdcl=dict(status=st, cpu=cd))
                rows_out.append(row)
                print(json.dumps(dict(v=variant, r=r, s=s, naive=row['naive'], prop=row['propagate'], cdcl=row['cdcl'])), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows_out), indent=1))


if __name__ == '__main__':
    main()
