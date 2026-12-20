"""K20-12: a direct apex repair for edge-added Mycielski graphs (Z20-08: greedy edge removal has no gradient on add5).
FROZEN HERE BEFORE ANY RUN.
Tolerant peel (on the colouring graph from AK6.colouring_structure), at each level on vertex set V (|V| = 2m + 1):
  * apex candidates z with exactly m neighbours in V (an added edge at the apex makes it decline -- recorded);
  * U = N(z) & V; every edge inside U is deleted (shadows are independent in a Mycielski graph);
  * C = V - U - {z}; each copy c is matched to a shadow u by minimal symmetric difference between N(u) & V and
    (N(c) & C) | {z} (greedy in order of the best cost, ties by vertex number); for the pair, an element w of
    want(c) missing from N(u) marks the edge (c, w) inside C as added (deleted), an element of N(u) outside want(c)
    marks (u, w) as added (deleted);
  * at most K_MAX = 8 deletions in total; then the next level on C;
  * finally the plain peel chain (Z20-08's chain()) must succeed on the reduced graph down to K2.
The certificate is Z20-08's: V20-07.certificate on the ORIGINAL clause list with the reduced adjacency (every clause it
cites is a source clause), checked in-process by v13_hints and again by verify_certificate_v13_hints.py in a separate
process. A wrong guess can only make the check fail (decline), never a wrong answer.
Panel: Y20-20's 15 frozen sources (add1 / add5 / del1 / del5 / relabel for M6 / M7 / M8); 0 wrong required.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_k20_12_myc_repair WORK
Written by Opus (Claude Opus 5.5) for todo.md task K20-12.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/k20-12-myc-repair')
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
            if len(adj[z] & V) != m:
                continue
            U = adj[z] & V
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
            dels = set((min(a, b), max(a, b)) for a, b in inner)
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
    certs = work / 'k2012certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for m in json.loads(Path('experiments/results/y20-20-myc-perturbed/manifest.json').read_text()):
        raw = (work / 'src' / f"{m['name']}.cnf").read_bytes()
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
