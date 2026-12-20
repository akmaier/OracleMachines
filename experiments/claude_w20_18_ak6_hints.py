"""W20-18: AK6's original (unmerged) Mycielski lift with its RUP hints emitted by construction, as V20-07 does for the
merged lift. The certificate is AK6.certificate's, line for line (asserted on every run: same defs, same proof clauses).
AK6 recurses per apex colour with a growing guard; a level's 'X' clauses (ALO / AMO / edge over X) are the source
clauses at the top and, below it, the parent level's guarded lines (their guard literals are false under the line's own
guard, so they act unguarded). Hints per line (labels a, b in K2 = K - {c}; g2 = guard + [-X(z, c)]):
  ALO_Y(v) v g2                  -X(v,a) (or-def), ALO_X(v) -> X(v,c), -P (or-def), -X(sh v,a) (and-def),
                                 edge(z, sh v, c), ALO_X(sh v)
  -X(v,a) v -Y(v,b) v g2         AMO_X(v,a,b), or-def(Y(v,b)) -> P(v,b), and-def -> X(v,c), AMO_X(v,a,c)
  -P(v,a) v -Y(v,b) v g2         and-def x2, AMO_X(v,c,b), or-def, and-def, AMO_X(sh v,a,b)
  -Y(v,a) v -Y(v,b) v g2         the two previous lines, or-def(Y(v,a))
  edge lines                     as V20-07 (Mycielski edges v ~ sh w, sh v ~ w)
  guard line after the children  the m child guard lines (guard + [-X(z,c)]) and ALO_X(z)
  guard line at the base (K_2)   ALO_X(v), ALO_X(w), edge(v, w, a)
Checked by v13_hints.check_hinted (in-process, as T19-18 / V20-07); generation CPU vs AN6 (T19-18: 557.8 s at M8).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_w20_18_ak6_hints 6 7 8
Written by Opus (Claude Opus 5.5) for todo.md task W20-18.
"""
from itertools import combinations
import json
from pathlib import Path
import resource
import sys
import time

OUT = Path('experiments/results/w20-18-ak6-hints')


def certificate(b, rec, adj, top):
    lits, levels, k = rec['lits'], rec['levels'], rec['k']
    defs, proof, hints = [], [], []
    key = lambda c: tuple(sorted(c))
    cid = {}
    for i, c in enumerate(b):
        cid.setdefault(key(c), i + 1)
    nxt = [top]
    dref = {}

    def fresh(op, ls):
        nxt[0] += 1
        dref[nxt[0]] = len(defs)
        defs.append([nxt[0], op, ls])
        return nxt[0]

    def D(y, i):
        return ('d', dref[y], i if i != 'long' else len(defs[dref[y]][2]))

    def L(c):
        return cid[key(c)]

    def line(c, h):
        proof.append(c)
        hints.append(h)
        cid.setdefault(key(c), ('p', len(proof) - 1))

    def level(li, K, X, guard):
        alo = lambda v: L([X[(v, a)] for a in K] + guard)
        amo = lambda v, a, b_: L([-X[(v, a)], -X[(v, b_)]] + guard)
        edg = lambda v, w, a: L([-X[(v, a)], -X[(w, a)]] + guard)
        if li == len(levels):
            v, w = rec['base']
            a = K[0]
            line(list(guard), [alo(v), alo(w), edg(v, w, a)])
            return
        z, C, sh = levels[li]
        Cs = sorted(C)
        edges = [(v, w) for v, w in combinations(Cs, 2) if w in adj[v]]
        for c in K:
            K2 = [a for a in K if a != c]
            g2 = guard + [-X[(z, c)]]
            Y, P = {}, {}
            for v in Cs:
                for a in K2:
                    P[(v, a)] = fresh('and', [X[(v, c)], X[(sh[v], a)]])
                    Y[(v, a)] = fresh('or', [X[(v, a)], P[(v, a)]])
            for v in Cs:
                s = sh[v]
                h = [D(Y[(v, a)], 0) for a in K2] + [alo(v)] + [D(Y[(v, a)], 1) for a in K2]
                h += [D(P[(v, a)], 'long') for a in K2] + [edg(z, s, c), alo(s)]
                line([Y[(v, a)] for a in K2] + g2, h)
                for a, b_ in combinations(K2, 2):
                    line([-X[(v, a)], -Y[(v, b_)]] + g2, [amo(v, a, b_), D(Y[(v, b_)], 'long'), D(P[(v, b_)], 0), amo(v, a, c)])
                    line([-P[(v, a)], -Y[(v, b_)]] + g2, [D(P[(v, a)], 0), D(P[(v, a)], 1), amo(v, c, b_), D(Y[(v, b_)], 'long'),
                                                          D(P[(v, b_)], 1), amo(s, a, b_)])
                    line([-Y[(v, a)], -Y[(v, b_)]] + g2, [L([-X[(v, a)], -Y[(v, b_)]] + g2), L([-P[(v, a)], -Y[(v, b_)]] + g2),
                                                          D(Y[(v, a)], 'long')])
            for v, w in edges:
                for a in K2:
                    line([-X[(v, a)], -Y[(w, a)]] + g2, [edg(v, w, a), D(Y[(w, a)], 'long'), D(P[(w, a)], 0), D(P[(w, a)], 1),
                                                         edg(v, sh[w], a)])
                    line([-P[(v, a)], -Y[(w, a)]] + g2, [D(P[(v, a)], 0), D(P[(v, a)], 1), edg(v, w, c), D(P[(w, a)], 0),
                                                         D(Y[(w, a)], 'long'), edg(sh[v], w, a)])
                    line([-Y[(v, a)], -Y[(w, a)]] + g2, [L([-X[(v, a)], -Y[(w, a)]] + g2), L([-P[(v, a)], -Y[(w, a)]] + g2),
                                                         D(Y[(v, a)], 'long')])
            level(li + 1, K2, Y, g2)
        line(list(guard), [L(guard + [-X[(z, c)]]) for c in K] + [alo(z)])

    X = {(v, a): lits[v][a] for v in range(len(lits)) for a in range(k)}
    level(0, list(range(k)), X, [])
    base, off = len(b) + 1, []
    for d in defs:
        off.append(base)
        base += len(d[2]) + 1
    res = lambda h: h if isinstance(h, int) else (off[h[1]] + h[2] if h[0] == 'd' else base + h[1])
    return defs, [[c, [res(h) for h in hs]] for c, hs in zip(proof, hints)]


def main(*specs):
    sys.path.insert(0, 'verifier')
    import verify_certificate_v13_hints as V13H
    import experiments.claude_ak6_mycielski_route as AK6
    import experiments.claude_u19_11_m9 as U11
    OUT.mkdir(parents=True, exist_ok=True)
    res = json.loads((OUT / 'run.json').read_text()) if (OUT / 'run.json').exists() else {}
    for spec in specs:
        i = int(spec)
        n, E, b, adj, rec, why = U11.source(i)
        top = max(abs(l) for c in b for l in c)
        t = time.process_time()
        defs, hp = certificate(b, rec, adj, top)
        gen = round(time.process_time() - t, 2)
        AK6.ADJ = adj
        d0, p0 = AK6.certificate(rec, top)
        same = d0 == defs and p0 == [c for c, _ in hp]
        del d0, p0
        t = time.process_time()
        hk = V13H.check_hinted(b, dict(defs=defs, proof=hp))
        out = dict(i=i, colours=i - 1, vertices=n, clauses=len(b), defs=len(defs), lines=len(hp), same_as_ak6=same,
                   hint_entries=sum(len(h) for _, h in hp), gen_cpu=gen, hinted=hk, hinted_cpu=round(time.process_time() - t, 2),
                   max_rss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20))
        print(json.dumps(out, default=str), flush=True)
        res[f'M{i}'] = out
        (OUT / 'run.json').write_text(json.dumps(res, indent=1, default=str))
        del defs, hp


if __name__ == '__main__':
    main(*sys.argv[1:])
