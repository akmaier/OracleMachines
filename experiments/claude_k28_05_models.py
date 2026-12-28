"""K28-05: completed models under the distinction between node labels and witness identity.

Representation. A completed model a of F is the record set M(F, a) = F + {(l) : l in a}: the original clauses and one
unit record per literal of a. It is satisfiable and unit propagation from the empty assignment assigns every variable
without conflict (checked). Trees are unordered binary trees with singleton leaves; a node exposes its shared variables
and may expose more of its support; its label is its G27-01 table up to a substitution of its interface:
  signed     any signed renaming (as on the UNSAT side);
  unsigned   variable permutations only (signs fixed).
Witness identity: two models of one F are the same witness class when a signed symmetry of F maps one to the other
(the midnight review); a renaming of the whole record set M(F, a) onto M(F, b) is exactly such a symmetry.

Examples (models from their closed forms, no model search): the star F_n = (x0 | x1) & ... & (x0 | xn), n = 2, 3, 4
(x0 true with any leaves, or x0 false with all leaves true); XOR {(1 | 2), (-1 | -2)}; XNOR {(-1 | 2), (1 | -2)}.

For each: |Aut(F)|, model orbits, fixed models; per model the least number of classes per arity over all trees, and
the least shared by all models of F, signed and unsigned; the units-first tree (units chained in variable order, then
the clauses in order), whose labels are the same for every model under signed labels, and whose alignment signs
at the unit leaves are the model.

Writes experiments/results/k28-05-models/models.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_g27_01_types import UP, relabel
from experiments.claude_k28_01_single import tab, canon, options, dp, capok

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/k28-05-models'
UCANON = {}


def ucanon(t, xs):
    """Least relabelling of t onto 1..w over variable permutations only (signs kept)."""
    k = (tuple(xs), tuple(t))
    if k not in UCANON:
        best = None
        for perm in itertools.permutations(range(1, len(xs) + 1)):
            sigma = {}
            for x, y in zip(xs, perm):
                sigma[x], sigma[-x] = y, -y
            r = str(relabel(t, xs, sigma)[0])
            best = r if best is None or r < best else best
        UCANON[k] = (len(xs), best)
    return UCANON[k]


def uoptions(R):
    n = len(R)
    V = [frozenset(abs(l) for l in c) for c in R]
    full = (1 << n) - 1
    opt = {}
    for mask in range(1, 1 << n):
        ins = [i for i in range(n) if mask >> i & 1]
        sup = frozenset().union(*(V[i] for i in ins))
        out = frozenset().union(*(V[i] for i in range(n) if not mask >> i & 1)) if mask != full else frozenset()
        sh, extra = sup & out, sorted(sup - out)
        opt[mask] = set()
        for k in range(len(extra) + 1):
            for add in itertools.combinations(extra, k):
                xs = sorted(sh | set(add))
                opt[mask].add(ucanon(tab([R[i] for i in ins], xs), xs))
    return opt


def formulas():
    out = {}
    for n in (2, 3, 4):
        F = [(1, i) for i in range(2, n + 2)]
        models = [(1,) + tuple(s * i for s, i in zip(signs, range(2, n + 2)))
                  for signs in itertools.product((1, -1), repeat=n)] + [(-1,) + tuple(range(2, n + 2))]
        out[f'star{n}'] = (F, models)
    out['XOR'] = ([(1, 2), (-1, -2)], [(1, -2), (-1, 2)])
    out['XNOR'] = ([(-1, 2), (1, -2)], [(1, 2), (-1, -2)])
    return out


def satisfies(F, a):
    s = set(a)
    return all(any(l in s for l in c) for c in F)


def automorphisms(F):
    vs = sorted({abs(l) for c in F for l in c})
    key = lambda cl: frozenset(frozenset(c) for c in cl)
    out = []
    for perm in itertools.permutations(vs):
        for signs in itertools.product((1, -1), repeat=len(vs)):
            g = {}
            for x, y, s in zip(vs, perm, signs):
                g[x], g[-x] = s * y, -s * y
            if key([[g[l] for l in c] for c in F]) == key(F):
                out.append(g)
    return out


def shared_cap(tops_by_model, cap):
    """Some choice of one minimal class set per model whose union has <= cap classes per arity."""
    lists = [sorted(t, key=len) for t in tops_by_model]

    def rec(i, acc):
        if i == len(lists):
            return True
        return any(capok(acc | s, {None: cap}) and rec(i + 1, acc | s) for s in lists[i])
    return rec(0, frozenset())


def units_first(F, a, signed=True):
    """Labels and leaf alignment signs of the units-first tree on M(F, a)."""
    R = [(l,) for l in sorted(a, key=abs)] + list(F)
    lab = []
    cur = []
    for c in R:
        cur = cur + [c]
        sup = {abs(l) for r in cur for l in r}
        out = {abs(l) for r in R if r not in cur for l in r}
        xs = sorted(sup & out)
        t = tab(cur, xs)
        lab.append((canon if signed else ucanon)(t, xs))
    leaves = [(canon if signed else ucanon)(tab([c], sorted({abs(l) for l in c})), sorted({abs(l) for l in c}))
              for c in R]
    return tuple(lab), tuple(leaves), tuple(1 if l > 0 else -1 for l in sorted(a, key=abs))


def study(name, F, models):
    assert all(satisfies(F, a) for a in models) and len(set(models)) == len(models)
    G = automorphisms(F)
    img = lambda g, a: tuple(sorted((g[l] for l in a), key=abs))
    orbits = {frozenset(img(g, a) for g in G) for a in models}
    assert all(o <= set(models) for o in orbits)
    fixed = [a for a in models if all(img(g, a) == a for g in G)]
    row = dict(name=name, clauses=len(F), models=len(models), automorphisms=len(G), orbits=len(orbits),
               fixed_models=len(fixed))
    for signed in (True, False):
        tops = []
        for a in models:
            R = sorted(F + [(l,) for l in a], key=str)
            val, _, conflict = UP([list(c) for c in R]).run([])
            assert conflict is None and len(val) == len({abs(l) for c in F for l in c})
            opt = options(R) if signed else uoptions(R)
            tops.append({c: dp(R, {None: c}, opt) for c in (1, 2, 3, 4)})
        per_model = sorted({min(c for c in (1, 2, 3, 4) if t[c]) for t in tops})
        shared = next(c for c in (1, 2, 3, 4) if all(t[c] for t in tops) and shared_cap([t[c] for t in tops], c))
        uf = [units_first(F, a, signed) for a in models]
        widest = 0
        for lab, leaves, _ in uf:
            cs = set(lab) | set(leaves)
            widest = max(widest, max(sum(1 for c in cs if c[0] == ar) for ar in {c[0] for c in cs}))
        row['signed' if signed else 'unsigned'] = dict(
            least_per_model=per_model, least_shared_by_all_models=shared,
            units_first_distinct_labellings=len({(u[0], u[1]) for u in uf}), units_first_max_per_arity=widest,
            leaf_signs_recover_model=len({u[2] for u in uf}) == len(models))
    return row


def main():
    rows = [study(name, F, models) for name, (F, models) in formulas().items()]
    out = dict(rows=rows)
    print(json.dumps(rows), flush=True)
    ok = all(r['signed']['units_first_distinct_labellings'] == 1 and r['signed']['leaf_signs_recover_model']
             for r in rows)
    ok &= [r['orbits'] for r in rows] == [4, 5, 6, 1, 1] and [r['fixed_models'] for r in rows] == [3, 3, 3, 0, 0]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'models.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
