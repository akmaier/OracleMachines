"""F67: checkable certificates for pruned splits (F66).

Certificate = F17's (groups with clash literals, the list of all joint
minimal covers) plus
  * probes: for cover index k = 0 .. max-1, the choice (min(k, n_g - 1) per
    group) and the excluded ports discover + replay produce under it;
  * pruned: for each pruned joint cover, the emptied table (its enabled
    ports);
  * kernels: strong-kernel hashes for the non-pruned covers only.
Checker (from the original clauses; shares only the router's capture and
repair replay, as F17):
  1. F17's group and clash-literal check and the cover-list check;
  2. every probe is recomputed (discover + replay must pass) and its
     excluded set must equal the certificate's; on every probe the discovery
     components must partition the ports and each forced port must lie in
     exactly one component (F52's precondition);
  3. for every pruned cover, the named table must be an active table of the
     source, all its ports must lie in groups, and every port s must be in
     the excluded set of the probe whose choice for s's group equals the
     cover's choice for that group;
  4. every other cover: kernel rebuilt, hash matched, refuted by the
     independent DPLL;
  5. every cover is either pruned or has a kernel.
Step 3 relies on the locality of exclusions (a group's excluded ports
depend only on its own forced ports), a property of the router code: F52
checks the precondition per cover and F66 confirmed 2,706 / 2,706 pruned
covers by rebuilding their kernels.
Forgeries per input set: a pruned cover's table replaced by a table that is
not fully excluded; a non-pruned cover marked pruned with some table; one
pruned entry dropped.

Run from the repository root: python3 -m experiments.claude_f67_pruned_certificates
Written by Opus (Claude Opus 5.5) for todo.md task F67.
"""
from collections import Counter
import inspect
from itertools import product
import json
from pathlib import Path
from time import process_time

import experiments.claude_f17_split_certificates as C17
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f47_discovery_reuse as F47
import experiments.claude_f52_group_memo as F52
import experiments.claude_repair_compose as X
import experiments.cnf_two_center_router as R
from experiments.claude_a1_repair_verdict import FORCE, forced_complete
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_b2_separator_decide import dpll_model
from experiments.claude_f7_two_groups import capture_all, group_structure

OUT = Path('experiments/results/claude-f67-pruned-certificates')


def structure(cnf):
    groups, cert = capture_all(cnf)
    sts = [group_structure(c, a) for c, a, _ in groups]
    covs = [[sorted(p for t in X_ for p in st['classes'][t]) for X_ in [set(c) for c in minimal_covers(st['adj'])]]
            or [[]] for st in sts]
    group_of = {p: gi for gi, st in enumerate(sts) for ps in st['classes'].values() for p in ps}
    tables = [sorted(en) for act, en in cert['blocks'] if act]
    return groups, sts, covs, group_of, tables


def probe(cnf, ports):
    FORCE['ports'] = set(ports)
    with X.patched():
        R.complete_template = forced_complete
        cert = R.discover(cnf, Counter(), completion=True)
        if cert is None:
            return None
        R.replay(cnf, cert, Counter(), completion=True)
    return sorted(cert['excluded_ports'])


def make(cnf):
    groups, sts, covs, group_of, tables = structure(cnf)
    full = C17_groups_and_covers(cnf)
    probes = []
    for k in range(max(len(c) for c in covs)):
        choice = [min(k, len(c) - 1) for c in covs]
        ex = probe(cnf, [p for gi, ci in enumerate(choice) for p in covs[gi][ci]])
        if ex is None:
            return None
        probes.append(dict(choice=choice, excluded=ex))
    excl = {}
    for pr in probes:
        ex = set(pr['excluded'])
        for gi, ci in enumerate(pr['choice']):
            excl[(gi, ci)] = ex
    usable = [t for t in tables if all(p in group_of for p in t)]
    pruned, kernels = {}, {}
    for idx, combo in enumerate(product(*[range(len(c)) for c in covs])):
        t = next((t for t in usable if all(p in excl[(group_of[p], combo[group_of[p]])] for p in t)), None)
        if t is not None:
            pruned[idx] = t
        else:
            k = C17.strong_kernel(cnf, [p for gi, ci in enumerate(combo) for p in covs[gi][ci]])
            if k is None:
                return None
            kernels[idx] = C17.khash(k)
    return dict(groups=full['groups'], covers=full['covers'], probes=probes,
                pruned={str(i): t for i, t in pruned.items()}, kernels={str(i): h for i, h in kernels.items()})


def C17_groups_and_covers(cnf):
    """F17's clash-literal groups and cover list, without building kernels."""
    saved = C17.strong_kernel
    C17.strong_kernel = lambda cnf, ports: []
    try:
        cert = C17.make_certificate(cnf)
    finally:
        C17.strong_kernel = saved
    return dict(groups=cert['groups'], covers=cert['covers'])


def build_front():
    src = inspect.getsource(C17.check)
    cut = src.index("    for combo, h in zip(cert['covers'], cert['kernels']):")
    src = src[:cut].replace('def check(', 'def f17_front(', 1) + "    return True, 'accepted'\n"
    ns = {}
    exec(compile(src, '<f67 F17 front>', 'exec'), C17.__dict__, ns)
    return ns['f17_front']


F17_FRONT = build_front()


def check(cnf, cert):
    # 1. F17's group/clash and cover-list checks, verbatim from F17's checker.
    ok, why = F17_FRONT(cnf, cert)
    if not ok:
        return False, why
    groups, sts, covs, group_of, tables = structure(cnf)
    combos = list(product(*[range(len(c)) for c in covs]))
    # 2. probes
    if len(cert['probes']) != max(len(c) for c in covs):
        return False, 'probe count'
    excl = {}
    pre = None
    for k, pr in enumerate(cert['probes']):
        choice = [min(k, len(c) - 1) for c in covs]
        if pr['choice'] != choice:
            return False, 'probe choice'
        forced = [p for gi, ci in enumerate(choice) for p in covs[gi][ci]]
        ex = probe(cnf, forced)
        if ex is None or ex != sorted(pr['excluded']):
            return False, 'probe exclusions differ'
        pre = pre or F47.scan(cnf, Counter())
        owners = Counter(s for ids in pre['components'] for s in F52.component_ports(pre['ports'], ids))
        if any(n != 1 for n in owners.values()) or not set(forced) <= owners.keys():
            return False, 'precondition fails on a probe'
        for gi, ci in enumerate(choice):
            excl[(gi, ci)] = set(ex)
    active = {tuple(t) for t in tables}
    seen = set()
    for key, t in cert['pruned'].items():
        i = int(key)
        if i in seen or not 0 <= i < len(combos):
            return False, 'bad pruned index'
        seen.add(i)
        if tuple(sorted(t)) not in active or any(p not in group_of for p in t):
            return False, 'pruned table is not an active grouped table'
        combo = combos[i]
        if not all(p in excl[(group_of[p], combo[group_of[p]])] for p in t):
            return False, 'pruned table not fully excluded'
    for key, h in cert['kernels'].items():
        i = int(key)
        if i in seen or not 0 <= i < len(combos):
            return False, 'bad kernel index'
        seen.add(i)
        combo = combos[i]
        kernel = C17.strong_kernel(cnf, [p for gi, ci in enumerate(combo) for p in covs[gi][ci]])
        if kernel is None:
            return False, 'cover has no certified repair'
        if C17.khash(kernel) != h:
            return False, 'kernel hash mismatch'
        if not any(len(c) == 0 for c in kernel) and dpll_model(kernel) is not None:
            return False, 'kernel satisfiable'
    if seen != set(range(len(combos))):
        return False, 'cover neither pruned nor refuted'
    return True, 'accepted'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f50_seven_in_dispatcher as F50
    import experiments.claude_f55_eight_in_dispatcher as F55
    import experiments.claude_f46_seven_groups as F46
    import experiments.claude_f68_union as F68
    n7 = {r['name'] for r in json.loads((F46.OUT / 'run.json').read_text())['rows'] if not r['truth']}
    n8 = {r['name'] for r in map(json.loads, (F55.OUT / 'run.jsonl').read_text().splitlines())
          if r['panel'] == 'eight_groups' and r['new_step'] == 'f16_split'}
    n9 = {r['name'] for r in json.loads((Path('experiments/results/claude-f62-nine-groups') / 'run.json').read_text())['rows']
          if not r['truth']}
    cases = [('g7', x) for x in F50.seven_group_inputs() if x['name'] in n7]
    cases += [('g8', x) for x in F55.eight_group_inputs() if x['name'] in n8]
    cases += [('g9', x) for x in F68.nine_group_inputs() if x['name'] in n9]
    rows, saved, forg = [], [], {}
    for g, x in cases:
        cnf = R.physical_normalize(x['raw'], Counter())
        with F42.both_sides():
            t0 = process_time()
            cert = make(cnf)
            t1 = process_time()
            ok, why = check(cnf, cert) if cert else (False, 'no certificate')
            t2 = process_time()
            if g not in forg and cert and cert['pruned'] and cert['kernels']:
                f = {}
                c1 = json.loads(json.dumps(cert))
                pk = next(iter(c1['pruned']))
                nk = next(iter(c1['kernels']))
                # a) pruned cover's table replaced by the table of no exclusion: take any active table not fully excluded
                groups, sts, covs, group_of, tables = structure(cnf)
                c1['pruned'][pk] = next(t for t in tables if all(p in group_of for p in t)
                                        and sorted(t) != sorted(cert['pruned'][pk]))
                f['wrong_table'] = check(cnf, c1)[1]
                c2 = json.loads(json.dumps(cert))
                c2['pruned'][nk] = cert['pruned'][pk]
                del c2['kernels'][nk]
                f['unpruned_marked_pruned'] = check(cnf, c2)[1]
                c3 = json.loads(json.dumps(cert))
                del c3['pruned'][pk]
                f['pruned_entry_dropped'] = check(cnf, c3)[1]
                forg[g] = f
        rows.append(dict(set=g, name=x['name'], verdict=why, covers=len(cert['covers']) if cert else 0,
                         pruned=len(cert['pruned']) if cert else 0, kernels=len(cert['kernels']) if cert else 0,
                         make_cpu=round(t1 - t0, 3), check_cpu=round(t2 - t1, 3)))
        print(json.dumps(rows[-1]), flush=True)
        if cert:
            saved.append(dict(name=x['name'], sha256=x['sha256'], certificate=cert))
    summary = {g: dict(inputs=sum(r['set'] == g for r in rows),
                       accepted=sum(r['set'] == g and r['verdict'] == 'accepted' for r in rows),
                       pruned=sum(r['pruned'] for r in rows if r['set'] == g),
                       kernels=sum(r['kernels'] for r in rows if r['set'] == g),
                       check_cpu=round(sum(r['check_cpu'] for r in rows if r['set'] == g), 2),
                       check_max=max(r['check_cpu'] for r in rows if r['set'] == g)) for g in ('g7', 'g8', 'g9')}
    summary['forgeries'] = forg
    (OUT / 'certificates.json').write_text(json.dumps(saved))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
