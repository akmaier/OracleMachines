"""V20-12: the 'ec_d6' C7 sources (w6:03121, 63 variables, 630 clauses; w6:03141, its renamed form, 123 / 1,230), unknown
to z3 at 1,800 s and V89 at 3,600 s (V89 with x1 fixed by the global-negation symmetry: still timeout at 600 s, probe).
Structure read from the clauses only: the clauses come in NAE pairs (a 4-clause and its full negation). Two NAE
4-sets lie in one block when they share >= 2 variables; each block must have exactly 6 variables, carry all 15 NAE
4-subsets with one literal orientation (s_1 x_1, ..., s_6 x_6) up to a global flip per 4-set, and blocks meet in at
most one variable -- otherwise the route declines. NAE on every 4-subset of 6 literals means exactly 3 are true, so
the literals have odd parity: XOR of the block's variables = 1 + #(negative orientations) (mod 2).
Certificate (verifier v22, new, 'rup_xor'): per block the 32 clauses spelling out that equation as RUP lemmas (each
forbids one assignment of the six with an even number of true literals: then four literals are equal and an NAE clause
of the block is falsified, so unit propagation conflicts at once), then the block equations; when every variable lies
in exactly two blocks they sum to 0 on the left and to #blocks + (sum of orientation signs) on the right -- the
contradiction when that is odd (the handshake argument: 3 * #blocks true incidences, each variable counted twice).
v22 checks the lemmas by RUP and the equations by v1's XOR check over source + lemmas. Mutations: one lemma dropped
(its equation then lacks a clause), one right-hand side flipped, one equation dropped, a unit lemma that is not implied prepended -- all rejected.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_v20_12_nae_parity W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task V20-12.
"""
from collections import Counter, defaultdict
from itertools import combinations, product
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/v20-12-nae-parity')


def route(cnf):
    S = {tuple(sorted(c)) for c in cnf}
    nae = {}
    for c in S:
        if len(c) == 4 and tuple(sorted(-l for l in c)) in S:
            nae.setdefault(tuple(sorted(abs(l) for l in c)), c)
    if not nae:
        return None, 'no NAE pairs'
    keys = list(nae)
    par = {k: k for k in keys}

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    byv = defaultdict(list)
    for k in keys:
        for v in k:
            byv[v].append(k)
    for v, ks in byv.items():
        for a, b in combinations(ks, 2):
            if len(set(a) & set(b)) >= 2:
                par[find(a)] = find(b)
    groups = defaultdict(list)
    for k in keys:
        groups[find(k)].append(k)
    blocks = []
    for ks in groups.values():
        vs = sorted({v for k in ks for v in k})
        if len(vs) != 6 or len(ks) != 15:
            return None, f'block with {len(vs)} variables / {len(ks)} NAE sets'
        c0 = nae[ks[0]]
        sgn = {abs(l): (1 if l > 0 else -1) for l in c0}  # orientation: the first NAE clause's literals; the rest through
        changed = True                                    # 4-sets sharing an oriented variable
        while changed:
            changed = False
            for k in ks:
                c = nae[k]
                known = [l for l in c if abs(l) in sgn]
                if not known or all(abs(l) in sgn for l in c):
                    continue
                f = sgn[abs(known[0])] * (1 if known[0] > 0 else -1)      # +1 if the clause's literal agrees with the orientation
                for l in c:
                    sgn.setdefault(abs(l), f * (1 if l > 0 else -1))
                changed = True
        if len(sgn) != 6:
            return None, 'orientation incomplete'
        for k in ks:                                     # every NAE set agrees with the orientation up to a global flip
            c = nae[k]
            rel = {sgn[abs(l)] * (1 if l > 0 else -1) for l in c}
            if len(rel) != 1:
                return None, 'inconsistent orientation'
        blocks.append((vs, sgn))
    inc = Counter(v for vs, _ in blocks for v in vs)
    if any(len(set(a[0]) & set(b[0])) > 1 for a, b in combinations(blocks, 2)):
        return None, 'blocks overlap in more than one variable'
    if set(inc.values()) != {2}:
        return None, f'variable incidences {dict(Counter(inc.values()))} (need every variable in exactly two blocks)'
    lemmas, eqs = [], []
    for vs, sgn in blocks:
        b = (1 + sum(sgn[v] < 0 for v in vs)) % 2
        for bits in product((0, 1), repeat=6):
            if sum(bits) % 2 == b:
                continue
            lemmas.append([-v if bit else v for v, bit in zip(vs, bits)])   # forbids x = bits (wrong parity)
        eqs.append([vs, b])
    rhs = sum(b for _, b in eqs) % 2
    if rhs != 1:
        return None, 'equations sum to 0 = 0 (no contradiction)'
    return dict(lemmas=lemmas, equations=eqs), dict(blocks=len(blocks), nae_sets=len(nae), negative_orientations=sum(sum(s[v] < 0 for v in vs) for vs, s in blocks))


def main(w6, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}

    def v22(name, raw, cert):
        (work / f'{name}.cnf').write_bytes(raw)
        (work / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-22', kind='rup_xor', cnf_sha256=hashlib.sha256(raw).hexdigest(), **cert)))
        t = time.time()
        r = subprocess.run([sys.executable, 'verifier/verify_certificate_v22.py', str(work / f'{name}.cert.json')], capture_output=True, text=True)
        info = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else dict(verified=False, reason=r.stderr[-200:])
        return dict(verified=info['verified'], reason=info['reason'], wall=round(time.time() - t, 2))
    for sid in ('03121', '03141'):
        raw = (Path(w6) / 'src' / f'{sid}.cnf').read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        t = time.process_time()
        cert, info = route(cnf)
        r = dict(clauses=len(cnf), vars=len({abs(l) for c in cnf for l in c}), route_cpu=round(time.process_time() - t, 3))
        if cert is None:
            r['declined'] = info
        else:
            r.update(info, lemmas=len(cert['lemmas']), equations=len(cert['equations']), v22=v22(sid, raw, cert))
            if sid == '03121':
                m = {}
                m['lemma dropped'] = v22('m1', raw, dict(cert, lemmas=cert['lemmas'][1:]))
                e2 = [list(e) for e in cert['equations']]
                e2[0] = [e2[0][0], 1 - e2[0][1]]
                m['rhs flipped'] = v22('m2', raw, dict(cert, equations=e2))
                m['equation dropped'] = v22('m3', raw, dict(cert, equations=cert['equations'][1:]))
                m['false lemma'] = v22('m4', raw, dict(cert, lemmas=[[cert['equations'][0][0][0]]] + cert['lemmas']))
                r['mutations'] = m
        res[f'w6:{sid}'] = r
        print(json.dumps({sid: r}), flush=True)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
