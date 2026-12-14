"""X190: X184's probing recovery with the end-clause candidates tried one at a time (s = 3 adder chains).

AB4: X184.recover_fast declines every s = 3 adder chain (12 / 12, canonical and random labels): its end-clause filter
takes every variable set carrying >= 2 width-s clauses as an end set, and at s = 3 every ripple sum gate (x' = x xor c,
4 width-3 clauses over 3 variables) is such a set, so the gates are removed from the propagation body.
The row's proposed filter ('the end set carries no other clauses') does not separate them: a sum gate's variable set
also carries only its own 4 width-3 clauses. Instead:
  recover_one(cnf, E)   X184.recover_fast verbatim (copied; X184 is unchanged) except that the end clauses are exactly
                        the width-s clauses over the one variable set E
  recover_x190(cnf)     candidate sets E = variable sets with >= 2 width-s clauses; if there is one, recover_one on it
                        (identical to X184); otherwise in order: sets that are not a parity group (not exactly
                        2^(s-1) clauses with one negation parity) first, then parity groups, each by fewer clauses
                        first; at most MAX_TRIES candidates; the first recovery returned wins
Soundness is unchanged: the recovered (s, t, R, map) is only used through X150's certificate / model, checked on the
input (AB4's pipeline).
Measured: AB4's 120-source grid with probing = recover_x190 (per cell before / after, CPU); X162's 90 renamed chains
(recall, CPU vs X184); X154's perturbations (0 false accepts: every accepted perturbed source must still check).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x190_end_candidates run
Written by Opus (Claude Opus 5.5) for todo.md task X190.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_x162_other_adders as X162

OUT = Path('experiments/results/x190-end-candidates')
DENS = X162.DENS
MAX_TRIES = 8


def recover_one(cnf, E, probes_first=96, probes_known=48, stage=0, seed='x184:probe'):
    units = [c[0] for c in cnf if len(c) == 1]
    s = len(units)
    if s == 0:
        return None
    sets = Counter(frozenset(abs(l) for l in c) for c in cnf if len(c) == s)
    end = [c for c in cnf if len(c) == s and frozenset(abs(l) for l in c) == E]
    endset = set(map(tuple, end))
    body = [c for c in cnf if len(c) > 1 and tuple(c) not in endset]
    P = X162.Prop(body)
    nbr = {}
    for c in body:
        for l in c:
            nbr.setdefault(abs(l), set()).update(abs(m) for m in c)
    deg = Counter(abs(l) for c in body for l in c)
    rng = random.Random(seed)
    endsets = {frozenset(abs(l) for l in c) for c in end}

    def probe_specs(order_known, n_random):
        specs = [('r', DENS[k % len(DENS)], rng.randrange(2)) for k in range(n_random)]
        specs += [('f', z, e) for z in list(range(s)) + [None] for e in (0, 1)]
        return specs

    def run_probe(spec, prev, order_known, w, L):
        kind, arg, e = spec
        pick = (lambda i_: rng.random() < arg) if kind == 'r' else (lambda i_, z=arg: i_ != z)
        if order_known:
            v = sum(pick(b) << b for b in range(s))
            A = {abs(p): ((v >> b) & 1 == 1) == (p > 0) for b, p in enumerate(prev)}
            bits = None
        else:
            v = None
            bits = {abs(p): int(pick(i_)) for i_, p in enumerate(prev)}
            A = {abs(p): (bits[abs(p)] == 1) == (p > 0) for p in prev}
        A[w] = (e == 1) == (L > 0)
        val = P.run(A)
        return None if val is None else (v, e, bits, val)

    def match_bits(trials, prev, order_known, used, w):
        new = set.intersection(*[set(t_[3]) for t_ in trials]) - used - {abs(p) for p in prev} - {w}
        order = list(prev) if order_known else []
        rest = [] if order_known else list(prev)
        outs, alts = [], []
        rank = {v_: i_ for i_, v_ in enumerate(trials[0][3])}
        for b in range(s):
            match = []
            for a in ([order[b]] if order_known else rest):
                for o in new - {abs(x) for x in outs}:
                    for so in (1, -1):
                        if all((val[o] == (so > 0)) == ((((v if order_known else sum(bits[abs(q)] << i for i, q in enumerate(order + [a]))) + 1 + e) >> b) & 1 == 1)
                               for v, e, bits, val in trials):
                            match.append((a, so * o))
            if not match or len({a for a, _ in match}) != 1:
                return None
            match.sort(key=lambda m: rank[abs(m[1])])
            a = match[0][0]
            if not order_known:
                order.append(a)
                rest.remove(a)
            outs.append(match[0][1])
            alts.append([ol for _, ol in match])
        return order, outs, alts

    def options(prev, order_known, used):
        if order_known:
            base = P.run({abs(p): rng.random() < 0.5 for p in prev}) or {}
        else:
            base = {}
        # c_j occurs only in layer j's clauses, x_j bit 0 also in layer j + 1's: fewer occurrences first resolves the
        # c <-> -out_0 swap without a wasted next layer
        cands = sorted({w for p in prev for w in nbr.get(abs(p), ())} - used - set(base), key=lambda w: (deg[w], w))
        n_random = probes_known if order_known else probes_first
        for w in cands:
            for sg in (1, -1):
                L = sg * w
                if order_known and stage:                 # quick stage (with the order known only 'no match' can fail)
                    quick = [run_probe(('r', d, e), prev, order_known, w, L) for d in (0.3, 0.7, 0.95) for e in (0, 1)][:stage]
                    if any(q is None for q in quick) or match_bits(quick, prev, order_known, used, w) is None:
                        continue
                trials = []
                for spec in probe_specs(order_known, n_random):
                    tr = run_probe(spec, prev, order_known, w, L)
                    if tr is None:
                        trials = None
                        break
                    trials.append(tr)
                if not trials:
                    continue
                m = match_bits(trials, prev, order_known, used, w)
                if m:
                    yield (L,) + m

    def dfs(j, prev, order_known, used, lit):
        any_opt = False
        for L, order, outs, alts in options(prev, order_known, used):
            any_opt = True
            lit2 = dict(lit)
            if j == 0:
                for b, p in enumerate(order):
                    lit2[('x', 0, b)] = p
            lit2[('c', j + 1)] = L
            for b, ol in enumerate(outs):
                lit2[('x', j + 1, b)] = ol
            lit2[('alts', j + 1)] = alts
            r = dfs(j + 1, outs, True, used | {abs(L)} | {abs(o) for o in outs}, lit2)
            if r:
                return r
        if any_opt or j == 0:
            return None
        if endsets:
            alts = lit.get(('alts', j), [[p] for p in prev])
            for es in endsets:
                ch = [next((a for a in al if abs(a) in es), None) for al in alts]
                if None not in ch and {abs(a) for a in ch} == es:
                    lit = dict(lit)
                    for b, a in enumerate(ch):
                        lit[('x', j, b)] = a
                    return j, lit
            return None
        return j, lit
    sys.setrecursionlimit(max(4000, sys.getrecursionlimit()))
    r = dfs(0, [-u for u in units], False, {abs(u) for u in units}, {})
    if r is None:
        return None
    t, lit = r
    xt = {abs(lit[('x', t, b)]): b for b in range(s)}
    R = set()
    for cl in cnf:
        if len(cl) == s and {abs(l) for l in cl} == set(xt):
            r_ = 0
            for l in cl:
                b = xt[abs(l)]
                if l == -lit[('x', t, b)]:
                    r_ |= 1 << b
            R.add(r_)
    return s, t, sorted(R), lit


def candidates(cnf, s):
    by = {}
    for c in cnf:
        if len(c) == s:
            by.setdefault(frozenset(abs(l) for l in c), []).append(c)
    cands = [(E, cl) for E, cl in by.items() if len(cl) >= 2]

    def parity(cl):
        return len(cl) == 2 ** (s - 1) and len({sum(l < 0 for l in c) % 2 for c in cl}) == 1
    cands.sort(key=lambda ec: (parity(ec[1]), len(ec[1]), sorted(ec[0])))
    return [E for E, _ in cands]


def recover_x190(cnf, stats=None):
    s = sum(1 for c in cnf if len(c) == 1)
    if s == 0:
        return None
    cs = candidates(cnf, s)
    if stats is not None:
        stats['candidates'] = len(cs)
    for k, E in enumerate(cs[:MAX_TRIES]):
        r = recover_one(cnf, E)
        if r is not None:
            if stats is not None:
                stats['tries'] = k + 1
            return r
    if stats is not None:
        stats['tries'] = min(len(cs), MAX_TRIES)
    return None


def run():
    import experiments.claude_aa16_fixed_scheme as AA16
    import experiments.claude_aa5_reachable_table as AA5
    import experiments.claude_ab4_cost_matrix as AB4
    import experiments.claude_x154_blind_adder as X154
    import experiments.claude_x184_fast_recovery as X184
    OUT.mkdir(parents=True, exist_ok=True)
    out = {}
    # 1 AB4's grid with probing = recover_x190 (AB4's other recognizers and pipeline unchanged)
    old_rec = AB4.recognizers

    def recognizers():
        recs = old_rec()

        def probing(cnf):
            r = recover_x190(cnf)
            if r is None:
                return None
            s, t, R, lit = r
            return ('blind', s, t, R, {k: v for k, v in lit.items() if k[0] in ('x', 'c')})
        return [(n, probing if n == 'probing' else f) for n, f in recs]
    AB4.recognizers = recognizers
    AB4.OUT = OUT / 'ab4'
    AB4.main()
    new = [json.loads(l) for l in (OUT / 'ab4' / 'run.jsonl').open()]
    old = [json.loads(l) for l in open('experiments/results/ab4-cost-matrix/run.jsonl')]
    key = lambda r: (r['encoding'], r['labels'], r['s'], r['t'], r['R'])
    od = {key(r): r for r in old}
    cells = {}
    for r in new:
        o = od[key(r)]
        c = cells.setdefault(f"{r['encoding']}/{r['labels']}/s={r['s']}", Counter())
        c['n'] += 1
        c['probing_before'] += o['recognizers']['probing']['accepted'] and o['recognizers']['probing']['params_ok']
        c['probing_after'] += r['recognizers']['probing']['accepted'] and r['recognizers']['probing']['params_ok']
        c['decided_before'] += bool(o['decided'])
        c['decided_after'] += bool(r['decided'])
        c['probing_cpu_after_max'] = max(c['probing_cpu_after_max'], r['recognizers']['probing']['cpu'])
        c['probing_cpu_before_max'] = max(c['probing_cpu_before_max'], o['recognizers']['probing']['cpu'])
    out['ab4'] = {k: dict(v) for k, v in sorted(cells.items())}
    out['ab4_total'] = dict(n=len(new), probing_before=sum(v['probing_before'] for v in cells.values()), probing_after=sum(v['probing_after'] for v in cells.values()),
                            decided_before=sum(v['decided_before'] for v in cells.values()), decided_after=sum(v['decided_after'] for v in cells.values()))
    print(json.dumps(out['ab4_total']), flush=True)
    # 2 X162's 90 renamed chains: recall and CPU vs X184
    x184 = {(r['kind'], r['s'], r['t'], r['R']): r for r in json.loads(Path('experiments/results/x184-fast-recovery/x162_default.json').read_text())['rows']}
    rows = []
    for kind, s, t, tag, R, cnf in X184.x162_inputs():
        st = {}
        t0 = time.process_time()
        rec = recover_x190(cnf, st)
        cpu = time.process_time() - t0
        o = x184[(kind, s, t, tag)]
        row = dict(kind=kind, s=s, t=t, R=tag, cpu=round(cpu, 3), x184_cpu=o['recover_cpu'], recovered=rec is not None, x184_recovered=o['recovered'], **st)
        if rec:
            row['params_ok'] = rec[:3] == (s, t, R)
            row.update(X162.answer_and_check(cnf, rec))
        rows.append(row)
    out['x162'] = dict(inputs=len(rows), recovered=sum(r['recovered'] for r in rows), x184_recovered=sum(r['x184_recovered'] for r in rows),
                       params_ok=sum(r.get('params_ok', False) for r in rows), checked=sum(r.get('checked', False) for r in rows),
                       cpu_total=round(sum(r['cpu'] for r in rows), 1), x184_cpu_total=round(sum(r['x184_cpu'] for r in rows), 1),
                       multi_candidate=sum(r.get('candidates', 0) > 1 for r in rows))
    (OUT / 'x162.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    print(json.dumps(out['x162']), flush=True)
    # 3 perturbations (X154's three kinds) of renamed ripple chains incl. s = 3, and Y11's table encoding renamed
    pert = Counter()
    prow = []
    for s in (3, 4, 6):
        for t in (4, 16):
            St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)}) if t + 1 < 2 ** s else list(range(2 ** s))
            rng = random.Random(f'x150:{s}:{t}')
            extra = rng.sample([v for v in range(2 ** s) if v not in St], min(3, 2 ** s - len(St)))
            Ru = sorted(set(St) | set(extra))
            Rs = sorted(set(Ru) - {St[rng.randrange(len(St))]})
            for tag, R in (('unsat', Ru), ('sat', Rs)):
                cnf = X154.rename(AA5.adder_build(s, t, R)[0], f'x190:{s}:{t}:{tag}')
                for kind in ('drop', 'flip', 'add'):
                    for k in range(3):
                        bad = [tuple(c) for c in AA16.perturb(cnf, kind, random.Random(f'x190:{s}:{t}:{tag}:{kind}:{k}'))]
                        r = recover_x190(bad)
                        if r is None:
                            res = 'declined'
                        else:
                            got = AB4.construct_and_check(bad, ('blind', r[0], r[1], r[2], {k_: v for k_, v in r[3].items() if k_[0] in ('x', 'c')}))
                            res = 'accepted_checks' if got and got[1]() else 'false_accept'
                        pert[(kind, res)] += 1
                        prow.append(dict(s=s, t=t, R=tag, kind=kind, k=k, result=res))
    out['perturbations'] = {f'{a}:{b}': v for (a, b), v in sorted(pert.items())}
    out['false_accepts'] = sum(v for (a, b), v in pert.items() if b == 'false_accept')
    (OUT / 'perturb.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in prow))
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'ab4'}, indent=1))


if __name__ == '__main__':
    run()
