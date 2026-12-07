"""F10: refute two-group sources by splitting over ALL joint cover choices (follow-up to F7).

Case split: a source model fixes the private bits b_g of every repaired group.
The types that disagree with b_g (in both orientations) form a vertex cover
Y_g of the group's disagreement graph (retained types fitting one assignment
are pairwise consistent), and every enabled port of the model has a type
outside Y_g. Y_g contains an inclusion-minimal cover X_g. Claim checked here:
the model then satisfies the router's STRONG kernel for the joint choice
(X_g)_g -- the strong kernel only forbids ports of types in X_g and keeps the
orientation/hub structure the model already satisfies. Hence
    source SAT  =>  some joint choice of minimal covers has a SAT strong kernel,
and if EVERY joint choice has an UNSAT strong kernel the source is UNSAT.
The implication is tested in both directions on F7's whole panel (548 inputs):
  * UNSAT sources: are all joint strong kernels UNSAT?  (refutation)
  * SAT sources:   is some joint strong kernel SAT?     (necessary for the claim)
Strong kernels come from forcing each joint choice through the certified repair
path and replaying; their satisfiability is decided by Z3 (check only). Each
refutation is a list of (joint cover, strong kernel hash) rows.

Run from the repository root: python3 -m experiments.claude_f10_cover_split
Written by Opus (Claude Opus 5.5) for todo.md task F10.
"""
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
import json

import experiments.cnf_two_center_router as R
import experiments.claude_repair_compose as X
from experiments.claude_a1_repair_verdict import FORCE, forced_complete
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_f7_two_groups import bases, capture_all, group_structure
from experiments.claude_r4_coupled_guards import add_table
from experiments.measure_cnf_completed_templates import HELD_OUT
from experiments.measure_cnf_one_bit_bounds import oracle, presentation, source_hash


def joint_kernels(cnf):
    groups, cert = capture_all(cnf)
    sts = [group_structure(c, a) for c, a, _ in groups]
    options = [[set(c) for c in minimal_covers(st['adj'])] or [set()] for st in sts]
    out = []
    for combo in product(*options):
        FORCE['ports'] = {p for gi, X_ in enumerate(combo) for t in X_ for p in sts[gi]['classes'][t]}
        with X.patched():
            R.complete_template = forced_complete
            c = R.discover(cnf, Counter(), completion=True)
            if c is None:
                out.append(dict(cover=[len(x) for x in combo], certificate=False))
                continue
            layer = R.replay(cnf, c, Counter(), completion=True)
        strong = [tuple(cl) for cl in layer.strong]
        out.append(dict(cover=[sorted(map(list, x)) for x in combo], certificate=True,
                        strong_sat=oracle(strong),
                        strong_sha256=sha256(json.dumps(sorted(strong)).encode()).hexdigest()[:16]))
    return out


def main():
    names = ['a0', 'a1', 'N', 'P']
    kinds = [(x, y) for x in names for y in names]
    stats, examples = Counter(), {}
    for base_name, (raw0, pa, pb) in bases().items():
        for tset in [()] + [(k,) for k in kinds] + list(combinations(kinds, 2)):
            raw = list(raw0)
            for x, y in tset:
                raw = add_table(raw, [pa[x], pb[y], pb[y]])
            for shuffle in (None, HELD_OUT):
                source, _ = presentation(raw, shuffle)
                cnf = R.physical_normalize(source, Counter())
                truth = oracle(cnf)
                ks = joint_kernels(cnf)
                failed = sum(not k['certificate'] for k in ks)
                any_sat = any(k.get('strong_sat') for k in ks)
                key = f'{base_name}|{"SAT" if truth else "UNSAT"}'
                stats[f'{key}|inputs'] += 1
                stats[f'{key}|joint_choices'] += len(ks)
                stats[f'{key}|certificate_failures'] += failed
                if truth:
                    stats[f'{key}|some_strong_sat'] += any_sat
                    if not any_sat:
                        examples.setdefault('claim_violated', dict(base=base_name, tables=tset, shuffle=shuffle))
                else:
                    refuted = not any_sat and failed == 0
                    stats[f'{key}|refuted_by_split'] += refuted
                    if refuted and 'refutation' not in examples:
                        examples['refutation'] = dict(base=base_name, tables=tset, shuffle=shuffle,
                                                      sha256=source_hash(cnf), rows=ks)
    print(json.dumps(dict(stats=dict(sorted(stats.items())), examples=examples), indent=1, default=str))


if __name__ == '__main__':
    main()
