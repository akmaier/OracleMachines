"""F90: incremental strong-kernel construction (prototype).

replay's strong lane: for each active table (in block order), with eligible =
enabled minus excluded, append tuple(diagonal[s] for s in eligible) when every
eligible diagonal is nonzero; then physical_normalize. Under locality (F81:
0 mismatches on 12,272 checks) a port's diagonal and exclusion depend only on
its group's cover (ports in no group: on nothing), so each kernel can be
ASSEMBLED from probe values without a replay:
  * probes: one discover + replay per cover index (as F66), recording per
    port its diagonal (terms[s][0], else 0) and exclusion, and the blocks;
  * assemble(combo): the strong clause list in block order from the values
    of each port's group under the combo's choice, then physical_normalize.
Check: on F73's 33 refutations and F85's 9 family-2 refutations, for every
representative non-pruned cover (as the split builds them), the assembled
kernel equals the replayed one (C17.strong_kernel, sorted clauses); CPU of
assembly vs replay per kernel; projected split time for F89's 5 inputs.
The router's replay validation is not repeated per cover: each (group,
cover) pair is validated on a probe, and the cover-independent checks are
the same for every cover (F58).

Run from the repository root: python3 -m experiments.claude_f90_incremental_kernels
Written by Opus (Claude Opus 5.5) for todo.md task F90.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
from time import process_time

import experiments.claude_f17_split_certificates as C17
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f58_replay_prefix as F58
import experiments.claude_f73_collapse_groups as F73
import experiments.claude_repair_compose as X
import experiments.cnf_two_center_router as R
from experiments.claude_a1_repair_verdict import FORCE, forced_complete
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_f7_two_groups import capture_all, group_structure

OUT = Path('experiments/results/claude-f90-incremental-kernels')


def prepare(cnf):
    groups, cert = capture_all(cnf)
    sts = [group_structure(c, a) for c, a, _ in groups]
    pt = {p: (gi, t) for gi, st in enumerate(sts) for t, ps in st['classes'].items() for p in ps}
    covers = [[set(c) for c in minimal_covers(st['adj'])] or [set()] for st in sts]
    tables = [set(en) for act, en in cert['blocks'] if act]
    ports_of = lambda combo: {p for gi, ci in enumerate(combo) for t in covers[gi][ci] for p in sts[gi]['classes'][t]}
    val, blocks = {}, None
    for k in range(max(len(c) for c in covers)):
        choice = tuple(min(k, len(c) - 1) for c in covers)
        FORCE['ports'] = ports_of(choice)
        with X.patched():
            R.complete_template = forced_complete
            c2 = R.discover(cnf, Counter(), completion=True)
            layer = R.replay(cnf, c2, Counter(), completion=True)
        ex = set(c2['excluded_ports'])
        blocks = blocks or [(a, list(e)) for a, e in c2['blocks']]
        for s, v in layer.terms.items():
            g = pt.get(s, (None,))[0]
            if g is None and k > 0:
                continue                                   # ports in no group: taken from probe 0
            key = (g, choice[g]) if g is not None else (None, None)
            val.setdefault(key, {})[s] = (v[0] if v else 0, s in ex)
    excl, sig = F73.probe_signatures(cnf, sts, covers, pt, Counter(), tables)
    reps = [[ci for ci in range(len(cs)) if all(sig[(gi, cj)] != sig[(gi, ci)] for cj in range(ci))]
            for gi, cs in enumerate(covers)]
    usable = [sorted(t) for t in tables if all(p in pt for p in t)]
    live = [c for c in product(*reps)
            if not any(all(p in excl[(pt[p][0], c[pt[p][0]])] for p in t) for t in usable)]
    return dict(pt=pt, val=val, blocks=blocks, live=live, ports_of=ports_of)


def assemble(prep, combo):
    pt, val = prep['pt'], prep['val']

    def look(s):
        g = pt.get(s, (None,))[0]
        return val[(g, combo[g]) if g is not None else (None, None)][s]

    strong = []
    for active, enabled in prep['blocks']:
        if not active:
            continue
        vals = [look(s) for s in enabled]
        eligible = [d for d, x in vals if not x]
        if all(eligible):
            strong.append(tuple(eligible))
    return R.physical_normalize(strong, Counter())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f46_seven_groups as F46
    import experiments.claude_f50_seven_in_dispatcher as F50
    import experiments.claude_f55_eight_in_dispatcher as F55
    import experiments.claude_f69_state_enumeration as F69
    import experiments.claude_f80_second_family as F80
    n7 = {r['name'] for r in json.loads((F46.OUT / 'run.json').read_text())['rows'] if not r['truth']}
    n8 = {r['name'] for r in map(json.loads, (F55.OUT / 'run.jsonl').read_text().splitlines())
          if r['panel'] == 'eight_groups' and r['new_step'] == 'f16_split'}
    f83 = json.loads(Path('experiments/results/claude-f83-reduced-cap/run.json').read_text())['family2']
    dec2 = {r['name'] for r in f83 if r['status'] == 'decided'}
    und2 = {r['name'] for r in f83 if r['status'] != 'decided'}
    cases = [('g7', x) for x in F50.seven_group_inputs() if x['name'] in n7]
    cases += [('g8', x) for x in F55.eight_group_inputs() if x['name'] in n8]
    cases += [('g9', x) for x in F69.nine_group_unsat()]
    cases += [('family2', x) for x in F80.inputs() if x['name'] in dec2]
    cases += [('family2_undecided', x) for x in F80.inputs() if x['name'] in und2]
    rows = []
    for g, x in cases:
        cnf = R.physical_normalize(x['raw'], Counter())
        with F42.both_sides(), F58.hoisted():
            prep = prepare(cnf)
            live = prep['live'] if g != 'family2_undecided' else prep['live'][:64]
            eq, ta, tr = 0, 0.0, 0.0
            for combo in live:
                t0 = process_time()
                a = sorted(tuple(c) for c in assemble(prep, combo))
                t1 = process_time()
                b = C17.strong_kernel(cnf, prep['ports_of'](combo))
                t2 = process_time()
                eq += a == b
                ta += t1 - t0
                tr += t2 - t1
        n = len(live)
        rows.append(dict(set=g, name=x['name'], live=len(prep['live']), checked=n, identical=eq,
                         assemble_per_kernel=round(ta / n, 5), replay_per_kernel=round(tr / n, 5)))
        print(json.dumps(rows[-1]), flush=True)
    summary = {}
    for g in ('g7', 'g8', 'g9', 'family2', 'family2_undecided'):
        rs = [r for r in rows if r['set'] == g]
        summary[g] = dict(inputs=len(rs), checked=sum(r['checked'] for r in rs), identical=sum(r['identical'] for r in rs),
                          assemble_mean=round(sum(r['assemble_per_kernel'] for r in rs) / len(rs), 5),
                          replay_mean=round(sum(r['replay_per_kernel'] for r in rs) / len(rs), 5))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
