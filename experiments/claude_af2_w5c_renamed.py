"""AF2: W5C under an X75 transform (variables permuted, signs flipped, clauses shuffled) certified within 10 s by
recovering commander's groups and running sums from the clauses, then AE2's proof and verifier v12.

Recovery per hole (literals are tracked by meaning; a clause's negated literals are its body, the rest its head):
  groups     every pigeon literal x occurs in exactly one binary clause (-x v h) of the hole: h = its group's first
             register c[1]; the group is the set of x with the same h
  c[j]       for j >= 2: the head of the clauses whose body is j literals of the group (any one such clause gives it)
  R chain    R_h[j] = head of the binary (-c_h[j] v .) for j <= |c_h|, or of (-R_(h-1)[j] v .) beyond; the order of the
             groups: R_h[1]'s binary predecessor among the other groups' R[1] (none for the first group)
  lits order the groups in chain order, each group's literals in any order (the counter's subset clauses and
             commander's group clauses are symmetric inside a group)
  local      every hole's local clauses (and the literals in each) listed by structural position, so v4 / v12's
             canon_signed coincides across holes and the other holes can reference hole 0's proof
Then AE2's proof (with the group gadgets restricted by variable) for hole 0, signed references for the rest, and v12
on the original bytes. n = 32 / 48 / 64, transform seed 'af2:w5c:<n>'.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_af2_w5c_renamed WORK
Written by Opus (Claude Opus 5.5) for todo.md task AF2.
"""
from collections import Counter, defaultdict
from itertools import combinations
import hashlib
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v12 as V12   # noqa: E402
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/af2-w5c-renamed')
K = 5


def recover(lits, local, k):
    litset = set(lits)
    bins = defaultdict(set)
    body_head = defaultdict(set)
    for c in local:
        if len(c) == 2:
            a, b = c
            bins[-a].add(b)
            bins[-b].add(a)
        for h in c:
            body = frozenset(-l for l in c if l != h)
            body_head[body].add(h)
    grp = defaultdict(list)
    for x in lits:
        hs = [h for h in bins.get(x, ()) if h not in litset and -h not in litset]
        if len(hs) != 1:
            return None
        grp[hs[0]].append(x)
    groups = list(grp.items())
    info = []
    for c1, G in groups:
        cs = [c1]
        for j in range(2, min(k + 1, len(G)) + 1):
            hs = body_head.get(frozenset(G[:j]), set())
            hs = [h for h in hs if abs(h) not in {abs(x) for x in G}]
            if len(hs) != 1:
                return None
            cs.append(hs[0])
        info.append(dict(G=G, c=cs))
    for g in info:                                   # R_h[1] = head of (-c[1] v .) that is not a group register
        hs = [h for h in bins.get(g['c'][0], ()) if all(h not in x['c'] for x in info)]
        if len(hs) != 1:
            return None
        g['R1'] = hs[0]
    r1 = {g['R1']: i for i, g in enumerate(info)}
    pred = {}
    for i, g in enumerate(info):
        ps = [r1[-a] for a in [-x for x in r1] if g['R1'] in bins.get(-a, ())] if False else \
             [j for j, h in enumerate(info) if j != i and g['R1'] in bins.get(h['R1'], ())]
        pred[i] = ps[0] if len(ps) == 1 else None
    starts = [i for i in range(len(info)) if pred[i] is None]
    if len(starts) != 1:
        return None
    succ = {p: i for i, p in pred.items() if p is not None}
    order = [starts[0]]
    while order[-1] in succ:
        order.append(succ[order[-1]])
    if len(order) != len(info):
        return None
    info = [info[i] for i in order]
    Rs = []
    prev = None
    for h, g in enumerate(info):
        R = []
        for j in range(1, k + 2):
            cand = set()
            if j <= len(g['c']):
                cand = set(bins.get(g['c'][j - 1], ()))
            if prev is not None:
                pc = set(bins.get(prev[j - 1], ()))
                cand = (cand & pc) if cand else pc
            cand = {x for x in cand if all(x not in y['c'] for y in info)}
            if len(cand) != 1:
                return None
            R.append(cand.pop())
        Rs.append(R)
        prev = R
    groups_l = [g['G'] for g in info]
    return [x for G in groups_l for x in G], groups_l, [g['c'] for g in info], Rs


def ordered_local(local, groups, cs, Rs):
    pos = {}
    for h, G in enumerate(groups):
        for i, x in enumerate(G):
            pos[abs(x)] = (0, h, i)
        for j, c in enumerate(cs[h]):
            pos[abs(c)] = (1, h, j)
        for j, r in enumerate(Rs[h]):
            pos[abs(r)] = (2, h, j)
    cl = [sorted(c, key=lambda l: pos[abs(l)]) for c in local]
    return sorted(cl, key=lambda c: [pos[abs(l)] for l in c])


def proof(lits, k, local, groups, cs, Rs, top):
    import experiments.claude_ae2_commander_counter as AE2
    import experiments.claude_v89_fast_cdcl as V89
    q, p = AE2.counter_regs(groups, k + 1, top)
    lines = []
    for h, G in enumerate(groups):
        vs = {abs(x) for x in G} | {abs(x) for x in cs[h]}
        gad0 = [cl for cl in local if all(abs(l) in vs for l in cl)]
        for s in range(1, len(q[h]) + 1):
            gad = gad0 + [[-q[h][s - 1]] + list(T) for T in combinations(G, len(G) - s + 1)]
            C = [-q[h][s - 1], cs[h][s - 1]]
            st, pf = V89.cdcl([list(x) for x in gad] + [[-l] for l in C], Counter())
            if st != 'UNSAT':
                return None
            lines += [list(dict.fromkeys(list(ln) + C)) for ln in pf if ln]
            lines.append(C)
    for s in range(1, len(p[0]) + 1):
        lines.append([-p[0][s - 1], Rs[0][s - 1]])
    for h in range(1, len(groups)):
        for s in range(1, len(p[h]) + 1):
            for i in range(1, min(s, len(p[h - 1])) + 1):
                lines.append([-p[h][s - 1], Rs[h][s - 1], Rs[h - 1][i - 1]])
            lines.append([-p[h][s - 1], Rs[h][s - 1]])
    lines.append([])
    return lines


def main(work):
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_x75_class_invariance as X75
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work)
    d.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in (32, 48, 64):
        cnf0 = X75.transform(V72.wphp(K, n, False, 'commander'), f'af2:w5c:{n}')
        nv = max(abs(l) for c in cnf0 for l in c)
        raw = (f'p cnf {nv} {len(cnf0)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf0)).encode()
        st = dict(n=n, bytes=len(raw))
        load0 = os.getloadavg()
        t = time.process_time()
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        st['parse'] = round(time.process_time() - t, 3)
        t = time.process_time()
        fam, holes = X60.holes_of(cnf)
        st['holes'] = round(time.process_time() - t, 3)
        st['holes_n'] = len(holes)
        t = time.process_time()
        recs = [recover(list(h['lits']), [tuple(c) for c in h['local']], K) for h in holes]
        st['recover'] = round(time.process_time() - t, 3)
        st['recovered'] = sum(r is not None for r in recs)
        if not all(recs):
            st['result'] = 'recovery failed'
            rows.append(st)
            print(json.dumps(st), flush=True)
            continue
        t = time.process_time()
        lits0, groups0, cs0, Rs0 = recs[0]
        loc0 = ordered_local([list(c) for c in holes[0]['local']], groups0, cs0, Rs0)
        top0 = max([abs(l) for c in loc0 for l in c] + [abs(x) for x in lits0])
        pf = proof(lits0, K, loc0, groups0, cs0, Rs0, top0)
        out = [dict(lits=lits0, c=K, local=loc0, counter='group', group_size=K + 2, proof=pf)]
        for (lits, groups, cs, Rs), h in zip(recs[1:], holes[1:]):
            out.append(dict(lits=lits, c=K, local=ordered_local([list(c) for c in h['local']], groups, cs, Rs),
                            counter='group', group_size=K + 2, ref=0, signed=True))
        st['proof'] = round(time.process_time() - t, 3)
        st['proof_lines'] = len(pf) if pf else None
        st['route_cpu'] = round(st['parse'] + st['holes'] + st['recover'] + st['proof'], 3)
        nm = f'af2_w5c_{n}'
        (d / f'{nm}.cnf').write_bytes(raw)
        cp = d / f'{nm}.cert.json'
        cp.write_text(json.dumps(dict(format='oracle-cert-12', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                      pigeons=[list(x) for x in fam], holes=out)))
        t = time.process_time()
        ok, why = V12.verify(cp)
        st['verify'] = round(time.process_time() - t, 3)
        st['v12'] = 'ok' if ok else f'rejected {why}'
        st['load'] = [load0, os.getloadavg()]
        for f in d.glob(f'{nm}.*'):
            f.unlink()
        rows.append(st)
        print(json.dumps(st), flush=True)
    (OUT / 'run.json').write_text(json.dumps(rows, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
