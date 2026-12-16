"""AE5: complement audit -- how many of AD5's 30 undecided W6 sources do today's new routes certify?

Routes tried on every undecided source (each alone, CPU recorded; the union's existing routes are not rerun):
  matching (AE3)  SAT: pigeons / holes, capacity-respecting matching, per-hole CDCL for auxiliaries, full model check
  hall            UNSAT: pigeons / holes (X60 or AE3's positive-family fallback); per hole the smallest capacity c with
                  local + verify_certificate.at_least(lits, c + 1) UNSAT, proved by V89 CDCL + X54 trim (each hole
                  checked by RUP when the certificate is verified); a capacitated matching (augmenting paths);
                  if a pigeon is unmatched, the Hall set S = pigeons reachable from it by alternating paths and Q =
                  their holes have sum c(Q) < |S|: an oracle-cert-4 capacity_hall certificate over S's pigeon clauses
                  and Q's holes, verified by verifier v4 on the original bytes
  others          AD2 (selective drop_pred) / AD3 (tree totalizer proofs) / AD8 (miters) apply to none of the 30 by
                  structure (no drop_pred orderings, no totalizer holes, no fragment pairs); recorded as 'not
                  applicable'
Reported per source: the route that certified it (if any), its CPU, and the remaining undecided list.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ae5_new_routes_audit W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task AE5.
"""
from collections import Counter, defaultdict, deque
import hashlib
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate as V1   # noqa: E402
import verify_certificate_v4 as V4   # noqa: E402
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/ae5-new-routes-audit')


def structure(cnf):
    import experiments.claude_ae3_matching_models as AE3
    import experiments.claude_x60_shape_classes as X60
    fam, holes = X60.holes_of(cnf)
    if not fam or len(holes) < 2:
        fam, holes = AE3.positive_family_holes(cnf)
    return fam, holes


def hole_capacity(h, cap_max=8):
    from collections import Counter as C
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x54_trimmed_hole_proof as X54
    lits = list(h['lits'])
    top = max([abs(l) for c in h['local'] for l in c] + [abs(l) for l in lits])
    for c in range(0, min(cap_max, len(lits))):
        if c == 0:
            continue
        prob = [tuple(x) for x in V1.normalize([list(x) for x in h['local']] + V1.at_least(lits, c + 1, top))]
        st, pf = V89.cdcl([list(x) for x in prob], C())
        if st == 'UNSAT':
            return c, X54.trim(prob, [list(x) for x in pf])
    return len(lits), None


def hall(cnf, raw, work, name):
    t0 = time.process_time()
    fam, holes = structure(cnf)
    if not fam or len(holes) < 2:
        return dict(result='no structure', cpu=round(time.process_time() - t0, 3))
    caps, proofs = [], []
    for h in holes:
        c, pf = hole_capacity(h)
        caps.append(c)
        proofs.append(pf)
    hole_of = {l: i for i, h in enumerate(holes) for l in h['lits']}
    adj = [[hole_of[l] for l in p if l in hole_of] for p in fam]
    load = [[] for _ in holes]
    match = [None] * len(fam)
    for p in range(len(fam)):                          # augmenting paths with hole capacities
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
            if sum(caps[i] for i in Q) >= len(S) or any(proofs[i] is None for i in Q):
                return dict(result='hall set not certifiable', cpu=round(time.process_time() - t0, 3))
            cert = dict(kind='capacity_hall', pigeons=[list(fam[i]) for i in S],
                        holes=[dict(lits=list(holes[i]['lits']), c=caps[i], local=[list(c) for c in holes[i]['local']],
                                    counter='sequential', proof=proofs[i]) for i in Q])
            d = Path(work)
            (d / f'{name}.cnf').write_bytes(raw)
            pth = d / f'{name}.cert.json'
            pth.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), **cert)))
            build = round(time.process_time() - t0, 3)
            t1 = time.process_time()
            ok, why = V4.verify(pth)
            for f in d.glob(f'{name}.*'):
                f.unlink()
            return dict(result='certified' if ok else f'rejected {why}', cpu=build, verify_cpu=round(time.process_time() - t1, 3),
                        S=len(S), Q=len(Q), capacity=sum(caps[i] for i in Q))
        hh = found
        cur = ('h', hh)
        while True:                                     # flip the augmenting path
            kp, pp = prev[cur]
            old = match[pp]
            match[pp] = cur[1]
            load[cur[1]].append(pp)
            if old is not None:
                load[old].remove(pp)
            if pp == p:
                break
            cur = ('h', old)
    return dict(result='matching complete (no Hall violation)', cpu=round(time.process_time() - t0, 3))


def main(w6, work):
    import experiments.claude_ae3_matching_models as AE3
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    und = json.load(open('experiments/results/ad5-complement-audit/run.json'))['undecided_list']
    rows = []
    load0 = os.getloadavg()
    for u in und:
        raw = (Path(w6) / 'src' / f"{u['id']}.cnf").read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        row = dict(id=u['id'], name=u['name'], truth=u['truth'], mb=round(len(raw) / 1e6, 2))
        if u['truth'] == 'SAT':
            t0 = time.process_time()
            model, st, _, why = AE3.route(raw)
            ok = model is not None and all(any(model.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
            row['matching'] = dict(result='certified' if ok else why, cpu=round(time.process_time() - t0, 3))
        else:
            row['hall'] = hall(cnf, raw, work, f"ae5_{u['id']}")
        rows.append(row)
        print(json.dumps(row), flush=True)
    cert = [r for r in rows if r.get('matching', {}).get('result') == 'certified' or r.get('hall', {}).get('result') == 'certified']
    s = dict(rows=rows, certified=len(cert), certified_ids=[(r['id'], r['name']) for r in cert],
             remaining=[(r['id'], r['name'], r['truth']) for r in rows if r not in cert], load=[load0, os.getloadavg()])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
