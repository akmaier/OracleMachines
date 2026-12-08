"""F83: apply the split cap after reduction, with class-representative collapse.

F80: family 2's groups have 4 minimal covers, so the raw joint count
2 * 4^(g-1) exceeds the cap of 512 before F66's probes run, and every UNSAT
input stops on the budget. Two changes to F73's step (built from F66's
source with F70's replacement and this one; earlier files unchanged):
  * class-representative collapse: F73 collapses a group only when ALL its
    covers share one strong-lane signature. By the same argument (equal
    signatures give the same kernel in every context), covers of a group with
    equal signatures are interchangeable, so only the first cover of each
    signature class is enumerated. For a group with one class this is F73's
    collapse.
  * cap after reduction: the probes run first; joint covers are enumerated
    lazily over the class representatives, F66's pruning is applied, and the
    cap (512) is applied to the surviving count. A raw representative product
    above 65,536 still declines before enumeration.
Checks:
  * F80's 14 UNSAT inputs through F75's route with this step (10 s): decided
    counts, kernels built;
  * on F73's 33 refutations, kernel-hash sets equal between the full
    enumeration and the class-representative enumeration (sibling check);
  * F75's 1,169 inputs: 0 lost, 0 step changes against F75.

Run from the repository root: python3 -m experiments.claude_f83_reduced_cap
Written by Opus (Claude Opus 5.5) for todo.md task F83.
"""
from collections import Counter
import inspect
from itertools import product
import json
from pathlib import Path

import experiments.claude_f16_union as F16
import experiments.claude_f17_split_certificates as C17
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f66_partial_pruning as F66
import experiments.claude_f70_state_search as F70
import experiments.claude_f72_kernel_memo as F72
import experiments.claude_f73_collapse_groups as F73
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-f83-reduced-cap')
RAW_LIMIT = 65536

OLD_SPLIT = '''    joint = list(product(*[range(len(c)) for c in covers]))
    if len(joint) > F16.SPLIT_CAP:
        work['split_over_cap'] += 1
        return None, None
    # --- F66: partial-choice pruning ---
    excl = probe_exclusions(cnf, sts, covers, port_type, work)
    usable = [sorted(t) for t in tables if all(p in port_type for p in t)] if excl is not None else []
    for combo in joint:
'''
NEW_SPLIT = '''    excl, sig = _f73_probe(cnf, sts, covers, port_type, work, tables)
    usable = [sorted(t) for t in tables if all(p in port_type for p in t)] if excl is not None else []
    reps = []
    for gi, cs in enumerate(covers):
        seen, keep = set(), []
        for ci in range(len(cs)):
            key = sig[(gi, ci)] if sig is not None else ci
            if key not in seen:
                seen.add(key)
                keep.append(ci)
        reps.append(keep)
    work['f83_class_reduced'] += sum(len(c) - len(r) for c, r in zip(covers, reps))
    raw_count = 1
    for r in reps:
        raw_count *= len(r)
    if raw_count > _f83_raw_limit:
        work['split_over_cap'] += 1
        return None, None
    joint = []
    for combo in product(*reps):
        if usable and any(all(p in excl[(port_type[p][0], combo[port_type[p][0]])] for p in t) for t in usable):
            work['split_pruned'] += 1
            continue
        joint.append(combo)
        if len(joint) > F16.SPLIT_CAP:
            work['split_over_cap'] += 1
            return None, None
    usable = []
    for combo in joint:
'''


def build():
    src = inspect.getsource(F66.pruned_groups_step)
    assert src.count(F70.OLD) == 1 and src.count(OLD_SPLIT) == 1
    src = src.replace(F70.OLD, F70.NEW).replace(OLD_SPLIT, NEW_SPLIT)
    src = src.replace('def pruned_groups_step(raw, work):',
                      'def reduced_groups_step(raw, work, *, _f70_search=None, _f73_probe=None, _f83_raw_limit=None):', 1)
    ns = {}
    exec(compile(src, '<f83 reduced_groups_step>', 'exec'), F66.__dict__, ns)
    fn = ns['reduced_groups_step']
    fn.__kwdefaults__.update(_f70_search=F70.search, _f73_probe=F73.probe_signatures, _f83_raw_limit=RAW_LIMIT)
    return fn


REDUCED_GROUPS_STEP = build()


def reduced_step(raw, work):
    with F42.both_sides():
        return REDUCED_GROUPS_STEP(raw, work)


route = F72.with_memo(F70.route_with(reduced_step, 512))


def class_sibling_check(raw):
    """Kernel-hash set over the full enumeration vs over class representatives; sibling mismatches."""
    import experiments.claude_f58_replay_prefix as F58
    from experiments.claude_a4_cover_choice import minimal_covers
    from experiments.claude_f7_two_groups import capture_all, group_structure
    cnf = R.physical_normalize(raw, Counter())
    with F42.both_sides(), F58.hoisted():
        groups, cert = capture_all(cnf)
        tables = [set(en) for act, en in cert['blocks'] if act]
        sts = [group_structure(c, a) for c, a, _ in groups]
        pt = {p: (gi, t) for gi, st in enumerate(sts) for t, ps in st['classes'].items() for p in ps}
        covers = [[set(c) for c in minimal_covers(st['adj'])] or [set()] for st in sts]
        _, sig = F73.probe_signatures(cnf, sts, covers, pt, Counter(), tables)
        rep = [{ci: next(cj for cj in range(len(cs)) if sig[(gi, cj)] == sig[(gi, ci)]) for ci in range(len(cs))}
               for gi, cs in enumerate(covers)]
        h = {}
        for combo in product(*[range(len(c)) for c in covers]):
            ports = [p for gi, ci in enumerate(combo) for t in covers[gi][ci] for p in sts[gi]['classes'][t]]
            h[combo] = C17.khash(C17.strong_kernel(cnf, ports))
    mism = sum(h[c] != h[tuple(rep[gi][ci] for gi, ci in enumerate(c))] for c in h)
    return len(h), mism


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f75_union as F75
    import experiments.claude_f80_second_family as F80
    import experiments.claude_f46_seven_groups as F46
    import experiments.claude_f50_seven_in_dispatcher as F50
    import experiments.claude_f55_eight_in_dispatcher as F55
    import experiments.claude_f69_state_enumeration as F69
    from experiments.measure_cnf_one_type_repair import trial
    # 1. family 2 UNSAT
    f80 = {r['name']: r for r in json.loads((F80.OUT / 'run.json').read_text())['rows']}
    fam = []
    for x in F80.inputs():
        if f80[x['name']]['truth']:
            continue
        t = trial(x['raw'], False, route, cutoff=True)
        w = t['work']
        fam.append(dict(name=x['name'], g=x['g'], status=t['status'], cpu=round(t['cpu_seconds'], 3),
                        kernels=w['split_kernels_solved'], pruned=w['split_pruned'],
                        class_reduced=w['f83_class_reduced'], over_cap=w['split_over_cap']))
        print(json.dumps(fam[-1]), flush=True)
    # 2. sibling check on F73's 33 refutations (g = 7, 8; g = 9 at 512 covers)
    n7 = {r['name'] for r in json.loads((F46.OUT / 'run.json').read_text())['rows'] if not r['truth']}
    n8 = {r['name'] for r in map(json.loads, (F55.OUT / 'run.jsonl').read_text().splitlines())
          if r['panel'] == 'eight_groups' and r['new_step'] == 'f16_split'}
    sib = Counter()
    cases = [x for x in F50.seven_group_inputs() if x['name'] in n7]
    cases += [x for x in F55.eight_group_inputs() if x['name'] in n8] + F69.nine_group_unsat()
    for x in cases:
        n, m = class_sibling_check(x['raw'])
        sib['covers'] += n
        sib['mismatches'] += m
    print(json.dumps(dict(sib)), flush=True)
    # 3. F75's 1,169: 0 lost / 0 step changes
    prev = {}
    for line in (F75.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            prev[(r['panel'], r['name'])] = r
    eq = Counter()
    for x in F75.inputs():
        p = prev[(x['panel'], x['name'])]
        t = trial(x['raw'], p['truth'], route, cutoff=True)
        step = next((k[5:] for k in t['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)
        new = t['answer'] is not None
        eq['lost'] += p['new'] and not new
        eq['gained'] += new and not p['new']
        eq['step_changed'] += p['new'] and new and p['new_step'] != step
        eq['inputs'] += 1
        eq['max_cpu_decided'] = max(eq['max_cpu_decided'], t['cpu_seconds'] if new else 0)
    summary = dict(family2={f'g{g}': dict(inputs=sum(r['g'] == g for r in fam),
                                          decided=sum(r['g'] == g and r['status'] == 'decided' for r in fam))
                            for g in (6, 7, 8)},
                   sibling=dict(sib), f75=dict(eq))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, family2=fam), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
