"""V20-13: a clue-cycle refutation for decoded Futoshiki sources (U19-16 declined 7 reversed-clue UNSAT members whose
clue edges form a directed cycle).
Decoding: U19-16's decode_chains, unchanged except that on a cycle it returns the clue graph instead of declining
(source text patched at that one return; everything before it is U19-16's exact decoding). Per clue edge A -> B the
forbidden value pairs are ge (B > A, strict) or gt (B >= A by the clue nogoods alone); a gt edge is strict as well when
the source has the binary clauses (-x(A, r), -x(B, r)) for every value r (A, B in one line: the equal-value pairs share a
group and are filtered out of the clue nogoods -- found in the smoke test, where all 7 cycles had only gt edges).
Route: find a directed cycle through a strict edge (for each strict edge (A, B): a path B ->* A by BFS); none: decline.
Walk the cycle repeatedly, A_0, A_1, ... with lower bounds lb_0 = 0, lb_t = lb_(t-1) + [edge strict]; at step t emit
the units -x(A_t, r) for r < lb_t (value ranks of the decoding); stop when lb_t = k, then the empty clause.
Each unit is RUP: x(A_t, r) with r < lb_t excludes, through the edge's clue nogoods, x(A_(t-1), v) for v >= r
(strict) or v > r; the earlier units exclude v < lb_(t-1); since r <= lb_(t-1) (strict) or r < lb_(t-1), A_(t-1)'s
ALO clause conflicts. The empty clause: A_t's ALO clause with every value excluded.
Certificate: oracle-cert-1 kind rup (proof file), checked by verifier/verify_certificate_v11.py in a separate process.
Panel: AT1's 32 Futoshiki sources (AR4 20 + AS9 12, U19-16's work directories). The route runs only where decoding
finds a cycle; elsewhere it declines and U19-16's verdicts stand (reported from its run.json).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_v20_13_clue_cycle AR4_WORK AS9_WORK WORK
Written by Opus (Claude Opus 5.5) for todo.md task V20-13.
"""
from collections import deque
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/v20-13-clue-cycle')


def decoder():
    import experiments.claude_u19_16_chain_bound as U16
    src = Path(U16.__file__).read_text()
    a, b = src.index('def decode_chains(cnf, dec):'), src.index('def solve(')
    old = 'return None                                 # a clue cycle: no solution, left to the search'
    body = src[a:b]
    assert body.count(old) == 1
    body = body.replace(old, "return dict(cycle=True, per=per, ge=ge, gt=gt, edges=edges, cells=dict(cells), rank=rank, val=val, cell=cell, k=k)")
    env = {}
    exec(compile('from collections import defaultdict\n' + body, 'v20_13_decode', 'exec'), env)
    return env['decode_chains']


def refute(ch, cnf):
    k, cells, edges = ch['k'], ch['cells'], ch['edges']
    bins = {tuple(sorted(c)) for c in cnf if len(c) == 2}
    same = lambda A, B: all(tuple(sorted((-cells[A][r], -cells[B][r]))) in bins for r in range(k))
    strict = {e: ch['per'][e] == ch['ge'] or same(*e) for e in edges}
    out = {}
    for A, B in edges:
        out.setdefault(A, []).append(B)
    for (A, B), s in sorted(strict.items()):
        if not s:
            continue
        prev, dq = {B: None}, deque([B])
        while dq and A not in prev:
            u = dq.popleft()
            for w in out.get(u, []):
                if w not in prev:
                    prev[w] = u
                    dq.append(w)
        if A in prev:
            path, u = [], A
            while u is not None:
                path.append(u)
                u = prev[u]
            cyc = [A] + path[::-1][:-1]                 # A, B, ..., (back to A)
            break
    else:
        return None, None
    proof, lb, t = [], 0, 0
    L = len(cyc)
    while lb < k:
        t += 1
        a, b = cyc[(t - 1) % L], cyc[t % L]
        lb += 1 if strict[(a, b)] else 0
        if lb >= k:
            break
        proof += [[-cells[b][r]] for r in range(lb)]
    proof += [[-cells[cyc[t % L]][r]] for r in range(k - 1)]
    proof.append([])
    return proof, dict(cycle_len=L, strict_edges=sum(strict[(cyc[i], cyc[(i + 1) % L])] for i in range(L)), steps=t)


def main(ar4, as9, work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_as2_latin_route as AS2
    import verify_model as VM
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    dc = decoder()
    u16 = {r['source']: r for r in json.loads(Path('experiments/results/u19-16-chain-bound/run.json').read_text())['rows']}
    rows = []
    for w, res in ((as9, 'as9-futoshiki-large'), (ar4, 'ar4-futoshiki')):
        man = {m['name']: m for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text())}
        for p in sorted(Path(w, 'src').glob('*.cnf')):
            m = man[p.stem]
            raw = p.read_bytes()
            cnf = [tuple(c) for c in VM.read_dimacs(raw)]
            t = time.process_time()
            dec, _ = AS2.decode(cnf)
            ch = dc(cnf, dec) if dec else None
            row = dict(set=res, source=p.stem, n=m['n'], k=m['k'], kind=m['kind'], truth=m['truth'], u19_16=u16[p.stem].get('verdict'))
            if not (ch and ch.get('cycle')):
                row['route'] = 'declined (no cycle)'
                row['verdict'] = row['u19_16']
                rows.append(row)
                print(json.dumps(row), flush=True)
                continue
            proof, info = refute(ch, cnf)
            row['route_cpu'] = round(time.process_time() - t, 3)
            if proof is None:
                row.update(route='declined (no strict cycle)', verdict=row['u19_16'])
            else:
                (work / f'{p.stem}.cnf').write_bytes(raw)
                (work / f'{p.stem}.rup').write_text(''.join(' '.join(map(str, c + [0])) + '\n' for c in proof))
                (work / f'{p.stem}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', kind='rup', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                                                         proof=f'{p.stem}.rup')))
                t = time.time()
                r = subprocess.run([sys.executable, 'verifier/verify_certificate_v11.py', str(work / f'{p.stem}.cert.json')], capture_output=True, text=True)
                row.update(route='cycle', lines=len(proof), check=(r.returncode, r.stdout.strip()[-200:]), check_wall=round(time.time() - t, 2),
                           verdict='UNSAT' if r.returncode == 0 else 'check failed', **info)
            rows.append(row)
            print(json.dumps(row), flush=True)
    exact = lambda v, tr: v == ('SAT' if tr else 'UNSAT')
    s = dict(load=os.getloadavg(), sources=len(rows), cycle_route=sum(r['route'] == 'cycle' for r in rows),
             certified=sum(r['route'] == 'cycle' and r['verdict'] == 'UNSAT' for r in rows), exact=sum(exact(r['verdict'], r['truth']) for r in rows),
             u19_16_exact=sum(exact(r['u19_16'], r['truth']) for r in rows),
             wrong=[r['source'] for r in rows if r['verdict'] in ('SAT', 'UNSAT') and not exact(r['verdict'], r['truth'])])
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:4])
