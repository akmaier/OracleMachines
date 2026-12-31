"""R31-07: what survives for completed refutations (addition-only RUP), checked on small originals.

Originals: all unsatisfiable normalized clause sets of width 1 or 2 on x = 1 and one private variable y = 2. A refutation is built greedily: while unit propagation on premises plus lines does not
conflict, add the first RUP clause of width at most 2 not already present; then the final empty line. The record set
is the premises (including an empty premise) plus the lines before the final empty line.

  * gluing: for every compatible-or-not context K on x and a fresh variable 3 (all sets of clauses of width at most 2
    containing 3), every line stays RUP with respect to premises + K + earlier lines and the final empty line stays
    RUP: the proof and its roles (premise / derived / final) are preserved under union;
  * signed renaming of the private variable (y -> -y on premises and lines) leaves the binary-join minimum b unchanged
    (exact local decision, N29-09), for every original;
  * spectrum: the set of minima across the refutations produced by different line orders (greedy from each start),
    reported to show that three values occur for binary joins.

Writes experiments/results/r31-07-refutations/refutations.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/r31-07-refutations'


def up(clauses, lits=()):
    lits = set(lits)
    while True:
        ch = False
        for c in clauses:
            if any(l in lits for l in c):
                continue
            rest = [l for l in c if -l not in lits]
            if not rest:
                return None
            if len(rest) == 1:
                lits.add(rest[0]); ch = True
        if not ch:
            return lits


def rup(clauses, c):
    return up(list(clauses), [-l for l in c]) is None


def sat(F, nv):
    return any(all(any((l > 0) == bool(a[abs(l) - 1]) for l in c) for c in F if c)
               and all(c for c in F) for a in itertools.product((0, 1), repeat=nv))


def pool(vars_):
    lits = [l for v in vars_ for l in (v, -v)]
    return [(l,) for l in lits] + [(a, b) for a, b in itertools.combinations(lits, 2) if abs(a) != abs(b)]


def refute(F, start=0):
    lines = []
    cand = pool((1, 2))
    order = cand[start:] + cand[:start]
    while up(F + lines) is not None:
        for c in order:
            if c not in F and c not in lines and rup(F + lines, c):
                lines.append(c)
                break
        else:
            return None
    return lines


def main():
    P = pool((1, 2))
    origs = []
    for k in range(1, len(P) + 1):
        for F in itertools.combinations(P, k):
            if not sat(list(F), 2):
                origs.append(list(F))
    ctxs = [list(K) for k in range(1, 3) for K in itertools.combinations(pool((1, 3)), k)
            if any(3 in map(abs, c) for c in K)]
    glue_ok, rename_ok, n = True, True, 0
    spectra = {}
    for F in origs:
        L = refute(F)
        if L is None:
            continue
        n += 1
        for K in ctxs:
            seq_ok = all(rup(F + K + L[:i], L[i]) for i in range(len(L))) and up(F + K + L) is None
            glue_ok &= seq_ok
        R = F + L
        flip = lambda cs: [tuple(-l if abs(l) == 2 else l for l in c) for c in cs]
        b0 = 1 if one_table(R) else 2
        b1 = 1 if one_table(flip(R)) else 2
        rename_ok &= b0 == b1
        spec = set()
        for s in range(0, len(P), 3):
            Ls = refute(F, s)
            if Ls is not None:
                spec.add(1 if one_table(F + Ls) else 2)
        spectra[str(sorted(spec))] = spectra.get(str(sorted(spec)), 0) + 1
    data = dict(unsat_originals=len(origs), refuted=n, contexts=len(ctxs), gluing_preserves_proof=glue_ok,
                renaming_preserves_minimum=rename_ok, spectra_under_cap_one_check=spectra,
                note='minima computed only as one-table (1) versus not (2); value 3 for binary joins is not '
                     'separated by this decision')
    print(json.dumps(data, sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'refutations.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    ok = glue_ok and rename_ok
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
