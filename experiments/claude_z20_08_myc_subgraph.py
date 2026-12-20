"""Z20-08: does a subgraph search extend the Mycielski gate (V20-23 recognition + V20-07 certificate) to edge-added
Mycielski graphs (Y20-20: add1 / add5 declined)? Deleting edges from the recognised colouring graph keeps any refutation of
the smaller graph's colouring a refutation of the source (its clauses are a subset), so the gate may search for a
spanning Mycielski subgraph. FROZEN HERE BEFORE ANY RUN.
Search (per source, 60 s CPU): AK6.colouring_structure -> (lits, adj, k); depth(adj) = number of Mycielski peels
(AK6.peel) that succeed from the full vertex set; if the peel chain reaches K2 the subgraph is recognised. Otherwise
greedy: try every edge's removal, keep the one with the largest depth (ties: first in sorted order), repeat, at most 8
removals; stop when recognised. A recognised subgraph (chi = depth + 2 > k) gives rec as V20-23.recognize_any does (the
embedded M_(k+1)); the certificate is V20-07.certificate on the ORIGINAL clause list with the reduced adjacency (every
clause it references is a source clause), checked in-process by v13_hints.check_hinted and again by
verifier/verify_certificate_v13_hints.py in a separate process (oracle-cert-13h).
Panel: Y20-20's 15 frozen sources (M6 / M7 / M8 at chi - 1 colours: add1, add5, del1, del5, relabel). Expected: add1 / add5
recognised after 1 / 5 removals; del1 / del5 (SAT) and relabel (exact recognition) unchanged; 0 wrong.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_z20_08_myc_subgraph WORK
Written by Opus (Claude Opus 5.5) for todo.md task Z20-08.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/z20-08-myc-subgraph')


def chain(adj, n):
    import experiments.claude_ak6_mycielski_route as AK6
    V, levels = set(range(n)), []
    while len(V) > 2:
        p = AK6.peel(V, adj)
        if p is None:
            return levels, False
        levels.append(p)
        V = p[1]
    return levels, len(V) == 2 and bool(adj[min(V)] & V)


def search(b, deadline):
    import experiments.claude_ak6_mycielski_route as AK6
    st, why = AK6.colouring_structure(b)
    if st is None:
        return None, why, []
    lits, adj, k = st
    n = len(lits)
    adj = {v: set(adj[v]) for v in range(n)}
    removed = []
    for _ in range(9):
        levels, ok = chain(adj, n)
        if ok:
            depth = len(levels) + 2
            if k > depth - 1:
                return None, f'{k} colours >= chi = {depth}', removed
            skip = depth - (k + 1)
            return (dict(lits=lits, levels=levels[skip:], k=k, depth=depth, skipped=skip), adj), 'ok', removed
        if len(removed) == 8:
            break
        best, bd = None, -1
        for v in range(n):
            for w in sorted(adj[v]):
                if w <= v:
                    continue
                if time.process_time() > deadline:
                    return None, 'search time', removed
                adj[v].discard(w)
                adj[w].discard(v)
                lv, ok2 = chain(adj, n)
                d = len(lv) + (100 if ok2 else 0)
                adj[v].add(w)
                adj[w].add(v)
                if d > bd:
                    best, bd = (v, w), d
        v, w = best
        adj[v].discard(w)
        adj[w].discard(v)
        removed.append([v, w])
    return None, 'no Mycielski subgraph within 8 removals', removed


def main(work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import verify_certificate_v13_hints as V13H
    import experiments.claude_v20_07_constructive_hints as V07
    work = Path(work)
    certs = work / 'z2008certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for m in json.loads(Path('experiments/results/y20-20-myc-perturbed/manifest.json').read_text()):
        raw = (work / 'src' / f"{m['name']}.cnf").read_bytes()
        b = [tuple(c) for c in VM.read_dimacs(raw)]
        t = time.process_time()
        r, why, removed = search(b, t + 60.0)
        row = dict(tag=m['tag'], truth=m['truth'], reason=why, removed=len(removed), search_cpu=round(time.process_time() - t, 2))
        if r is not None:
            rec, adj = r
            t = time.process_time()
            defs, hp = V07.certificate(b, rec, adj, max(abs(l) for c in b for l in c))
            ok, rr = V13H.check_hinted(b, dict(defs=defs, proof=hp))
            row.update(depth=rec['depth'], k=rec['k'], skipped=rec['skipped'], lines=len(hp), cert_cpu=round(time.process_time() - t, 2), hinted=[ok, rr])
            h = hashlib.sha256(raw).hexdigest()
            (certs / f"{m['name']}.cnf").write_bytes(raw)
            cp = certs / f"{m['name']}.cert.json"
            cp.write_text(json.dumps(dict(format='oracle-cert-13h', kind='extended_lrat', cnf_sha256=h, defs=defs, proof=hp)))
            v = subprocess.run([sys.executable, 'verifier/verify_certificate_v13_hints.py', str(cp)], capture_output=True, text=True)
            row['v13h'] = (v.stdout.strip().splitlines() or [''])[-1][:120]
            row['result'] = 'certified' if ok is True else 'rejected'
        else:
            row['result'] = 'declined'
        row['wrong'] = row['result'] == 'certified' and m['truth'] is True
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, wrong=sum(r['wrong'] for r in rows)), indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
