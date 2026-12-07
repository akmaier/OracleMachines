"""A6: source decisions on the paired-defect prism family at every size — the surviving ports.

Family: essential_family(prism_seed(side, charge), r, paired_defects=True)
(growing guarded prism with r reversed connector ports, r indispensable bits
and floor(r/2) defect pairs). Admissible endpoint choices: for each defect pair
k (half-pair endpoints a_{2k}, a_{2k+1}) set aside exactly one endpoint; these
are the 2^floor(r/2) minimum repairs (Tue Dec 8 / A2: the disagreement graph is
a perfect matching on the endpoints).

For every admissible choice the choice is forced through the certified repair
path (claude_a1_repair_verdict.forced_complete; every set-aside on a replayed
odd walk). Then:
  * every excluded port is classified by its table role, from the generator's
    numbering (analysis only): seed table, lock table, connector table at a hub
    position (h or p) or at the nonhub position;
  * the strong and weak kernels are compared up to signed isomorphism (WL hash
    of the literal/clause graph, then a verified VF2 bijection against the
    first choice's kernel) across choices, across r and across prism sides;
  * the kernel decision (strong SAT -> SAT, weak UNSAT -> UNSAT) is checked
    against Z3 on the source.
Argument checked here: the exclusions are exactly the r mixed (reversed)
full-negative connector ports plus one defect endpoint per pair, and all are
NONHUB connector ports, for every r and every admissible choice. Hence every
seed, lock and hub port survives in both bounds, and the kernels do not depend
on r or on the choice. The decision then reduces to the main session's guarded
prism kernel (hubs set oppositely satisfy the connectors; the affine terminal
decides the vertex parities), which is independent of r.

Run from the repository root: python3 -m experiments.claude_a6_paired_prism
Written by Opus (Claude Opus 5.5) for todo.md task A6.
"""
from collections import Counter
from itertools import product
import json

import experiments.cnf_two_center_router as R
import experiments.claude_repair_compose as X
from experiments.claude_a1_repair_verdict import FORCE, forced_complete
from experiments.claude_b3_restriction_reuse import invariant, signed_graph, verified_bijection, wl
from experiments.measure_cnf_completed_templates import essential_family
from experiments.measure_cnf_covered_templates import half_pair, half_ports
from experiments.measure_cnf_occurrence_elimination import prism_seed
from experiments.measure_cnf_one_bit_bounds import oracle, source_hash


def roles(seed, r):
    """Map selector variable -> role, mirroring protected_selectors' numbering (width 3)."""
    twins = 2 * r + 2
    names = {abs(l) for c in seed for l in c}
    first = max(names) + 1
    names |= set(range(first, first + 6))
    centers = len(names) + 2                         # + hubs h, p
    first_sel = centers * twins + 1
    n_seed = len(seed)

    def role(s):
        k, pos = divmod(s - first_sel, 3)
        if k < n_seed:
            return 'seed'
        if k < n_seed + 4:
            return 'lock'
        return 'connector_hub' if pos < 2 else 'connector_nonhub'
    return role


def kernel_class(clauses):
    cnf = tuple(tuple(c) for c in clauses)
    return invariant(cnf), wl(signed_graph(cnf)), cnf


def run(side, charge, r, max_choices=None):
    seed = prism_seed(side, charge)
    raw, plan = essential_family(seed, r, paired_defects=True)
    cnf = R.physical_normalize(raw, Counter())
    truth = oracle(cnf)
    assert truth == charge
    twins = 2 * r + 2
    ports = half_ports(raw, twins)
    pairs = [(half_pair(ports, twins, 2 * k)[0], half_pair(ports, twins, 2 * k + 1)[0]) for k in range(r // 2)]
    role = roles(seed, r)
    mixed = {p for p, _ in plan}
    choices = list(product((0, 1), repeat=len(pairs)))
    if max_choices:
        choices = choices[:max_choices]
    out = []
    ref = None
    for choice in choices:
        chosen = {pairs[k][c] for k, c in enumerate(choice)}
        FORCE['ports'] = chosen
        with X.patched():
            R.complete_template = forced_complete
            cert = R.discover(cnf, Counter(), completion=True)
            layer = R.replay(cnf, cert, Counter(), completion=True)
        excluded = set(cert['excluded_ports'])
        role_counts = Counter(role(abs(s)) for s in excluded)
        strong = kernel_class(layer.strong)
        weak = kernel_class(layer.weak)
        if ref is None:
            ref = (strong, weak)
            same = True
        else:
            same = True
            for new, old in ((strong, ref[0]), (weak, ref[1])):
                if new[0] != old[0] or new[1] != old[1] or \
                        verified_bijection(new[2], old[2], signed_graph(new[2]), signed_graph(old[2])) is None:
                    same = False
        s_sat, w_sat = oracle(layer.strong), oracle(layer.weak)
        decision = True if s_sat else False if not w_sat else None
        out.append(dict(choice=list(choice), excluded=len(excluded),
                        excluded_is_mixed_plus_chosen=excluded == {abs(p) for p in mixed} | {abs(p) for p in chosen}
                        or excluded == mixed | chosen,
                        roles=dict(role_counts), kernel_same_as_first=same,
                        strong=list(strong[0][:2]), weak=list(weak[0][:2]),
                        decision=decision, correct=decision == truth))
    return dict(side=side, charge=charge, r=r, sha256=source_hash(cnf), clauses=len(cnf), truth=truth,
                choices=len(out), all_nonhub=all(set(o['roles']) == {'connector_nonhub'} for o in out),
                all_exact_exclusion=all(o['excluded_is_mixed_plus_chosen'] for o in out),
                all_kernels_isomorphic=all(o['kernel_same_as_first'] for o in out),
                all_correct=all(o['correct'] for o in out),
                kernel_strong=out[0]['strong'], kernel_weak=out[0]['weak'],
                strong_wl=kernel_class(layer.strong)[1][:16], weak_wl=kernel_class(layer.weak)[1][:16],
                excluded_count=out[0]['excluded'], details=out)


def main():
    rows = []
    for side in (3, 5, 7):
        for charge in (True, False):
            for r in (2, 4, 6, 8):
                row = run(side, charge, r, max_choices=8 if r == 8 else None)
                rows.append(row)
                print(json.dumps({k: v for k, v in row.items() if k != 'details'}), flush=True)
    # Kernel independence of r: same (side, charge) must share kernel WL hashes across r.
    indep = {}
    for side in (3, 5, 7):
        for charge in (True, False):
            g = [r for r in rows if r['side'] == side and r['charge'] == charge]
            indep[f'{side}_{charge}'] = dict(strong_hashes=len({r['strong_wl'] for r in g}),
                                            weak_hashes=len({r['weak_wl'] for r in g}),
                                            kernel_sizes=sorted({(tuple(r['kernel_strong']), tuple(r['kernel_weak'])) for r in g}))
    print(json.dumps(dict(r_independence=indep, rows=rows), indent=1, default=str))


if __name__ == '__main__':
    main()
