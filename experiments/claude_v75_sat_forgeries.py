"""V75: forgeries on satisfiable sources.

On an UNSAT source every claim is implied, so a mutated certificate cannot be
judged 'false' semantically. On a SAT source any accepted certificate is a
soundness failure. For SAT controls with an UNSAT sibling, forged
certificates of each kind are written in the `oracle-cert-1` format and given
to the standalone verifier (verifier/verify_certificate.py):
  capacity_hall  (V62 / V72 weak PHP k*n pigeons; V69 / V70 timetabling; V74 scheduling)
    transplant   the UNSAT sibling's certificate (V74.find), literals by name
    lowered      the SAT source's own holes (V68.capacity per component) with
                 every capacity lowered by one, proofs kept, all pigeons
    honest       the SAT source's own holes at their proved capacities, all
                 pigeons (sum of capacities >= #pigeons)
  hall           (V52 balanced tilings, V54 SAT controls)
    transplant   the UNSAT sibling's Hall certificate (V63 route's search)
    shrunk       all pigeon clauses against V46's holes for the SAT source,
                 one hole dropped
  rup            (all of the above)
    transplant   the UNSAT sibling's CDCL proof (V36), checked against the SAT source
Expected: 0 accepted. Run from the repository root:
  python3 -m experiments.claude_v75_sat_forgeries [OUTDIR]
Written by Opus (Claude Opus 5.5) for todo.md task V75.
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys

import experiments.claude_v36_cdcl_rup as V36
import experiments.claude_v46_hall_certificates as V46
import experiments.claude_v55_fast_hall as V55
import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v68_direct_proofs as V68
import experiments.claude_v74_single_clause_holes as V74
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-v75-sat-forgeries')
DEFAULT = OUT / 'certs'


def dimacs(clauses):
    nv = max((abs(l) for c in clauses for l in c), default=0)
    return f'p cnf {nv} {len(clauses)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in clauses)


def write(d, name, raw, cert):
    src = dimacs([list(c) for c in raw]).encode()
    (d / f'{name}.cnf').write_bytes(src)
    cert = dict(format='oracle-cert-1', cnf_sha256=hashlib.sha256(src).hexdigest(), **cert)
    if cert['kind'] == 'rup':
        (d / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in cert.pop('lemmas')))
        cert['proof'] = f'{name}.rup'
    (d / f'{name}.cert.json').write_text(json.dumps(cert))


def cap_holes(h):
    out = dict(lits=h['vars'], c=h['c'], local=h['local'], counter=h.get('counter', 'sequential'))
    for key in ('proof', 'ref', 'carrier'):
        if key in h:
            out[key] = h[key]
    return out


def own_holes(cnf):
    """The SAT source's holes with proved capacities (V74's component rule, V68's proofs), no matching."""
    pig = [i for i, c in enumerate(cnf) if len(c) >= 2 and all(l > 0 for l in c) and len(set(c)) == len(c)]
    pvars = {l for i in pig for l in cnf[i]}
    comps = defaultdict(list)
    parent = {}

    def root(v):
        while parent.setdefault(v, v) != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v
    ps = set(pig)
    for i, c in enumerate(cnf):
        if i in ps:
            continue
        if any(abs(l) not in pvars for l in c) or (c and all(l < 0 for l in c) and len(c) > 2):
            for l in c[1:]:
                parent[root(abs(l))] = root(abs(c[0]))
    for i, c in enumerate(cnf):
        if i not in ps and c:
            comps[root(abs(c[0]))].append(c)
    cv = defaultdict(set)
    for v in pvars:
        cv[root(v)].add(v)
    holes = []
    for r, vs in cv.items():
        if comps.get(r) and len(vs) >= 2:
            res = V68.capacity(comps[r], sorted(vs), Counter())
            if res:
                c, counter, proof = res
                holes.append(dict(vars=sorted(vs), c=c, counter=counter, local=[list(x) for x in comps[r]],
                                  proof=[list(x) for x in proof]))
    seen, P = set(), []
    for i in pig:
        if not set(cnf[i]) & seen:
            P.append(list(cnf[i]))
            seen |= set(cnf[i])
    return P, holes


def pairs():
    import experiments.claude_v52_hall_panel as V52
    import experiments.claude_v54_shaped_hall as V54
    import experiments.claude_v72_heldout_encodings as V72
    out = []
    for enc in ('sinz', 'totalizer', 'subset'):
        for k, n in ((2, 8), (3, 8), (2, 16)):
            out.append(('capacity', f'v62_{enc}_{k}_{n}', V62.wphp(k, n, True, enc), V62.wphp(k, n, False, enc)))
    for enc in ('bubble', 'order', 'commander', 'adder'):
        out.append(('capacity', f'v72_{enc}_2_8', V72.wphp(2, 8, True, enc), V72.wphp(2, 8, False, enc)))
    for s in range(4):
        rng = random.Random(7500 + s)
        st = rng.getstate()
        sat = V74.sched(rng, 2, 100, s % 3, True)
        rng.setstate(st)
        uns = V74.sched(rng, 2, 100, s % 3, False)
        out.append(('capacity', f'v74_sched_{s}', sat, uns))
    insts = V52.instances()
    for (f1, s1, r1, _), (f2, s2, r2, _) in zip(insts, insts[1:]):
        if f1 == 'tiling_unbalanced' and f2 == 'tiling_balanced' and s1 == s2:
            out.append(('hall', f'v52_tiling_{s1}', r2, r1))
    v54 = V54.instances()
    for (f1, a1, q1, s1, r1, _), (f2, a2, q2, s2, r2, _) in zip(v54, v54[1:]):
        if f1 == 'noisy' and f2 == 'sat' and a1 <= 100 and s1 == 0:
            out.append(('hall', f'v54_{a1}_{q1}', r2, r1))
    return out


def main():
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    d.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    V62.PER_HOLE = 30.0
    made = []
    for kind, name, sat, uns in pairs():
        scnf, ucnf = [tuple(c) for c in sat], [tuple(c) for c in uns]
        if kind == 'capacity':
            cert = V74.find(ucnf)
            if cert:
                write(d, f'{name}__transplant', sat, dict(kind='capacity_hall', pigeons=cert['pigeons'],
                                                          holes=[cap_holes(h) for h in cert['holes']]))
                made.append((name, 'capacity_hall', 'transplant'))
            P, holes = own_holes(scnf)
            if holes:
                low = [dict(cap_holes(h), c=h['c'] - 1) for h in holes if h['c'] > 1]
                if low:
                    write(d, f'{name}__lowered', sat, dict(kind='capacity_hall', pigeons=P, holes=low))
                    made.append((name, 'capacity_hall', 'lowered'))
                write(d, f'{name}__honest', sat, dict(kind='capacity_hall', pigeons=P, holes=[cap_holes(h) for h in holes]))
                made.append((name, 'capacity_hall', 'honest'))
        else:
            cert = V55.find(V55.V53.structural(ucnf)) or V46.find(ucnf)
            if cert:
                write(d, f'{name}__transplant', sat, dict(kind='hall', **cert))
                made.append((name, 'hall', 'transplant'))
            ex = V46.exclusions(scnf)
            P = []
            seen = set()
            for c in scnf:
                if len(c) >= 2 and all(l > 0 for l in c) and not {abs(l) for l in c} & seen:
                    P.append(list(c))
                    seen |= {abs(l) for l in c}
            lits = sorted({l for p in P for l in p}, key=abs)
            groups = []                            # exclusion cliques over the pigeon literals, greedily
            for l in lits:
                for g in groups:
                    if all(u in ex[l] for u in g):
                        g.append(l)
                        break
                else:
                    groups.append([l])
            if len(groups) > 1:
                write(d, f'{name}__shrunk', sat, dict(kind='hall', pigeons=P, holes=groups[1:]))
                made.append((name, 'hall', 'shrunk'))
        proof = V62.refute(ucnf, 10.0)               # CDCL, capped (weak PHP is hard for resolution)
        if proof is not None:
            write(d, f'{name}__rup', sat, dict(kind='rup', lemmas=[list(c) for c in proof]))
            made.append((name, 'rup', 'transplant'))
    out = subprocess.run([sys.executable, 'verifier/verify_certificate.py', str(d)], capture_output=True, text=True)
    res = [json.loads(l) for l in out.stdout.splitlines() if l.startswith('{"certificate"')]
    acc = [r['certificate'] for r in res if r['verified']]
    by = Counter((k, m) for _, k, m in made)
    reasons = Counter((r['kind'], (r['reason'] or '').split(':')[0][:40]) for r in res if not r['verified'])
    s = dict(forgeries=len(res), accepted=acc, by_kind_mode={f'{k}/{m}': n for (k, m), n in sorted(by.items())},
             rejection_reasons={f'{k}: {r}': n for (k, r), n in reasons.most_common()},
             verify_cpu=round(sum(r['cpu'] for r in res), 2))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=res), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
