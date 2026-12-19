"""U19-10: the Mycielski certificate with the lower level's refutation shared across apex colours -- AK6 / AI8's lift
derives M_(i-1)'s refutation once per apex colour c (k guarded copies, recursively: the copies multiply down the
levels); here the k recoloured families are merged into one family before recursing, so the M_(i-1) refutation (and
everything below it) is derived once per level.
Per level (apex z, copy C, shadow map sh, colours K, |K| = m, literal map X; no guards):
  per c in K, with K - {c} relabelled 0..m-2 (j -> K2[j]), as AI8 with the guard -x(z, c):
    P_c(v, j) = x(v, c) AND x(sh(v), K2[j]),  Y_c(v, j) = x(v, K2[j]) OR P_c(v, j)
    M_(i-1)'s colouring clauses over Y_c (ALO; AMO and edge clauses in AI8's three steps), each with -x(z, c) appended
  merge   Q_c(v, j) = x(z, c) AND Y_c(v, j),  Z(v, j) = OR_c Q_c(v, j)
          for each M_(i-1) colouring clause D over Z: per c, D v -x(z, c) (RUP: x(z, c) makes the other apex colours
          false by z's AMO, so Z(v, j) = Q_c(v, j) = Y_c(v, j) by unit propagation, and the guarded Y_c clause
          conflicts), then D (RUP: every per-c line gives -x(z, c), against z's ALO clause)
  recurse on (C, colours 0..m-2, Z), unguarded; at K_2 with one colour the ALO / edge clauses give the empty clause.
Lines per level ~ (2m + 1) x (M_(i-1)'s colouring clauses) instead of AI8's m copies of everything below.
Checked as T19-18: the v13 certificate file by verifier/verify_certificate_v13.py (separate process), then AN6's
hints and v13_hints.check_hinted. Sources as T19-18 (AH4.mycielski(i), AH4.colouring(..., i - 1), blinded with seed
't19-18:blind:' + canonical hash, so M8 is T19-18's source byte for byte), recognized by AK6.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_u19_10_merged_lift WORK I [I ...]   (e.g. 7 8; 'I:hinted' skips the v13 file check)
Written by Opus (Claude Opus 5.5) for todo.md task U19-10.
"""
from itertools import combinations
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/u19-10-merged-lift')


def certificate(rec, adj, top):
    lits, levels, k = rec['lits'], rec['levels'], rec['k']
    defs, proof = [], []
    nxt = [top]

    def fresh(op, ls):
        nxt[0] += 1
        defs.append([nxt[0], op, ls])
        return nxt[0]

    def colouring_clauses(Cs, edges, m, W):
        out = []
        for v in Cs:
            out.append([W[(v, j)] for j in range(m)])
            for a, b in combinations(range(m), 2):
                out.append([-W[(v, a)], -W[(v, b)]])
        for v, w in edges:
            for a in range(m):
                out.append([-W[(v, a)], -W[(w, a)]])
        return out

    X = {(v, a): lits[v][a] for v in range(len(lits)) for a in range(k)}
    m = k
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
                proof.append([Y[(v, j)] for j in range(m - 1)] + g)
                for a, b in combinations(range(m - 1), 2):
                    proof.append([-X[(v, K2[a])], -Y[(v, b)]] + g)
                    proof.append([-P[(v, a)], -Y[(v, b)]] + g)
                    proof.append([-Y[(v, a)], -Y[(v, b)]] + g)
            for v, w in edges:
                for j in range(m - 1):
                    proof.append([-X[(v, K2[j])], -Y[(w, j)]] + g)
                    proof.append([-P[(v, j)], -Y[(w, j)]] + g)
                    proof.append([-Y[(v, j)], -Y[(w, j)]] + g)
            for v in Cs:
                for j in range(m - 1):
                    Q[(c, v, j)] = fresh('and', [X[(z, c)], Y[(v, j)]])
        Z = {(v, j): fresh('or', [Q[(c, v, j)] for c in range(m)]) for v in Cs for j in range(m - 1)}
        D = colouring_clauses(Cs, edges, m - 1, Z)
        for c in range(m):
            proof += [d + [-X[(z, c)]] for d in D]
        proof += D
        X, m = Z, m - 1
    proof.append([])                                     # K_2, one colour: ALO, ALO and the edge clause conflict
    return defs, proof


def main(work, *specs):
    sys.path.insert(0, 'verifier')
    import verify_certificate_v13_hints as V13H
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ah4_mycielski as AH4
    import experiments.claude_ak6_mycielski_route as AK6
    import experiments.claude_an6_fast_hints as AN6
    from experiments.claude_r19_batch1 import run
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    res = json.loads((OUT / 'run.json').read_text()) if (OUT / 'run.json').exists() else {}
    for spec in specs:
        i, _, mode = spec.partition(':')
        i = int(i)
        n, E = AH4.mycielski(i)
        cnf = AH4.colouring(n, E, i - 1)
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        b = [tuple(c) for c in AC17.blind(cnf, f't19-18:blind:{ch}')]
        raw = AC17.dimacs(b)
        t = time.process_time()
        st, _ = AK6.colouring_structure(b)
        rec, why = AK6.recognize(b)
        defs, proof = certificate(rec, st[1], max(abs(l) for c in b for l in c))
        out = dict(i=i, colours=i - 1, vertices=n, edges=len(E), clauses=len(b), cnf_sha256=hashlib.sha256(raw).hexdigest(), recognize=why,
                   defs=len(defs), lines=len(proof), build_cpu=round(time.process_time() - t, 2))
        print(json.dumps(out), flush=True)
        if mode != 'hinted':
            (work / f'm{i}.cnf').write_bytes(raw)
            (work / f'm{i}.cert.json').write_text(json.dumps(dict(format='oracle-cert-13', kind='extended_rup', cnf_sha256=out['cnf_sha256'], defs=defs, proof=proof)))
            out['v13'] = run([sys.executable, 'verifier/verify_certificate_v13.py', str(work / f'm{i}.cert.json')])
            print(json.dumps(out['v13']), flush=True)
        t = time.process_time()
        hp = AN6.hint_fast(b, defs, proof)
        t1 = time.process_time()
        hk = V13H.check_hinted(b, dict(defs=defs, proof=hp))
        out.update(hint_gen_cpu=round(t1 - t, 1), hinted=hk, hinted_cpu=round(time.process_time() - t1, 2))
        print(json.dumps(out, default=str), flush=True)
        res[f'M{i}'] = out
        (OUT / 'run.json').write_text(json.dumps(res, indent=1, default=str))


if __name__ == '__main__':
    main(*sys.argv[1:])
