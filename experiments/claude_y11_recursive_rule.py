"""Y11: one recursive composition rule on a growing family, with termination, bounds, checking and a family outside.

Family G(s, t, R): a chain of t copies of one gadget joined through s-bit separators x_0, x_1, ..., x_t.
  gadget(in, out, c):  out = in + 1 + c (mod 2^s), c a free choice bit; encoded as its truth table: for every (in, c) and
                       every out bit b, the clause (not[in = v] v not[c = e] v out_b = bit_b(v + 1 + e))
  start:               x_0 = 0 (units)
  end:                 x_t not in R (one clause not[x_t = r] per r in R)
  G is SAT iff the set of values reachable at level t, {t, t + 1, ..., 2t} mod 2^s, is not contained in R.
Recursive rule (X7's composition criterion applied once per level; a separator of s variables):
  S_0 = {0};  S_j = { v' : exists v in S_(j-1), c with gadget(v, v', c) SAT }  (the boundary table of the gadget is
  computed once, 4^s conditioned solves, and reused at every level: the recursion's local reuse)
  SAT:   some v in S_t \\ R; a model is glued backwards (each level picks a predecessor and c)
  UNSAT: S_t subset of R; the refutation is a chain of lemmas, all RUP from G:
           for each level j and v' not in S_j:   L(j, v') = not[x_j = v']
             derived from the 2^s clauses not[x_(j-1) = v] v not[x_j = v'] (each RUP: for v in S_(j-1) the gadget's table
             clauses force a mismatching out bit under both values of c; for v not in S_(j-1) it is L(j - 1, v)
             widened), combined by prefix resolution over x_(j-1)'s bits (2^s - 1 lines), then the empty clause from
             the end clauses and the lemmas at level t, combined by prefix resolution over x_t's bits
Induction (both verdicts, all t): S_j = { v : G_j restricted to x_j = v is SAT } where G_j is the chain prefix
  (X7's criterion with A = G_(j-1), B = gadget, Sep = x_(j-1)); hence G SAT iff S_t is not contained in R, and every
  lemma above is a valid RUP step by the same induction (L(j - 1, v) is available for every v not in S_(j-1)).
Termination: t levels, each finite. Bounds for fixed s: recognition O(|G|) (the chain is read off the separator
  clauses), distinct boundary states <= 2^s per level, table 4^s gadget solves once, lifting / lemma lines
  O(t * 4^s), checking O(lines * |G|) unit propagation.
Checks here: for s = 1, 2, 3 and t = 1..8 and every R of size 2^s - 1 (one allowed value) plus R = all values but two:
  the rule's verdict equals V89 on G, every SAT answer's glued model satisfies G, every UNSAT answer's lemma chain is
  accepted by verify_certificate's RUP check on G.
Outside the bounded-cost hypotheses: s grows with t (s = t, R = all values but one unreachable value): states and the
  table grow as 2^s and 4^s; measured.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y11_recursive_rule
Written by Opus (Claude Opus 5.5) for todo.md task Y11.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import time

import experiments.claude_v89_fast_cdcl as V89
import sys
sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/y11-recursive-rule')


def bits(v, s):
    return [(v >> b) & 1 for b in range(s)]


def build(s, t, R):
    """Variables: x_j bit b = j * s + b + 1 (j = 0..t); c_j = (t + 1) * s + j (j = 1..t)."""
    x = lambda j, b: j * s + b + 1
    c = lambda j: (t + 1) * s + j
    eq = lambda j, v: [(-x(j, b) if bit else x(j, b)) for b, bit in enumerate(bits(v, s))]   # clause body: not[x_j = v]
    cnf = [(-x(0, b),) for b in range(s)]
    for j in range(1, t + 1):
        for v in range(2 ** s):
            for e in (0, 1):
                w = (v + 1 + e) % (2 ** s)
                for b, bit in enumerate(bits(w, s)):
                    cnf.append(tuple(eq(j - 1, v) + [(-c(j) if e else c(j))] + [x(j, b) if bit else -x(j, b)]))
    for r in R:
        cnf.append(tuple(eq(t, r)))
    return cnf, x, c, eq


def rule(s, t, R):
    """The recursion with the gadget's boundary table computed once (4^s conditioned solves) and reused per level."""
    t0 = time.process_time()
    g, gx, gc, geq = build(s, 1, [])
    g = g[s:]                                          # the gadget alone: drop the chain start units x_0 = 0
    table = {}
    solves = 0
    for v in range(2 ** s):
        for w in range(2 ** s):
            units = [(-l,) for l in geq(0, v)] + [(-l,) for l in geq(1, w)]
            st, _ = V89.cdcl(g + units, Counter())
            solves += 1
            table[(v, w)] = st == 'SAT'
    S = [{0}]
    for j in range(1, t + 1):
        S.append({w for w in range(2 ** s) if any(table[(v, w)] for v in S[-1])})
    sat = not S[-1] <= set(R)
    return dict(sat=sat, S=[sorted(x) for x in S], table_solves=solves, states_max=max(len(x) for x in S), cpu=time.process_time() - t0), table


def glue_model(s, t, R, S, table):
    cnf, x, c, eq = build(s, t, R)
    v = next(w for w in sorted(S[-1]) if w not in R)
    vals = [v]
    for j in range(t, 0, -1):
        vals.insert(0, next(u for u in S[j - 1] if table[(u, vals[0])]))
    model = {}
    for j, w in enumerate(vals):
        for b, bit in enumerate(bits(w, s)):
            model[x(j, b)] = bool(bit)
    for j in range(1, t + 1):
        e = (vals[j] - vals[j - 1] - 1) % (2 ** s)
        model[c(j)] = bool(e)
    return cnf, model


def prefix_close(lines, var, s, target, extra=()):
    """From clauses target v not[var = v] for every v (all 2^s values), derive target by prefix resolution over the bits."""
    for k in range(s - 1, -1, -1):
        for pre in product((0, 1), repeat=k):
            lines.append(list(target) + [(-var(b) if pre[b] else var(b)) for b in range(k)])


def refutation(s, t, R, S):
    cnf, x, c, eq = build(s, t, R)
    lines = []
    for j in range(1, t + 1):
        for w in range(2 ** s):
            if w in S[j]:
                continue
            for v in range(2 ** s):                     # not[x_(j-1) = v] v not[x_j = w]
                lines.append(eq(j - 1, v) + eq(j, w))
            # combine over x_(j-1): clauses over prefixes of x_(j-1) bits, each widened by not[x_j = w]
            for k in range(s - 1, -1, -1):
                for pre in product((0, 1), repeat=k):
                    lines.append([(-x(j - 1, b) if pre[b] else x(j - 1, b)) for b in range(k)] + eq(j, w))
    for k in range(s - 1, -1, -1):                      # x_t takes no value: not[x_t = v] holds for all v (R or lemma)
        for pre in product((0, 1), repeat=k):
            lines.append([(-x(t, b) if pre[b] else x(t, b)) for b in range(k)])
    return cnf, lines


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for s in (1, 2, 3):
        for t in range(1, 9):
            Rs = [sorted(set(range(2 ** s)) - {a}) for a in range(2 ** s)] + ([sorted(set(range(2 ** s)) - {0, 1})] if s > 1 else [])
            for R in Rs:
                info, table = rule(s, t, R)
                cnf, *_ = build(s, t, R)
                st, _ = V89.cdcl(cnf, Counter())
                row = dict(s=s, t=t, R=R, rule_sat=info['sat'], v89=st, agree=info['sat'] == (st == 'SAT'), states_max=info['states_max'],
                           table_solves=info['table_solves'], clauses=len(cnf))
                if info['sat']:
                    cnf2, model = glue_model(s, t, R, [set(x) for x in info['S']], table)
                    row['model_ok'] = all(any(model.get(abs(l)) == (l > 0) for l in cl) for cl in cnf2)
                else:
                    cnf2, lines = refutation(s, t, R, [set(x) for x in info['S']])
                    ok, why = VC.check_rup(VC.normalize([list(cl) for cl in cnf2]), lines)
                    row.update(proof_lines=len(lines), proof_ok=ok and lines[-1] == [], reason=why)
                rows.append(row)
    agree = sum(r['agree'] for r in rows)
    print(json.dumps(dict(n=len(rows), agree=agree, sat=sum(r['rule_sat'] for r in rows), models_ok=sum(r.get('model_ok', False) for r in rows),
                          proofs_ok=sum(r.get('proof_ok', False) for r in rows), unsat=sum(not r['rule_sat'] for r in rows))), flush=True)
    outside = []
    for s in range(1, 8):                               # s = t: separator width grows with the chain (s = 8 needs 65,536 solves)
        t = s
        R = sorted(set(range(2 ** s)) - {(2 * t + 1) % (2 ** s)}) if 2 ** s > 2 * t + 1 else sorted(set(range(2 ** s)) - {0})
        info, _ = rule(s, t, R)
        outside.append(dict(s=s, t=t, table_solves=info['table_solves'], states_max=info['states_max'], rule_cpu=round(info['cpu'], 3), sat=info['sat']))
        print(json.dumps(outside[-1]), flush=True)
    scale = []
    for t in (8, 16, 32, 64, 128):                      # fixed s = 3: cost linear in t
        R = sorted(set(range(8)) - {0, 1})
        info, _ = rule(3, t, R)
        cnf, *_ = build(3, t, R)
        res = dict(s=3, t=t, sat=info['sat'], clauses=len(cnf), rule_cpu=round(info['cpu'], 3), table_solves=info['table_solves'])
        if not info['sat']:
            cnf2, lines = refutation(3, t, R, [set(x) for x in info['S']])
            t0 = time.process_time()
            ok, _ = VC.check_rup(VC.normalize([list(cl) for cl in cnf2]), lines)
            res.update(proof_lines=len(lines), proof_ok=ok, check_cpu=round(time.process_time() - t0, 3))
        scale.append(res)
        print(json.dumps(res), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(exhaustive=rows, outside=outside, scale=scale), indent=1))


if __name__ == '__main__':
    main()
