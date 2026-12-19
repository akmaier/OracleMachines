"""V20-07: U19-10's merged Mycielski lift with its RUP hints emitted by construction (no AN6 hint search).
The certificate (defs and proof clauses) is U19-10's, line for line (asserted equal to U10.certificate on every run);
each line gets the unit-propagation chain that justifies it (the hint ids are looked up by clause: source clauses,
definition clauses, earlier lines). Per level (apex z, copy C, shadow sh, colours m, apex colour c, g = -x(z, c)):
  ALO_Y(v)                       Y(v,j) false -> -X(v,K2[j]) (or-def), ALO_X(v) -> X(v,c), -P(v,j) (or-def),
                                 -X(sh v,K2[j]) (and-def), edge(z, sh v, c) -> -X(sh v,c), ALO_X(sh v) conflicts
  -X(v,K2a) v -Y(v,b) v g        AMO_X(v,K2a,K2b), or-def(Y(v,b)) -> P(v,b), and-def -> X(v,c), AMO_X(v,K2a,c)
  -P(v,a) v -Y(v,b) v g          and-def -> X(v,c), X(sh v,K2a); AMO_X(v,c,K2b); or-def -> P(v,b); and-def ->
                                 X(sh v,K2b); AMO_X(sh v,K2a,K2b)
  -Y(v,a) v -Y(v,b) v g          the two previous lines, or-def(Y(v,a))
  -X(v,K2j) v -Y(w,j) v g        edge(v,w,K2j), or-def -> P(w,j), and-def -> X(w,c), X(sh w,K2j), edge(v, sh w, K2j)
  -P(v,j) v -Y(w,j) v g          and-def -> X(v,c), X(sh v,K2j); edge(v,w,c); and-def -> -P(w,j); or-def ->
                                 X(w,K2j); edge(sh v, w, K2j)
  -Y(v,j) v -Y(w,j) v g          the two previous lines, or-def(Y(v,j))
  D over Z, guarded by c         ALO: -Q_c (or-def), -Y_c (and-def), guarded ALO_Y line; AMO / edge: AMO_X(z,c,c')
                                 -> -X(z,c'), -Q_c' (and-def), or-def(Z) -> Q_c, and-def -> Y_c, guarded Y line
  D unguarded                    the m guarded lines, ALO_X(z)
  empty clause (K_2, one colour) ALO, ALO, edge
(Mycielski edges used: z ~ sh v; v ~ w implies v ~ sh w and sh v ~ w.)
Checked by v13_hints.check_hinted (in-process, as U19-10 / U19-11); generation CPU vs AN6's 30.6 s (M7), 454.8 s (M8),
8,975.6 s (M9).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_v20_07_constructive_hints 7 8 9
Written by Opus (Claude Opus 5.5) for todo.md task V20-07.
"""
from itertools import combinations
import json
from pathlib import Path
import resource
import sys
import time

OUT = Path('experiments/results/v20-07-constructive-hints')


def certificate(b, rec, adj, top):
    lits, levels, k = rec['lits'], rec['levels'], rec['k']
    defs, proof, hints = [], [], []
    key = lambda c: tuple(sorted(c))
    cid = {}
    for i, c in enumerate(b):
        cid.setdefault(key(c), i + 1)
    nxt = [top]
    dref = {}                                   # def var -> (def index, arity)

    def fresh(op, ls):
        nxt[0] += 1
        dref[nxt[0]] = len(defs)
        defs.append([nxt[0], op, ls])
        return nxt[0]

    def D(y, i):                                # i-th clause of y's definition ('long' = the last); symbolic
        return ('d', dref[y], i if i != 'long' else len(defs[dref[y]][2]))

    def L(c):
        return cid[key(c)]

    def line(c, h):
        proof.append(c)
        hints.append(h)
        cid.setdefault(key(c), ('p', len(proof) - 1))

    def colouring_clauses(Cs, edges, m, W):
        out = []
        for v in Cs:
            out.append([W[(v, j)] for j in range(m)])
            for a, b_ in combinations(range(m), 2):
                out.append([-W[(v, a)], -W[(v, b_)]])
        for v, w in edges:
            for a in range(m):
                out.append([-W[(v, a)], -W[(w, a)]])
        return out

    X = {(v, a): lits[v][a] for v in range(len(lits)) for a in range(k)}
    m = k
    alo = lambda v, mm: L([X[(v, a)] for a in range(mm)])
    amo = lambda v, a, b_: L([-X[(v, a)], -X[(v, b_)]])
    edg = lambda v, w, a: L([-X[(v, a)], -X[(w, a)]])
    for z, C, sh in levels:
        Cs = sorted(C)
        edges = [(v, w) for v, w in combinations(Cs, 2) if w in adj[v]]
        Q = {}
        for c in range(m):
            K2 = [a for a in range(m) if a != c]
            g = [-X[(z, c)]]
            Y, P = {}, {}
            for v in Cs:
                for j, a in enumerate(K2):
                    P[(v, j)] = fresh('and', [X[(v, c)], X[(sh[v], a)]])
                    Y[(v, j)] = fresh('or', [X[(v, a)], P[(v, j)]])
            for v in Cs:
                s = sh[v]
                h = [D(Y[(v, j)], 0) for j in range(m - 1)] + [alo(v, m)] + [D(Y[(v, j)], 1) for j in range(m - 1)]
                h += [D(P[(v, j)], 'long') for j in range(m - 1)] + [edg(z, s, c), alo(s, m)]
                line([Y[(v, j)] for j in range(m - 1)] + g, h)
                for a, b_ in combinations(range(m - 1), 2):
                    A, B = K2[a], K2[b_]
                    line([-X[(v, A)], -Y[(v, b_)]] + g, [amo(v, A, B), D(Y[(v, b_)], 'long'), D(P[(v, b_)], 0), amo(v, A, c)])
                    line([-P[(v, a)], -Y[(v, b_)]] + g, [D(P[(v, a)], 0), D(P[(v, a)], 1), amo(v, c, B), D(Y[(v, b_)], 'long'),
                                                         D(P[(v, b_)], 1), amo(s, A, B)])
                    line([-Y[(v, a)], -Y[(v, b_)]] + g, [L([-X[(v, A)], -Y[(v, b_)]] + g), L([-P[(v, a)], -Y[(v, b_)]] + g),
                                                         D(Y[(v, a)], 'long')])
            for v, w in edges:
                for j in range(m - 1):
                    A = K2[j]
                    line([-X[(v, A)], -Y[(w, j)]] + g, [edg(v, w, A), D(Y[(w, j)], 'long'), D(P[(w, j)], 0), D(P[(w, j)], 1),
                                                        edg(v, sh[w], A)])
                    line([-P[(v, j)], -Y[(w, j)]] + g, [D(P[(v, j)], 0), D(P[(v, j)], 1), edg(v, w, c), D(P[(w, j)], 0),
                                                        D(Y[(w, j)], 'long'), edg(sh[v], w, A)])
                    line([-Y[(v, j)], -Y[(w, j)]] + g, [L([-X[(v, A)], -Y[(w, j)]] + g), L([-P[(v, j)], -Y[(w, j)]] + g),
                                                        D(Y[(v, j)], 'long')])
            for v in Cs:
                for j in range(m - 1):
                    Q[(c, v, j)] = fresh('and', [X[(z, c)], Y[(v, j)]])
            Q[('Y', c)] = Y
        Z = {(v, j): fresh('or', [Q[(c, v, j)] for c in range(m)]) for v in Cs for j in range(m - 1)}

        def other(c, v, j):                     # Z(v,j) true, x(z,c) true -> Y_c(v,j)
            h = [D(Q[(c2, v, j)], 0) for c2 in range(m) if c2 != c]
            return h + [D(Z[(v, j)], 'long'), D(Q[(c, v, j)], 1)]
        zamo = lambda c: [amo(z, *sorted((c, c2))) for c2 in range(m) if c2 != c]
        Dl = colouring_clauses(Cs, edges, m - 1, Z)
        kinds = []
        for v in Cs:
            kinds.append(('alo', v))
            for a, b_ in combinations(range(m - 1), 2):
                kinds.append(('amo', v, a, b_))
        for v, w in edges:
            for a in range(m - 1):
                kinds.append(('edge', v, w, a))
        for c in range(m):
            Y = Q[('Y', c)]
            g = [-X[(z, c)]]
            for d, kd in zip(Dl, kinds):
                if kd[0] == 'alo':
                    v = kd[1]
                    h = []
                    for j in range(m - 1):
                        h += [D(Z[(v, j)], c), D(Q[(c, v, j)], 'long')]
                    h.append(L([Y[(v, j)] for j in range(m - 1)] + g))
                elif kd[0] == 'amo':
                    _, v, a, b_ = kd
                    h = zamo(c) + other(c, v, a) + other(c, v, b_) + [L([-Y[(v, a)], -Y[(v, b_)]] + g)]
                else:
                    _, v, w, a = kd
                    h = zamo(c) + other(c, v, a) + other(c, w, a) + [L([-Y[(v, a)], -Y[(w, a)]] + g)]
                line(d + g, h)
        for d in Dl:
            line(list(d), [L(d + [-X[(z, c)]]) for c in range(m)] + [alo(z, m)])
        X, m = Z, m - 1
        last = (Cs, edges)
    Cs, edges = last
    assert m == 1 and len(Cs) == 2 and len(edges) == 1, (m, len(Cs), len(edges))
    v, w = edges[0]
    line([], [alo(v, 1), alo(w, 1), edg(v, w, 0)])
    # resolve symbolic ids: source 1..n, definition clauses next (v13.def_clauses order), then proof lines
    base, off = len(b) + 1, []
    for d in defs:
        off.append(base)
        base += len(d[2]) + 1
    res = lambda h: h if isinstance(h, int) else (off[h[1]] + h[2] if h[0] == 'd' else base + h[1])
    return defs, [[c, [res(h) for h in hs]] for c, hs in zip(proof, hints)]


def main(*specs):
    sys.path.insert(0, 'verifier')
    import verify_certificate_v13_hints as V13H
    import experiments.claude_u19_10_merged_lift as U10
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
        d0, p0 = U10.certificate(rec, adj, top)
        same = d0 == defs and p0 == [c for c, _ in hp]
        del d0, p0
        t = time.process_time()
        hk = V13H.check_hinted(b, dict(defs=defs, proof=hp))
        out = dict(i=i, colours=i - 1, vertices=n, clauses=len(b), recognize=why, defs=len(defs), lines=len(hp),
                   same_as_u19_10=same, hint_entries=sum(len(h) for _, h in hp), gen_cpu=gen, hinted=hk,
                   hinted_cpu=round(time.process_time() - t, 2),
                   max_rss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20))
        print(json.dumps(out, default=str), flush=True)
        res[f'M{i}'] = out
        (OUT / 'run.json').write_text(json.dumps(res, indent=1, default=str))
        del defs, hp


if __name__ == '__main__':
    main(*sys.argv[1:])
