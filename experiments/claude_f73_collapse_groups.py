"""F73: collapse groups whose cover choice cannot change the strong kernel.

F71: in g9_39 only 256 of 512 strong kernels are distinct -- one group's
cover choice never changes the kernel. The strong lane's clauses read, per
port s, only diagonal[s] (= terms[s][0] in bounds mode, else 0) and whether
s is excluded; the later layers of strong_unsat are a function of the strong
layer alone. A group's diagonal and excluded ports depend only on its own
forced cover (F52's precondition; F52/F58 identical hashes). So if a group's
SIGNATURE (see probe_signatures: the group's part of every strong clause,
as a multiset over tables with equal cover-independent rest) is the same
under each of its covers, every joint cover that differs only in that
group has the same strong kernel, and the split needs only its first cover.
Signatures come from F66's probes (one discover + replay per cover index;
the replay's Layer.terms and the certificate's excluded ports).
collapse_groups_step = F70's state step (F66 pruning + backtracking state
search) with the probe extended to signatures and the joint enumeration
restricted to cover 0 for collapsed groups (built from F66's source with
F70's and this replacement; neither file changed).
Checks:
  * on F62's 10 g = 9 refutations and F63's 23 g = 7/8 refutations: the set
    of strong-kernel hashes over the full enumeration equals the set over the
    collapsed enumeration (each skipped cover's kernel equals its cover-0
    sibling's), verdicts identical;
  * CPU of the group step: F70 vs F73 (with F72's memo in both);
  * g9_39 through the production route at 10 s.

Run from the repository root: python3 -m experiments.claude_f73_collapse_groups
Written by Opus (Claude Opus 5.5) for todo.md task F73.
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
import experiments.claude_repair_compose as X
import experiments.cnf_two_center_router as R
from experiments.claude_a1_repair_verdict import FORCE, forced_complete

OUT = Path('experiments/results/claude-f73-collapse-groups')


def probe_signatures(cnf, sts, covers, port_type, work, tables):
    """F66's probes, also returning per (group, cover) the strong-lane signature; None if a probe declines.

    A table's strong clause is tuple(diagonal[s] for s in eligible) when every eligible diagonal is
    nonzero (else no clause); eligible = enabled minus excluded. The group's part of it, per active
    table, is the sorted eligible diagonals of the group's ports plus whether one of them is zero.
    Tables whose other ports lie in no group have a cover-independent rest, so they enter the
    signature as a multiset keyed by that rest (a swap between two such tables with equal rest gives
    the same clauses); tables shared with another group enter by identity.
    """
    ordered = [sorted(t) for t in tables]
    excl, sig = {}, {}
    for k in range(max(len(c) for c in covers)):
        choice = [min(k, len(c) - 1) for c in covers]
        FORCE['ports'] = {p for gi, ci in enumerate(choice) for t in covers[gi][ci] for p in sts[gi]['classes'][t]}
        with X.patched():
            R.complete_template = forced_complete
            cert = R.discover(cnf, work, completion=True)
            if cert is None:
                return None, None
            layer = R.replay(cnf, cert, work, completion=True)
        ex = set(cert['excluded_ports'])
        diag = lambda p: layer.terms[p][0] if layer.terms.get(p) else 0
        for gi, ci in enumerate(choice):
            excl[(gi, ci)] = frozenset(p for p in ex if port_type.get(p, (None,))[0] == gi)
            parts = Counter()
            for ti, t in enumerate(ordered):
                owners = {port_type[p][0] for p in t if p in port_type}
                if gi not in owners:
                    continue
                own = [diag(p) for p in t if port_type.get(p, (None,))[0] == gi and p not in ex]
                part = (tuple(sorted(own)), any(v == 0 for v in own))
                if owners == {gi}:
                    # The rest of the clause comes from ports in no group: cover-independent context, so
                    # tables with equal context are interchangeable.
                    rest = [diag(p) for p in t if p not in port_type and p not in ex]
                    parts[(('context', tuple(sorted(rest)), any(v == 0 for v in rest)), part)] += 1
                else:
                    parts[(('table', ti), part)] += 1
            sig[(gi, ci)] = frozenset(parts.items())
        work['split_probes'] += 1
    return excl, sig


OLD_PROBE = '''    excl = probe_exclusions(cnf, sts, covers, port_type, work)
    usable = [sorted(t) for t in tables if all(p in port_type for p in t)] if excl is not None else []
    for combo in joint:
'''
NEW_PROBE = '''    excl, sig = _f73_probe(cnf, sts, covers, port_type, work, tables)
    usable = [sorted(t) for t in tables if all(p in port_type for p in t)] if excl is not None else []
    collapsed = {gi for gi in range(len(covers)) if sig is not None and len(covers[gi]) > 1
                 and len({sig[(gi, ci)] for ci in range(len(covers[gi]))}) == 1}
    work['f73_collapsed_groups'] += len(collapsed)
    for combo in joint:
        if any(combo[gi] for gi in collapsed):
            work['f73_collapsed_covers'] += 1
            continue
'''


def build():
    src = inspect.getsource(F66.pruned_groups_step)
    assert src.count(F70.OLD) == 1 and src.count(OLD_PROBE) == 1
    src = src.replace(F70.OLD, F70.NEW).replace(OLD_PROBE, NEW_PROBE)
    src = src.replace('def pruned_groups_step(raw, work):',
                      'def collapse_groups_step(raw, work, *, _f70_search=None, _f73_probe=None):', 1)
    ns = {}
    exec(compile(src, '<f73 collapse_groups_step>', 'exec'), F66.__dict__, ns)
    fn = ns['collapse_groups_step']
    fn.__kwdefaults__.update(_f70_search=F70.search, _f73_probe=probe_signatures)
    return fn


COLLAPSE_GROUPS_STEP = build()


def collapse_step(raw, work):
    with F42.both_sides():
        return COLLAPSE_GROUPS_STEP(raw, work)


def kernel_sets(raw, cap):
    """Strong-kernel hashes over the full and over the collapsed enumeration."""
    import experiments.claude_f58_replay_prefix as F58
    from experiments.claude_a4_cover_choice import minimal_covers
    from experiments.claude_f7_two_groups import capture_all, group_structure
    cnf = R.physical_normalize(raw, Counter())
    with F42.both_sides(), F58.hoisted():
        groups, cert = capture_all(cnf)
        tables = [set(en) for act, en in cert['blocks'] if act]
        sts = [group_structure(c, a) for c, a, _ in groups]
        port_type = {p: (gi, t) for gi, st in enumerate(sts) for t, ps in st['classes'].items() for p in ps}
        covers = [[set(c) for c in minimal_covers(st['adj'])] or [set()] for st in sts]
        _, sig = probe_signatures(cnf, sts, covers, port_type, Counter(), tables)
        collapsed = {gi for gi in range(len(covers)) if len(covers[gi]) > 1
                     and len({sig[(gi, ci)] for ci in range(len(covers[gi]))}) == 1}
        full, kept, mismatched = set(), set(), 0
        for combo in product(*[range(len(c)) for c in covers]):
            ports = [p for gi, ci in enumerate(combo) for t in covers[gi][ci] for p in sts[gi]['classes'][t]]
            h = C17.khash(C17.strong_kernel(cnf, ports))
            full.add(h)
            if not any(combo[gi] for gi in collapsed):
                kept.add(h)
            else:
                base = tuple(0 if gi in collapsed else ci for gi, ci in enumerate(combo))
                bports = [p for gi, ci in enumerate(base) for t in covers[gi][ci] for p in sts[gi]['classes'][t]]
                mismatched += C17.khash(C17.strong_kernel(cnf, bports)) != h
    return dict(collapsed=sorted(collapsed), full=len(full), kept=len(kept), equal_sets=full == kept,
                sibling_mismatches=mismatched)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f46_seven_groups as F46
    import experiments.claude_f50_seven_in_dispatcher as F50
    import experiments.claude_f55_eight_in_dispatcher as F55
    import experiments.claude_f69_state_enumeration as F69
    from experiments.measure_cnf_one_type_repair import trial
    n7 = {r['name'] for r in json.loads((F46.OUT / 'run.json').read_text())['rows'] if not r['truth']}
    n8 = {r['name'] for r in map(json.loads, (F55.OUT / 'run.jsonl').read_text().splitlines())
          if r['panel'] == 'eight_groups' and r['new_step'] == 'f16_split'}
    cases = [('g7', x, 128) for x in F50.seven_group_inputs() if x['name'] in n7]
    cases += [('g8', x, 256) for x in F55.eight_group_inputs() if x['name'] in n8]
    cases += [('g9', x, 512) for x in F69.nine_group_unsat()]
    rows = []
    for g, x, cap in cases:
        ks = kernel_sets(x['raw'], cap)
        a0, c0, w0 = F66.timed(F72.with_memo(F66.capped(F70.state_step, cap)), x['raw'])
        a1, c1, w1 = F66.timed(F72.with_memo(F66.capped(collapse_step, cap)), x['raw'])
        rows.append(dict(set=g, name=x['name'], **ks, verdicts=[a0, a1], cpu_f70=c0, cpu_f73=c1,
                         kernels_f70=w0['split_kernels_solved'], kernels_f73=w1['split_kernels_solved'],
                         collapsed_covers=w1['f73_collapsed_covers'], pruned=w1['split_pruned']))
        print(json.dumps(rows[-1]), flush=True)
    x39 = next(x for g, x, _ in cases if x['name'] == 'g9_39')
    route = F72.with_memo(F70.route_with(collapse_step, 512))
    prod39 = [round(trial(x39['raw'], False, route, cutoff=True)['cpu_seconds'], 3) for _ in range(3)]
    summary = {}
    for g in ('g7', 'g8', 'g9'):
        rs = [r for r in rows if r['set'] == g]
        summary[g] = dict(inputs=len(rs), equal_sets=sum(r['equal_sets'] for r in rs),
                          sibling_mismatches=sum(r['sibling_mismatches'] for r in rs),
                          verdicts_identical=sum(len(set(r['verdicts'])) == 1 for r in rs),
                          inputs_with_collapse=sum(bool(r['collapsed']) for r in rs),
                          kernels_f70=sum(r['kernels_f70'] for r in rs), kernels_f73=sum(r['kernels_f73'] for r in rs),
                          cpu_f70=round(sum(r['cpu_f70'] for r in rs), 2), cpu_f73=round(sum(r['cpu_f73'] for r in rs), 2))
    summary['g9_39_production_cpu'] = prod39
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
