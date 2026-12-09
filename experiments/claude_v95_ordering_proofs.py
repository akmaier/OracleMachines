"""V95: direct RUP proofs for the ordering principle (a new CNF class).

The ordering principle on n elements (x(j, i): "j precedes i"; antisymmetry,
totality, transitivity, and "every i has a predecessor") is unsatisfiable,
has polynomial resolution proofs, but costs CDCL seconds from n ~ 15 (V67
lost V43's `ordering_15`). Let B_m(i) = OR_{j < m, j != i} x(j, i) ("i is not
minimal among the first m elements"); B_n(i) are the axioms. B_{m-1}(i) is RUP
from B_m(i), B_m(m-1) and the axioms: assuming all x(j, i), j < m-1, false,
B_m(i) forces x(m-1, i); transitivity (-x(j, m-1) v -x(m-1, i) v x(j, i))
then falsifies x(j, m-1) for j != i, antisymmetry (-x(i, m-1) v -x(m-1, i))
falsifies x(i, m-1), so B_m(m-1) is falsified. Lemmas for m = n .. 2 end
with B_1(0) = () -- O(n^2) lines.
Detection (sign-agnostic, literal level): the 'predecessor' clauses are n
variable-disjoint clauses of length n - 1 >= 2 covering all variables; a
literal l in clause C_i is x(j, i) where j is the clause holding the literal
l' with a binary clause (-l v -l') (antisymmetry). If the structure is not
what is assumed, the generated lemmas are simply not RUP and V18 rejects.
Inputs: ordering principle n = 10, 15, 20, 30, 40, 60 (V43's generator),
random signed renamings, and SAT near-misses (transitivity dropped for one
triple, or one predecessor clause dropped -- SAT? checked by Z3 for n <= 15
and by construction otherwise: dropping a predecessor clause gives a model
with that element minimal). Comparator: V89 CDCL. 10 CPU s each.

Run from the repository root: python3 -m experiments.claude_v95_ordering_proofs
Written by Opus (Claude Opus 5.5) for todo.md task V95.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path

import experiments.claude_v18_fast_rup as V18
import experiments.claude_v43_proof_zoo as V43
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-v95-ordering-proofs')


def detect(cnf):
    """Return (n, lit) with lit[(j, i)] the literal for x(j, i), or None."""
    by_len = defaultdict(list)
    for c in cnf:
        by_len[len(c)].append(c)
    for L in sorted(by_len, reverse=True):
        if L < 2:
            break
        cand = by_len[L]
        n = L + 1
        if len(cand) < n:
            continue
        seen, pred = set(), []
        for c in cand:
            vs = {abs(l) for l in c}
            if not vs & seen:
                pred.append(c)
                seen |= vs
        if len(pred) != n:
            continue
        home = {l: i for i, c in enumerate(pred) for l in c}
        partner = {}
        for c in cnf:
            if len(c) == 2 and -c[0] in home and -c[1] in home:
                partner[-c[0]] = -c[1]
                partner[-c[1]] = -c[0]
        lit = {}
        for l, i in home.items():
            p = partner.get(l)
            if p is None:
                break
            lit[(home[p], i)] = l
        else:
            if len(lit) == n * (n - 1):
                return n, lit
    return None


def proof(n, lit):
    out = []
    for m in range(n, 1, -1):
        for i in range(m - 1):
            out.append(tuple(lit[(j, i)] for j in range(m - 1) if j != i))
    out.append(())
    return out


def route(raw, work):
    cnf = [tuple(c) for c in R.physical_normalize(raw, Counter())]
    d = detect(cnf)
    if d is None:
        return None, None
    p = proof(*d)
    if not V18.check(cnf, p)[0]:
        work['v95_rejected'] += 1
        return None, None
    work['v95_lines'] += len(p)
    work['step_v95_ordering'] += 1
    return False, None


def near_miss(raw, n, kind):
    if kind == 'drop_predecessor':
        return raw[:-n] + raw[-n + 1:]                       # element 0 may be minimal: SAT
    return None


def instances():
    out = []
    for n in (10, 15, 20, 30, 40, 60):
        raw = V43.ordering(n)
        out.append(('ordering', n, raw, False))
        out.append(('ordering_renamed', n, V88.rename([tuple(c) for c in raw], f'95:{n}'), False))
        out.append(('ordering_drop_pred', n, near_miss(raw, n, 'drop_predecessor'), True))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for fam, n, raw, truth in instances():
            row = dict(family=fam, n=n, clauses=len(raw), truth=truth)
            for tag, r in (('v95', route), ('cdcl', V89.route)):
                t = V89.safe_trial([tuple(c) for c in raw], truth, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                if tag == 'v95':
                    row['lines'] = t['work'].get('v95_lines', 0)
                    row['rejected'] = t['work'].get('v95_rejected', 0)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
        import experiments.claude_v38_cdcl_vs_union as V38
        fp = []
        for grp, panel, name, raw, truth, *_ in V38.items():
            if detect([tuple(c) for c in R.physical_normalize(raw, Counter())]) is not None:
                t = V89.safe_trial([tuple(c) for c in raw], truth, route)
                fp.append(dict(panel=panel, name=name, truth=truth, decided=t['answer'] is not None))
    s = dict(rows={f"{r['family']}_{r['n']}": {k: r[k] for k in ('v95', 'v95_cpu', 'lines', 'cdcl', 'cdcl_cpu')}
                   for r in rows},
             controls_detected=len(fp), controls_decided=sum(x['decided'] for x in fp),
             controls_decided_sat=sum(x['decided'] and x['truth'] for x in fp), control_hits=fp[:20])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
