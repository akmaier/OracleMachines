"""AI12: AG10's composition argument applied to whole sources with several groups -- replacing EVERY edge-predicate group
by its cover summary leaves every checked verdict unchanged.

Sources (20, seed 'ai12:src'): each has g = 2 .. 4 groups; group i is AC9's direct edge-predicate circuit A(G_i) on its
own interface (v^i_1 .. v^i_n, o^i), n = 6 .. 8, edge probability 0.4; groups are variable-disjoint; a context K of
random 3-clauses over the union of all interfaces plus 8 fresh variables (4 .. 80 clauses) ties them together, plus a
random choice of 'o^i' units for some groups. Original = K and every A(G_i). Summary version = K and every B(G_i, C_i)
(greedy vertex cover C_i). Control = the same with ONE group replaced by an equal-size missing-edge summary (AG10's swap).
Every version is renamed by a held-out signed permutation with literal and clause shuffle (seed
'ai12:transport:<source>:<version>'), decided by V89 CDCL and checked on its own bytes (models by evaluation,
refutations by verify_certificate.check_rup). Claim: summary verdict = original verdict on every source; the control
may differ. By AG10's theorem the claim follows from per-group projection equality, applied group by group (each other
group belongs to the context of the one being replaced).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ai12_multi_group_transport
Written by Opus (Claude Opus 5.5) for todo.md task AI12.
"""
from collections import Counter
import json
from pathlib import Path
import random

OUT = Path('experiments/results/ai12-multi-group-transport')


def relabel(cl, base, n):
    """Shift a fragment's variables: interface 1..n+1 -> base+1..base+n+1, internal likewise."""
    return [tuple((1 if l > 0 else -1) * (abs(l) + base) for l in c) for c in cl]


def main():
    import experiments.claude_ac9_fragment_interfaces as AC9
    import experiments.claude_ag10_summary_transport as AG10
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random('ai12:src')
    rows = []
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
                groups.append((n, E, C, sw[0]))
        frags, base, iface = {'original': [], 'summary': [], 'control': []}, 0, []
        for gi, (n, E, C, C2) in enumerate(groups):
            A, nvA = AC9.direct(n, E)
            B, nvB = AC9.cover(n, E, C)
            B2, nvB2 = AC9.cover(n, E, C2)
            span = max(nvA, nvB, nvB2)
            frags['original'] += relabel(A, base, n)
            frags['summary'] += relabel(B, base, n)
            frags['control'] += relabel(B2 if gi == 0 else B, base, n)
            iface += [base + v for v in range(1, n + 2)]
            base += span
        fresh = list(range(base + 1, base + 9))
        pool = iface + fresh
        K = [tuple(v * rng.choice((1, -1)) for v in rng.sample(pool, 3)) for _ in range(rng.randint(4, 80))]
        K += [(rng.choice((1, -1)) * iface[sum(n + 1 for n, *_ in groups[:gi + 1]) - 1],) for gi in range(g) if rng.random() < 0.5]
        row = dict(source=si, groups=g, context_clauses=len(K))
        for ver, F in frags.items():
            cl = F + K
            t, _ = AC9.shuffle(cl, max(abs(l) for c in cl for l in c), f'ai12:transport:{si}:{ver}')
            row[ver] = AG10.decide(t)
        rows.append(row)
        print(json.dumps(row), flush=True)
    agree = lambda r, a: r[a][0] == r['original'][0]
    s = dict(sources=len(rows), original=dict(Counter(r['original'][0] for r in rows)),
             checked={a: sum(r[a][1] for r in rows) for a in ('original', 'summary', 'control')},
             summary_agrees=sum(agree(r, 'summary') for r in rows), control_agrees=sum(agree(r, 'control') for r in rows),
             control_disagreements=[(r['source'], r['original'][0], r['control'][0]) for r in rows if not agree(r, 'control')])
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
