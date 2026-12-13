"""X146: X142's prefix-tree interval lemmas with wrap-around (2t >= 2^s).

Family: AA5's adder chain x_0 = 0, x_j = x_(j-1) + 1 + c_j mod 2^s (`adder_build` unchanged). The reachable set at
level j is the cyclic interval {j, ..., 2j} mod 2^s: all 2^s values once j + 1 >= 2^s, otherwise at most two linear
intervals. With R = S_t (the reachable set at level t) the chain is UNSAT; R = S_t minus one value is the SAT sibling.
Certificate as X142, with "in range" meaning membership in the union of intervals:
  L_j     not P(x_j) for every maximal prefix P disjoint from S_j (none when S_j is everything)
  derive  each not P(x_j) by post-order over x_(j-1)'s prefixes meeting S_(j-1): leaves not[x_(j-1) = v] v not P(x_j)
          (RUP through the gates: v + 1 + c mod 2^s, the dropped top carry is the wrap), inner nodes from two children
  final   post-order over x_t's prefixes meeting S_t with the end clauses as leaves; root = empty clause
Grid: s = 4, 5, 6 with t in {2^(s-1), 2^s - 2, 2^s, 2^(s+1)}; s = 7, 8 with t in {2^(s-1), 2^s - 2}.
Controls: the certificate on the SAT sibling (must be rejected), the final line removed (must be rejected).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x146_wrap_lemmas
Written by Opus (Claude Opus 5.5) for todo.md task X146.
"""
import json
import math
from pathlib import Path
import time

import experiments.claude_aa5_reachable_table as AA5
import experiments.claude_x142_interval_lemmas as X142

import sys
sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/x146-wrap-lemmas')


def reach(j, s):
    M = 2 ** s
    if j + 1 >= M:
        return [(0, M - 1)]
    lo, hi = j % M, (2 * j) % M
    return [(lo, hi)] if lo <= hi else [(0, hi), (lo, M - 1)]


def meets(prefix, s, ivs):
    a, b = X142.span(prefix, s)
    return any(not (b < lo or a > hi) for lo, hi in ivs)


def maxout(s, ivs, prefix=()):
    if not meets(prefix, s, ivs):
        return [prefix]
    if len(prefix) == s:
        return []
    return maxout(s, ivs, prefix + (0,)) + maxout(s, ivs, prefix + (1,))


def tree(s, ivs, var, extra, lines, prefix=()):
    if not meets(prefix, s, ivs):
        return
    if len(prefix) < s:
        tree(s, ivs, var, extra, lines, prefix + (0,))
        tree(s, ivs, var, extra, lines, prefix + (1,))
    lines.append(X142.neg(prefix, s, var) + extra)


def certificate(s, t):
    xs = lambda j: (lambda b: j * s + b + 1)
    lines = [X142.neg(P, s, xs(0)) for P in maxout(s, reach(0, s))]
    for j in range(1, t + 1):
        for P in maxout(s, reach(j, s)):
            tree(s, reach(j - 1, s), xs(j - 1), X142.neg(P, s, xs(j)), lines)
    tree(s, reach(t, s), xs(t), [], lines)
    return lines


def values(ivs):
    return [v for lo, hi in ivs for v in range(lo, hi + 1)]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    grid = [(s, t) for s in (4, 5, 6) for t in (2 ** (s - 1), 2 ** s - 2, 2 ** s, 2 ** (s + 1))]
    grid += [(s, t) for s in (7, 8) for t in (2 ** (s - 1), 2 ** s - 2)]
    rows = []
    for s, t in grid:
        R = values(reach(t, s))
        cnf, *_ = AA5.adder_build(s, t, R)
        nbytes = sum(len(' '.join(map(str, c))) + 3 for c in cnf)
        t0 = time.process_time()
        lines = certificate(s, t)
        build = time.process_time() - t0
        norm = VC.normalize([list(c) for c in cnf])
        t1 = time.process_time()
        ok, why = VC.check_rup(norm, lines)
        chk = time.process_time() - t1
        trunc_ok, _ = VC.check_rup(norm, lines[:-1])
        Rs = R[:-1]
        cnf2, *_ = AA5.adder_build(s, t, Rs)
        sat_ok, _ = VC.check_rup(VC.normalize([list(c) for c in cnf2]), lines)
        S = AA5.direct('adder', s, t, Rs)[3]
        row = dict(s=s, t=t, wrap=2 * t >= 2 ** s, full=t + 1 >= 2 ** s, intervals_t=len(reach(t, s)), clauses=len(cnf), bytes=nbytes, lines=len(lines),
                   accepted=ok, reason=why, build_cpu=round(build, 3), check_cpu=round(chk, 3), truncated_rejected=not trunc_ok,
                   on_sat_sibling_rejected=not sat_ok, sat_sibling_sat=not S[-1] <= set(Rs), reach_closed_form_ok=sorted(S[-1] | set()) == sorted(set(values(reach(t, s)))))
        rows.append(row)
        print(json.dumps(row), flush=True)
    pts = [(math.log(r['bytes']), math.log(r['lines'])) for r in rows]
    mx, my = sum(a for a, _ in pts) / len(pts), sum(b for _, b in pts) / len(pts)
    s = dict(inputs=len(rows), accepted=sum(r['accepted'] for r in rows), truncated_rejected=sum(r['truncated_rejected'] for r in rows),
             on_sat_sibling_rejected=sum(r['on_sat_sibling_rejected'] for r in rows), sat_siblings_sat=sum(r['sat_sibling_sat'] for r in rows),
             loglog_slope_lines_vs_bytes=round(sum((a - mx) * (b - my) for a, b in pts) / sum((a - mx) ** 2 for a, _ in pts), 2),
             max_lines=max(r['lines'] for r in rows), max_check_cpu=max(r['check_cpu'] for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
