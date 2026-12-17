"""AJ12: AI12's multi-group transport panel with a distinguishing pin per source -- the equal-cost missing-edge summary
(control) changes the verdict wherever the pin is consistent with the rest of the source, the cover summary never.

Sources: AI12's 20 sources, regenerated with AI12's own seed and draw order ('ai12:src'; group 0 carries the control's
missing-edge summary C', with its uncovered edge (u, w)). Two contexts per source:
  'random' -- AI12's context K unchanged (re-run, so this half reproduces AI12);
  'pinned' -- K plus the distinguishing pin of group 0: units (v_u), (v_w), (not o) on group 0's interface.
Pin consistency (decided independently of every summary): K, every other group's direct circuit, the pin, and all other
group-0 vertex inputs false is SAT. On such an assignment only the edge (u, w) of G_0 is active and it is uncovered by C',
so the control's o may be false: consistency implies control SAT, while the original (o forced by the edge AND) and the
cover summary (C covers (u, w)) are UNSAT under the pin.
Exact condition (also decided, independently of the control's circuit): K, the other groups, the pin, and the
clause (not v_a or not v_b) for every edge (a, b) of G_0 with an endpoint in C' -- the control's o is false exactly
when no such edge has both endpoints true, so control SAT iff this condition is SAT; the strict witness above implies it.
Prediction: pinned -- original UNSAT on all 20; cover summary agrees on all 20; control SAT (disagrees) on every
consistent source. random -- AI12's 20 / 20 agreement for both summaries.
Every formula is renamed by a held-out signed permutation (seed 'aj12:transport:<source>:<context>:<version>') and
decided by V89 CDCL with its checked verdict (models by evaluation, refutations by check_rup), as AI12 / AG10.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aj12_pinned_transport
Written by Opus (Claude Opus 5.5) for todo.md task AJ12.
"""
from collections import Counter
import json
from pathlib import Path
import random

OUT = Path('experiments/results/aj12-pinned-transport')


def sources():
    """AI12's 20 sources, same seed and draw order; additionally returns group 0's uncovered edge and interfaces."""
    import experiments.claude_ac9_fragment_interfaces as AC9
    import experiments.claude_ag10_summary_transport as AG10
    from experiments.claude_ai12_multi_group_transport import relabel
    rng = random.Random('ai12:src')
    out = []
    for si in range(20):
        g = rng.randint(2, 4)
        groups = []
        while len(groups) < g:
            n = rng.randint(6, 8)
            E = [(u, w) for u in range(n) for w in range(u + 1, n) if rng.random() < 0.4]
            if not E:
                continue
            C = AG10.greedy_cover(n, E)
            sw = AG10.swapped(n, E, C)
            if sw:
                groups.append((n, E, C, sw[0], sw[1]))
        frags, base, iface, ifaces = {'original': [], 'summary': [], 'control': []}, 0, [], []
        direct_by_group = []
        for gi, (n, E, C, C2, _) in enumerate(groups):
            A, nvA = AC9.direct(n, E)
            B, nvB = AC9.cover(n, E, C)
            B2, nvB2 = AC9.cover(n, E, C2)
            span = max(nvA, nvB, nvB2)
            direct_by_group.append(relabel(A, base, n))
            frags['original'] += relabel(A, base, n)
            frags['summary'] += relabel(B, base, n)
            frags['control'] += relabel(B2 if gi == 0 else B, base, n)
            ifaces.append([base + v for v in range(1, n + 2)])
            iface += ifaces[-1]
            base += span
        fresh = list(range(base + 1, base + 9))
        pool = iface + fresh
        K = [tuple(v * rng.choice((1, -1)) for v in rng.sample(pool, 3)) for _ in range(rng.randint(4, 80))]
        K += [(rng.choice((1, -1)) * iface[sum(n + 1 for n, *_ in groups[:gi + 1]) - 1],) for gi in range(g) if rng.random() < 0.5]
        out.append(dict(source=si, groups=groups, frags=frags, K=K, ifaces=ifaces, direct=direct_by_group))
    return out


def main():
    import experiments.claude_ac9_fragment_interfaces as AC9
    import experiments.claude_ag10_summary_transport as AG10
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for s in sources():
        si, groups, K = s['source'], s['groups'], s['K']
        n0, E0, C0, C20, (u, w) = groups[0]
        v0 = s['ifaces'][0]                                   # v_1 .. v_n0, o
        pin = [(v0[u],), (v0[w],), (-v0[n0],)]
        others_false = [(-v0[x],) for x in range(n0) if x not in (u, w)]
        witness = [tuple(c) for d in s['direct'][1:] for c in d] + K + pin + others_false
        cons = AG10.decide(witness)
        # exact condition: the control's o is false iff no edge of G_0 with an endpoint in C' has both endpoints true
        touch = [(-v0[a], -v0[b]) for a, b in E0 if a in C20 or b in C20]
        exact = AG10.decide([tuple(c) for d in s['direct'][1:] for c in d] + K + pin + touch)
        for ctx, Kc in (('random', K), ('pinned', K + pin)):
            row = dict(source=si, groups=len(groups), context=ctx, uncovered=[u, w], cover=sorted(C0), control=sorted(C20),
                       pin_consistent=cons if ctx == 'pinned' else None, control_condition=exact if ctx == 'pinned' else None)
            for ver, F in s['frags'].items():
                cl = [tuple(c) for c in F] + Kc
                t, _ = AC9.shuffle(cl, max(abs(l) for c in cl for l in c), f'aj12:transport:{si}:{ctx}:{ver}')
                row[ver] = AG10.decide(t)
            rows.append(row)
            print(json.dumps(row), flush=True)
    agree = lambda r, a: r[a][0] == r['original'][0]
    summ = {}
    for ctx in ('random', 'pinned'):
        R = [r for r in rows if r['context'] == ctx]
        summ[ctx] = dict(sources=len(R), original=dict(Counter(r['original'][0] for r in R)),
                         checked={a: sum(r[a][1] for r in R) for a in ('original', 'summary', 'control')},
                         summary_agrees=sum(agree(r, 'summary') for r in R), control_agrees=sum(agree(r, 'control') for r in R))
    P = [r for r in rows if r['context'] == 'pinned']
    summ['pinned'].update(
        consistent=sum(r['pin_consistent'][0] == 'SAT' for r in P),
        consistency_checked=sum(r['pin_consistent'][1] for r in P),
        control_flips_on_consistent=sum(r['control'][0] != r['original'][0] for r in P if r['pin_consistent'][0] == 'SAT'),
        control_flips_on_inconsistent=sum(r['control'][0] != r['original'][0] for r in P if r['pin_consistent'][0] != 'SAT'),
        summary_flips=sum(not agree(r, 'summary') for r in P),
        exact_condition_sat=sum(r['control_condition'][0] == 'SAT' for r in P),
        control_sat_iff_exact=sum((r['control'][0] == 'SAT') == (r['control_condition'][0] == 'SAT') for r in P))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
