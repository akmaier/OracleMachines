"""X142: polynomial RUP certificates for UNSAT adder chains by interval lemmas over bit prefixes.

Family (AA5's adder encoding of Y11's chain, `adder_build` unchanged): x_0 = 0, x_j = x_(j-1) + 1 + c_j (mod 2^s), a
ripple adder per layer (7s clauses), end clauses not[x_t = r] for r in R. While 2t < 2^s no value wraps, so the reachable
set is exactly [j, 2j]; with R = [t, 2t] the chain is UNSAT. AA16: Y11's lemma chain has Theta(t 4^s) lines here,
exponential in the input (N = Theta(t s)).
Certificate (all lines RUP, checked by verify_certificate.check_rup on the input):
  prefixes   a prefix Q of x_j fixes its top k bits (MSB first); not Q(x_j) is the clause negating them
  level lemma L_j = { not P(x_j) : P a maximal prefix whose values all lie outside [j, 2j] } (<= 2s clauses; X117's
             lexicographic bounds in prefix form)
  derivation of not P(x_j) for each P in L_j: by post-order over x_(j-1)'s prefix tree restricted to [j-1, 2j-2]:
             leaf   not[x_(j-1) = v] v not P(x_j)  (RUP: with in = v and the prefix of out fixed, unit propagation
                    through the XOR / AND / OR gate clauses recovers the carries and c, and v + 1 + c contradicts P)
             inner  not Q(x_(j-1)) v not P(x_j), RUP from its two children (an out-of-range child is a clause of L_(j-1))
             root   not P(x_j)
  final      the same post-order over x_t's tree restricted to [t, 2t] with the end clauses as leaves; root = empty clause
Size: per level <= 2s targets x O(j + s) tree nodes -> O(s t (t + s)) lines, each of width <= 2s: polynomial in N.
Grid: s = 4, 6, 8, 10, 12, 16; t = 4, 8, 16, 32, 64 with 2t < 2^s. Controls: the same certificate checked on the SAT
sibling (R without 2t; must be rejected; the sibling's model comes from AA5.direct), one literal flipped in a random
line, the final (empty) line removed; one random line removed is reported (leaves are redundant under RUP, so it may pass).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x142_interval_lemmas
Written by Opus (Claude Opus 5.5) for todo.md task X142.
"""
import json
import math
from pathlib import Path
import random
import time

import experiments.claude_aa5_reachable_table as AA5

import sys
sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/x142-interval-lemmas')


def span(prefix, s):
    k = len(prefix)
    p = 0
    for bit in prefix:
        p = 2 * p + bit
    lo = p << (s - k)
    return lo, lo + (1 << (s - k)) - 1


def disjoint(prefix, s, lo, hi):
    a, b = span(prefix, s)
    return b < lo or a > hi


def neg(prefix, s, var):
    """Clause not[top bits of the variable equal prefix]: prefix[i] is bit s - 1 - i."""
    return [(-var(s - 1 - i) if bit else var(s - 1 - i)) for i, bit in enumerate(prefix)]


def maxout(s, lo, hi, prefix=()):
    if disjoint(prefix, s, lo, hi):
        return [prefix]
    if len(prefix) == s:
        return []
    return maxout(s, lo, hi, prefix + (0,)) + maxout(s, lo, hi, prefix + (1,))


def tree(s, lo, hi, var, extra, lines, prefix=()):
    """Post-order lines not Q(var) v extra over the prefixes intersecting [lo, hi]; out-of-range children are lemmas."""
    if disjoint(prefix, s, lo, hi):
        return
    if len(prefix) < s:
        tree(s, lo, hi, var, extra, lines, prefix + (0,))
        tree(s, lo, hi, var, extra, lines, prefix + (1,))
    lines.append(neg(prefix, s, var) + extra)


def certificate(s, t):
    assert 2 * t < 2 ** s
    xs = lambda j: (lambda b: j * s + b + 1)
    lines = []
    for P in maxout(s, 0, 0):                               # L_0 from the start units
        lines.append(neg(P, s, xs(0)))
    for j in range(1, t + 1):
        for P in maxout(s, j, 2 * j):
            tree(s, j - 1, 2 * j - 2, xs(j - 1), neg(P, s, xs(j)), lines)
    tree(s, t, 2 * t, xs(t), [], lines)                     # leaves: the end clauses; root: the empty clause
    return lines


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for s in (4, 6, 8, 10, 12, 16):
        for t in (4, 8, 16, 32, 64):
            if 2 * t >= 2 ** s:
                continue
            R = list(range(t, 2 * t + 1))
            cnf, *_ = AA5.adder_build(s, t, R)
            nbytes = sum(len(' '.join(map(str, c))) + 3 for c in cnf)
            t0 = time.process_time()
            lines = certificate(s, t)
            build = time.process_time() - t0
            assert lines[-1] == []
            norm = VC.normalize([list(c) for c in cnf])
            t1 = time.process_time()
            ok, why = VC.check_rup(norm, lines)
            chk = time.process_time() - t1
            rng = random.Random(f'x142:{s}:{t}')
            k = rng.randrange(len(lines) - 1)
            drop_ok, _ = VC.check_rup(norm, lines[:k] + lines[k + 1:])          # redundant lines: may still pass
            flipped = [list(l) for l in lines]
            k2 = rng.choice([i for i, l in enumerate(flipped) if l])
            flipped[k2][rng.randrange(len(flipped[k2]))] *= -1
            flip_ok, _ = VC.check_rup(norm, flipped)
            trunc_ok, _ = VC.check_rup(norm, lines[:-1])
            Rs = R[:-1]                                     # SAT sibling: 2t allowed
            cnf2, *_ = AA5.adder_build(s, t, Rs)
            sat_ok, _ = VC.check_rup(VC.normalize([list(c) for c in cnf2]), lines)
            _, x, c, S, links, props, _ = AA5.direct('adder', s, t, Rs)
            sat = not S[-1] <= set(Rs)
            row = dict(s=s, t=t, clauses=len(cnf), bytes=nbytes, lines=len(lines), literals=sum(len(l) for l in lines), accepted=ok, reason=why,
                       build_cpu=round(build, 3), check_cpu=round(chk, 3), drop_one_accepted=drop_ok, flip_one_rejected=not flip_ok,
                       truncated_rejected=not trunc_ok, on_sat_sibling_rejected=not sat_ok,
                       sat_control_sat=sat, y11_chain_lines_formula=t * (2 ** s) * (2 ** s + 2 ** s - 1))
            rows.append(row)
            print(json.dumps(row), flush=True)
    fit = {}
    for key in ('lines', 'check_cpu'):
        pts = [(math.log(r['bytes']), math.log(r[key])) for r in rows if r[key] > 0 and r['t'] >= 8]
        mx = sum(a for a, _ in pts) / len(pts)
        my = sum(b for _, b in pts) / len(pts)
        fit[key] = round(sum((a - mx) * (b - my) for a, b in pts) / sum((a - mx) ** 2 for a, _ in pts), 2)
    s = dict(inputs=len(rows), accepted=sum(r['accepted'] for r in rows), drop_one_accepted=sum(r['drop_one_accepted'] for r in rows),
             flip_one_rejected=sum(r['flip_one_rejected'] for r in rows), truncated_rejected=sum(r['truncated_rejected'] for r in rows),
             on_sat_sibling_rejected=sum(r['on_sat_sibling_rejected'] for r in rows),
             sat_controls_sat=sum(r['sat_control_sat'] for r in rows), loglog_slope_vs_input_bytes=fit,
             largest=max(rows, key=lambda r: r['bytes']))
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
