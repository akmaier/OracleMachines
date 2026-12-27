"""H28-01: when can an original carry a witness that is invariant under all its signed symmetries?

For every clause set F over variables 1..n (n <= 2 exhaustively, every variable occurring, no tautologies),
computes the group Aut(F) of signed renamings preserving F and:
  SAT    the models fixed by Aut(F) (invariant witnesses), checked against the literal-orbit criterion and
         against the models of F plus the equalities l = g(l) for generators g; and the Aut(F)-orbits on
         models (invariant witness classes, which always exist);
  UNSAT  whether a linear RUP refutation made only of Aut(F)-fixed clauses exists (fixed-clause closure),
         and an Aut(F)-invariant layered refutation (each layer a union of orbits), checked by check_rup.
Also the orbit-of-originals construction s(gF) = g.w for the smallest examples and the positive controls,
and the star F_n of the 00:00 review for n = 2..5.

Construction only; nothing archived is read, nothing is solved or timed.
Writes experiments/results/h28-01-selection/selection.json.
"""
import itertools
import json
import sys
from pathlib import Path

from verifier.verify_certificate import check_rup, normalize
from experiments.claude_g27_01_types import UP

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/h28-01-selection'


def group(n):
    """All signed renamings of 1..n as tuples g with g[v-1] the image literal of v."""
    out = []
    for perm in itertools.permutations(range(1, n + 1)):
        for signs in itertools.product((1, -1), repeat=n):
            out.append(tuple(s * p for s, p in zip(signs, perm)))
    return out


def lit(g, l):
    return g[abs(l) - 1] if l > 0 else -g[abs(l) - 1]


def act_clause(g, c):
    return frozenset(lit(g, l) for l in c)


def act(g, F):
    return frozenset(act_clause(g, c) for c in F)


def compose(g, h):
    """(g o h)(v) = g(h(v))."""
    return tuple(lit(g, l) for l in h)


def key(F):
    return sorted(sorted(c, key=lambda l: (abs(l), l)) for c in F)


def aut(F, n, G):
    return [g for g in G if act(g, F) == F]


def models(F, n):
    out = []
    for bits in itertools.product((1, -1), repeat=n):
        T = frozenset(b * v for b, v in zip(bits, range(1, n + 1)))
        if all(c & T for c in F):
            out.append(T)
    return out


def orbits(items, H, op):
    seen, out = set(), []
    for x in items:
        if x in seen:
            continue
        orb = {op(g, x) for g in H}
        seen |= orb
        out.append(orb)
    return out


def literal_criterion(H, n):
    """A fixed full assignment exists iff no literal shares its H-orbit with its negation."""
    for v in range(1, n + 1):
        if -v in {lit(g, v) for g in H}:
            return False, v
    return True, None


def equality_formula(F, H, n):
    """F plus l <-> g(l) for every g in H and every variable l, as clauses; its models are the fixed models."""
    eq = set()
    for g in H:
        for v in range(1, n + 1):
            w = lit(g, v)
            if w != v:
                eq.add(frozenset((-v, w)))
                eq.add(frozenset((v, -w)))
    return F | frozenset(c for c in eq if not any(-l in c for l in c))


def rup(base, c):
    _, _, conflict = UP([list(x) for x in base]).run([-l for l in c])
    return conflict is not None


def fixed_clauses(H, n):
    """Non-tautological clauses over 1..n fixed by every g in H, including the empty clause."""
    lits = [l for v in range(1, n + 1) for l in (v, -v)]
    out = []
    for k in range(0, n + 1):
        for vs in itertools.combinations(range(1, n + 1), k):
            for signs in itertools.product((1, -1), repeat=k):
                c = frozenset(s * v for s, v in zip(signs, vs))
                if all(act_clause(g, c) == c for g in H):
                    out.append(c)
    assert all(l in lits for c in out for l in c)
    return out


def fixed_proof(F, H, n):
    """Greedy closure over Aut-fixed clauses (RUP is monotone, so the closure is order independent)."""
    cand = sorted(fixed_clauses(H, n), key=lambda c: (len(c), sorted(c)))
    derived, have = [], set(F)
    changed = True
    while changed:
        changed = False
        if rup(have, frozenset()):
            return derived + [frozenset()]
        for c in cand:
            if c and c not in have and rup(have, c):
                derived.append(c)
                have.add(c)
                changed = True
    return None


def any_proof(F, n):
    """Some linear RUP refutation, by closure over all non-tautological clauses (tiny n only)."""
    cand = []
    for k in range(1, n + 1):
        for vs in itertools.combinations(range(1, n + 1), k):
            for signs in itertools.product((1, -1), repeat=k):
                cand.append(frozenset(s * v for s, v in zip(signs, vs)))
    derived, have = [], set(F)
    while not rup(have, frozenset()):
        c = next(c for c in cand if c not in have and rup(have, c))
        derived.append(c)
        have.add(c)
    return derived + [frozenset()]


def layered(proof, H):
    """Layer i is the H-orbit of lemma i; every lemma of layer i is RUP from F and earlier layers."""
    layers = []
    for c in proof:
        orb = {act_clause(g, c) for g in H}
        layers.append(sorted((sorted(x, key=lambda l: (abs(l), l)) for x in orb), key=lambda x: (len(x), x)))
    return layers


def accepts(F, proof):
    return check_rup(normalize([sorted(c) for c in F]), [list(c) for c in proof])[0]


def selection_on_orbit(F, w, n, G, op):
    """Try s(gF) = g.w on the orbit of F; return (well_defined, orbit_size, equivariant)."""
    s = {}
    ok = True
    for g in G:
        gF = act(g, F)
        gw = op(g, w)
        if gF in s and s[gF] != gw:
            ok = False
        s.setdefault(gF, gw)
    eq = ok and all(s[act(h, gF)] == op(h, s[gF]) for gF in list(s) for h in G)
    return ok, len(s), eq


def act_model(g, T):
    return frozenset(lit(g, l) for l in T)


def act_proof(g, P):
    return tuple(act_clause(g, c) for c in P)


def all_formulas(n, max_clauses=None):
    cls = []
    for k in range(1, n + 1):
        for vs in itertools.combinations(range(1, n + 1), k):
            for signs in itertools.product((1, -1), repeat=k):
                cls.append(frozenset(s * v for s, v in zip(signs, vs)))
    for r in range(1, (max_clauses or len(cls)) + 1):
        for sub in itertools.combinations(cls, r):
            F = frozenset(sub)
            if {abs(l) for c in F for l in c} == set(range(1, n + 1)):
                yield F


def survey(n):
    G = group(n)
    rows = []
    for F in all_formulas(n):
        H = aut(F, n, G)
        M = models(F, n)
        row = dict(F=key(F), vars=n, clauses=len(F), literals=sum(len(c) for c in F), aut=len(H))
        if M:
            fixed = [T for T in M if all(act_model(g, T) == T for g in H)]
            crit, bad = literal_criterion(H, n)
            eqm = models(equality_formula(F, H, n), n)
            assert set(eqm) == set(fixed)
            assert crit or not fixed
            row.update(label='SAT', models=len(M), fixed_models=len(fixed),
                       model_orbits=len(orbits(M, H, act_model)), literal_criterion=crit, flipped_variable=bad)
        else:
            fp = fixed_proof(F, H, n)
            ap = any_proof(F, n)
            assert accepts(F, ap)
            lay = layered(ap, H)
            flat = [c for layer in lay for c in layer]
            lay_ok = accepts(F, flat) and all(
                {act_clause(g, frozenset(c)) for c in layer for g in H} == {frozenset(c) for c in layer} for layer in lay)
            row.update(label='UNSAT', up_refutes=rup(F, frozenset()),
                       fixed_linear_proof=None if fp is None else [sorted(c) for c in fp],
                       fixed_linear_accepted=None if fp is None else accepts(F, fp),
                       layered_proof=lay, layered_invariant_and_accepted=lay_ok)
        rows.append(row)
    return rows


def criterion_gap(n, max_clauses):
    """SAT formulas where no literal is conjugate to its negation, yet no model is fixed."""
    G = group(n)
    count, found = 0, []
    for F in all_formulas(n, max_clauses):
        H = aut(F, n, G)
        if len(H) == 1:
            continue
        M = models(F, n)
        if not M or not literal_criterion(H, n)[0]:
            continue
        count += 1
        if not any(all(act_model(g, T) == T for g in H) for T in M):
            found.append(dict(F=key(F), clauses=len(F), literals=sum(len(c) for c in F), aut=len(H),
                              models=[sorted(T, key=abs) for T in M]))
    found.sort(key=lambda r: (r['clauses'], r['literals'], r['F']))
    return dict(vars=n, max_clauses=max_clauses, sat_symmetric_criterion_holds=count, without_fixed_model=len(found),
                smallest=found[:3])


def size(r):
    return (r['vars'], r['clauses'], r['literals'], r['F'])


def star(n):
    G = group(n + 1)
    F = frozenset(frozenset((1, i)) for i in range(2, n + 2))
    H = aut(F, n + 1, G)
    M = models(F, n + 1)
    fixed = [T for T in M if all(act_model(g, T) == T for g in H)]
    return dict(n=n, aut=len(H), models=len(M), model_orbits=len(orbits(M, H, act_model)),
                fixed_models=sorted(sorted(T, key=abs) for T in fixed))


def main():
    rows = survey(1) + survey(2)
    sat = [r for r in rows if r['label'] == 'SAT']
    uns = [r for r in rows if r['label'] == 'UNSAT']
    no_fixed_model = sorted((r for r in sat if r['fixed_models'] == 0), key=size)
    no_fixed_proof = sorted((r for r in uns if r['fixed_linear_proof'] is None), key=size)
    G2 = group(2)

    def orbit_check(Fk, w, op):
        F = frozenset(frozenset(c) for c in Fk)
        return dict(zip(('well_defined', 'orbit_size', 'equivariant'), selection_on_orbit(F, w, 2, G2, op)))

    ex_sat = no_fixed_model[0]
    Fs = frozenset(frozenset(c) for c in ex_sat['F'])
    Ms = models(Fs, 2)
    ex_sat_orbit = [orbit_check(ex_sat['F'], T, act_model) for T in Ms]
    pos_sat = sorted((r for r in sat if r['fixed_models'] and r['aut'] > 1), key=size)[0]
    Fp = frozenset(frozenset(c) for c in pos_sat['F'])
    Hp = aut(Fp, 2, G2)
    wp = next(T for T in models(Fp, 2) if all(act_model(g, T) == T for g in Hp))
    ex_uns = no_fixed_proof[0]
    Fu = frozenset(frozenset(c) for c in ex_uns['F'])
    pu = any_proof(Fu, 2)
    ex_uns_orbit = orbit_check(ex_uns['F'], tuple(pu), act_proof)
    Hs, Hu = aut(Fs, 2, G2), aut(Fu, 2, G2)
    class_sat = orbit_check(ex_sat['F'], frozenset(act_model(g, Ms[0]) for g in Hs),
                            lambda g, S: frozenset(act_model(g, T) for T in S))
    class_uns = orbit_check(ex_uns['F'], frozenset(act_proof(g, tuple(pu)) for g in Hu),
                            lambda g, S: frozenset(act_proof(g, P) for P in S))
    pos_uns = sorted((r for r in uns if r['fixed_linear_proof'] is not None and r['aut'] > 1), key=size)[0]
    res = dict(
        counts=dict(formulas=len(rows), sat=len(sat), unsat=len(uns),
                    sat_without_fixed_model=len(no_fixed_model),
                    sat_literal_criterion_fails=sum(not r['literal_criterion'] for r in sat),
                    sat_criterion_holds_but_no_fixed_model=sum(r['literal_criterion'] and not r['fixed_models'] for r in sat),
                    unsat_without_fixed_linear_proof=len(no_fixed_proof),
                    unsat_up_refuted=sum(r['up_refutes'] for r in uns),
                    unsat_layered_ok=sum(r['layered_invariant_and_accepted'] for r in uns)),
        smallest_sat_without_fixed_model=dict(row=ex_sat, models=[sorted(T, key=abs) for T in Ms],
                                              orbit_selection=ex_sat_orbit, class_selection=class_sat),
        sat_positive_control=dict(row=pos_sat, witness=sorted(wp, key=abs),
                                  orbit_selection=orbit_check(pos_sat['F'], wp, act_model)),
        smallest_unsat_without_fixed_linear_proof=dict(row=ex_uns, proof=[sorted(c) for c in pu],
                                                       orbit_selection=ex_uns_orbit, class_selection=class_uns,
                                                       empty_alone_accepted=accepts(Fu, [frozenset()])),
        unsat_positive_control=dict(row=pos_uns),
        star=[star(n) for n in range(2, 6)],
        criterion_gap=criterion_gap(3, 4),
        sat_without_fixed_model=[r['F'] for r in no_fixed_model],
        unsat_without_fixed_linear_proof=[r['F'] for r in no_fixed_proof],
    )
    for k, v in res.items():
        print(k, json.dumps(v)[:300], flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'selection.json').write_text(json.dumps(res, indent=1, sort_keys=True) + '\n')
    ok = (not any(o['well_defined'] for o in ex_sat_orbit)
          and res['sat_positive_control']['orbit_selection']['equivariant']
          and not ex_uns_orbit['well_defined'] and class_sat['equivariant'] and class_uns['equivariant']
          and res['counts']['unsat_layered_ok'] == len(uns)
          and all(r['fixed_linear_accepted'] for r in uns if r['fixed_linear_proof'] is not None)
          and all(s['model_orbits'] == s['n'] + 2 and len(s['fixed_models']) == 3 for s in res['star']))
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
