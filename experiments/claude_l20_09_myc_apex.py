"""L20-09: K20-12's tolerant peel with apex candidates of m + j neighbours (j <= J_MAX = 2): the j surplus apex edges are
chosen as those whose removal leaves N(z) independent, or failing that, those to the neighbours with the largest degree
inside N(z); everything else is K20-12's repair unchanged (shadow-internal edges deleted, copies matched by minimal
symmetric difference, at most K_MAX = 8 deletions, final exact peel chain to K2, certificate on the ORIGINAL clauses
checked by v13_hints in-process and in a separate process). FROZEN HERE BEFORE ANY RUN.
Panel: Y20-20's 15 frozen sources plus fresh add-k sources (AH4.mycielski(i), i = 6, 7, coloured with i - 1 colours,
k = 1..8 random non-edges added, seed 'l20-09:<i>:<k>', blinded as Y20-20) -- 16 more, all UNSAT (supergraphs); 0 wrong.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_l20_09_myc_apex WORK
Written by Opus (Claude Opus 5.5) for todo.md task L20-09 (from K20-12's module).
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/l20-09-myc-apex')
J_MAX = 2
K_MAX = 8


def repair(adj, n):
    adj = {v: set(adj[v]) for v in range(n)}
    removed = []

    def drop(a, b):
        if b in adj[a]:
            adj[a].discard(b)
            adj[b].discard(a)
            removed.append([a, b])
    V = set(range(n))
    while len(V) > 2:
        if (len(V) - 1) % 2:
            return None, removed, f'odd level size {len(V)}'
        m = (len(V) - 1) // 2
        done = False
        for z in sorted(V, key=lambda x: (abs(len(adj[x] & V) - m), x)):
            surplus = len(adj[z] & V) - m
            if surplus < 0 or surplus > J_MAX:
                continue
            N = adj[z] & V
            cut = []
            if surplus:
                inner_deg = sorted(N, key=lambda u: (-len(adj[u] & N), u))
                cut = inner_deg[:surplus]
            U = N - set(cut)
            C = V - U - {z}
            trial = list(removed)
            inner = [(a, b) for a in U for b in U if a < b and b in adj[a]]
            pairs = []
            cost = {}
            for c in C:
                want = (adj[c] & C) | {z}
                for u in U:
                    have = adj[u] & V
                    cost[(c, u)] = len(want ^ have)
            used_u, used_c = set(), set()
            for (c, u), k in sorted(cost.items(), key=lambda t: (t[1], t[0])):
                if c in used_c or u in used_u:
                    continue
                pairs.append((c, u))
                used_c.add(c)
                used_u.add(u)
            if len(pairs) != len(C):
                continue
            dels = set((min(a, b), max(a, b)) for a, b in inner) | {(min(z, u), max(z, u)) for u in cut}
            for c, u in pairs:
                want = (adj[c] & C) | {z}
                have = (adj[u] & V) - {a for a, b in inner if b == u} - {b for a, b in inner if a == u}
                for w in want - have:
                    if w != z:
                        dels.add((min(c, w), max(c, w)))
                for w in have - want:
                    dels.add((min(u, w), max(u, w)))
            if len(removed) + len(dels) > K_MAX:
                continue
            for a, b in sorted(dels):
                drop(a, b)
            V = C
            done = True
            break
        if not done:
            return None, removed, f'no tolerant peel at {len(V)} vertices'
    return adj, removed, 'ok'


def main(work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import verify_certificate_v13_hints as V13H
    import experiments.claude_ak6_mycielski_route as AK6
    import experiments.claude_v20_07_constructive_hints as V07
    import experiments.claude_z20_08_myc_subgraph as Z08
    work = Path(work)
    certs = work / 'l2009certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    items = [(m, (work / 'src' / f"{m['name']}.cnf").read_bytes()) for m in json.loads(Path('experiments/results/y20-20-myc-perturbed/manifest.json').read_text())]
    import random as _r
    import experiments.claude_ah4_mycielski as AH4
    import experiments.claude_ac17_lineages as AC17
    for i in (6, 7):
        n0, E0 = AH4.mycielski(i)
        Es = {tuple(sorted(e)) for e in E0}
        non = [(a, b) for a in range(n0) for b in range(a + 1, n0) if (a, b) not in Es]
        for kk in range(1, 9):
            rng = _r.Random(f'l20-09:{i}:{kk}')
            E2 = sorted(Es | set(rng.sample(non, kk)))
            cnf = AH4.colouring(n0, E2, i - 1)
            ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
            raw2 = AC17.dimacs(AC17.blind(cnf, f'l20-09:blind:{ch}'))
            items.append((dict(name=ch[:16], tag=f'M{i}:fresh_add{kk}', truth=False), raw2))
    for m, raw in items:
        b = [tuple(c) for c in VM.read_dimacs(raw)]
        t = time.process_time()
        st, why = AK6.colouring_structure(b)
        row = dict(tag=m['tag'], truth=m['truth'])
        if st is None:
            row.update(result='declined', reason=why, cpu=round(time.process_time() - t, 2))
        else:
            lits, adj0, k = st
            n = len(lits)
            adj, removed, why = repair(adj0, n)
            row.update(removed=len(removed), reason=why)
            rec = None
            if adj is not None:
                levels, okc = Z08.chain(adj, n)
                if okc:
                    depth = len(levels) + 2
                    if k <= depth - 1:
                        skip = depth - (k + 1)
                        rec = dict(lits=lits, levels=levels[skip:], k=k, depth=depth, skipped=skip)
                    else:
                        row['reason'] = f'{k} colours >= chi = {depth}'
                else:
                    row['reason'] = 'chain fails after repair'
            row['search_cpu'] = round(time.process_time() - t, 2)
            if rec is None:
                row['result'] = 'declined'
            else:
                t = time.process_time()
                defs, hp = V07.certificate(b, rec, adj, max(abs(l) for c in b for l in c))
                ok, rr = V13H.check_hinted(b, dict(defs=defs, proof=hp))
                h = hashlib.sha256(raw).hexdigest()
                (certs / f"{m['name']}.cnf").write_bytes(raw)
                cp = certs / f"{m['name']}.cert.json"
                cp.write_text(json.dumps(dict(format='oracle-cert-13h', kind='extended_lrat', cnf_sha256=h, defs=defs, proof=hp)))
                v = subprocess.run([sys.executable, 'verifier/verify_certificate_v13_hints.py', str(cp)], capture_output=True, text=True)
                row.update(depth=rec['depth'], lines=len(hp), cert_cpu=round(time.process_time() - t, 2), hinted=[ok, rr],
                           v13h=(v.stdout.strip().splitlines() or [''])[-1][:80], result='certified' if ok is True else 'rejected')
        row['wrong'] = row['result'] == 'certified' and m['truth'] is True
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, wrong=sum(r['wrong'] for r in rows)), indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
