"""AG10: can a compact summary of one group's input/output relation replace the whole group in an arbitrary context?

Composition argument (proved in the result doc): if a group F (interface I, internal variables H) and a summary S
(interface I, internal H') have the same projection relation on I, then for every context K that shares only I with
them, K and F is SAT iff K and S is SAT; if the relations differ at a pin p, the context 'the units of p' separates them.
Instances (AC9's edge-predicate group): direct A(G) (one AND per edge) is the group; the summary is AC9's cover circuit
B(G, C), which is compact (|C| AND gates instead of |E|). Positive: C a vertex cover (greedy). Missing-edge control: C'
of the SAME size with one edge uncovered (a cover vertex swapped for a non-adjacent vertex) -- an equal-cost summary.
Graphs: 24 random graphs, n = 6 .. 9 (seed 'ag10:graph'), edge probability 0.4, each with >= 1 edge leaving a swap.
Contexts K per graph (disjoint fresh variables above every fragment variable): 12 random 3-clause contexts over the
interface and 6 fresh variables (clause count drawn from 4 .. 60, seed 'ag10:ctx', so that random contexts include UNSAT originals), plus the distinguishing pin
context of the control (v_u, v_w, not o for an uncovered edge (u, w)) and a non-distinguishing pin (not v_u).
Transport: every composed formula (K and A, K and B(C), K and B(C')) is renamed by a HELD-OUT signed permutation with
literal and clause shuffle (AC9.shuffle, seed 'ag10:transport:<graph>:<context>:<arm>', not used anywhere before).
Each transported formula is decided by V89 CDCL and checked on its own bytes: models by evaluation, refutations by
verify_certificate.check_rup. Reported: per arm SAT / UNSAT counts, agreement with the original (K and A), and every
disagreement with its context; SAT and UNSAT originals both present.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ag10_summary_transport
Written by Opus (Claude Opus 5.5) for todo.md task AG10.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/ag10-summary-transport')


def greedy_cover(n, E):
    C, left = set(), set(E)
    while left:
        deg = Counter(v for e in left for v in e)
        v = max(sorted(deg), key=lambda x: deg[x])
        C.add(v)
        left = {e for e in left if v not in e}
    return C


def swapped(n, E, C):
    """Same size as C, one edge uncovered: drop a cover vertex c with an edge (c, w), w not in C, add a vertex x outside
    C u {w} -- returns (C', the uncovered edge) or None."""
    for c in sorted(C):
        for (a, b) in E:
            w = b if a == c else a if b == c else None
            if w is None or w in C:
                continue
            for x in range(n):
                if x not in C and x != w:
                    C2 = (C - {c}) | {x}
                    unc = [(u, v) for u, v in E if u not in C2 and v not in C2]
                    if unc:
                        return C2, unc[0]
    return None


def decide(cl):
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import verify_certificate as VC
    st, out = V89.cdcl([list(c) for c in cl], Counter())
    if st == 'SAT':
        ok = all(any(out.get(abs(l), False) == (l > 0) for l in c) for c in cl)
    else:
        ok = VC.check_rup(VC.normalize([list(c) for c in cl]), out)[0]
    return st, ok


def main():
    import experiments.claude_ac9_fragment_interfaces as AC9
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random('ag10:graph')
    graphs = []
    while len(graphs) < 24:
        n = rng.randint(6, 9)
        E = [(u, w) for u in range(n) for w in range(u + 1, n) if rng.random() < 0.4]
        if not E:
            continue
        C = greedy_cover(n, E)
        sw = swapped(n, E, C)
        if sw:
            graphs.append((n, E, C, sw[0], sw[1]))
    crng = random.Random('ag10:ctx')
    rows = []
    for gi, (n, E, C, C2, (u, w)) in enumerate(graphs):
        A, nvA = AC9.direct(n, E)
        B, nvB = AC9.cover(n, E, C)
        B2, nvB2 = AC9.cover(n, E, C2)
        assert AC9.is_cover(E, C) and not AC9.is_cover(E, C2) and len(C) == len(C2)
        base = max(nvA, nvB, nvB2)
        iface = list(range(1, n + 2))                         # v_1 .. v_n, o = n + 1
        ctxs = []
        for j in range(12):
            fresh = list(range(base + 1, base + 7))
            pool = iface + fresh
            m = crng.randint(4, 60)
            ctxs.append((f'random{j}', [tuple(v * crng.choice((1, -1)) for v in crng.sample(pool, 3)) for _ in range(m)]))
        ctxs.append(('distinguishing_pin', [(u + 1,), (w + 1,), (-(n + 1),)]))
        ctxs.append(('other_pin', [(-(u + 1),)]))
        for name, K in ctxs:
            row = dict(graph=gi, n=n, edges=len(E), cover=sorted(C), control=sorted(C2), uncovered=[u, w], context=name,
                       gates=dict(direct=len(E), summary=len(C), control=len(C2)))
            for arm, F, nv in (('original', A, nvA), ('summary', B, nvB), ('control', B2, nvB2)):
                cl = [tuple(c) for c in F] + K
                nvt = max(abs(l) for c in cl for l in c)
                t, _ = AC9.shuffle(cl, nvt, f'ag10:transport:{gi}:{name}:{arm}')
                row[arm] = decide(t)
            rows.append(row)
    agree = lambda r, a: r[a][0] == r['original'][0]
    s = dict(graphs=len(graphs), contexts=len(rows),
             original=dict(Counter(r['original'][0] for r in rows)),
             checked=dict((a, sum(r[a][1] for r in rows)) for a in ('original', 'summary', 'control')),
             summary_agrees=sum(agree(r, 'summary') for r in rows),
             control_agrees=sum(agree(r, 'control') for r in rows),
             summary_disagreements=[(r['graph'], r['context']) for r in rows if not agree(r, 'summary')],
             control_disagreements=dict(Counter(r['context'] if r['context'] != 'distinguishing_pin' else 'distinguishing_pin' for r in rows if not agree(r, 'control'))),
             control_on_distinguishing_pin=dict(Counter(f"{r['original'][0]}->{r['control'][0]}" for r in rows if r['context'] == 'distinguishing_pin')),
             control_on_other_pin=dict(Counter(f"{r['original'][0]}->{r['control'][0]}" for r in rows if r['context'] == 'other_pin')))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
