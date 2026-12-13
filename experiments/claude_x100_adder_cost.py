"""X100: per-source cost of the adder route (growing-family bound, after X91 / X94).

X94: X90's blind adder certificates scale near-linearly in lines but the one-clock limit is the source size (k = 2,
n = 96; k = 3 / 4, n = 64). Profile (X100 doc): at k = 2, n = 128 the build spends most of its time in X60.holes_of's
dict-based union-find and in X90's per-node value tables (unit propagation at every one of the 513 tree nodes,
although X90 already replays the lemmas of equal gadget keys); v4's own cost (parse, normalize, per-reference
canonical forms) is fixed. Two output-preserving changes, verifier untouched (v4):
  holes_of   X60's partition with an array-based union-find (same groups, same hole and clause order)
  tables     each node's value table cached by (X90's gadget key, the children's output signs) in frame coordinates
             (value xor the node's sign normalization) and mapped back, instead of recomputed by UP
Certificates are compared byte for byte with X90's on every instance. Inputs: X94's V72 adder weak PHP, k = 2, 3, 4,
n = 64, 96, 128, 192. Measured in process (parse / holes / construct / write / v4 verify CPU, X90 vs X100,
interleaved) and cold (X100's worker, RLIMIT_CPU = 10 s, against X90's worker).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x100_adder_cost WORKDIR
  python3 -m experiments.claude_x100_adder_cost one ARM CNF OUTDIR   (cold worker; ARM = x90 or x100)
Written by Opus (Claude Opus 5.5) for todo.md task X100.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

import experiments.claude_w116_tree_recognition as W116
import experiments.claude_x60_shape_classes as X60
import experiments.claude_x90_binary_fallback as X90

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/x100-adder-cost')


def holes_of(cnf):
    """X60.holes_of with an array-based union-find; identical output."""
    import experiments.claude_w84_pigeon_orientation as W84
    fam = W84.pigeon_family(cnf)
    famset = {tuple(c) for c in fam}
    nv = max(abs(l) for c in cnf for l in c)
    parent = list(range(nv + 1))

    def find(v):
        while parent[v] != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v
    rest = [c for c in cnf if tuple(c) not in famset]
    for c in rest:
        a = find(abs(c[0]))
        for l in c[1:]:
            b = find(abs(l))
            if a != b:
                parent[a] = b
                a = b
    occ = defaultdict(list)
    for c in fam:
        for l in c:
            occ[find(abs(l))].append(l)
    local = defaultdict(list)
    for c in rest:
        local[find(abs(c[0]))].append(list(c))
    holes = []
    for h in sorted(occ, key=lambda h: min(abs(l) for l in occ[h])):
        pos = {abs(l): l for l in occ[h]}
        order, seen = [], set()
        for c in local[h]:
            for l in c:
                if abs(l) in pos and abs(l) not in seen:
                    seen.add(abs(l))
                    order.append(pos[abs(l)])
        order += [l for l in occ[h] if abs(l) not in seen]
        holes.append(dict(lits=order, local=local[h]))
    return fam, holes


def up(clauses, asg):
    """Unit propagation over a few clauses; returns the extended assignment or None on conflict."""
    asg = dict(asg)
    changed = True
    while changed:
        changed = False
        for c in clauses:
            free, sat = [], False
            for l in c:
                v = asg.get(abs(l))
                if v is None:
                    free.append(l)
                elif v == (l > 0):
                    sat = True
                    break
            if sat:
                continue
            if not free:
                return None
            if len(free) == 1:
                asg[abs(free[0])] = free[0] > 0
                changed = True
    return asg


def proof(lits, local, k):
    nodes, root = W116.recover(lits, local)
    leaves = W116.order(nodes, root)
    c = k + 1
    top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in lits])
    import experiments.claude_w89_adder_tree_counter as W89
    R = W89.tree_registers(list(leaves), c, top)
    lines, cache, keys, lemmas, table, tcache = [], {}, {('sgn', abs(l)): (1 if l > 0 else -1) for l in lits}, {}, {}, {}
    stats = dict(nodes=0, shapes=0, replayed=0, patterns=0, tables_replayed=0)

    def tree_clauses(A, B, r):
        out = []
        for i in range(len(A) + 1):
            for j in range(len(B) + 1):
                n = i + j + 1
                if n <= len(r):
                    cl = [-r[n - 1]] + ([A[i]] if i < len(A) else []) + ([B[j]] if j < len(B) else [])
                    if len(cl) > 1:
                        out.append(cl)
        return out

    def emit(rup, target, bits, out):
        def rec(sigma):
            cl = target + [-l for l in sigma]
            if rup.implied(cl):
                rup.add(cl)
                out.append(cl)
                return
            if len(sigma) == len(bits):
                raise W116.Decline(f'branch not closed by UP: {cl[:8]}')
            rec(sigma + [bits[len(sigma)]])
            rec(sigma + [-bits[len(sigma)]])
            if not rup.implied(cl):
                raise W116.Decline('resolvent not RUP')
            rup.add(cl)
            out.append(cl)
        rec([])

    def values(g):
        d = nodes[g]
        if d['kids'] is None:
            v = abs(d['leaves'][0])
            pos = d['leaves'][0] > 0
            return {0: {((v, not pos),)}, 1: {((v, pos),)}}
        a, b = d['kids']
        S = W116.outputs(nodes, local, g)
        own = [local[i] for i in d['clauses']]
        t, seen = defaultdict(set), {}
        for va, PA in table[a].items():
            for vb, PB in table[b].items():
                for pa in PA:
                    for pb in PB:
                        asg = up(own, dict(pa + pb))
                        if asg is None:
                            continue
                        if any(s not in asg for s in S):
                            raise W116.Decline('outputs not set by UP')
                        P = tuple((s, asg[s]) for s in S)
                        if seen.setdefault(P, va + vb) != va + vb:
                            raise W116.Decline('one pattern, two values')
                        t[va + vb].add(P)
        return dict(t)

    def walk(g, lo, hi):
        d = nodes[g]
        if d['kids'] is None:
            table[g] = values(g)
            return
        a, b = d['kids']
        mid = lo + (hi - lo) // 2
        walk(a, lo, mid)
        walk(b, mid, hi)
        stats['nodes'] += 1
        S = W116.outputs(nodes, local, g)
        inner = [v for v in d['vars'] if v not in S]
        kidsout = W116.outputs(nodes, local, a) + W116.outputs(nodes, local, b)
        bits = kidsout + inner
        r = R[(lo, hi)]
        is_root = d['parent'] is None
        own, sgn = W116.shape_key(nodes, local, g, S, inner, kidsout)
        rel = tuple(sgn.get(x, 1) * keys.get(('sgn', x), 1) for x in kidsout)
        key = (own, len(r), keys.get(a, 'L'), keys.get(b, 'L'), rel, is_root)
        frame = kidsout + S + inner
        pos = {v: i for i, v in enumerate(frame)}
        # X100: the value table depends only on the key (own clauses up to the frame map and signs, the children's
        # keys and relative signs); computed once per key in frame coordinates (value xor sign) and mapped back
        tkey = (key, tuple(keys.get(('sgn', x), 1) for x in kidsout))
        if tkey in tcache:
            stats['tables_replayed'] += 1
            table[g] = {v: {tuple((frame[i], val != (sgn.get(frame[i], 1) < 0)) for i, val in P) for P in Ps} for v, Ps in tcache[tkey].items()}
        else:
            table[g] = values(g)
            tcache[tkey] = {v: {tuple((pos[s], val != (sgn.get(s, 1) < 0)) for s, val in P) for P in Ps} for v, Ps in table[g].items()}
        keys[g] = key
        for x in S:
            keys[('sgn', x)] = sgn.get(x, 1)
        rpos = {x: i for i, x in enumerate(r)}
        if key in cache:
            stats['replayed'] += 1
            targets, body = cache[key]
            back = lambda kind, i, s: (r[i] if kind == 'R' else frame[i] * sgn.get(frame[i], 1)) * s
            lemmas[g] = [[back(*x) for x in row] for row in targets]
            lines.extend([back(*x) for x in row] for row in body)
            return
        stats['shapes'] += 1
        Rk = lambda x, lo_, hi_: R[(lo_, hi_)] if nodes[x]['kids'] else [nodes[x]['leaves'][0]]
        gad = [local[i] for i in d['clauses']] + lemmas.get(a, []) + lemmas.get(b, []) + \
            tree_clauses(Rk(a, lo, mid), Rk(b, mid, hi), r) + ([[r[c - 1]]] if is_root and len(r) >= c else [])
        rup = VC.RUP(VC.normalize(gad))
        found = []
        for v in range(1, len(r) + 1):
            for u in sorted(table[g]):
                if u >= v:
                    break
                for P in sorted(table[g][u]):
                    found.append([-r[v - 1]] + [(-s if val else s) for s, val in P])
        stats['patterns'] += len(found)
        body = []
        for t_ in found:
            emit(rup, t_, bits, body)
        if is_root:
            emit(rup, [], S, body)
        lemmas[g] = found
        lines.extend(body)

        def canon(l):
            x = abs(l)
            if x in rpos:
                return ('R', rpos[x], 1 if l > 0 else -1)
            return ('P', pos[x], (1 if l > 0 else -1) * sgn.get(x, 1))
        cache[key] = ([[canon(l) for l in row] for row in found], [[canon(l) for l in row] for row in body])
    walk(root, 0, len(leaves))
    if not lines or lines[-1] != []:
        raise W116.Decline('no empty clause')
    return leaves, lines, stats


def construct(cnf):
    """X90's construct with X100's holes_of and cached value tables."""
    saved, saved_h = W116.proof, X60.holes_of
    W116.proof = lambda lits, local, k, mode='monotone': proof(lits, local, k)
    X60.holes_of = holes_of
    try:
        return W116.construct(cnf)
    finally:
        W116.proof, X60.holes_of = saved, saved_h


def measure(cnf_bytes, arm):
    import verify_model as VM
    t = time.process_time()
    cnf = [tuple(c) for c in VM.read_dimacs(cnf_bytes)]
    parse = time.process_time() - t
    t = time.process_time()
    cert, info = (X90.construct if arm == 'x90' else construct)(cnf)
    build = time.process_time() - t
    return cert, dict(parse=round(parse, 3), build=round(build, 3), lines=info.get('proof_lines') or info.get('lines'), stage=info.get('stage'))


def worker(arm, cnf_path, outdir):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    import verify_certificate_v4 as V4
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    raw = Path(cnf_path).read_bytes()
    cert, info = measure(raw, arm)
    say(step='build', **info)
    if cert is None:
        say(final='declined')
        return
    name = Path(cnf_path).stem + '__' + arm
    p = Path(outdir) / f'{name}.cert.json'
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), **cert)))
    t = time.process_time()
    ok, why = V4.verify(p)
    say(final='certified' if ok else 'rejected', reason=why, verify=round(time.process_time() - t, 3))


def call(arm, path, d):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x100_adder_cost', 'one', arm, str(path), str(d)], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    return dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'), cpu=fin['cpu'] if fin else 10.0)


def main(work):
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_w6_cold_union as W6
    import verify_certificate_v4 as V4
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    rows = []
    with (OUT / 'run.jsonl').open('w') as f:
        for k in (2, 3, 4):
            for n in (64, 96, 128, 192):
                raw = W6.dimacs([list(c) for c in V72.wphp(k, n, False, 'adder')]).encode()
                p = work / f'adder_{k}_{n}.cnf'
                p.write_bytes(raw)
                r = dict(k=k, n=n, sha256=hashlib.sha256(raw).hexdigest())
                certs = {}
                for arm in (('x90', 'x100') if (k + n) % 2 == 0 else ('x100', 'x90')):
                    cert, info = measure(raw, arm)
                    certs[arm] = json.dumps(cert, sort_keys=True)
                    r[arm] = info
                r['identical_certificate'] = certs['x90'] == certs['x100']
                q = work / f'adder_{k}_{n}.cert.json'
                q.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=r['sha256'], **json.loads(certs['x100']))))
                t = time.process_time()
                ok, why = V4.verify(q)
                r['verify'] = dict(ok=ok, reason=why, cpu=round(time.process_time() - t, 3))
                r['cold'] = {arm: call(arm, p, work) for arm in ('x90', 'x100')}
                rows.append(r)
                f.write(json.dumps(r) + '\n')
                f.flush()
                print(json.dumps(dict(k=k, n=n, same=r['identical_certificate'], x90=r['x90'], x100=r['x100'], verify=r['verify'], cold=r['cold'])), flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:5])
    else:
        main(sys.argv[1])
