"""AF6: AE5's Hall route, fixed: (a) the pigeon family, (b) v4's 'subsets' justification for subset-encoded holes.

(a) AE5 used X60.holes_of (W84's longest variable-disjoint family) unless it failed outright. On sched_4_400 /
    sched_4_200 / sched_subset_4_400 W84 picks 81 / 39 / 83 clauses instead of the 400 / 200 / 400 positive job clauses
    (width-3 encoding clauses compete with the width-3 job clauses), so the holes are wrong and the matching finds no
    Hall violation. Fix: when the all-positive clauses are variable-disjoint and outnumber W84's family, they are the
    pigeons and the holes are the components of the remaining clauses (AE3's positive-family rule).
(b) A hole whose local clauses are exactly all (c + 1)-subsets of its literals, negated, gets {subsets: true} with that
    c (v4 checks every such clause is in the source; no proof), instead of a CDCL capacity proof.
Everything else is AE5's route (per-hole CDCL capacity otherwise, capacitated matching, Hall set S / Q, oracle-cert-4
capacity_hall on S and Q, v4 on the original bytes). Sources: AE5's five capacity UNSAT sources (wphp_subset_4_4,
wphp_subset_5_4, sched_4_400, sched_4_200, sched_subset_4_400) and sched_adder_4_400 (AE5 certified it) as control.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_af6_hall_fixes W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task AF6.
"""
from collections import deque
from itertools import combinations
import hashlib
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v4 as V4   # noqa: E402
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/af6-hall-fixes')
IDS = ('02532', '02534', '02526', '02524', '02542', '02910')


def structure(cnf):
    import experiments.claude_ae3_matching_models as AE3
    import experiments.claude_x60_shape_classes as X60
    fam, holes = X60.holes_of(cnf)
    pf, ph = AE3.positive_family_holes(cnf)
    if pf and len(ph) >= 2 and len(pf) > len(fam):
        return pf, ph, 'positive_family'
    return fam, holes, 'X60'


def subset_capacity(h):
    lits = list(h['lits'])
    local = {tuple(sorted(c)) for c in h['local']}
    if not local:
        return None
    widths = {len(c) for c in local}
    if len(widths) != 1:
        return None
    w = widths.pop()
    want = {tuple(sorted(-l for l in T)) for T in combinations(lits, w)}
    return w - 1 if want == local else None


def run(cnf, raw, work, name):
    import experiments.claude_ae5_new_routes_audit as AE5
    t0 = time.process_time()
    fam, holes, rule = structure(cnf)
    caps, just = [], []
    for h in holes:
        c = subset_capacity(h)
        if c is not None:
            caps.append(c)
            just.append('subsets')
        else:
            c, pf = AE5.hole_capacity(h)
            caps.append(c)
            just.append(pf)
    hole_of = {l: i for i, h in enumerate(holes) for l in h['lits']}
    adj = [[hole_of[l] for l in p if l in hole_of] for p in fam]
    load = [[] for _ in holes]
    match = [None] * len(fam)
    for p in range(len(fam)):
        prev, seen, q = {}, {('p', p)}, deque([('p', p)])
        found = None
        while q and found is None:
            kind, x = q.popleft()
            if kind == 'p':
                for hh in adj[x]:
                    if ('h', hh) not in seen:
                        seen.add(('h', hh))
                        prev[('h', hh)] = ('p', x)
                        if len(load[hh]) < caps[hh]:
                            found = hh
                            break
                        q.append(('h', hh))
            else:
                for p2 in load[x]:
                    if ('p', p2) not in seen:
                        seen.add(('p', p2))
                        prev[('p', p2)] = ('h', x)
                        q.append(('p', p2))
        if found is None:
            S = sorted(x for k, x in seen if k == 'p')
            Q = sorted(x for k, x in seen if k == 'h')
            if sum(caps[i] for i in Q) >= len(S) or any(just[i] is None for i in Q):
                return dict(rule=rule, result='hall set not certifiable', cpu=round(time.process_time() - t0, 3))
            hs = []
            for i in Q:
                e = dict(lits=list(holes[i]['lits']), c=caps[i], local=[list(c) for c in holes[i]['local']])
                if just[i] == 'subsets':
                    e['subsets'] = True
                else:
                    e.update(counter='sequential', proof=just[i])
                hs.append(e)
            d = Path(work)
            (d / f'{name}.cnf').write_bytes(raw)
            pth = d / f'{name}.cert.json'
            pth.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                           pigeons=[list(fam[i]) for i in S], holes=hs)))
            build = round(time.process_time() - t0, 3)
            t1 = time.process_time()
            ok, why = V4.verify(pth)
            for f in d.glob(f'{name}.*'):
                f.unlink()
            return dict(rule=rule, result='certified' if ok else f'rejected {why}', cpu=build, verify_cpu=round(time.process_time() - t1, 3),
                        S=len(S), Q=len(Q), capacity=sum(caps[i] for i in Q), subset_holes=sum(just[i] == 'subsets' for i in Q),
                        pigeons=len(fam), holes=len(holes))
        cur = ('h', found)
        while True:
            kp, pp = prev[cur]
            old = match[pp]
            match[pp] = cur[1]
            load[cur[1]].append(pp)
            if old is not None:
                load[old].remove(pp)
            if pp == p:
                break
            cur = ('h', old)
    return dict(rule=rule, result='matching complete (no Hall violation)', cpu=round(time.process_time() - t0, 3), pigeons=len(fam), holes=len(holes))


def main(w6, work):
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    names = {s['id']: s for s in json.loads((Path(w6) / 'sources.json').read_text())}
    rows = []
    load0 = os.getloadavg()
    for i in IDS:
        raw = (Path(w6) / 'src' / f'{i}.cnf').read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        r = dict(id=i, truth=names[i]['truth'], **run(cnf, raw, work, f'af6_{i}'))
        rows.append(r)
        print(json.dumps(r), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, load=[load0, os.getloadavg()]), indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
