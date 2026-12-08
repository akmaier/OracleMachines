"""F74: certificates that also cover F73's collapsed groups.

F67's certificate plus
  * collapsed: the groups whose strong-lane signatures (F73.probe_signatures)
    are equal across their covers.
Covers with a nonzero choice in a collapsed group are SKIPPED: they carry
neither a pruned table nor a kernel; each is justified by its sibling with
the collapsed groups set to cover 0, whose strong kernel equals its own
(F73: the strong layer reads only the group's signature). The sibling must
itself be pruned or refuted.
Checker = F67's checker with two changes:
  * the probes' signatures are recomputed and every collapsed group must
    have equal signatures across its covers;
  * completeness: every cover is pruned, refuted, or skipped with a sibling
    that is pruned or refuted.
Forgery: collapse a group whose signatures differ (its skipped covers drop
out of the certificate).
Inputs: F73's 33 refutations (g = 7, 8, 9).

Run from the repository root: python3 -m experiments.claude_f74_collapse_certificates
Written by Opus (Claude Opus 5.5) for todo.md task F74.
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
import experiments.claude_f73_collapse_groups as F73
import experiments.cnf_two_center_router as R
from experiments.claude_b2_separator_decide import dpll_model

OUT = Path('experiments/results/claude-f74-collapse-certificates')


def signatures(cnf):
    from experiments.claude_a4_cover_choice import minimal_covers
    from experiments.claude_f7_two_groups import capture_all, group_structure
    groups, cert = capture_all(cnf)
    sts = [group_structure(c, a) for c, a, _ in groups]
    port_type = {p: (gi, t) for gi, st in enumerate(sts) for t, ps in st['classes'].items() for p in ps}
    covers = [[set(c) for c in minimal_covers(st['adj'])] or [set()] for st in sts]
    tables = [set(en) for act, en in cert['blocks'] if act]
    _, sig = F73.probe_signatures(cnf, sts, covers, port_type, Counter(), tables)
    return sig, [len(c) for c in covers]


def make(cnf):
    base = F67.make(cnf)                        # probes, pruned, kernels over the full enumeration
    if base is None:
        return None
    sig, ncov = signatures(cnf)
    collapsed = [gi for gi, n in enumerate(ncov) if n > 1 and len({sig[(gi, ci)] for ci in range(n)}) == 1]
    combos = list(product(*[range(n) for n in ncov]))
    keep = {str(i) for i, c in enumerate(combos) if not any(c[gi] for gi in collapsed)}
    return dict(base, collapsed=collapsed,
                pruned={k: v for k, v in base['pruned'].items() if k in keep},
                kernels={k: v for k, v in base['kernels'].items() if k in keep})


def check(cnf, cert):
    ok, why = F67.F17_FRONT(cnf, cert)
    if not ok:
        return False, why
    groups, sts, covs, group_of, tables = F67.structure(cnf)
    combos = list(product(*[range(len(c)) for c in covs]))
    if len(cert['probes']) != max(len(c) for c in covs):
        return False, 'probe count'
    excl, pre = {}, None
    for k, pr in enumerate(cert['probes']):
        choice = [min(k, len(c) - 1) for c in covs]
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
    sig, ncov = signatures(cnf)
    for gi in cert['collapsed']:
        if not 0 <= gi < len(covs) or len({sig[(gi, ci)] for ci in range(len(covs[gi]))}) != 1:
            return False, 'collapsed group has differing signatures'
    collapsed = set(cert['collapsed'])
    active = {tuple(t) for t in tables}
    refuted = set()
    for key, t in cert['pruned'].items():
        i = int(key)
        if i in refuted or not 0 <= i < len(combos):
            return False, 'bad pruned index'
        if tuple(sorted(t)) not in active or any(p not in group_of for p in t):
            return False, 'pruned table is not an active grouped table'
        combo = combos[i]
        if not all(p in excl[(group_of[p], combo[group_of[p]])] for p in t):
            return False, 'pruned table not fully excluded'
        refuted.add(i)
    for key, h in cert['kernels'].items():
        i = int(key)
        if i in refuted or not 0 <= i < len(combos):
            return False, 'bad kernel index'
        combo = combos[i]
        kernel = C17.strong_kernel(cnf, [p for gi, ci in enumerate(combo) for p in covs[gi][ci]])
        if kernel is None:
            return False, 'cover has no certified repair'
        if C17.khash(kernel) != h:
            return False, 'kernel hash mismatch'
        if not any(len(c) == 0 for c in kernel) and dpll_model(kernel) is not None:
            return False, 'kernel satisfiable'
        refuted.add(i)
    index = {c: i for i, c in enumerate(combos)}
    for i, c in enumerate(combos):
        if i in refuted:
            continue
        if not any(c[gi] for gi in collapsed):
            return False, 'cover neither pruned nor refuted'
        sibling = index[tuple(0 if gi in collapsed else ci for gi, ci in enumerate(c))]
        if sibling not in refuted:
            return False, 'skipped cover without a refuted sibling'
    return True, 'accepted'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f46_seven_groups as F46
    import experiments.claude_f50_seven_in_dispatcher as F50
    import experiments.claude_f55_eight_in_dispatcher as F55
    import experiments.claude_f68_union as F68
    n7 = {r['name'] for r in json.loads((F46.OUT / 'run.json').read_text())['rows'] if not r['truth']}
    n8 = {r['name'] for r in map(json.loads, (F55.OUT / 'run.jsonl').read_text().splitlines())
          if r['panel'] == 'eight_groups' and r['new_step'] == 'f16_split'}
    n9 = {r['name'] for r in json.loads(Path('experiments/results/claude-f62-nine-groups/run.json').read_text())['rows']
          if not r['truth']}
    cases = [('g7', x) for x in F50.seven_group_inputs() if x['name'] in n7]
    cases += [('g8', x) for x in F55.eight_group_inputs() if x['name'] in n8]
    cases += [('g9', x) for x in F68.nine_group_inputs() if x['name'] in n9]
    rows, saved, forg = [], [], {}
    for g, x in cases:
        cnf = R.physical_normalize(x['raw'], Counter())
        with F42.both_sides():
            cert = make(cnf)
            t0 = process_time()
            ok, why = check(cnf, cert) if cert else (False, 'no certificate')
            t1 = process_time()
            if g not in forg and cert and cert['collapsed']:
                sig, ncov = signatures(cnf)
                bad = next((gi for gi, n in enumerate(ncov) if n > 1 and gi not in cert['collapsed']), None)
                if bad is not None:
                    combos = list(product(*[range(n) for n in ncov]))
                    f = json.loads(json.dumps(cert))
                    f['collapsed'] = cert['collapsed'] + [bad]
                    drop = {str(i) for i, c in enumerate(combos) if c[bad]}
                    f['pruned'] = {k: v for k, v in f['pruned'].items() if k not in drop}
                    f['kernels'] = {k: v for k, v in f['kernels'].items() if k not in drop}
                    forg[g] = check(cnf, f)[1]
        rows.append(dict(set=g, name=x['name'], verdict=why, collapsed=cert['collapsed'] if cert else None,
                         pruned=len(cert['pruned']) if cert else 0, kernels=len(cert['kernels']) if cert else 0,
                         check_cpu=round(t1 - t0, 3)))
        print(json.dumps(rows[-1]), flush=True)
        if cert:
            saved.append(dict(name=x['name'], sha256=x['sha256'], certificate=cert))
    summary = {g: dict(inputs=sum(r['set'] == g for r in rows),
                       accepted=sum(r['set'] == g and r['verdict'] == 'accepted' for r in rows),
                       kernels=sum(r['kernels'] for r in rows if r['set'] == g),
                       check_cpu=round(sum(r['check_cpu'] for r in rows if r['set'] == g), 2),
                       check_max=max(r['check_cpu'] for r in rows if r['set'] == g)) for g in ('g7', 'g8', 'g9')}
    summary['forgery_collapse_differing_group'] = forg
    (OUT / 'certificates.json').write_text(json.dumps(saved))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
