"""AL10: a parity route for graceful-cycle formulas -- recognizes AK12's encoding from blinded clauses and emits AL1's
v13 certificate for n = 1, 2 mod 4; declines otherwise.

Recognition (literal space; no variable numbers, signs or clause order):
  1. wide clauses: width w clauses; the largest width W must occur n times (vertex at-least-one clauses, W = n + 1)
     and width n exactly 2n times (edge and label at-least-one clauses over the y literals); every y literal must lie in
     exactly two of the width-n clauses.
  2. channel clauses: the width-3 clauses with two x literals (negated, of two different vertices) and one y literal.
     A width-n group is an edge group if its literals' channel clauses involve exactly two vertices, else a label
     group; n of each. Edge groups must form a single cycle over the vertices.
  3. label classes: binary clauses (-x, -x') joining literals of two different vertices group the x literals into n + 1
     classes (one per label), each with one literal per vertex.
  4. label numbers: the difference class (label group) d1 whose (label class, label class) pairs, read off the channel
     clauses, form one path over all n + 1 label classes is difference 1; the label numbers are the positions along
     that path (from one end; the reflection a -> n - a preserves differences). Difference values follow from the
     path numbering and are checked on every channel clause (decline on any mismatch).
  5. n = 1, 2 mod 4 (m = ceil(n / 2) odd): AL1's certificate over the recognized literals (edges in cycle order);
     otherwise decline. The certificate is checked by v13 inside one 10 s CPU slice.
Sources: AK12's 12 blinded sources (sha256 = manifest) and 10 controls (n = 9, 10, 13, 14, 17: one channel clause
removed, and one at-most-one clause between two vertices removed; blinded with seed 'al10:blind:'). Prediction: UNSAT
with checked certificates on n = 5, 6, 9, 10, 13, 14; declines on the SAT members and on all controls.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_al10_parity_route
Written by Opus (Claude Opus 5.5) for todo.md task AL10.
"""
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import random
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v13 as V13   # noqa: E402

OUT = Path('experiments/results/al10-parity-route')
CAP = 10.0


def recognize(cnf):
    cnf = [tuple(c) for c in cnf]
    widths = Counter(len(c) for c in cnf)
    W = max(widths)
    n = widths[W]
    if W != n + 1 or widths.get(n, 0) != 2 * n or n < 3:
        return None, 'widths'
    vert = [c for c in cnf if len(c) == W]
    vg = {}
    for vi, c in enumerate(vert):
        for l in c:
            if l in vg:
                return None, 'x literal twice'
            vg[l] = vi
    ygroups = [c for c in cnf if len(c) == n]
    ycount = Counter(l for c in ygroups for l in c)
    if any(v != 2 for v in ycount.values()) or len(ycount) != n * n:
        return None, 'y literals'
    chan = []
    for c in cnf:
        if len(c) == 3:
            xs = [-l for l in c if -l in vg]
            ys = [l for l in c if l in ycount]
            if len(xs) == 2 and len(ys) == 1 and vg[xs[0]] != vg[xs[1]]:
                chan.append((xs[0], xs[1], ys[0]))
    verts_of_y = defaultdict(set)
    for a, b, yl in chan:
        verts_of_y[yl] |= {vg[a], vg[b]}
    edge_groups, label_groups = [], []
    for g in ygroups:
        vs = set().union(*(verts_of_y[l] for l in g))
        (edge_groups if len(vs) == 2 else label_groups).append((g, vs))
    if len(edge_groups) != n or len(label_groups) != n:
        return None, 'edge / label groups'
    ends = [tuple(sorted(vs)) for _, vs in edge_groups]
    nb = defaultdict(list)
    for i, (u, v) in enumerate(ends):
        nb[u].append((v, i))
        nb[v].append((u, i))
    if any(len(nb[v]) != 2 for v in range(n)):
        return None, 'not a cycle'
    order, eorder, prev, cur = [0], [], None, 0
    for _ in range(n):
        nxt = next(((w, i) for w, i in nb[cur] if i not in eorder), None)
        if nxt is None:
            break
        w, i = nxt
        eorder.append(i)
        cur = w
        order.append(w)
    if len(eorder) != n or order[-1] != 0 or len(set(order[:-1])) != n:
        return None, 'not a single cycle'
    # label classes from cross-vertex binary clauses
    parent = {l: l for l in vg}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for c in cnf:
        if len(c) == 2 and -c[0] in vg and -c[1] in vg and vg[-c[0]] != vg[-c[1]]:
            parent[find(-c[0])] = find(-c[1])
    cls = defaultdict(list)
    for l in vg:
        cls[find(l)].append(l)
    if len(cls) != n + 1 or any(len({vg[l] for l in ls}) != n or len(ls) != n for ls in cls.values()):
        return None, 'label classes'
    cid = {l: k for k, ls in enumerate(cls.values()) for l in ls}
    lab_of_y = {}
    for gi, (g, _) in enumerate(label_groups):
        for l in g:
            lab_of_y[l] = gi
    pairs = defaultdict(set)
    for a, b, yl in chan:
        pairs[lab_of_y[yl]].add(frozenset((cid[a], cid[b])))
    path = None
    for gi, ps in pairs.items():
        if len(ps) != n:
            continue
        deg = Counter(x for p in ps for x in p)
        if len(deg) == n + 1 and sorted(deg.values()) == [1, 1] + [2] * (n - 1):
            adj = defaultdict(list)
            for p in ps:
                a, b = tuple(p)
                adj[a].append(b)
                adj[b].append(a)
            start = min(x for x, dg in deg.items() if dg == 1)
            seq, prevn = [start], None
            while len(seq) < n + 1:
                nx_ = [y for y in adj[seq[-1]] if y != prevn]
                if not nx_:
                    break
                prevn = seq[-1]
                seq.append(nx_[0])
            if len(seq) == n + 1:
                path = seq
                break
    if path is None:
        return None, 'no difference-1 path'
    label = {c: i for i, c in enumerate(path)}
    dval = {}
    for gi, ps in pairs.items():
        vals = {abs(label[tuple(p)[0]] - label[tuple(p)[1]]) for p in ps}
        if len(vals) != 1:
            return None, 'difference values'
        dval[gi] = vals.pop()
    if sorted(dval.values()) != list(range(1, n + 1)):
        return None, 'differences not 1..n'
    for a, b, yl in chan:
        if dval[lab_of_y[yl]] != abs(label[cid[a]] - label[cid[b]]):
            return None, 'channel mismatch'
    # literal maps in AL1's conventions: vertex order[i], edge e_i between order[i] and order[i+1]
    xlit = {}
    for l, v in vg.items():
        xlit[(order.index(v), label[cid[l]])] = l
    ylit = {}
    for pos, i in enumerate(eorder):
        g, _ = edge_groups[i]
        for l in g:
            ylit[(pos, dval[lab_of_y[l]])] = l
    if len(xlit) != n * (n + 1) or len(ylit) != n * n:
        return None, 'maps'
    return dict(n=n, xlit=xlit, ylit=ylit), 'ok'


def route(cnf):
    import experiments.claude_al1_graceful_parity as AL1
    rec, why = recognize(cnf)
    if rec is None:
        return 'declined', why
    n = rec['n']
    if n % 4 not in (1, 2):
        return 'declined', f'n = {n}: m = ceil(n / 2) even (the route only refutes)'
    try:
        _, B = AL1.certificate(n, cnf=[tuple(c) for c in cnf], xl=lambda v, a: rec['xlit'][(v, a)], yl=lambda e, d: rec['ylit'][(e, d)])
    except AssertionError as e:
        return 'declined', f'certificate: {str(e)[:60]}'
    ok, why = V13.check_extended([tuple(c) for c in cnf], dict(defs=B.defs, proof=B.proof))
    return ('UNSAT' if ok else 'UNSAT_unchecked'), dict(defs=len(B.defs), lines=len(B.proof), reason=why)


def timed(cnf):
    import experiments.claude_v93_cdcl_slice as V93
    t0 = time.process_time()
    try:
        r = V93.run_slice(lambda: route(cnf), CAP)
    except (V93.Slice, TimeoutError):
        r = None
    if r is None:
        r = ('timeout', None)
    return dict(result=r[0], info=r[1], cpu=round(time.process_time() - t0, 3))


def sources():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ak12_graceful_cycles as AK12
    out = []
    man = {m['canonical_sha256']: m for m in json.loads(Path('experiments/results/ak12-graceful-cycles/manifest.json').read_text())}
    for meta, cnf in AK12.instances():
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        b = AC17.blind(cnf, f'ak12:blind:{ch}')
        out.append(dict(kind='ak12', n=meta['n'], truth=meta['truth'], manifest_match=hashlib.sha256(AC17.dimacs(b)).hexdigest() == man[ch]['sha256'], cnf=b))
    rng = random.Random('al10:controls')
    for n in (9, 10, 13, 14, 17):
        cnf = AK12.graceful_cycle(n)
        L = n + 1
        chan_idx = [i for i, c in enumerate(cnf) if len(c) == 3]
        amo_idx = [i for i, c in enumerate(cnf) if len(c) == 2 and c[0] < 0 and c[1] < 0 and abs(c[0]) <= n * L and abs(c[1]) <= n * L
                   and (abs(c[0]) - 1) // L != (abs(c[1]) - 1) // L]
        for mode, pool in (('channel_removed', chan_idx), ('label_amo_removed', amo_idx)):
            j = rng.choice(pool)
            c2 = cnf[:j] + cnf[j + 1:]
            ch = hashlib.sha256(AC17.dimacs(c2)).hexdigest()
            out.append(dict(kind=f'control_{mode}', n=n, truth=None, manifest_match=None, cnf=AC17.blind(c2, f'al10:blind:{ch}')))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for s in sources():
        r = timed(s['cnf'])
        row = dict(kind=s['kind'], n=s['n'], truth=s['truth'], manifest_match=s['manifest_match'], clauses=len(s['cnf']), **r)
        rows.append(row)
        print(json.dumps(row), flush=True)
    summ = dict(load=os.getloadavg(),
                ak12=dict(Counter(f"n{r['n']}:{r['result']}" for r in rows if r['kind'] == 'ak12')),
                decided_unsat=sum(r['result'] == 'UNSAT' for r in rows), wrong=sum(r['result'] == 'UNSAT' and r['truth'] is True for r in rows),
                controls=dict(Counter(r['result'] for r in rows if r['kind'] != 'ak12')),
                max_cpu=max(r['cpu'] for r in rows))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
