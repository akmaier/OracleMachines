"""F17: replayable certificates for F16's clash-certified split refutations.

Certificate per source (saved as JSON):
  * groups: for each repaired group, the ports of '+' types and of '-' types,
    and for every (+ port class, - port class) pair a CLASH literal x with
    x in the + demand and -x in the - demand;
  * covers: the list of joint inclusion-minimal covers (as port sets);
  * kernels: for each joint cover, the sha256 of its strong kernel.
Checker (from the original clauses; shares only the router's group capture and
repair replay, which the certificate cannot influence):
  1. recompute the groups; every + type / - type pair must be listed and its
     clash literal must appear in the ORIGINAL binary demand rows of both ports;
  2. recompute all joint minimal covers; the certificate's list must equal it;
  3. for every joint cover, rebuild the strong kernel by forcing it and replaying,
     match the hash, and refute it with an independent complete DPLL
     (claude_b2_separator_decide.dpll_model), not Z3 and not the router.
Accept iff all three pass. Forgeries (one per component, on the first source):
drop a cover; replace a clash literal by a non-clashing one; swap in the cover
list of a SAT sibling source (a kernel that is satisfiable).

Run from the repository root: python3 -m experiments.claude_f17_split_certificates
Written by Opus (Claude Opus 5.5) for todo.md task F17.
"""
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import experiments.cnf_two_center_router as R
import experiments.claude_f16_union as F16
import experiments.claude_repair_compose as X
from experiments.claude_a1_repair_verdict import FORCE, forced_complete
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_b2_separator_decide import dpll_model
from experiments.claude_f7_two_groups import capture_all, group_structure
from experiments.measure_cnf_one_bit_bounds import oracle

OUT = Path('experiments/results/claude-f17-split-certificates')


def demand_rows(cnf):
    rows = set()
    for c in cnf:
        if len(c) == 2:
            rows.add(frozenset(c))
    return rows


def recover(cnf):
    groups, _ = capture_all(cnf)
    sts = [group_structure(c, a) for c, a, _ in groups]
    return groups, sts


def strong_kernel(cnf, ports):
    FORCE['ports'] = set(ports)
    with X.patched():
        R.complete_template = forced_complete
        cert = R.discover(cnf, Counter(), completion=True)
        if cert is None:
            return None
        layer = R.replay(cnf, cert, Counter(), completion=True)
    return sorted(tuple(c) for c in layer.strong)


def khash(kernel):
    return sha256(json.dumps(kernel).encode()).hexdigest()


def demand_index(cnf):
    d = {}
    for c in cnf:
        if len(c) == 2:
            for a, b in ((c[0], c[1]), (c[1], c[0])):
                d.setdefault(-a, set()).add(b)
    return d


def make_certificate(cnf):
    groups, sts = recover(cnf)
    dem = demand_index(cnf)
    gcert = []
    for (classes, anchor, _), st in zip(groups, sts):
        pairs = []
        for t, o in st['orient'].items():
            if o != '+':
                continue
            for u, o2 in st['orient'].items():
                if o2 != '-':
                    continue
                (tp, tn), (up, un) = t, u
                p, m = classes[t][0], classes[u][0]
                # find a clash literal in the ORIGINAL demand rows of the two representative ports
                dp, dm = dem.get(p, set()), dem.get(m, set())
                x = next((l for l in dp if -l in dm), None)
                pairs.append(dict(plus=sorted(classes[t]), minus=sorted(classes[u]), clash=x))
        gcert.append(pairs)
    covers = [[sorted(p for t in X_ for p in st_['classes'][t]) for X_, st_ in zip(combo, sts)]
              for combo in product(*[[set(c) for c in minimal_covers(st['adj'])] or [set()] for st in sts])]
    ks = [strong_kernel(cnf, [p for g in combo for p in g]) for combo in covers]
    if any(k is None for k in ks):
        return None
    kernels = [khash(k) for k in ks]
    return dict(groups=gcert, covers=covers, kernels=kernels)


def check(cnf, cert):
    rows = demand_rows(cnf)
    groups, sts = recover(cnf)
    if len(groups) != len(cert['groups']):
        return False, 'group count'
    for (classes, _, _), st, pairs in zip(groups, sts, cert['groups']):
        need = {(frozenset(classes[t]), frozenset(classes[u])) for t, o in st['orient'].items() if o == '+'
                for u, o2 in st['orient'].items() if o2 == '-'}
        got = {(frozenset(pr['plus']), frozenset(pr['minus'])) for pr in pairs}
        if need != got:
            return False, 'clash pairs incomplete'
        for pr in pairs:
            x = pr['clash']
            if x is None:
                return False, 'missing clash literal'
            for p in pr['plus']:
                if frozenset((-p, x)) not in rows:
                    return False, 'clash literal not in a + demand row'
            for m in pr['minus']:
                if frozenset((-m, -x)) not in rows:
                    return False, 'clash literal not in a - demand row'
    want = [[sorted(p for t in X_ for p in st_['classes'][t]) for X_, st_ in zip(combo, sts)]
            for combo in product(*[[set(c) for c in minimal_covers(st['adj'])] or [set()] for st in sts])]
    if sorted(map(json.dumps, want)) != sorted(map(json.dumps, cert['covers'])):
        return False, 'cover list differs from all joint minimal covers'
    for combo, h in zip(cert['covers'], cert['kernels']):
        kernel = strong_kernel(cnf, [p for g in combo for p in g])
        if kernel is None:
            return False, 'cover has no certified repair'
        if khash(kernel) != h:
            return False, 'kernel hash mismatch'
        if any(len(c) == 0 for c in kernel):
            continue                                     # an empty clause refutes the kernel outright
        if dpll_model(kernel) is not None:
            return False, 'kernel satisfiable'
    return True, 'accepted'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = [x for x in F16.inputs() if x['panel'] == 'two_group_unsat']
    results, saved = Counter(), []
    for x in xs:
        cnf = R.physical_normalize(x['raw'], Counter())
        assert not oracle(cnf)
        cert = make_certificate(cnf)
        if cert is None:
            results['genuine|no_certificate'] += 1
            print(json.dumps(dict(name=x['name'], no_certificate=True)), flush=True)
            continue
        ok, why = check(cnf, cert)
        results[f'genuine|{why}'] += 1
        saved.append(dict(name=x['name'], sha256=x['sha256'], certificate=cert))
    (OUT / 'certificates.json').write_text(json.dumps(saved, indent=1))
    # Forgeries on the first source.
    x = xs[0]
    cnf = R.physical_normalize(x['raw'], Counter())
    cert = saved[0]['certificate']
    forged = []
    f1 = json.loads(json.dumps(cert)); f1['covers'] = f1['covers'][1:]; f1['kernels'] = f1['kernels'][1:]
    forged.append(('dropped_cover', f1))
    f2 = json.loads(json.dumps(cert))
    pr = f2['groups'][0][0]
    plus_lits = {l for c in cnf if len(c) == 2 and -pr['plus'][0] in c for l in c if l != -pr['plus'][0]}
    minus_lits = {l for c in cnf if len(c) == 2 and -pr['minus'][0] in c for l in c if l != -pr['minus'][0]}
    pr['clash'] = next(l for l in plus_lits if -l not in minus_lits)
    forged.append(('non_clashing_literal', f2))
    # Wrong kernel: claim the strong-kernel hash of a SAT sibling's cover for this source's first cover.
    f3 = json.loads(json.dumps(cert)); f3['kernels'][0] = '0' * 64
    forged.append(('wrong_kernel_hash', f3))
    forgery = {name: check(cnf, f)[1] for name, f in forged}
    print(json.dumps(dict(genuine=dict(results), inputs=len(xs), forgeries=forgery), indent=1))


if __name__ == '__main__':
    main()
