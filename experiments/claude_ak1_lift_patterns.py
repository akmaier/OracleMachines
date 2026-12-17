"""AK1: an all-size proof for AI8's Mycielski lifting certificate -- closed-form size and a generic RUP check of every
local lemma pattern.

Size. n_i = |V(M_i)| = 3 * 2^(i-2) - 1 and e_i = |E(M_i)| = (7 * 3^(i-2) + 1) / 2 - 3 * 2^(i-2) (from n_(i+1) = 2 n_i + 1,
e_(i+1) = 3 e_i + n_i, n_2 = 2, e_2 = 1). AI8's level for M_i uses k = i - 1 colours and, per apex colour c (k of them),
2 n_(i-1) (k - 1) definitions, then per copy vertex one ALO line and 3 C(k-1, 2) AMO lines, per copy edge 3 (k - 1)
edge lines, the level below, and one closing line:
  D(2) = 0,  D(i) = (i - 1) (2 n_(i-1) (i - 2) + D(i - 1))
  L(2) = 1,  L(i) = (i - 1) (n_(i-1) (1 + 3 C(i - 2, 2)) + 3 (i - 2) e_(i-1) + L(i - 1)) + 1
Checked against the generated certificate for M3 .. M8 (M8 counted only).
Patterns. Every line of the certificate is one of: ALO_y(v), the AMO triple (-x(v,a) v -y(v,b); -p(v,a) v -y(v,b);
-y(v,a) v -y(v,b)), the edge triple (-x(v,a) v -y(w,a); -p(v,a) v -y(w,a); -y(v,a) v -y(w,a)), the level closure
(guard, from the k lines -x(apex,c) v guard and ALO(apex)), and the base (K2, one colour). Each line is RUP from clauses
that involve only a bounded neighbourhood: copy vertices v, w (adjacent), their shadows sv, sw, the apex z, with the edges
v-w, v-sw, sv-w, sv-z, sw-z that every Mycielskian has (AH4's construction), every vertex's ALO / AMO, and the
definitions p, y of v and w. The enclosing levels' guard is one literal G (all guard literals are false under the RUP
assumption, so a longer guard propagates identically; at levels below, the 'x' literals are the parent's y variables,
whose colouring clauses are exactly the parent's lemma lines, so the same neighbourhood applies; extra clauses only
strengthen unit propagation). The check builds this neighbourhood for k = 2 .. 12 colours and every apex colour c and
asserts each pattern line is RUP (verify_certificate.RUP.implied) in the certificate's order, so the lemma patterns hold
at every level of every M_i with up to 13 levels' colours; the ALO line's propagation is the same for every k (all
y(v,.) false -> x(v,a), p(v,a) false for a != c -> x(v,c) by ALO(v) -> x(sv,a) false for a != c by the p definitions ->
x(sv,c) false by the edge sv-z and x(z,c) -> ALO(sv) conflicts), and likewise AMO and edges use at most three colours,
so the check for k <= 12 with that argument covers all k.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ak1_lift_patterns
Written by Opus (Claude Opus 5.5) for todo.md task AK1.
"""
from itertools import combinations
import json
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/ak1-lift-patterns')


def n_(i):
    return 3 * 2 ** (i - 2) - 1


def e_(i):
    return (7 * 3 ** (i - 2) + 1) // 2 - 3 * 2 ** (i - 2)


def D(i):
    return 0 if i == 2 else (i - 1) * (2 * n_(i - 1) * (i - 2) + D(i - 1))


def L(i):
    return 1 if i == 2 else (i - 1) * (n_(i - 1) * (1 + 3 * comb(i - 2, 2)) + 3 * (i - 2) * e_(i - 1) + L(i - 1)) + 1


def neighbourhood_check(k):
    """All pattern lines RUP on the generic neighbourhood with k colours; returns (lines checked, failures)."""
    checked, fails = 0, []
    verts = ['v', 'w', 'sv', 'sw', 'z']
    edges = [('v', 'w'), ('v', 'sw'), ('sv', 'w'), ('sv', 'z'), ('sw', 'z')]
    for c in range(k):
        var = {}
        nxt = [1]

        def new():
            nxt[0] += 1
            return nxt[0] - 1
        G = new()
        X = {(u, a): new() for u in verts for a in range(k)}
        base = [[X[(u, a)] for a in range(k)] + [G] for u in verts]
        base += [[-X[(u, a)], -X[(u, b)], G] for u in verts for a, b in combinations(range(k), 2)]
        base += [[-X[(u, a)], -X[(t, a)], G] for u, t in edges for a in range(k)]
        K2 = [a for a in range(k) if a != c]
        P, Y, defs = {}, {}, []
        for u, s in (('v', 'sv'), ('w', 'sw')):
            for a in K2:
                P[(u, a)] = p = new()
                defs += [[-p, X[(u, c)]], [-p, X[(s, a)]], [p, -X[(u, c)], -X[(s, a)]]]
                Y[(u, a)] = y = new()
                defs += [[y, -X[(u, a)]], [y, -p], [-y, X[(u, a)], p]]
        g2 = [G, -X[('z', c)]]
        lines = []
        for u in ('v', 'w'):
            lines.append(('ALO', [Y[(u, a)] for a in K2] + g2))
            for a, b in combinations(K2, 2):
                for a1, b1 in ((a, b), (b, a)):
                    lines.append(('AMO1', [-X[(u, a1)], -Y[(u, b1)]] + g2))
                    lines.append(('AMO2', [-P[(u, a1)], -Y[(u, b1)]] + g2))
                    lines.append(('AMO3', [-Y[(u, a1)], -Y[(u, b1)]] + g2))
        for v, w in (('v', 'w'), ('w', 'v')):
            for a in K2:
                lines.append(('EDGE1', [-X[(v, a)], -Y[(w, a)]] + g2))
                lines.append(('EDGE2', [-P[(v, a)], -Y[(w, a)]] + g2))
                lines.append(('EDGE3', [-Y[(v, a)], -Y[(w, a)]] + g2))
        e = VC.RUP(VC.normalize(base + defs))
        for name, ln in lines:
            checked += 1
            if not e.implied(ln):
                fails.append((k, c, name, ln))
            e.add(ln)
        del var
    # closure: lines (-x(z, c) v G) for every c plus ALO(z) v G imply G
    G, X = 1, {a: a + 2 for a in range(k)}
    e = VC.RUP(VC.normalize([[X[a] for a in range(k)] + [G]] + [[-X[a], G] for a in range(k)]))
    checked += 1
    if not e.implied([G]):
        fails.append((k, None, 'CLOSURE', [G]))
    return checked, fails


def base_check():
    G, x0, x1 = 1, 2, 3
    e = VC.RUP(VC.normalize([[x0, G], [x1, G], [-x0, -x1, G]]))
    return e.implied([G])


def main():
    import experiments.claude_ai8_mycielski_lift as AI8
    import experiments.claude_ah4_mycielski as AH4
    OUT.mkdir(parents=True, exist_ok=True)
    sizes = []
    for i in range(2, 9):
        n, E = AH4.mycielski(i)
        row = dict(i=i, n=n, n_formula=n_(i), e=len(E), e_formula=e_(i), D=D(i), L=L(i))
        if 3 <= i <= 8:
            _, defs, proof = AI8.certificate(i)
            row.update(defs=len(defs), lines=len(proof))
        sizes.append(row)
        print(json.dumps(row), flush=True)
    pats = {}
    for k in range(2, 13):
        checked, fails = neighbourhood_check(k)
        pats[k] = dict(checked=checked, failures=fails[:5], failed=len(fails))
        print(k, pats[k], flush=True)
    s = dict(sizes=sizes, size_formula_matches=all(r['n'] == r['n_formula'] and r['e'] == r['e_formula'] and
                                                  r.get('defs', r['D']) == r['D'] and r.get('lines', r['L']) == r['L'] for r in sizes),
             patterns=pats, patterns_all_rup=all(p['failed'] == 0 for p in pats.values()), base_rup=base_check(),
             growth={i: dict(D=D(i), L=L(i)) for i in range(3, 13)})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k not in ('sizes', 'patterns')}, indent=1))


if __name__ == '__main__':
    main()
