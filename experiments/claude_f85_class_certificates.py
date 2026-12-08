"""F85: certificates for class-representative collapse (F83).

Certificate = F67's (F17 groups and clash literals, all joint minimal covers,
probes) plus
  * rep: per group, for each cover the representative cover of its
    strong-lane signature class (F73.probe_signatures);
  * pruned / kernels: only for joint covers whose every choice is a
    representative (rep[c] == c).
Every other joint cover is skipped, justified by its representative cover
(each choice replaced by rep), whose strong kernel equals its own.
Checker: F17's front checks (verbatim), the probes recomputed with F52's
precondition, the signatures recomputed (rep[c] must share c's signature and
be a fixed point), pruned covers by set membership, other representative
covers by kernel rebuild + independent DPLL, and completeness over the full
product (each cover refuted or represented by a refuted cover).
Forgery: map one cover to a representative with a different signature.
Inputs: F83's 9 decided family-2 refutations.

Run from the repository root: python3 -m experiments.claude_f85_class_certificates
Written by Opus (Claude Opus 5.5) for todo.md task F85.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
from time import process_time

import experiments.claude_f17_split_certificates as C17
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f47_discovery_reuse as F47
import experiments.claude_f52_group_memo as F52
import experiments.claude_f67_pruned_certificates as F67
import experiments.claude_f74_collapse_certificates as F74
import experiments.cnf_two_center_router as R
from experiments.claude_b2_separator_decide import dpll_model

OUT = Path('experiments/results/claude-f85-class-certificates')


def make(cnf):
    groups, sts, covs, group_of, tables = F67.structure(cnf)
    full = F67.C17_groups_and_covers(cnf)
    probes = []
    for k in range(max(len(c) for c in covs)):
        choice = [min(k, len(c) - 1) for c in covs]
        ex = F67.probe(cnf, [p for gi, ci in enumerate(choice) for p in covs[gi][ci]])
        if ex is None:
            return None
        probes.append(dict(choice=choice, excluded=ex))
    excl = {}
    for pr in probes:
        for gi, ci in enumerate(pr['choice']):
            excl[(gi, ci)] = set(pr['excluded'])
    sig, ncov = F74.signatures(cnf)
    rep = [[next(cj for cj in range(n) if sig[(gi, cj)] == sig[(gi, ci)]) for ci in range(n)]
           for gi, n in enumerate(ncov)]
    usable = [t for t in tables if all(p in group_of for p in t)]
    pruned, kernels = {}, {}
    for idx, combo in enumerate(product(*[range(n) for n in ncov])):
        if any(rep[gi][ci] != ci for gi, ci in enumerate(combo)):
            continue
        t = next((t for t in usable if all(p in excl[(group_of[p], combo[group_of[p]])] for p in t)), None)
        if t is not None:
            pruned[str(idx)] = t
        else:
            k = C17.strong_kernel(cnf, [p for gi, ci in enumerate(combo) for p in covs[gi][ci]])
            if k is None:
                return None
            kernels[str(idx)] = C17.khash(k)
    return dict(groups=full['groups'], covers=full['covers'], probes=probes, rep=rep, pruned=pruned, kernels=kernels)


def check(cnf, cert):
    ok, why = F67.F17_FRONT(cnf, cert)
    if not ok:
        return False, why
    groups, sts, covs, group_of, tables = F67.structure(cnf)
    ncov = [len(c) for c in covs]
    combos = list(product(*[range(n) for n in ncov]))
    if len(cert['probes']) != max(ncov):
        return False, 'probe count'
    excl, pre = {}, None
    for k, pr in enumerate(cert['probes']):
        choice = [min(k, n - 1) for n in ncov]
        if pr['choice'] != choice:
            return False, 'probe choice'
        forced = [p for gi, ci in enumerate(choice) for p in covs[gi][ci]]
        ex = F67.probe(cnf, forced)
        if ex is None or ex != sorted(pr['excluded']):
            return False, 'probe exclusions differ'
        pre = pre or F47.scan(cnf, Counter())
        owners = Counter(s for ids in pre['components'] for s in F52.component_ports(pre['ports'], ids))
        if any(n != 1 for n in owners.values()) or not set(forced) <= owners.keys():
            return False, 'precondition fails on a probe'
        for gi, ci in enumerate(choice):
            excl[(gi, ci)] = set(ex)
    sig, _ = F74.signatures(cnf)
    rep = cert['rep']
    if [len(r) for r in rep] != ncov:
        return False, 'rep shape'
    for gi, r in enumerate(rep):
        for ci, cj in enumerate(r):
            if not 0 <= cj < ncov[gi] or r[cj] != cj or sig[(gi, ci)] != sig[(gi, cj)]:
                return False, 'representative with a different signature'
    active = {tuple(t) for t in tables}
    refuted = set()
    for key, t in cert['pruned'].items():
        i = int(key)
        combo = combos[i]
        if any(rep[gi][ci] != ci for gi, ci in enumerate(combo)) or i in refuted:
            return False, 'pruned cover is not a representative'
        if tuple(sorted(t)) not in active or any(p not in group_of for p in t):
            return False, 'pruned table is not an active grouped table'
        if not all(p in excl[(group_of[p], combo[group_of[p]])] for p in t):
            return False, 'pruned table not fully excluded'
        refuted.add(i)
    for key, h in cert['kernels'].items():
        i = int(key)
        combo = combos[i]
        if any(rep[gi][ci] != ci for gi, ci in enumerate(combo)) or i in refuted:
            return False, 'kernel cover is not a representative'
        kernel = C17.strong_kernel(cnf, [p for gi, ci in enumerate(combo) for p in covs[gi][ci]])
        if kernel is None:
            return False, 'cover has no certified repair'
        if C17.khash(kernel) != h:
            return False, 'kernel hash mismatch'
        if not any(len(c) == 0 for c in kernel) and dpll_model(kernel) is not None:
            return False, 'kernel satisfiable'
        refuted.add(i)
    index = {c: i for i, c in enumerate(combos)}
    for c in combos:
        if index[tuple(rep[gi][ci] for gi, ci in enumerate(c))] not in refuted:
            return False, 'cover without a refuted representative'
    return True, 'accepted'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f80_second_family as F80
    decided = {r['name'] for r in json.loads(Path('experiments/results/claude-f83-reduced-cap/run.json').read_text())['family2']
               if r['status'] == 'decided'}
    assert len(decided) == 9
    rows, saved, forgery = [], [], None
    for x in F80.inputs():
        if x['name'] not in decided:
            continue
        cnf = R.physical_normalize(x['raw'], Counter())
        with F42.both_sides():
            t0 = process_time()
            cert = make(cnf)
            t1 = process_time()
            ok, why = check(cnf, cert) if cert else (False, 'no certificate')
            t2 = process_time()
            if forgery is None and cert:
                sig, ncov = F74.signatures(cnf)
                f = json.loads(json.dumps(cert))
                for gi, n in enumerate(ncov):
                    other = [cj for cj in range(n) if sig[(gi, cj)] != sig[(gi, 0)]]
                    if other:
                        f['rep'][gi][other[0]] = 0
                        break
                forgery = check(cnf, f)[1]
        rows.append(dict(name=x['name'], g=x['g'], verdict=why, joint=len(cert['covers']) if cert else 0,
                         pruned=len(cert['pruned']) if cert else 0, kernels=len(cert['kernels']) if cert else 0,
                         make_cpu=round(t1 - t0, 3), check_cpu=round(t2 - t1, 3)))
        print(json.dumps(rows[-1]), flush=True)
        if cert:
            saved.append(dict(name=x['name'], sha256=x['sha256'], certificate=cert))
    summary = dict(inputs=len(rows), accepted=sum(r['verdict'] == 'accepted' for r in rows),
                   forgery_different_class=forgery,
                   check_cpu=round(sum(r['check_cpu'] for r in rows), 2), check_max=max(r['check_cpu'] for r in rows))
    (OUT / 'certificates.json').write_text(json.dumps(saved))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
