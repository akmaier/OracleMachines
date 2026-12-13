"""X150: an exact adder-chain route: recognition (rebuild and compare), decision (AA5), certificate (X142 / X146 lemmas).

Domain D_add = { AA5.adder_build(s, t, R) : s >= 1, t >= 1, R any set of s-bit values } as clause lists in AA5's
numbering, any clause order. Variables n = (t + 1) s + t + t (s - 1) = s (2t + 1).
Recognizer (exact both ways by construction, as AA16): for each s dividing n with t = (n / s - 1) / 2 >= 1 and the
  start units (-1) .. (-s) present: R = the values excluded by the width-s clauses over x_t's variables; accept iff the
  clause multiset equals that of adder_build(s, t, R).
Decision: AA5's direct successor enumeration gives S_0 .. S_t.
  SAT    (S_t not inside R): a model glued backwards along the successor links (layer values include the carries), checked
         against every clause
  UNSAT  prefix-tree lemmas as X142 / X146 but with membership in the enumerated set S_j (no closed form needed): for each
         level, every maximal prefix disjoint from S_j, derived by post-order over x_(j-1)'s prefixes meeting S_(j-1);
         final post-order over x_t's prefixes meeting S_t with the end clauses as leaves; checked by check_rup
Inputs: s = 2, 4, 6, 8, 10, 12; t = 4, 16, 64 (wrap-around included); per (s, t) one UNSAT R = S_t plus seeded extra
values, one SAT R = that minus one reachable value. Non-members: per member one clause dropped, one literal flipped,
one random clause added, variables renamed; and Y11's table encoding of the same (s, t, R). An accepted perturbation must
be another member (its rebuild equal); every answer is checked.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x150_adder_route
Written by Opus (Claude Opus 5.5) for todo.md task X150.
"""
from bisect import bisect_left
from collections import Counter
import json
import math
from pathlib import Path
import random
import time

import experiments.claude_aa16_fixed_scheme as AA16
import experiments.claude_aa5_reachable_table as AA5
import experiments.claude_x142_interval_lemmas as X142
import experiments.claude_y11_recursive_rule as Y11

import sys
sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/x150-adder-route')
key = AA16.key


def recognize(cnf):
    n = max(abs(l) for c in cnf for l in c)
    units = {c for c in cnf if len(c) == 1}
    counts = Counter(map(key, cnf))
    for s in range(1, n + 1):
        if n % s or (n // s - 1) % 2 or (n // s - 1) // 2 < 1 or not all((-b,) in units for b in range(1, s + 1)):
            continue
        t = (n // s - 1) // 2
        xt = {t * s + b + 1 for b in range(s)}
        R = sorted({sum(1 << b for b in range(s) if -(t * s + b + 1) in c) for c in cnf if len(c) == s and {abs(l) for l in c} == xt})
        ref, *_ = AA5.adder_build(s, t, R)
        if Counter(map(key, ref)) == counts:
            return s, t, R
    return None


def meets(prefix, s, sorted_vals):
    a, b = X142.span(prefix, s)
    i = bisect_left(sorted_vals, a)
    return i < len(sorted_vals) and sorted_vals[i] <= b


def maxout(s, vals, prefix=()):
    if not meets(prefix, s, vals):
        return [prefix]
    if len(prefix) == s:
        return []
    return maxout(s, vals, prefix + (0,)) + maxout(s, vals, prefix + (1,))


def tree(s, vals, var, extra, lines, prefix=()):
    if not meets(prefix, s, vals):
        return
    if len(prefix) < s:
        tree(s, vals, var, extra, lines, prefix + (0,))
        tree(s, vals, var, extra, lines, prefix + (1,))
    lines.append(X142.neg(prefix, s, var) + extra)


def decide(s, t, R):
    cnf, x, c, S, links, props, _ = AA5.direct('adder', s, t, R)
    if not S[-1] <= set(R):
        w = min(S[-1] - set(R))
        model = {}
        for j in range(t, 0, -1):
            v, e, val = links[j][w]
            model.update(val)
            model[c(j)] = bool(e)
            w = v
        for b in range(s):
            model.setdefault(x(0, b), False)
        return 'SAT', model, cnf
    xs = lambda j: (lambda b: j * s + b + 1)
    vals = [sorted(z) for z in S]
    lines = [X142.neg(P, s, xs(0)) for P in maxout(s, vals[0])]
    for j in range(1, t + 1):
        for P in maxout(s, vals[j]):
            tree(s, vals[j - 1], xs(j - 1), X142.neg(P, s, xs(j)), lines)
    tree(s, vals[t], xs(t), [], lines)
    return 'UNSAT', lines, cnf


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows, ctrl = [], Counter()
    for s in (2, 4, 6, 8, 10, 12):
        for t in (4, 16, 64):
            St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)}) if t + 1 < 2 ** s else list(range(2 ** s))
            rng = random.Random(f'x150:{s}:{t}')
            extra = rng.sample([v for v in range(2 ** s) if v not in St], min(3, 2 ** s - len(St)))
            Ru = sorted(set(St) | set(extra))
            Rs = sorted(set(Ru) - {St[rng.randrange(len(St))]})
            for tag, R in (('unsat', Ru), ('sat', Rs)):
                cnf, *_ = AA5.adder_build(s, t, R)
                nbytes = sum(len(' '.join(map(str, c))) + 3 for c in cnf)
                pres = list(cnf)
                rng.shuffle(pres)
                t0 = time.process_time()
                got = recognize(pres)
                t_rec = time.process_time() - t0
                assert got == (s, t, R), (s, t, got)
                t1 = time.process_time()
                verdict, cert, _ = decide(s, t, R)
                t_dec = time.process_time() - t1
                t2 = time.process_time()
                if verdict == 'SAT':
                    checked = all(any(cert.get(abs(l), False) == (l > 0) for l in cl) for cl in cnf)
                    lines = 0
                else:
                    checked, _ = VC.check_rup(VC.normalize([list(c) for c in cnf]), cert)
                    lines = len(cert)
                t_chk = time.process_time() - t2
                row = dict(s=s, t=t, R=tag, clauses=len(cnf), bytes=nbytes, verdict=verdict, correct=(verdict == 'SAT') == (tag == 'sat'),
                           checked=bool(checked), cert_lines=lines, recog_cpu=round(t_rec, 4), decide_cpu=round(t_dec, 4), check_cpu=round(t_chk, 4))
                for kind in ('drop', 'flip', 'add', 'rename'):
                    bad = AA16.perturb(cnf, kind, random.Random(f'x150:{s}:{t}:{tag}:{kind}'))
                    g = recognize(bad)
                    member = g is not None and Counter(map(key, AA5.adder_build(*g)[0])) == Counter(map(key, bad))
                    ctrl[(kind, 'rejected' if g is None else ('member' if member else 'NONMEMBER'))] += 1
                    row[f'{kind}'] = 'rejected' if g is None else ('member' if member else 'NONMEMBER')
                tab, *_ = Y11.build(s, t, R)
                g = recognize(tab)
                row['table'] = 'rejected' if g is None else 'accepted'
                ctrl[('table', row['table'])] += 1
                rows.append(row)
                print(json.dumps(row), flush=True)
    u = [r for r in rows if r['verdict'] == 'UNSAT' and r['t'] >= 16]
    pts = [(math.log(r['bytes']), math.log(r['cert_lines'])) for r in u]
    mx, my = sum(a for a, _ in pts) / len(pts), sum(b for _, b in pts) / len(pts)
    s = dict(inputs=len(rows), correct=sum(r['correct'] for r in rows), checked=sum(r['checked'] for r in rows),
             controls={f'{k}:{v}': n for (k, v), n in sorted(ctrl.items())},
             loglog_slope_cert_lines_vs_bytes=round(sum((a - mx) * (b - my) for a, b in pts) / sum((a - mx) ** 2 for a, _ in pts), 2),
             max=dict(bytes=max(r['bytes'] for r in rows), cert_lines=max(r['cert_lines'] for r in rows),
                      recog=max(r['recog_cpu'] for r in rows), decide=max(r['decide_cpu'] for r in rows), check=max(r['check_cpu'] for r in rows)))
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
