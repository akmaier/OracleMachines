"""V14: a negative control for the split's locality premise.

Every split speed-up (F52 memo, F66 pruning, F73/F83 collapse, F90 assembly)
and the class-representative certificates assume that a group's exclusions
and diagonals depend only on its own cover (F81: 0 / 12,272 mismatches on
the generators). Here that premise is attacked directly: each of F102's 40
dense family-3 sources at g = 6 gets one coupling clause between a port p0
of group 0 and a port p1 of group 1 (both from each group's first minimal
cover), or between demand (bit) variables x0, x1 of the two groups (x with
an original row (-p v x) for a port p of the group), in four kinds:
  neg / pos           -- (-p0 v -p1) / (p0 v p1) on the ports;
  bits_neg / bits_pos -- (-x0 v -x1) / (x0 v x1) on the demand variables.
Per input:
  * truth by Z3 on the original clauses;
  * locality: F81's check (probe references vs 16 random joint covers,
    plain discover/replay, F42's rule) -- exclusion / diagonal mismatches;
  * F114's frozen route through trial(), with a wrong verdict CAUGHT and
    recorded instead of raised;
  * for a split refutation: F85.make, then F111's compact checker (which
    re-probes and checks the per-component precondition) -- accepted or the
    rejection reason; a certificate the checker accepts on a source that is
    actually SAT would be the failure to look for;
  * F52's precondition counter with CHECK on during the route.

Run from the repository root: python3 -m experiments.claude_v14_locality_control
Written by Opus (Claude Opus 5.5) for todo.md task V14.
"""
from collections import Counter
import json
from pathlib import Path
import random

import experiments.claude_f102_dense_third_family as F102
import experiments.claude_f111_compact_certificates as F111
import experiments.claude_f114_union as F114
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f52_group_memo as F52
import experiments.claude_f67_pruned_certificates as F67
import experiments.claude_f85_class_certificates as F85
import experiments.cnf_two_center_router as R
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_f7_two_groups import capture_all, group_structure
from experiments.claude_f81_locality_check import state
from experiments.measure_cnf_one_bit_bounds import oracle
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v14-locality-control')


def locality(cnf, rng, samples=16):
    with F42.both_sides():
        groups, _ = capture_all(cnf)
        if not groups:
            return dict(groups=0)
        sts = [group_structure(c, a) for c, a, _ in groups]
        if any(s is None for s in sts):
            return dict(groups=len(sts), structure='none')
        covers = [[set(c) for c in minimal_covers(st['adj'])] or [set()] for st in sts]
        group_of = {p: gi for gi, st in enumerate(sts) for ps in st['classes'].values() for p in ps}
        ports_of = lambda combo: [p for gi, ci in enumerate(combo) for t in covers[gi][ci]
                                  for p in sts[gi]['classes'][t]]
        ref = {}
        for k in range(max(len(c) for c in covers)):
            choice = tuple(min(k, len(c) - 1) for c in covers)
            got = state(cnf, ports_of(choice))
            if got is None:
                return dict(groups=len(sts), probe_declined=True)
            ex, diag = got
            for gi, ci in enumerate(choice):
                ref[(gi, ci)] = ({p for p in ex if group_of.get(p) == gi},
                                 {s: v for s, v in diag.items() if group_of.get(s) == gi})
        row = Counter(groups=len(sts))
        for _ in range(samples):
            combo = tuple(rng.randrange(len(c)) for c in covers)
            got = state(cnf, ports_of(combo))
            if got is None:
                row['declined'] += 1
                continue
            ex, diag = got
            for gi, ci in enumerate(combo):
                e_ref, d_ref = ref[(gi, ci)]
                row['checks'] += 1
                row['excl_mismatch'] += {p for p in ex if group_of.get(p) == gi} != e_ref
                row['diag_mismatch'] += {s: v for s, v in diag.items() if group_of.get(s) == gi} != d_ref
        return dict(row)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(20261211)
    xs = [x for x in F102.inputs() if x['name'].startswith('f3d_g6_')]
    rows, s = [], Counter()
    with open(OUT / 'run.jsonl', 'w') as log:
        for x in xs:
            cnf0 = R.physical_normalize(x['raw'], Counter())
            with F42.both_sides():
                groups, sts, covs, group_of, tables = F67.structure(cnf0)
            if len(covs) < 2 or not covs[0][0] or not covs[1][0]:
                s['skipped_no_two_groups'] += 1
                continue
            p0, p1 = covs[0][0][0], covs[1][0][0]
            # demand (bit) variables of each group: x with an original row (-p v x) for a port p of the group
            gp = [{p for c in covs[g] for p in c} for g in (0, 1)]
            dem = [sorted({l for c in cnf0 if len(c) == 2 for a, l in ((c[0], c[1]), (c[1], c[0]))
                           if -a in gp[g] and abs(l) not in gp[0] | gp[1]}, key=abs) for g in (0, 1)]
            kinds = [('neg', (-p0, -p1)), ('pos', (p0, p1))]
            if dem[0] and dem[1]:
                x0, x1 = abs(dem[0][0]), abs(dem[1][0])
                kinds += [('bits_neg', (-x0, -x1)), ('bits_pos', (x0, x1))]
            for kind, clause in kinds:
                raw = [tuple(c) for c in x['raw']] + [clause]
                cnf = R.physical_normalize(raw, Counter())
                truth = oracle(cnf)
                row = dict(name=x['name'], kind=kind, clause=list(clause), base_truth=oracle(cnf0), truth=truth)
                row['locality'] = locality(cnf, rng)
                F52.CHECK.update(on=True, covers_checked=0, violations=0)
                try:
                    t = trial(raw, truth, F114.route, cutoff=True)
                    row.update(route=t['status'], step=next((k[5:] for k in t['work'] if k.startswith('step_')
                                                             and not k.startswith('step_detail')), None),
                               cpu=round(t['cpu_seconds'], 3))
                except AssertionError as e:
                    row.update(route='WRONG', error=str(e)[:200])
                finally:
                    row['precondition'] = dict(covers_checked=F52.CHECK['covers_checked'],
                                               violations=F52.CHECK['violations'])
                    F52.CHECK['on'] = False
                if row.get('step') == 'f16_split':
                    with F42.both_sides():
                        cert = F85.make(cnf)
                        if cert is None:
                            row['certificate'] = 'make declined'
                        else:
                            ok, why = F111.compact_check(cnf, {k: v for k, v in cert.items() if k != 'covers'})
                            row['certificate'] = 'accepted' if ok else f'rejected: {why}'
                rows.append(row)
                log.write(json.dumps(row) + '\n')
                log.flush()
                print(json.dumps(row), flush=True)
                L = row['locality']
                s[f'{kind}|inputs'] += 1
                s[f'{kind}|truth_sat'] += truth
                s[f'{kind}|route_{row["route"]}'] += 1
                s[f'{kind}|step_{row.get("step")}'] += row['route'] == 'decided'
                s[f'{kind}|locality_checks'] += L.get('checks', 0)
                s[f'{kind}|excl_mismatch'] += L.get('excl_mismatch', 0)
                s[f'{kind}|diag_mismatch'] += L.get('diag_mismatch', 0)
                s[f'{kind}|inputs_with_mismatch'] += bool(L.get('excl_mismatch') or L.get('diag_mismatch'))
                s[f'{kind}|precondition_violations'] += row['precondition']['violations']
                if 'certificate' in row:
                    s[f'{kind}|certificate_{row["certificate"].split(":")[0]}'] += 1
                    s[f'{kind}|certificate_accepted_on_sat'] += row['certificate'] == 'accepted' and truth
    (OUT / 'run.json').write_text(json.dumps(dict(summary=dict(sorted(s.items())), rows=rows), indent=1))
    print(json.dumps(dict(sorted(s.items())), indent=1))


if __name__ == '__main__':
    main()
