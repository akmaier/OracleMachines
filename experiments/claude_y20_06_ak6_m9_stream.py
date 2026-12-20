"""Y20-06: AK6's own Mycielski M9 certificate (8,572,225 lines, 1,560,272 defs; counted in U19-11, V20-05's AN6 run)
with W20-18's hints by construction, generated in two streamed passes (as W20-07) and checked by the streaming hinted
verifier v23 (W20-06).
certificate_stream = W20-18's construction patched in three places only: lines written as [clause, resolved hints]
JSON lines; clause lookups through 64-bit hashes of the sorted clause (one dict over source clauses and all lines: AK6's
recursion refers back to parent levels' guarded lines anywhere below them); ids resolved from pass 1's definitions. A
hash collision could only produce a wrong hint, which v23 would reject. Equality with W20-18's in-memory output is
asserted on M5-M7 before M9 runs.
Recorded: pass CPU, generator RSS, lines, file size, v23 user / wall / RSS / verdict.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y20_06_ak6_m9_stream WORK I [I ...]
Written by Opus (Claude Opus 5.5) for todo.md task Y20-06.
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

OUT = Path('experiments/results/y20-06-ak6-m9-stream')


def certificate_stream(b, rec, adj, top, out=None, off=None, base=None):
    lits, levels, k = rec['lits'], rec['levels'], rec['k']
    defs = []
    nlines = [0]
    key = lambda c: hash(tuple(sorted(c)))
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

    def res(h):
        return h if isinstance(h, int) else (off[h[1]] + h[2] if h[0] == 'd' else base + h[1])

    def line(c, h):
        if out is not None:
            out.write(json.dumps([c, [res(x) for x in h]]) + '\n')
        cid.setdefault(key(c), ('p', nlines[0]))
        nlines[0] += 1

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
    return defs, nlines[0]




def gen_child(i, work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_u19_11_m9 as U11
    work = Path(work)
    nv, E, b, adj, rec, why = U11.source(i)
    raw = AC17.dimacs(b)
    top = max(abs(l) for c in b for l in c)
    t = time.process_time()
    defs, n = certificate_stream(b, rec, adj, top)
    base, off = len(b) + 1, []
    for d in defs:
        off.append(base)
        base += len(d[2]) + 1
    p1 = round(time.process_time() - t, 1)
    name = f'k{i}'
    (work / f'{name}.cnf').write_bytes(raw)
    t = time.process_time()
    with open(work / f'{name}.lines.jsonl', 'w') as f:
        defs2, n2 = certificate_stream(b, rec, adj, top, out=f, off=off, base=base)
    p2 = round(time.process_time() - t, 1)
    assert n2 == n and len(defs2) == len(defs)
    same = None
    if i <= 7:
        import experiments.claude_w20_18_ak6_hints as W18
        d0, hp = W18.certificate(b, rec, adj, top)
        with open(work / f'{name}.lines.jsonl') as f:
            same = d0 == defs and all(json.loads(ln) == [c, h] for ln, (c, h) in zip(f, hp))
    (work / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-23', kind='extended_lrat_stream',
                                                             cnf_sha256=hashlib.sha256(raw).hexdigest(), defs=defs, lines_file=f'{name}.lines.jsonl')))
    print(json.dumps(dict(i=i, clauses=len(b), defs=len(defs), lines=n, pass1_cpu=p1, pass2_cpu=p2, same_as_w20_18=same,
                          bytes=(work / f'{name}.lines.jsonl').stat().st_size,
                          gen_max_rss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20))), flush=True)


def main(work, *specs):
    import experiments.claude_w20_06_stream_hinted as W06
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    res = json.loads((OUT / 'run.json').read_text()) if (OUT / 'run.json').exists() else {}
    for s in specs:
        i = int(s)
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_y20_06_ak6_m9_stream', 'gen', str(i), str(work)], capture_output=True, text=True)
        gen = json.loads(pr.stdout.strip().splitlines()[-1]) if pr.stdout.strip() else dict(error=pr.stderr[-400:])
        r = dict(gen, load=os.getloadavg())
        if 'error' not in gen:
            r['v23'] = W06.check(work / f'k{i}.cert.json')
        res[f'M{i}'] = r
        print(json.dumps(r), flush=True)
        (OUT / 'run.json').write_text(json.dumps(res, indent=1))
        for q in work.glob(f'k{i}.lines.jsonl'):
            q.unlink()


if __name__ == '__main__':
    if sys.argv[1] == 'gen':
        gen_child(int(sys.argv[2]), sys.argv[3])
    else:
        main(*sys.argv[1:])
