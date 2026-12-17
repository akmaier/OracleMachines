"""AM10: an untouched family -- graceful labellings of complete graphs K_n (graceful iff n <= 4, by Golomb's theorem on
perfect rulers) -- against the frozen union, and Rosa's parity argument as a v13 certificate for K_5 and K_7.
GENERATOR, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN.

Encoding (AK12's, for any graph with q edges): vertex labels x(v, a), a in 0..q (exactly one per vertex, at most one
vertex per label); edge labels y(e, d), d in 1..q (exactly one per edge, exactly one edge per label); channel
(-x(u, a) v -x(v, b) v y(e, |a - b|)) for every edge e = (u, v) and a != b.
Instances: K_3 .. K_7 (q = 3, 6, 10, 15, 21): SAT for n = 3, 4, UNSAT for n = 5, 6, 7 -- 5 sources. Blinding as AC17
(seed 'am10:blind:' + canonical hash); AG6's uniqueness check; manifest committed before the union run. Arm: v7k23, one
10 s CPU clock, v11 replay.
Parity certificate (graphs whose vertices all have even degree, and q(q + 1) / 2 odd -- K_5: 55, K_7: 231): AL1's
construction with the cycle part replaced by an Eulerian accumulation: S_k = Q(e_0) + .. + Q(e_(k-1)) with the fact
S_k + XOR of P(v) over the vertices of odd degree in e_0..e_(k-1) = 0 (each step adds Q(e) = P(u) + P(v)); at the end
every degree is even, so S = 0; the row / column / grid double count gives S = m mod 2 with m = #odd labels in 1..q, odd.
Checked by v13.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_am10_graceful_complete generate WORK | evaluate WORK | certify
Written by Opus (Claude Opus 5.5) for todo.md task AM10.
"""
from itertools import combinations
import hashlib
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v13 as V13   # noqa: E402

OUT = Path('experiments/results/am10-graceful-complete')
NS = {3: True, 4: True, 5: False, 6: False, 7: False}


def graceful_graph(nv, E):
    q = len(E)
    L = q + 1
    x = lambda v, a: v * L + a + 1
    y = lambda e, d: nv * L + e * q + d
    cnf = []
    for v in range(nv):
        cnf.append(tuple(x(v, a) for a in range(L)))
        cnf += [(-x(v, a), -x(v, b)) for a, b in combinations(range(L), 2)]
    for a in range(L):
        cnf += [(-x(u, a), -x(v, a)) for u, v in combinations(range(nv), 2)]
    for e in range(q):
        cnf.append(tuple(y(e, d) for d in range(1, q + 1)))
        cnf += [(-y(e, d), -y(e, d2)) for d, d2 in combinations(range(1, q + 1), 2)]
    for d in range(1, q + 1):
        cnf.append(tuple(y(e, d) for e in range(q)))
        cnf += [(-y(e, d), -y(e2, d)) for e, e2 in combinations(range(q), 2)]
    for e, (u, v) in enumerate(E):
        for a in range(L):
            for b in range(L):
                if a != b:
                    cnf.append((-x(u, a), -x(v, b), y(e, abs(a - b))))
    return cnf, x, y


def complete(n):
    return n, list(combinations(range(n), 2))


def instances():
    for n, truth in NS.items():
        nv, E = complete(n)
        yield dict(n=n, edges=len(E), truth=truth), graceful_graph(nv, E)[0]


def generate(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ag6_presentation_audit as AG6
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    items = list(instances())
    AG6.uniqueness_check(((m['n'],), cnf) for m, cnf in items)
    man = []
    for m, cnf in items:
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        raw = AC17.dimacs(AC17.blind(cnf, f'am10:blind:{ch}'))
        h = hashlib.sha256(raw).hexdigest()
        (d / f'{h[:16]}.cnf').write_bytes(raw)
        man.append(dict(name=h[:16], sha256=h, canonical_sha256=ch, clauses=len(cnf), **m))
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1))
    print(len(man), 'sources')


def evaluate(work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    d = Path(work)
    certs = d / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    load0 = os.getloadavg()
    runs = []
    for p in sorted((d / 'src').glob('*.cnf')):
        r = AE6.call('experiments.claude_x257_cdcl_first', p, certs, p.stem)
        r.pop('pre_cpu', None)
        if r['result'] == 'certified':
            r['replay'] = R.replay(certs, p.stem, verifier='verifier/verify_certificate_v11.py')
        runs.append(dict(name=p.stem, **r))
    man = {m['name']: m for m in json.loads((OUT / 'manifest.json').read_text())}
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    for r in runs:
        m = man[r['name']]
        r.update(n=m['n'], truth=m['truth'], clauses=m['clauses'], correct=(r['answer'] == m['truth']) if ok(r) else None)
    runs.sort(key=lambda r: r['n'])
    s = dict(load=[load0, os.getloadavg()], sources=len(runs), decided=sum(ok(r) for r in runs), wrong=sum(ok(r) and not r['correct'] for r in runs),
             first_miss={str(t): min((r['n'] for r in runs if r['truth'] is t and not ok(r)), default=None) for t in (True, False)},
             rows=[(r['n'], r['truth'], r['clauses'], r['result'], r['route'], r['cpu'], r.get('replay')) for r in runs])
    (OUT / 'eval.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in runs))
    (OUT / 'eval.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


def parity_certificate(nv, E):
    """AL1's Rosa certificate generalised to a graph with all degrees even (Eulerian accumulation)."""
    from experiments.claude_al1_graceful_parity import Builder
    cnf, x, y = graceful_graph(nv, E)
    q = len(E)
    L = q + 1
    B = Builder(cnf, max(abs(l) for c in cnf for l in c))
    odd_l = [a for a in range(L) if a % 2]
    even_l = [a for a in range(L) if a % 2 == 0]
    O = [d for d in range(1, q + 1) if d % 2]
    m = len(O)
    P = [B.define('or', [x(v, a) for a in odd_l]) for v in range(nv)]
    Och = []
    for e in range(q):
        ch = [B.define('or', [y(e, O[0])])]
        for k in range(1, m):
            ch.append(B.define('or', [ch[-1], y(e, O[k])]))
        Och.append(ch)
    Q = [Och[e][-1] for e in range(q)]
    B.part = 'edge'
    for e, (u, v) in enumerate(E):
        qq = Q[e]
        for d in O:
            for a in even_l:
                B.emit([-y(e, d), -x(u, a), P[v]])
            B.emit([-y(e, d), P[u], P[v]])
        B.emit([-qq, P[u], P[v]])
        for a in odd_l:
            B.emit([qq, -x(u, a), P[v]])
        B.emit([qq, -P[u], P[v]])
        for b in odd_l:
            B.emit([qq, -x(v, b), P[u]])
        B.emit([qq, P[u], -P[v]])
        for d in O:
            for a in odd_l:
                B.emit([-y(e, d), -x(u, a), -P[v]])
            B.emit([-y(e, d), -P[u], -P[v]])
        B.emit([-qq, -P[u], -P[v]])
    B.part = 'euler'
    S = [None, Q[0]]
    T = {E[0][0], E[0][1]}
    for k in range(2, q + 1):
        u, v = E[k - 1]
        S.append(B.xor(S[k - 1], Q[k - 1]))
        T2 = T ^ {u, v}
        B.fact([S[k]] + [P[w] for w in sorted(T2)], 0, [S[k - 1], P[u], P[v]])
        T = T2
    assert not T, 'some vertex has odd degree'
    B.part = 'rows'
    Rp = []
    for e in range(q):
        ch = [y(e, O[0])]
        B.fact([ch[0], Och[e][0]], 0, [])
        for k in range(1, m):
            for j in range(k):
                B.emit([-Och[e][j], -y(e, O[k])])
            ch.append(B.xor(ch[-1], y(e, O[k])))
            B.fact([ch[k], Och[e][k]], 0, [y(e, O[k]), ch[k - 1]])
        Rp.append(ch)
    B.part = 'columns'
    Cc = {}
    for d in O:
        c, V = [y(0, d)], [B.define('or', [y(0, d)])]
        B.fact([c[0], V[0]], 0, [])
        for j in range(1, q):
            for i in range(j):
                B.emit([-V[i], -y(j, d)])
            V.append(B.define('or', [V[-1], y(j, d)]))
            c.append(B.xor(c[-1], y(j, d)))
            B.fact([c[j], V[j]], 0, [y(j, d), c[j - 1]])
        B.emit([V[-1]])
        B.emit([c[-1]])
        Cc[d] = c
    B.part = 'grid'
    Uprev = Rp[0]
    B.fact([S[1], Uprev[-1]], 0, [])
    for j in range(1, q):
        Ucur = [Cc[O[0]][j]]
        for k in range(1, m):
            Ucur.append(B.xor(Ucur[-1], Cc[O[k]][j]))
        R = Rp[j]
        B.fact([Ucur[0], Uprev[0], R[0]], 0, [])
        for k in range(1, m):
            cc, cp, yy = Cc[O[k]][j], Cc[O[k]][j - 1], y(j, O[k])
            B.fact([Ucur[k], cc, Uprev[k - 1], R[k - 1]], 0, [Ucur[k - 1]])
            B.fact([Ucur[k], cc, Uprev[k], cp, R[k - 1]], 0, [Uprev[k - 1]])
            B.fact([Ucur[k], Uprev[k], yy, R[k - 1]], 0, [cc, cp])
            B.fact([Ucur[k], Uprev[k], R[k]], 0, [yy, R[k - 1]])
        B.fact([S[j + 1], Ucur[-1]], 0, [S[j], Uprev[-1], R[-1]])
        Uprev = Ucur
    B.part = 'close'
    B.fact([S[q]], m % 2, [])
    B.emit([])
    return cnf, B


def certify():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in (5, 7):
        nv, E = complete(n)
        t0 = time.process_time()
        cnf, B = parity_certificate(nv, E)
        t1 = time.process_time()
        ok, why = V13.check_extended([tuple(c) for c in cnf], dict(defs=B.defs, proof=B.proof))
        t2 = time.process_time()
        r = dict(n=n, edges=len(E), label_sum=len(E) * (len(E) + 1) // 2, clauses=len(cnf), defs=len(B.defs), lines=len(B.proof),
                 parts=dict(B.count), build_cpu=round(t1 - t0, 2), check_cpu=round(t2 - t1, 2), verified=ok, reason=why)
        rows.append(r)
        print(json.dumps(r), flush=True)
    (OUT / 'certify.json').write_text(json.dumps(dict(rows=rows, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    {'generate': generate, 'evaluate': evaluate, 'certify': lambda *a: certify()}[sys.argv[1]](*sys.argv[2:])
