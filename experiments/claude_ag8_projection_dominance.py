"""AG8: projection-aware local dominance for SAT -- which preservation does the rule need, and does it help direct search?

Rule (SAT form of the local dominance in Kutzkov's Max-SAT pruning): x = 1 dominates x = 0 in F iff for every clause
C = (-x v R) of F, the conjunction  not R  and  AND over D = (x v Q) in F of Q  is unsatisfiable over the neighbours
(exactly: no neighbour assignment falsifies a clause through x = 1 without falsifying one through x = 0). Symmetric for
x = 0. Fixing x to a dominant value maps every model with the other value to a model (flip x), so:
  one model / satisfiability       preserved (F SAT iff F[x := b] SAT)
  all models                       NOT preserved (the flipped models are dropped)
  projection onto a set I          preserved iff x is not in I (the flip changes only x)
  substitution into a context C    sound when vars(C) and F meet only in I and x is not in I (then the dominance
                                   condition holds in F and C unchanged, since every clause with x is F's)
Projection-aware rule: fix x only if x is outside the interface I; the naive rule fixes any dominant x.
Exhaustive check (small interfaces): fragments F over variables {1, 2, 3} built from the 18 width-1 / width-2 clauses
-- every fragment of <= 4 clauses (4,048) plus 20,000 random larger ones per (rule, interface) -- and every interface I
of size 1 or 2 (all six); for each rule, the projection of the models onto I before and after fixing (to fixpoint) is
compared on every fragment, and the substitution claim 'F ~ F_reduced in every context over I' is tested directly on all
contexts made of width <= 2 clauses over I for the first 3,000 fragments where the rule fires (and until a
counterexample is found once the projection has changed). A claim counts as true only with zero counterexamples; the
first counterexample is stored for each false claim.
Panel (direct SAT search, I = {} so the rule is sound for satisfiability): AG1's 41 complement sources and 100 random
W6 sources (seed 'ag8:w6'); arms 'cdcl' (V89 on the source) and 'dom+cdcl' (dominance to fixpoint, neighbourhoods of
<= 12 variables, then V89 on the reduced formula), one 10 s CPU slice each. A SAT verdict counts only if the lifted
model satisfies the original bytes (verify_model); an UNSAT verdict of the reduced formula is reported but NOT counted,
since dominance steps are not RUP and our verifiers check RUP only.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ag8_projection_dominance W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task AG8.
"""
from itertools import combinations, product
import json
from multiprocessing import Pool
import os
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/ag8-projection-dominance')


def satisfiable(clauses, vs):
    vs = sorted(vs)
    for bits in product((False, True), repeat=len(vs)):
        a = dict(zip(vs, bits))
        if all(any(a.get(abs(l), False) == (l > 0) for l in c) for c in clauses):
            return True
    return False


def dominant(cnf, x, b, max_nb=12):
    """True iff x = b dominates x = not b (exact check over the neighbours; None if the neighbourhood is too large)."""
    lit = x if b else -x
    against = [tuple(l for l in c if l != -lit) for c in cnf if -lit in c]          # C = (-lit v R): R
    support = [tuple(l for l in c if l != lit) for c in cnf if lit in c]            # D = (lit v Q): Q
    nb = {abs(l) for c in against + support for l in c}
    if len(nb) > max_nb:
        return None
    for R in against:
        # not R and all Q: R's literals all false, every Q true
        cl = [(-l,) for l in R] + [Q for Q in support]
        if any(len(Q) == 0 for Q in support):
            continue                                       # an empty Q (unit clause lit) makes 'all Q' false
        if satisfiable(cl, {abs(l) for c in cl for l in c}):
            return False
    return True


def reduce(cnf, protect=frozenset(), max_nb=12):
    """Fix dominant variables outside `protect` to fixpoint; returns (reduced cnf, fixed assignment)."""
    cnf = [tuple(c) for c in cnf]
    fixed = {}
    changed = True
    while changed:
        changed = False
        for x in sorted({abs(l) for c in cnf for l in c} - set(protect)):
            for b in (True, False):
                if dominant(cnf, x, b, max_nb):
                    fixed[x] = b
                    lit = x if b else -x
                    cnf = [tuple(l for l in c if l != -lit) for c in cnf if lit not in c]
                    changed = True
                    break
            if changed:
                break
    return cnf, fixed


def projection(cnf, vs, I):
    out = set()
    for bits in product((False, True), repeat=len(vs)):
        a = dict(zip(vs, bits))
        if all(any(a.get(abs(l), False) == (l > 0) for l in c) for c in cnf):
            out.add(tuple(a[i] for i in I))
    return out


def exhaustive():
    V = (1, 2, 3)
    lits = [v * s for v in V for s in (1, -1)]
    clauses = [(l,) for l in lits] + [(a, b) for a, b in combinations(lits, 2) if abs(a) != abs(b)]
    assert len(clauses) == 18
    res = {}
    for rule in ('projection_aware', 'naive'):
        for k in (1, 2):
            for I in combinations(V, k):
                ctx_clauses = [(l,) for v in I for l in (v, -v)] + ([(a, b) for a, b in combinations([v * s for v in I for s in (1, -1)], 2) if abs(a) != abs(b)] if k == 2 else [])
                contexts = [[c for j, c in enumerate(ctx_clauses) if m >> j & 1] for m in range(1 << len(ctx_clauses))]
                key = f'{rule}:I={list(I)}'
                proj_bad = subst_bad = sat_bad = fired = 0
                first = {}
                small = [m for m in range(1 << 18) if bin(m).count('1') <= 4]                # every fragment of <= 4 clauses
                rng = random.Random(f'ag8:frag:{key}')
                large = [m for m in (rng.getrandbits(18) for _ in range(20000)) if bin(m).count('1') > 4]
                for m in small + large:
                    F = [clauses[j] for j in range(18) if m >> j & 1]
                    red, fx = reduce(F, frozenset(I) if rule == 'projection_aware' else frozenset())
                    if not fx:
                        continue
                    fired += 1
                    full = [c for c in F]
                    redc = red + [((v if b else -v),) for v, b in fx.items()]          # the reduced fragment with the fixings
                    if projection(full, V, I) != projection(redc, V, I):
                        proj_bad += 1
                        first.setdefault('projection', dict(F=F, fixed=fx))
                    if satisfiable(full, V) != satisfiable(redc, V):
                        sat_bad += 1
                        first.setdefault('satisfiability', dict(F=F, fixed=fx))
                    for C in (contexts if fired <= 3000 or proj_bad and 'substitution' not in first else ()):
                        if satisfiable(full + C, V) != satisfiable(redc + C, V):
                            subst_bad += 1
                            first.setdefault('substitution', dict(F=F, fixed=fx, context=C))
                            break
                res[key] = dict(fragments_where_rule_fired=fired, satisfiability_changed=sat_bad, projection_changed=proj_bad,
                                some_context_distinguishes=subst_bad, contexts=len(contexts), first_counterexamples=first)
                print(key, {k2: v for k2, v in res[key].items() if k2 != 'first_counterexamples'}, flush=True)
    return res


def panel_one(item):
    sid, path, truth = item
    import resource
    sys.path.insert(0, 'verifier')
    from collections import Counter
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import verify_model as VM
    raw = Path(path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    row = dict(id=sid, truth=truth)
    for arm in ('cdcl', 'dom+cdcl'):
        t0 = time.process_time()

        def go():
            if arm == 'cdcl':
                st, out = V89.cdcl([list(c) for c in cnf], Counter())
                return st, out, {}
            red, fx = reduce(cnf)
            if any(len(c) == 0 for c in red):
                return 'UNSAT', None, fx
            st, out = V89.cdcl([list(c) for c in red], Counter()) if red else ('SAT', {})
            return st, out, fx
        try:
            res = V93.run_slice(go, 10.0)
        except (V93.Slice, TimeoutError):
            res = None
        cpu = round(time.process_time() - t0, 3)
        if res is None:
            row[arm] = dict(result='timeout', cpu=cpu)
            continue
        st, out, fx = res
        r = dict(result=st, cpu=cpu, fixed=len(fx))
        if st == 'SAT':
            model = {abs(l): False for c in cnf for l in c}
            model.update({v: b for v, b in (out or {}).items()})
            model.update(fx)
            r['checked'] = all(any(model.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
        else:
            r['checked'] = None                 # UNSAT of the reduced formula: not RUP-certifiable here
        row[arm] = r
    return row


def main(w6, work):
    OUT.mkdir(parents=True, exist_ok=True)
    ex = exhaustive()
    audit = json.load(open('experiments/results/cnf-opus-dec16-noon/audit.json'))['partition']['w6_unresolved']
    srcs = {s['id']: s for s in json.loads((Path(w6) / 'sources.json').read_text())}
    ids = [u['id'] for u in audit]
    rest = sorted(set(srcs) - set(ids))
    ids += random.Random('ag8:w6').sample(rest, 100)
    load0 = os.getloadavg()
    with Pool(3, maxtasksperchild=1) as pool:
        rows = pool.map(panel_one, [(i, str(Path(w6) / 'src' / f'{i}.cnf'), srcs[i]['truth']) for i in ids])
    ok = lambda r, a: r[a]['result'] == 'SAT' and r[a].get('checked')
    s = dict(exhaustive={k: {k2: v for k2, v in r.items() if k2 != 'first_counterexamples'} for k, r in ex.items()},
             panel=dict(n=len(rows), rule_fired=sum(1 for r in rows if r['dom+cdcl'].get('fixed')),
                        fixed_vars=sorted(r['dom+cdcl'].get('fixed', 0) for r in rows if r['dom+cdcl'].get('fixed')),
                        checked_sat={a: sum(ok(r, a) for r in rows) for a in ('cdcl', 'dom+cdcl')},
                        unsat_reported={a: sum(r[a]['result'] == 'UNSAT' for r in rows) for a in ('cdcl', 'dom+cdcl')},
                        sat_gains=[r['id'] for r in rows if ok(r, 'dom+cdcl') and not ok(r, 'cdcl')],
                        sat_losses=[r['id'] for r in rows if ok(r, 'cdcl') and not ok(r, 'dom+cdcl')],
                        model_rejected=[r['id'] for r in rows if r['dom+cdcl']['result'] == 'SAT' and not r['dom+cdcl'].get('checked')],
                        wrong=[(r['id'], a) for r in rows for a in ('cdcl', 'dom+cdcl') if r[a]['result'] in ('SAT', 'UNSAT') and r['truth'] is not None and (r[a]['result'] == 'SAT') != r['truth']]),
             load=[load0, os.getloadavg()])
    (OUT / 'exhaustive.json').write_text(json.dumps(ex, indent=1))
    (OUT / 'panel.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:3])
