"""AF1: AE2's commander hole proof (v12 'group' counter) is valid for every m > k >= 1, with a line count linear in m.

Proof (induction, as AE1 for totalizer). Let g = k + 2, groups G_0 .. G_last (consecutive, |G_h| = g except possibly the
last). (1) Group lemma Q(h, s) = (-q[h][s] v c_h[s]) for s <= min(|G_h|, k + 1): the clause is implied by the group's
own clauses (if q[h][s] holds, the counter's subset clauses force at least s true literals in G_h, and the encoding's
clause for any s of them forces c_h[s]), so the refutation of (group clauses + q[h][s] + -c_h[s]) exists; V89 finds one
and its learned lines, each widened by Q(h, s), are RUP relative to the hole + counter (standard relativisation: a line
l RUP from F + (-C) gives l v C RUP from F); then Q(h, s) is RUP from the last widened line (the empty clause widened).
(2) Running sums: (-p[0][s] v R_0[s]) is RUP from Q(0, s) and the encoding's (-c_0[s] v R_0[s]); for h >= 1, the
encoding's update clauses (-R_(h-1)[a] v -c_h[b] v R_h[a + b]), (-R_(h-1)[s] v R_h[s]), (-c_h[s] v R_h[s]) and the
counter's (-p[h][s] v p[h-1][i] v q[h][j]) (i + j = s - 1, the shifted 'at least' indices) are exactly AD3 / AE1's node
pattern with A = prefix (lemma G(h - 1, .)) and B = group (lemma Q(h, .)), so AE1's argument gives L(h, s, i) and
G(h, s) as RUP lines. (3) The counter's unit p[last][k + 1], G(last, k + 1) and the encoding's unit -R_last[k + 1]
close the proof. Registers exist because both constructions cap at min(size, k + 1). QED.
Line count: |P| = sum over groups of sum_s (cdcl_lines(|G_h|, s) + 1) + |p[0]| + sum_{h >= 1} sum_s (min(s, |p[h-1]|) + 1)
+ 1; V89 is deterministic and the gadget depends only on (|G_h|, s), so for fixed k every full group contributes the
same number of lines: |P| is affine in the number of groups, i.e. linear in m.
Check: k = 1 .. 6, every m with k < m <= 120 and m in a stride-23 grid to 600: validity by RUP against local +
v12.group_at_least, and |P| against the formula (per-(size, s) gadget line counts measured once per k).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_af1_commander_allsize
Written by Opus (Claude Opus 5.5) for todo.md task AF1.
"""
import json
from multiprocessing import Pool
from pathlib import Path

OUT = Path('experiments/results/af1-commander-allsize')


def one(args):
    import experiments.claude_ae2_commander_counter as AE2
    import experiments.claude_v62_encoded_capacity as V62
    k, m = args
    lits = list(range(1, m + 1))
    local, groups, cs, Rs = AE2.commander(lits, k, V62.Fresh(m))
    top = max([abs(l) for c in local for l in c] + lits)
    lines = AE2.proof(lits, k, [list(c) for c in local], groups, cs, Rs, top)
    ok, why, cpu = AE2.check(lits, local, k, k + 2, lines)
    q, p = AE2.counter_regs(groups, k + 1, top)
    return dict(k=k, m=m, ok=ok, lines=len(lines), groups=len(groups), last=len(groups[-1]), cpu=cpu,
                chain=len(p[0]) + sum(min(s, len(p[h - 1])) + 1 for h in range(1, len(groups)) for s in range(1, len(p[h]) + 1)) + 1)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cfgs = [(k, m) for k in range(1, 7) for m in sorted(set(range(k + 1, 121)) | set(range(121, 601, 23)))]
    with Pool(3) as pool:
        rows = pool.map(one, cfgs, chunksize=10)
    # gadget lines per (k, group size) = (lines - chain) split over groups: full groups must contribute equally
    per = {}
    affine_ok = True
    for r in rows:
        gad = r['lines'] - r['chain']
        key = (r['k'], r['last'])
        per.setdefault(key, set()).add((r['groups'], gad))
    for (k, last), pts in per.items():
        pts = sorted(pts)
        if len(pts) >= 2:
            (g0, v0), (g1, v1) = pts[0], pts[-1]
            if g1 > g0:
                slope = (v1 - v0) / (g1 - g0)
                affine_ok &= all(abs(v - (v0 + slope * (g - g0))) < 1e-9 for g, v in pts)
    s = dict(cases=len(rows), valid=sum(r['ok'] for r in rows), failures=[r for r in rows if not r['ok']][:10],
             gadget_lines_affine_in_groups=affine_ok, max_lines=max(r['lines'] for r in rows), max_check_cpu=max(r['cpu'] for r in rows),
             lines_per_m_at_600={k: next(r['lines'] / r['m'] for r in rows if r['k'] == k and r['m'] == max(x['m'] for x in rows if x['k'] == k)) for k in range(1, 7)})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
