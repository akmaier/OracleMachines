"""F95: where the split's time goes after assembly (F92).

cProfile of F92's group step (cap 1,024, F72 memo, F58 hoisted, F42 rule) on
F76's 18 g = 10 and F83's 9 decided family-2 refutations; cumulative CPU of
the step's parts, aggregated per set: group capture (capture_all), the probe
pass (probe_all), the joint-state search (F70.search), kernel assembly +
refutation (assembled_unsat), and inside it physical_normalize (kernel
normalization), the later discover / replay layers and selector_route; the
remainder is the joint enumeration with pruning and the step's own code.
Profiler overhead inflates absolute times; shares are what count.

Run from the repository root: python3 -m experiments.claude_f95_assembly_profile
Written by Opus (Claude Opus 5.5) for todo.md task F95.
"""
from collections import Counter
import cProfile
import json
from pathlib import Path
import pstats

import experiments.claude_f16_union as F16
import experiments.claude_f58_replay_prefix as F58
import experiments.claude_f72_kernel_memo as F72
import experiments.claude_f92_assembled_split as F92

OUT = Path('experiments/results/claude-f95-assembly-profile')
WATCH = {
    'step': ('claude_f92_assembled_split.py', 'assembled_step'),
    'capture_all': ('claude_f7_two_groups.py', 'capture_all'),
    'probe_all': ('claude_f92_assembled_split.py', 'probe_all'),
    'state_search': ('claude_f70_state_search.py', 'search'),
    'assembled_unsat': ('claude_f92_assembled_split.py', 'assembled_unsat'),
    'physical_normalize': ('cnf_occurrence_elimination.py', 'physical_normalize'),
    'selector_route': ('cnf_selector_projection.py', 'selector_route'),
}


def step(raw, work):
    saved = F16.SPLIT_CAP
    F16.SPLIT_CAP = 1024
    try:
        with F72.kernel_memo(), F58.hoisted():
            return F92.assembled_step(raw, work)
    finally:
        F16.SPLIT_CAP = saved


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f80_second_family as F80
    import experiments.claude_f93_union as F93
    t10 = {f"g10_{r['name'].split('_')[1]}": r['truth']
           for r in json.loads(Path('experiments/results/claude-f76-ten-groups/run.json').read_text())['rows']}
    dec2 = {r['name'] for r in json.loads(Path('experiments/results/claude-f83-reduced-cap/run.json').read_text())['family2']
            if r['status'] == 'decided'}
    cases = [('g10', x) for x in F93.ten_group_inputs() if not t10[x['name']]]
    cases += [('family2', x) for x in F80.inputs() if x['name'] in dec2]
    agg, kernels = {}, Counter()
    for g, x in cases:
        pr = cProfile.Profile()
        w = Counter()
        pr.enable()
        answer, _ = step(x['raw'], w)
        pr.disable()
        assert answer is False
        kernels[g] += w['f92_assembled']
        st = pstats.Stats(pr).stats
        a = agg.setdefault(g, Counter())
        for k, (f, fn) in WATCH.items():
            a[k] += sum(v[3] for (file, _, name), v in st.items() if name == fn and file.endswith(f))
        a['inputs'] += 1
    summary = {}
    for g, a in agg.items():
        tot = a['step']
        inner = a['assembled_unsat']
        summary[g] = dict(inputs=a['inputs'], kernels=kernels[g], profiled_step_s=round(tot, 2),
                          share={k: round(a[k] / tot, 3) for k in WATCH if k != 'step'},
                          inside_assembled={'physical_normalize': round(a['physical_normalize'] / inner, 3) if inner else None,
                                            'selector_route': round(a['selector_route'] / inner, 3) if inner else None},
                          rest_share=round(1 - (a['capture_all'] + a['probe_all'] + a['state_search'] + inner) / tot, 3),
                          per_kernel_ms=round(1000 * inner / kernels[g], 2) if kernels[g] else None)
    (OUT / 'run.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
