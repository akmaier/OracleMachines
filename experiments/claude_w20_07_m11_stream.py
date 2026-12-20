"""W20-07: Mycielski M11 at 10 colours (~13.5M lines projected, V20-08) with streamed generation and W20-06's streaming
checker v23.
certificate_stream: V20-07's construction and hints by construction, unchanged line for line (its source patched in
four places only): (1) no line / hint lists -- lines are written to a JSON-lines file as [clause, resolved hints];
(2) clause lookups by a 64-bit hash of the sorted clause, in three dicts (source clauses; the previous level's unguarded
colouring lines, the next level's X clauses; the current level's lines, dropped at the level's end); (3) ids resolved
while writing: pass 1 runs the construction without output to collect the definitions (their clause offsets and the
first line id follow, as v13.def_clauses orders them), pass 2 runs it again (deterministic) writing every line.
A hash collision could only make a hint wrong, which v23 then rejects (no soundness risk).
Checked: the streamed output equals V20-07.certificate's [clause, hints] lines on M6-M8 (asserted, then M11 is run);
M11 written as oracle-cert-23 and checked by verifier v23 in a separate process under /usr/bin/time -l. Recorded: pass
CPU, generator max RSS, lines, file size, v23 CPU / RSS / verdict. Budget from the row: 2 h CPU and 4 GB.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_w20_07_m11_stream WORK I [I ...]
Written by Opus (Claude Opus 5.5) for todo.md task W20-07.
"""
from itertools import combinations
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/w20-07-m11-stream')


def certificate_stream(b, rec, adj, top, out=None, off=None, base=None):
    lits, levels, k = rec['lits'], rec['levels'], rec['k']
    defs = []
    key = lambda c: hash(tuple(sorted(c)))
    cid = {}
    for i, c in enumerate(b):
        cid.setdefault(key(c), i + 1)
    st = dict(keep={}, lvl={})
    nlines = [0]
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
        kk = key(c)
        lv, kp = st['lvl'], st['keep']
        return lv[kk] if kk in lv else kp[kk] if kk in kp else cid[kk]

    def res(h):
        return h if isinstance(h, int) else (off[h[1]] + h[2] if h[0] == 'd' else base + h[1])

    def line(c, h):
        if out is not None:
            out.write(json.dumps([c, [res(x) for x in h]]) + '\n')
        st['lvl'].setdefault(key(c), ('p', nlines[0]))
        nlines[0] += 1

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
        st['keep'] = {key(list(d)): st['lvl'][key(list(d))] for d in Dl}
        st['lvl'] = {}
        X, m = Z, m - 1
        last = (Cs, edges)
    Cs, edges = last
    assert m == 1 and len(Cs) == 2 and len(edges) == 1, (m, len(Cs), len(edges))
    v, w = edges[0]
    line([], [alo(v, 1), alo(w, 1), edg(v, w, 0)])
    return defs, nlines[0]




def generate(b, rec, adj, top, path):
    t = time.process_time()
    defs, n = certificate_stream(b, rec, adj, top)
    base, off = len(b) + 1, []
    for d in defs:
        off.append(base)
        base += len(d[2]) + 1
    p1 = round(time.process_time() - t, 1)
    t = time.process_time()
    with open(path, 'w') as f:
        defs2, n2 = certificate_stream(b, rec, adj, top, out=f, off=off, base=base)
    assert n2 == n and len(defs2) == len(defs)
    return defs, n, p1, round(time.process_time() - t, 1)


def gen_child(i, work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_u19_11_m9 as U11
    work = Path(work)
    t = time.process_time()
    nv, E, b, adj, rec, why = U11.source(i)
    src_cpu = round(time.process_time() - t, 1)
    raw = AC17.dimacs(b)
    name = f'm{i}'
    (work / f'{name}.cnf').write_bytes(raw)
    top = max(abs(l) for c in b for l in c)
    defs, n, p1, p2 = generate(b, rec, adj, top, work / f'{name}.lines.jsonl')
    same = None
    if i <= 8:
        import experiments.claude_v20_07_constructive_hints as V07
        d0, hp = V07.certificate(b, rec, adj, top)
        with open(work / f'{name}.lines.jsonl') as f:
            same = d0 == defs and all(json.loads(ln) == [c, h] for ln, (c, h) in zip(f, hp))
        del d0, hp
    (work / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-23', kind='extended_lrat_stream',
                                                             cnf_sha256=hashlib.sha256(raw).hexdigest(), defs=defs, lines_file=f'{name}.lines.jsonl')))
    print(json.dumps(dict(i=i, vertices=nv, edges=len(E), clauses=len(b), recognize=why, defs=len(defs), lines=n, source_cpu=src_cpu,
                          pass1_cpu=p1, pass2_cpu=p2, same_as_v20_07=same, bytes=(work / f'{name}.lines.jsonl').stat().st_size,
                          gen_max_rss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20))), flush=True)


def main(work, *specs):
    import experiments.claude_w20_06_stream_hinted as W06
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    res = json.loads((OUT / 'run.json').read_text()) if (OUT / 'run.json').exists() else {}
    for s in specs:
        i = int(s)
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_w20_07_m11_stream', 'gen', str(i), str(work)], capture_output=True, text=True)
        gen = json.loads(pr.stdout.strip().splitlines()[-1]) if pr.stdout.strip() else dict(error=pr.stderr[-400:])
        r = dict(gen, load=os.getloadavg())
        if 'error' not in gen:
            r['v23'] = W06.check(work / f'm{i}.cert.json')
        res[f'M{i}'] = r
        print(json.dumps(r), flush=True)
        (OUT / 'run.json').write_text(json.dumps(res, indent=1))
        if i >= 9:
            for q in work.glob(f'm{i}.lines.jsonl'):
                q.unlink()


if __name__ == '__main__':
    if sys.argv[1] == 'gen':
        gen_child(int(sys.argv[2]), sys.argv[3])
    else:
        main(*sys.argv[1:])
