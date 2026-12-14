"""AB10: two proof emitters on the same compact adder CNFs with matched end conditions - which conclusions belong to the
emitter and which to the proof system?

AA16's construction (Y11.refutation, 'dense exclusions'): for every layer j and every unreachable value w of x_j, the
2^s lemmas not[x_(j-1) = v] v not[x_j = w] over all v, then a prefix-resolution tree over x_(j-1) down to not[x_j = w],
and a final tree over x_t: about 2 * 2^s lines per excluded (j, w), i.e. Theta(t 4^s) lines - the review's failed bound.
X150's construction ('prefix RUP'): per level, lemmas only on maximal prefixes of x_(j-1) / x_j disjoint from the
reachable sets (AA5's enumeration), a post-order tree per excluded prefix.
Both emit lemma lines over x variables only (Y11 and AA5 number x_j bit b = j s + b + 1 identically), so both can be
checked by check_rup on the same compact adder CNF AA5.adder_build(s, t, R).
Inputs (matched): s = 2, 3, 4, 5, 6 (dense also s = 8 at t = 4), t = 4, 12, 16, 64; R as X150 (UNSAT: S_t plus three seeded
extra values; SAT: that minus one reachable value). Wrapped intervals: t .. 2t mod 2^s wraps past 0 for (s, t) =
(2, 4), (3, 4), (4, 12), (4, 16), (5, 16), (3, 12), ... (marked per row).
Checks per (s, t):
  UNSAT CNF   each emitter's proof: lines, serialized bytes, emit CPU, check_rup verdict and CPU (120 s cap)
  SAT CNF     the UNSAT sibling's proofs replayed on the SAT CNF: must be rejected (both verdicts of the pair)
  broken      the UNSAT CNF with one transition clause of layer t // 2 removed (a deliberately broken transition; the
              CNF's own truth by V89 CDCL): each proof's verdict and the first failing lemma's level
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ab10_proof_emitters
Written by Opus (Claude Opus 5.5) for todo.md task AB10.
"""
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_aa5_reachable_table as AA5
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_x150_adder_route as X150
import experiments.claude_y11_recursive_rule as Y11

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/ab10-proof-emitters')
CAP = 120.0


def nbytes(lines):
    return sum(len(' '.join(map(str, l))) + 3 for l in lines)


def check(cnf, lines):
    t0 = time.process_time()
    try:
        r = V93.run_slice(lambda: VC.check_rup(VC.normalize([list(c) for c in cnf]), lines), CAP)
    except (V93.Slice, TimeoutError):
        r = None
    cpu = round(time.process_time() - t0, 3)
    if r is None:
        return dict(verdict='cap', cpu=cpu)
    return dict(verdict='accepted' if r[0] else 'rejected', reason=None if r[0] else (r[1] or '')[:60], cpu=cpu)


def Rs(s, t):
    St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)}) if t + 1 < 2 ** s else list(range(2 ** s))
    rng = random.Random(f'x150:{s}:{t}')
    extra = rng.sample([v for v in range(2 ** s) if v not in St], min(3, 2 ** s - len(St)))
    Ru = sorted(set(St) | set(extra))
    Rs_ = sorted(set(Ru) - {St[rng.randrange(len(St))]})
    wrapped = (t % 2 ** s) > ((2 * t) % 2 ** s) or t + 1 >= 2 ** s
    return Ru, Rs_, wrapped


def emit(kind, s, t, R):
    t0 = time.process_time()
    if kind == 'dense':
        S = AA5.direct('adder', s, t, R)[3]
        lines = Y11.refutation(s, t, R, [set(z) for z in S])[1]
    else:
        verdict, lines, _ = X150.decide(s, t, R)
        if verdict != 'UNSAT':
            return None, round(time.process_time() - t0, 3)
    return lines, round(time.process_time() - t0, 3)


def broken(cnf, s, t, x, rng):
    j = max(1, t // 2)
    layer = {x(j, b) for b in range(s)}
    idx = [i for i, c in enumerate(cnf) if len(c) > 1 and any(abs(l) in layer for l in c)]
    i = rng.choice(idx)
    return cnf[:i] + cnf[i + 1:], j, list(cnf[i])


def main():
    from collections import Counter
    import experiments.claude_v89_fast_cdcl as V89
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    grid = [(s, t) for s in (2, 3, 4, 5, 6) for t in (4, 12, 16, 64)] + [(8, 4)]
    for s, t in grid:
        Ru, Rs_, wrapped = Rs(s, t)
        cnf_u, x, c, _ = AA5.adder_build(s, t, Ru)
        cnf_s = AA5.adder_build(s, t, Rs_)[0]
        row = dict(s=s, t=t, wrapped=wrapped, clauses=len(cnf_u), reachable_end=len({(j % 2 ** s) for j in range(t, 2 * t + 1)}))
        bcnf, bj, bclause = broken([tuple(cl) for cl in cnf_u], s, t, x, random.Random(f'ab10:{s}:{t}'))
        bt = V89.cdcl(bcnf, Counter())[0]
        row['broken'] = dict(layer=bj, removed=bclause, truth=bt)
        for kind in ('prefix', 'dense'):
            if kind == 'dense' and (s >= 8 and t > 4 or 2 * t * 4 ** s > 3_000_000):
                row[kind] = dict(skipped=f'~{2 * t * 4 ** s} lines')
                continue
            lines, ecpu = emit(kind, s, t, Ru)
            e = dict(lines=len(lines), bytes=nbytes(lines), emit_cpu=ecpu, unsat=check(cnf_u, lines), sat_sibling=check(cnf_s, lines),
                     broken=check(bcnf, lines))
            row[kind] = e
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    import math
    fit = {}
    for kind in ('prefix', 'dense'):
        pts = [(r['s'], math.log(r[kind]['lines'] / r['t'])) for r in rows if 'lines' in r.get(kind, {}) and r['t'] == 16]
        if len(pts) >= 2:
            mx = sum(p[0] for p in pts) / len(pts)
            my = sum(p[1] for p in pts) / len(pts)
            fit[kind] = round(math.exp(sum((a - mx) * (b - my) for a, b in pts) / sum((a - mx) ** 2 for a, _ in pts)), 2)
    s = dict(rows=len(rows), growth_factor_per_bit_at_t16=fit,
             unsat_accepted={k: sum(r[k].get('unsat', {}).get('verdict') == 'accepted' for r in rows if k in r) for k in ('prefix', 'dense')},
             sat_sibling_rejected={k: sum(r[k].get('sat_sibling', {}).get('verdict') == 'rejected' for r in rows if k in r) for k in ('prefix', 'dense')},
             broken_rejected={k: sum(r[k].get('broken', {}).get('verdict') == 'rejected' for r in rows if k in r) for k in ('prefix', 'dense')},
             broken_accepted_sat=[(r['s'], r['t'], k) for r in rows for k in ('prefix', 'dense') if r[k].get('broken', {}).get('verdict') == 'accepted' and r['broken']['truth'] == 'SAT'])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
