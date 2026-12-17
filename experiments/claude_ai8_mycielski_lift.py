"""AI8: M_i with i - 1 colours refuted by lifting the M_(i-1) refutation through the shadow / apex construction
(Mycielski's argument), as an extended-RUP certificate checked by verifier v13.

Graph and encoding: AH4's (mycielski(i): M_(i+1) = mu(M_i) on vertices 0..n-1 (copy), n..2n-1 (shadows: n + v is
adjacent to every neighbour of v), 2n (apex, adjacent to every shadow); colouring(n, E, k): x(v, a) with at-least-one,
pairwise at-most-one, and an edge conflict per edge and colour).
Argument (all sizes): suppose M_i has an (i - 1)-colouring x and the apex has colour c. Recolour the copy of M_(i-1):
  g(v) = a  iff  x(v) = a, or x(v) = c and x(shadow(v)) = a          (a != c)
g is a proper (i - 2)-colouring of M_(i-1) (Mycielski), contradicting the level below. As a certificate, per apex colour
c and with the guard -x(apex, c) appended to every line (plus all enclosing levels' guards):
  definitions  p(v, a) = x(v, c) AND x(shadow(v), a),  y(v, a) = x(v, a) OR p(v, a)   (v in M_(i-1), a != c)
  lemmas       M_(i-1)'s colouring clauses over y, each by RUP from M_i's clauses and the definitions:
                 ALO  OR_a y(v, a)                                            (one line)
                 AMO  -x(v,a) v -y(v,b);  -p(v,a) v -y(v,b);  -y(v,a) v -y(v,b)    (three lines per pair)
                 edge -x(v,a) v -y(w,a);  -p(v,a) v -y(w,a);  -y(v,a) v -y(w,a)    (three lines per edge, colour)
  recursion    the same construction for M_(i-1) on the y literals with colours K - {c}, down to M_2 = K_2 with one
               colour (ALO, ALO, edge -> the guard)
then -x(apex, c) v guards follows for every c, and with ALO(apex) the guard clause (the empty clause at the top).
Every line is RUP over the source, the definitions and earlier lines (verified by v13). No search is used.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ai8_mycielski_lift WORK
Written by Opus (Claude Opus 5.5) for todo.md task AI8.
"""
from itertools import combinations
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v13 as V13   # noqa: E402

OUT = Path('experiments/results/ai8-mycielski-lift')


def graphs(i):
    """[(n_j, E_j, adj_j) for j = 2..i] with AH4's numbering."""
    import experiments.claude_ah4_mycielski as AH4
    out = []
    for j in range(2, i + 1):
        n, E = AH4.mycielski(j)
        out.append((n, E))
    return out


def certificate(i):
    """(defs, proof) refuting AH4's colouring(M_i, i - 1)."""
    import experiments.claude_ah4_mycielski as AH4
    G = graphs(i)
    n, E = G[-1]
    k = i - 1
    top = [n * k]                                           # AH4's x(v, c) = v k + c + 1
    defs, proof = [], []

    def fresh(op, lits):
        top[0] += 1
        defs.append([top[0], op, lits])
        return top[0]

    def level(j, K, X, guard):
        """refute M_j's colouring with colours K over literals X[(v, a)], every line or-ed with guard."""
        nj, Ej = G[j - 2]
        if j == 2:
            proof.append(list(guard))                       # ALO(0), ALO(1), edge -> guard
            return
        m, Em = G[j - 3]                                    # M_(j-1): copy 0..m-1, shadows m.., apex 2m
        apex = 2 * m
        nbr = {v: set() for v in range(m)}
        for a, b in Em:
            nbr[a].add(b)
            nbr[b].add(a)
        for c in K:
            K2 = [a for a in K if a != c]
            g2 = guard + [-X[(apex, c)]]
            Y, P = {}, {}
            for v in range(m):
                for a in K2:
                    P[(v, a)] = fresh('and', [X[(v, c)], X[(m + v, a)]])
                    Y[(v, a)] = fresh('or', [X[(v, a)], P[(v, a)]])
            for v in range(m):
                proof.append([Y[(v, a)] for a in K2] + g2)
                for a, b in combinations(K2, 2):
                    proof.append([-X[(v, a)], -Y[(v, b)]] + g2)
                    proof.append([-P[(v, a)], -Y[(v, b)]] + g2)
                    proof.append([-Y[(v, a)], -Y[(v, b)]] + g2)
            for v, w in Em:
                for a in K2:
                    proof.append([-X[(v, a)], -Y[(w, a)]] + g2)
                    proof.append([-P[(v, a)], -Y[(w, a)]] + g2)
                    proof.append([-Y[(v, a)], -Y[(w, a)]] + g2)
            level(j - 1, K2, Y, g2)
        proof.append(list(guard))                            # every apex colour excluded, ALO(apex)

    X = {(v, a): v * k + a + 1 for v in range(n) for a in range(k)}
    level(i, list(range(k)), X, [])
    cnf = AH4.colouring(n, E, k)
    return cnf, defs, proof


def run(i, work):
    t0 = time.process_time()
    cnf, defs, proof = certificate(i)
    t1 = time.process_time()
    ok, why = V13.check_extended([tuple(c) for c in cnf], dict(defs=defs, proof=proof))
    t2 = time.process_time()
    nv = max(abs(l) for c in cnf for l in c)
    raw = (f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()
    base = Path(work) / f'M{i}_k{i - 1}'
    base.with_suffix('.cnf').write_bytes(raw)
    cert = dict(format='oracle-cert-13', kind='extended_rup', cnf_sha256=hashlib.sha256(raw).hexdigest(), defs=defs, proof=proof)
    Path(str(base) + '.cert.json').write_text(json.dumps(cert))
    p = subprocess.run([sys.executable, '-c', 'import resource, subprocess, sys; '
                        'r = subprocess.run([sys.executable, "verifier/verify_certificate_v13.py", sys.argv[1]], capture_output=True, text=True); '
                        'u = resource.getrusage(resource.RUSAGE_CHILDREN); print(r.stdout.strip(), round(u.ru_utime + u.ru_stime, 3))',
                        str(base) + '.cert.json'], capture_output=True, text=True)
    verdict, cli_cpu = p.stdout.rsplit(' ', 1)
    return dict(graph=f'M{i}', colours=i - 1, clauses=len(cnf), defs=len(defs), lines=len(proof),
                build_cpu=round(t1 - t0, 3), check_cpu=round(t2 - t1, 3), total_cpu=round(t2 - t0, 3),
                verified=ok, reason=why, cli=verdict, cli_cpu=float(cli_cpu),
                cnf_sha256=cert['cnf_sha256'], cert_sha256=hashlib.sha256(Path(str(base) + '.cert.json').read_bytes()).hexdigest())


def blinded(i, work):
    """AH4's blinded source for M_i with i - 1 colours (AC17.blind, seed 'ah4:blind:<canonical sha256>'), its sha256
    compared with AH4's manifest, and the certificate mapped through the same signed permutation (fresh definition
    variables lie above the source's variables and keep their numbers); checked by v13's CLI. Clause and literal order
    of the blinded file do not matter to v13."""
    import random
    import experiments.claude_ac17_lineages as AC17
    t0 = time.process_time()
    cnf, defs, proof = certificate(i)
    canon = AC17.dimacs(cnf)
    ch = hashlib.sha256(canon).hexdigest()
    raw = AC17.dimacs(AC17.blind(cnf, f'ah4:blind:{ch}'))
    man = json.loads(Path('experiments/results/ah4-mycielski/manifest.json').read_text())
    entry = next(m for m in man if m['canonical_sha256'] == ch)
    rng = random.Random(f'ah4:blind:{ch}')                 # AC17.blind's draws, in its order
    n = max(abs(l) for c in cnf for l in c)
    perm = list(range(1, n + 1))
    rng.shuffle(perm)
    sg = {v: rng.choice((1, -1)) for v in range(1, n + 1)}
    f = lambda l: sg[abs(l)] * perm[abs(l) - 1] * (1 if l > 0 else -1) if abs(l) <= n else l
    cert = dict(format='oracle-cert-13', kind='extended_rup', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                defs=[[y, op, [f(l) for l in lits]] for y, op, lits in defs], proof=[[f(l) for l in c] for c in proof])
    t1 = time.process_time()
    base = Path(work) / entry['name']
    base.with_suffix('.cnf').write_bytes(raw)
    Path(str(base) + '.cert.json').write_text(json.dumps(cert))
    p = subprocess.run([sys.executable, '-c', 'import resource, subprocess, sys; '
                        'r = subprocess.run([sys.executable, "verifier/verify_certificate_v13.py", sys.argv[1]], capture_output=True, text=True); '
                        'u = resource.getrusage(resource.RUSAGE_CHILDREN); print(r.stdout.strip(), round(u.ru_utime + u.ru_stime, 3))',
                        str(base) + '.cert.json'], capture_output=True, text=True)
    verdict, cli_cpu = p.stdout.rsplit(' ', 1)
    return dict(graph=f'M{i}', source=entry['name'], manifest_sha256_match=hashlib.sha256(raw).hexdigest() == entry['sha256'],
                map_cpu=round(t1 - t0, 3), cli=verdict, cli_cpu=float(cli_cpu))


def tamper(work):
    """v13 must reject: a stale definition variable, a literal over a later variable, a dropped lemma, a source clause
    flipped, and one edge clause removed from the source (the certificate uses it). Dropping a single lemma may be
    accepted: some lemmas are redundant for RUP (reported, not a soundness issue)."""
    cnf, defs, proof = certificate(6)
    cl = [tuple(c) for c in cnf]
    out = {}
    d = json.loads(json.dumps(defs)); d[0][0] = 3
    out['definition_not_fresh'] = V13.check_extended(cl, dict(defs=d, proof=proof))
    d = json.loads(json.dumps(defs)); d[0][2] = [d[1][0]]
    out['definition_forward_literal'] = V13.check_extended(cl, dict(defs=d, proof=proof))
    pr = proof[:5] + proof[6:]
    out['lemma_dropped'] = V13.check_extended(cl, dict(defs=defs, proof=pr))
    d = json.loads(json.dumps(defs)); d[0][1] = 'or'
    out['definition_op_flipped'] = V13.check_extended(cl, dict(defs=d, proof=proof))
    edge = next(j for j, c in enumerate(cl) if len(c) == 2 and (abs(c[0]) - 1) // 5 != (abs(c[1]) - 1) // 5)
    out['edge_clause_removed'] = V13.check_extended(cl[:edge] + cl[edge + 1:], dict(defs=defs, proof=proof))
    return {k: [bool(v[0]), v[1]] for k, v in out.items()}


def main(work):
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    rows = [run(i, work) for i in range(3, 8)]
    for r in rows:
        print(json.dumps(r), flush=True)
    b = [blinded(i, work) for i in (3, 4, 5, 6)]
    for r in b:
        print(json.dumps(r), flush=True)
    t = tamper(work)
    print(json.dumps(t, indent=1))
    import os
    s = dict(rows=rows, blinded=b, tamper=t, load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
