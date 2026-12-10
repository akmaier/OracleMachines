"""W23: pair exclusions beyond unit propagation.

W22: the adder at-most-one encoding hides every pair exclusion from unit
propagation, so the modular step declines (blind and with q given).
Measured first (group sizes 6 / 12): failed-literal probing over the
encoder's auxiliaries recovers 2 / 0 pairs at depth 1 and 6 / 0 at depth 2
-- not enough. Local CDCL refutes every pair (m = 6, 12, 24: all pairs,
0.6 / 2.3 / 4.8 ms per pair, 6 / 27 / 49 proof lines). Step:
  block variables  variables of all-positive clauses of length >= 3 (polarity-
                   dependent: a signed renaming defeats it; a sign-invariant
                   rule 'length >= 4' was tried before the run and failed --
                   the adder's own XOR clauses have length 4)
  local(c)         for a candidate all-positive clause c: the clauses reached
                   from c's variables by moving only through non-block
                   variables (the encoder's private auxiliaries)
  exclusion(a, b)  the binary clause is present, or unit propagation from
                   {a, b} conflicts on the source, or V89's CDCL refutes
                   local(c) + {a, b}; the CDCL proof lines are RUP-checked
                   against the source (with earlier lines) and the derived
                   (-a v -b) is then added
  groups           candidate clauses all of whose pairs are excluded (with
                   W8b's plain and RUP groups and units)
  modulus          W8b's candidate rule; V101 elimination; the certificate is
                   checked by V109.check on the source augmented with the
                   derived exclusions (each derivation already checked)
Standalone verification would need a verifier kind that accepts RUP lemmas
before an eo_modq certificate; not added here (verifier is frozen in W6 /
W8 manifests).
Inputs: W21's Count_q generator with V72's adder (negative control in W22)
and order encodings, q = 3, 5; n = 41, 101, 201 (UNSAT; q does not divide
n) and SAT siblings; renamed copies. Arms (10 CPU s, trial()): W23's step,
W8b's blind step, V89's CDCL.

Run from the repository root: python3 -m experiments.claude_w23_local_exclusions
Written by Opus (Claude Opus 5.5) for todo.md task W23.
"""
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path
import random

import experiments.claude_v18_fast_rup as V18
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v101_count3 as V101
import experiments.claude_v104_countq as V104
import experiments.claude_v109_modq_heldout as V109
import experiments.claude_w8b_blind_modular as W8b
import experiments.claude_w21_heldout_amo as W21
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/w23-local-exclusions')


def local_groups(cnf, work):
    cs = {frozenset(c) for c in cnf}
    block = {abs(l) for c in cnf if len(c) >= 3 and all(l > 0 for l in c) for l in c}
    occ = defaultdict(list)
    for i, c in enumerate(cnf):
        for l in c:
            occ[abs(l)].append(i)
    eng = V18.Engine([tuple(c) for c in R.physical_normalize(cnf, Counter())])
    derived = []
    groups = []
    for c in dict.fromkeys(tuple(c) for c in cnf if len(c) >= 2 and all(l > 0 for l in c)):
        seen_v, seen_c, stack = set(c), set(), list(c)
        while stack:
            v = stack.pop()
            for i in occ[v]:
                if i in seen_c:
                    continue
                seen_c.add(i)
                for l in cnf[i]:
                    u = abs(l)
                    if u not in seen_v and u not in block:
                        seen_v.add(u)
                        stack.append(u)
        local = [tuple(cnf[i]) for i in sorted(seen_c)]
        ok = True
        for a, b in combinations(c, 2):
            if frozenset((-a, -b)) in cs or eng.assumptions_conflict([a, b]):
                continue
            st, proof = V89.cdcl(local + [(a,), (b,)], Counter())
            if st != 'UNSAT':
                ok = False
                break
            for line in proof:                    # RUP w.r.t. the source plus a, b as units: check (-a -b ...) form
                if not line:
                    continue
                lem = tuple(line) + (-a, -b)
                if not eng.rup(lem):
                    ok = False
                    break
                eng.add(lem)
            if not ok or not eng.rup((-a, -b)):
                ok = False
                break
            eng.add((-a, -b))
            cs.add(frozenset((-a, -b)))
            derived.append((-a, -b))
            work['w23_cdcl_pairs'] += 1
        if ok:
            groups.append(c)
    return groups, derived


def step(raw, work):
    cnf = [tuple(c) for c in raw]
    groups, derived = local_groups(cnf, work)
    aug = cnf + derived
    gs = list(dict.fromkeys(groups + [c for c in cnf if len(c) == 1]))
    qs = W8b.modq_candidates([g for g in gs if len(g) >= 2])
    work['w23_groups'] += len(groups)
    for q in qs:
        if not V104.is_prime(q):
            continue
        saved = V101.Q
        V101.Q = q
        try:
            combo = V101.solve([V101.group_equation(g) for g in gs])
        finally:
            V101.Q = saved
        if combo is None:
            continue
        cert = dict(q=q, rup_exclusions=True, groups=[[list(gs[j]), c] for j, c in sorted(combo.items())])
        if V109.check(aug, cert):
            work['step_w23'] += 1
            return False, None
    return None, None


def instances():
    saved = dict(W21.ENC)                             # W107: restore the shared encoder table afterwards
    W21.ENC.clear()
    W21.ENC.update(adder=lambda vs, fresh: V72.enc_adder(vs, 1, fresh), order=lambda vs, fresh: V72.enc_order(vs, 1, fresh))
    try:
        rng = random.Random(20261223)
        out = []
        for q in (3, 5):
            for n in (41, 101, 201):
                for enc in ('adder', 'order'):
                    for sat in (False, True):
                        m = n if not sat else n - n % q
                        raw = W21.instance(rng, m, q, enc, 0, sat)
                        out.append((enc, q, m, sat, raw))
                        out.append((enc + '_renamed', q, m, sat, V88.rename([tuple(c) for c in raw], f'w23:{enc}:{q}:{m}:{sat}')))
    finally:
        W21.ENC.clear()
        W21.ENC.update(saved)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for enc, q, n, sat, raw in instances():
        cnf = [tuple(c) for c in raw]
        row = dict(encoding=enc, q=q, n=n, truth=sat, clauses=len(cnf))
        for tag, r in (('w23', step), ('w8b_blind', W8b.modq_blind), ('cdcl', V89.route)):
            t = V89.safe_trial(cnf, sat, r)
            row[tag] = t['answer'] is not None
            row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            if tag == 'w23':
                row['groups'] = t['work'].get('w23_groups', 0)
                row['cdcl_pairs'] = t['work'].get('w23_cdcl_pairs', 0)
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = {}
    for enc in ('adder', 'order'):
        for sat in (False, True):
            for n in (41, 101, 201):
                g = [r for r in rows if r['encoding'].startswith(enc) and r['truth'] == sat and abs(r['n'] - n) < 5]
                s[f'{enc}|{"SAT" if sat else "UNSAT"}|n~{n}'] = dict(
                    n=len(g), **{a: sum(r[a] for r in g) for a in ('w23', 'w8b_blind', 'cdcl')},
                    cpu={a: round(sum(r[f'{a}_cpu'] for r in g), 1) for a in ('w23', 'w8b_blind', 'cdcl')})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
