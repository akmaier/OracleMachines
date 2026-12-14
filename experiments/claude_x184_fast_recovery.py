"""X184: a faster blind adder-chain recovery (X162's probing, cut down), and its time on X162's 90 inputs.

X162's recover_generic finds ripple / CLA / carry-select chains blind but costs up to 33 s at s = 12, t = 64: every
candidate c_j (each neighbour of x_(j-1), both signs) gets 96 random + 2 s + 2 fixed probes on every layer. Here, with
the same matching rule (bit b of x_j = the new variable equal, up to sign, to bit b of x_(j-1) + 1 + c_j on every probe;
copies kept, the first-propagated as representative; DFS over the c <-> -out_0 swap; end clauses pick the last copies):
  candidates   only neighbours of x_(j-1) that stay undetermined when x_(j-1) alone is set (one probe)
  staging      on known-order layers a candidate first gets 6 probes (3 densities x c = 0 / 1); only if every bit still
               has a match does it get the full set (the first layer, order unknown, always gets the full set)
  probes       full set: 96 random on the first layer (bit order unknown), 32 random on later layers (order known; 16 left coincidences),
               plus 'all ones but one bit' / 'all ones' for both c values on every layer
  lazy         options are generated one at a time; the DFS takes the first that passes and asks for more only on
               backtracking
Soundness is unchanged: the recovered layers are used only through X150's certificate / model, checked on the input.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x184_fast_recovery x162
Written by Opus (Claude Opus 5.5) for todo.md task X184.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_aa5_reachable_table as AA5
import experiments.claude_x154_blind_adder as X154
import experiments.claude_x162_other_adders as X162

OUT = Path('experiments/results/x184-fast-recovery')
DENS = X162.DENS


def recover_fast(cnf, probes_first=96, probes_known=32, stage=6, seed='x184:probe'):
    units = [c[0] for c in cnf if len(c) == 1]
    s = len(units)
    if s == 0:
        return None
    sets = Counter(frozenset(abs(l) for l in c) for c in cnf if len(c) == s)
    end = [c for c in cnf if len(c) == s and sets[frozenset(abs(l) for l in c)] >= 2]
    endset = set(map(tuple, end))
    body = [c for c in cnf if len(c) > 1 and tuple(c) not in endset]
    P = X162.Prop(body)
    nbr = {}
    for c in body:
        for l in c:
            nbr.setdefault(abs(l), set()).update(abs(m) for m in c)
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
        cands = sorted({w for p in prev for w in nbr.get(abs(p), ())} - used - set(base))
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


def x162_inputs():
    for kind in ('ripple', 'cla', 'csel'):
        for s in (4, 6, 8, 10, 12):
            for t in (4, 16, 64):
                St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)}) if t + 1 < 2 ** s else list(range(2 ** s))
                rng = random.Random(f'x150:{s}:{t}')
                extra = rng.sample([v for v in range(2 ** s) if v not in St], min(3, 2 ** s - len(St)))
                Ru = sorted(set(St) | set(extra))
                Rs = sorted(set(Ru) - {St[rng.randrange(len(St))]})
                for tag, R in (('unsat', Ru), ('sat', Rs)):
                    orig = AA5.adder_build(s, t, R)[0] if kind == 'ripple' else X162.build(kind, s, t, R)[0]
                    yield kind, s, t, tag, R, X154.rename(orig, f'x162:blind:{kind}:{s}:{t}:{tag}')


def x162():
    OUT.mkdir(parents=True, exist_ok=True)
    old = {(r['kind'], r['s'], r['t'], r['R']): r for r in json.loads(Path('experiments/results/x162-other-adders/blind.json').read_text())['rows']}
    rows = []
    for kind, s, t, tag, R, cnf in x162_inputs():
        t0 = time.process_time()
        rec = recover_fast(cnf)
        cpu = time.process_time() - t0
        row = dict(kind=kind, s=s, t=t, R=tag, recover_cpu=round(cpu, 3), x162_cpu=old[(kind, s, t, tag)]['recover_cpu'], recovered=rec is not None)
        if rec:
            row['params_ok'] = rec[:3] == (s, t, R)
            row.update(X162.answer_and_check(cnf, rec))
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(inputs=len(rows), recovered=sum(r['recovered'] for r in rows), params_ok=sum(r.get('params_ok', False) for r in rows),
             checked=sum(r.get('checked', False) for r in rows), cpu_total=round(sum(r['recover_cpu'] for r in rows), 1),
             x162_cpu_total=round(sum(r['x162_cpu'] for r in rows), 1), max_cpu=max(r['recover_cpu'] for r in rows),
             max_cpu_by_t={t: max(r['recover_cpu'] for r in rows if r['t'] == t) for t in (4, 16, 64)})
    (OUT / 'x162.json').write_text(json.dumps(dict(rows=rows, summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'x162':
        x162()
