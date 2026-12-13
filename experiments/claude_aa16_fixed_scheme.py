"""AA16: one fixed recursive proof scheme on a syntactically recognizable infinite domain.

Domain D = { Y11.build(s, t, R) : s, t >= 1, R a set of s-bit values } as clause lists (Y11's numbering, any clause order).
Recognizer (exact both ways by construction): for each s with n = (t + 1) s + t (n = number of variables, t >= 1) and
  start units (-1), ..., (-s) present; R = the values excluded by the width-s clauses over x_t's variables; accept iff
  the multiset of sorted clauses equals that of Y11.build(s, t, R). Accept => member (it is literally rebuilt);
  member => accept (the rebuild is deterministic in (s, t, R), all three read off the input).
Scheme (fixed, the same for every member): AA5's direct successor enumeration on the original layer clauses gives the
  reachable sets S_0 .. S_t; SAT -> a model glued backwards along the successor links, checked against every clause;
  UNSAT -> Y11.refutation(s, t, R, S) (lemmas not[x_j = w] for w not in S_j, prefix resolution), checked by
  verify_certificate.check_rup on the input.
Measured on members s = 1..5, t in {1, s, 2s} (and 3s for s <= 3), R = reachable minus one endpoint (SAT), R = reachable
  (UNSAT) and a seeded random R: verdict vs the closed form, certificate / model checked, costs vs input size N.
Non-members (exactness): per member, one clause dropped, one literal flipped, one random clause added, and the
  variables renamed (seeded permutation): every one must be rejected.
Excluded growing families: renamed members (same semantics, any size, all rejected) and AA5's adder encoding of the
  same chain (rejected; decision polynomial by AA5, certificate not).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aa16_fixed_scheme
Written by Opus (Claude Opus 5.5) for todo.md task AA16.
"""
from collections import Counter
import json
from math import log
from pathlib import Path
import random
import time

import experiments.claude_aa5_reachable_table as AA5
import experiments.claude_y11_recursive_rule as Y11

import sys
sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/aa16-fixed-scheme')


def key(c):
    return tuple(sorted(c, key=lambda l: (abs(l), l)))


def recognize(cnf):
    n = max(abs(l) for c in cnf for l in c)
    units = {c for c in cnf if len(c) == 1}
    counts = Counter(map(key, cnf))
    for s in range(1, n + 1):                                  # s is read off n = (t + 1) s + t and the start units
        if (n - s) % (s + 1) or (n - s) // (s + 1) < 1 or not all((-b,) in units for b in range(1, s + 1)):
            continue
        t = (n - s) // (s + 1)
        xt = {t * s + b + 1 for b in range(s)}
        R = sorted({sum(1 << b for b in range(s) if -(t * s + b + 1) in c) for c in cnf if len(c) == s and {abs(l) for l in c} == xt})
        ref, *_ = Y11.build(s, t, R)
        if Counter(map(key, ref)) == counts:
            return s, t, R
    return None


def decide(s, t, R):
    cnf, x, c, S, links, props, _ = AA5.direct('table', s, t, R)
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
        ok = all(any(model.get(abs(l), False) == (l > 0) for l in cl) for cl in cnf)
        return 'SAT', ok, 0, props, S
    _, lines = Y11.refutation(s, t, R, [set(z) for z in S])
    return 'UNSAT', lines, len(lines), props, S


def closed(s, t, R):
    return not {(j % 2 ** s) for j in range(t, 2 * t + 1)} <= set(R)


def perturb(cnf, kind, rng):
    cnf = list(cnf)
    if kind == 'drop':
        cnf.pop(rng.randrange(len(cnf)))
    elif kind == 'flip':
        i = rng.randrange(len(cnf))
        cl = list(cnf[i])
        k = rng.randrange(len(cl))
        cl[k] = -cl[k]
        cnf[i] = tuple(cl)
    elif kind == 'add':
        n = max(abs(l) for c in cnf for l in c)
        cnf.append(tuple(v if rng.random() < 0.5 else -v for v in rng.sample(range(1, n + 1), min(3, n))))
    elif kind == 'rename':
        n = max(abs(l) for c in cnf for l in c)
        perm = list(range(1, n + 1))
        rng.shuffle(perm)
        cnf = [tuple(perm[abs(l) - 1] * (1 if l > 0 else -1) for l in c) for c in cnf]
    rng.shuffle(cnf)
    return cnf


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows, ctrl = [], Counter()
    for s in range(1, 6):
        ts = sorted({1, s, 2 * s} | ({3 * s} if s <= 3 else set()))
        for t in ts:
            reach = sorted({j % 2 ** s for j in range(t, 2 * t + 1)})
            rng = random.Random(f'aa16:{s}:{t}')
            Rs = [('sat', reach[:-1]), ('unsat', reach), ('random', sorted(rng.sample(range(2 ** s), rng.randrange(2 ** s + 1))))]
            for tag, R in Rs:
                cnf, *_ = Y11.build(s, t, R)
                text_bytes = sum(len(' '.join(map(str, c))) + 3 for c in cnf)
                pres = perturb(cnf, 'shuffle', rng)                   # clause order shuffled only: still a member
                t0 = time.process_time()
                got = recognize(pres)
                t_rec = time.process_time() - t0
                assert got == (s, t, R), (s, t, R, got)
                t1 = time.process_time()
                verdict, cert, lines, props, S = decide(s, t, R)
                t_dec = time.process_time() - t1
                t2 = time.process_time()
                if verdict == 'SAT':
                    checked = cert
                else:
                    checked, _ = VC.check_rup(VC.normalize([list(c) for c in cnf]), cert)
                t_chk = time.process_time() - t2
                row = dict(s=s, t=t, R=tag, clauses=len(cnf), bytes=text_bytes, verdict=verdict, closed_form_sat=closed(s, t, R),
                           correct=(verdict == 'SAT') == closed(s, t, R), checked=bool(checked), cert_lines=lines, propagations=props,
                           states_max=max(len(z) for z in S), recog_cpu=round(t_rec, 4), decide_cpu=round(t_dec, 4), check_cpu=round(t_chk, 4))
                for kind in ('drop', 'flip', 'add', 'rename'):
                    bad = perturb(cnf, kind, random.Random(f'aa16:{s}:{t}:{tag}:{kind}'))
                    acc = recognize(bad) is not None
                    ctrl[(kind, acc)] += 1
                    row[f'accepts_{kind}'] = acc
                ab, *_ = AA5.adder_build(s, t, R)
                row['accepts_adder'] = recognize(ab) is not None
                ctrl[('adder', row['accepts_adder'])] += 1
                rows.append(row)
                print(json.dumps(row), flush=True)
    big = [r for r in rows if r['clauses'] >= 200]
    fit = {}
    for k in ('decide_cpu', 'check_cpu', 'cert_lines'):
        pts = [(log(r['clauses']), log(r[k])) for r in big if r[k] > 0]
        if len(pts) >= 3:
            mx = sum(p[0] for p in pts) / len(pts)
            my = sum(p[1] for p in pts) / len(pts)
            fit[k] = round(sum((a - mx) * (b - my) for a, b in pts) / sum((a - mx) ** 2 for a, _ in pts), 2)
    summ = dict(members=len(rows), correct=sum(r['correct'] for r in rows), checked=sum(r['checked'] for r in rows),
                sat=sum(r['verdict'] == 'SAT' for r in rows), controls={f'{k}:{"accepted" if a else "rejected"}': v for (k, a), v in sorted(ctrl.items())},
                loglog_slope_vs_clauses=fit, max_clauses=max(r['clauses'] for r in rows),
                max_cert_lines=max(r['cert_lines'] for r in rows), max_check_cpu=max(r['check_cpu'] for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, summary=summ), indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
