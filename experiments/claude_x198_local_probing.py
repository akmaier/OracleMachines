"""X198: the probing recovery's cost on table encodings: an exact faster propagator (and a negative: local propagation).

X190 / AB4: X184's probing recovery costs 0.5 / 1.5 / 4.4 / 10 s on table chains at s = 3 / 4 / 5 / 6 (4 / 6 at s = 6
hit the 10 s budget) while adder chains stay <= 0.7 s. Measured (table, random labels, t = 64, no profiler): 97-99 % of
the recovery CPU is X162.Prop.run (s = 5: 6,000 probe propagations, 6.4 of 6.6 s); each probe propagates one layer
(the next layer's carry is free), whose table has ~ s 2^s clauses, so the cost is probes x s 2^s.
Tried first: LocalProp, propagation restricted to clauses within H hops of the assigned variables -- no gain
(H = 2 / 3 / 4: s = 5 7.99 / 8.82 / 9.36 s vs 6.57 s), because propagation already stays within one layer; kept for
the record (prop='local').
FastProp: X162.Prop's unit propagation with the true literals in a set and an explicit loop instead of a per-literal
generator, returning the values in the same insertion order. Unit propagation is confluent (the same fixpoint, or a conflict, in every order), so it returns exactly what
X162.Prop returns (checked: 0 mismatches on 4,000 random partial assignments over AB4's chains) and every recovery is
identical; only the CPU changes.
recover_x198(cnf) = X190.recover_x190 with FastProp (X184 / X190 / X162 unchanged).
Measured: AB4's 120-source grid (recall, decided, CPU vs X190's AB4 rerun); table s = 6 / 7, t = 4 / 16 / 64 (120 s
cap); X162's 90 renamed chains and X190's 108 perturbations (output identical to X190, so X190's 0 false accepts holds).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x198_local_probing run
Written by Opus (Claude Opus 5.5) for todo.md task X198.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_x162_other_adders as X162
import experiments.claude_x190_end_candidates as X190

OUT = Path('experiments/results/x198-local-probing')
DENS = X162.DENS
MAX_TRIES = X190.MAX_TRIES


class LocalProp:
    """Unit propagation restricted to the clauses within H hops of the assigned variables."""

    def __init__(self, body, H):
        self.body = [tuple(c) for c in body]
        self.H = H
        self.vc = {}
        for i, c in enumerate(self.body):
            for l in c:
                self.vc.setdefault(abs(l), []).append(i)
        self.cache = {}

    def local(self, vs):
        key = frozenset(vs)
        p = self.cache.get(key)
        if p is None:
            ball, front = set(vs), set(vs)
            for _ in range(self.H):
                nxt = set()
                for v in front:
                    for i in self.vc.get(v, ()):
                        for l in self.body[i]:
                            if abs(l) not in ball:
                                nxt.add(abs(l))
                ball |= nxt
                front = nxt
            cl = {i for v in ball for i in self.vc.get(v, ()) if all(abs(l) in ball for l in self.body[i])}
            p = X162.Prop([self.body[i] for i in sorted(cl)])
            if len(self.cache) > 4096:
                self.cache.clear()
            self.cache[key] = p
        return p

    def run(self, assign):
        return self.local(assign.keys()).run(assign)


class FastProp:
    """X162.Prop's unit propagation (same fixpoint or conflict: unit propagation is confluent) with the true literals
    kept in a set, clauses as tuples and no per-literal generator."""

    def __init__(self, clauses):
        self.cl = [tuple(c) for c in clauses]
        self.occ = {}
        for i, c in enumerate(self.cl):
            for l in c:
                self.occ.setdefault(-l, []).append(i)

    def run(self, assign):
        val = dict(assign)                      # insertion order = X162.Prop's (assignment, then propagation order)
        T = {v if b else -v for v, b in assign.items()}
        q = [v if b else -v for v, b in assign.items()]
        occ, cl = self.occ, self.cl
        while q:
            l = q.pop()
            for i in occ.get(l, ()):
                c = cl[i]
                unit = 0
                n_free = 0
                for m in c:
                    if m in T:
                        break
                    if -m not in T:
                        n_free += 1
                        if n_free > 1:
                            break
                        unit = m
                else:
                    if n_free == 0:
                        return None
                    T.add(unit)
                    val[abs(unit)] = unit > 0
                    q.append(unit)
        return val


def recover_local(cnf, E, H=3, probes_first=96, probes_known=48, stage=0, seed='x184:probe', prop='fast'):
    units = [c[0] for c in cnf if len(c) == 1]
    s = len(units)
    if s == 0:
        return None
    sets = Counter(frozenset(abs(l) for l in c) for c in cnf if len(c) == s)
    end = [c for c in cnf if len(c) == s and frozenset(abs(l) for l in c) == E]
    endset = set(map(tuple, end))
    body = [c for c in cnf if len(c) > 1 and tuple(c) not in endset]
    P = FastProp(body) if prop == 'fast' else LocalProp(body, H) if prop == 'local' else X162.Prop(body)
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


def recover_x198(cnf, H=3, stats=None, prop='fast'):
    s = sum(1 for c in cnf if len(c) == 1)
    if s == 0:
        return None
    cs = X190.candidates(cnf, s)
    if stats is not None:
        stats['candidates'] = len(cs)
    for k, E in enumerate(cs[:MAX_TRIES]):
        r = recover_local(cnf, E, H, prop=prop)
        if r is not None:
            if stats is not None:
                stats['tries'] = k + 1
            return r
    return None


def run():
    import experiments.claude_aa16_fixed_scheme as AA16
    import experiments.claude_aa5_reachable_table as AA5
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_ab4_cost_matrix as AB4
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x154_blind_adder as X154
    import experiments.claude_x184_fast_recovery as X184
    import experiments.claude_y11_recursive_rule as Y11
    OUT.mkdir(parents=True, exist_ok=True)
    out = {}
    # 1 AB4's grid with probing = recover_x198 (fast propagator), compared with X190's AB4 rerun
    old_rec = AB4.recognizers

    def recognizers():
        def probing(cnf):
            r = recover_x198(cnf)
            if r is None:
                return None
            s, t, R, lit = r
            return ('blind', s, t, R, {k: v for k, v in lit.items() if k[0] in ('x', 'c')})
        return [(n, probing if n == 'probing' else f) for n, f in old_rec()]
    AB4.recognizers = recognizers
    AB4.OUT = OUT / 'ab4'
    AB4.main()
    new = [json.loads(l) for l in (OUT / 'ab4' / 'run.jsonl').open()]
    old = [json.loads(l) for l in open('experiments/results/x190-end-candidates/ab4/run.jsonl')]
    key = lambda r: (r['encoding'], r['labels'], r['s'], r['t'], r['R'])
    od = {key(r): r for r in old}
    cells = {}
    for r in new:
        o = od[key(r)]
        c = cells.setdefault(f"{r['encoding']}/{r['labels']}/s={r['s']}", Counter())
        pn, po = r['recognizers']['probing'], o['recognizers']['probing']
        c['n'] += 1
        c['recall_x190'] += po['accepted'] and po['params_ok']
        c['recall_x198'] += pn['accepted'] and pn['params_ok']
        c['decided_x190'] += bool(o['decided'])
        c['decided_x198'] += bool(r['decided'])
        c['cpu_x190_max'] = max(c['cpu_x190_max'], po['cpu'])
        c['cpu_x198_max'] = max(c['cpu_x198_max'], pn['cpu'])
    out['ab4'] = {k: {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items()} for k, v in sorted(cells.items())}
    out['ab4_total'] = {k: sum(v[k] for v in cells.values()) for k in ('n', 'recall_x190', 'recall_x198', 'decided_x190', 'decided_x198')}
    print(json.dumps(out['ab4_total']), flush=True)
    # 2 table s = 7 (and 6) beyond AB4's budget: X190 vs X198 recovery CPU (120 s cap each), recall
    big = []
    for s in (6, 7):
        for t in (4, 16, 64):
            St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)}) if t + 1 < 2 ** s else list(range(2 ** s))
            rng = random.Random(f'x150:{s}:{t}')
            extra = rng.sample([v for v in range(2 ** s) if v not in St], min(3, 2 ** s - len(St)))
            Ru = sorted(set(St) | set(extra))
            cnf = AB3.signed_perm(Y11.build(s, t, Ru)[0], f'x198:table:{s}:{t}')
            row = dict(s=s, t=t, clauses=len(cnf))
            for name, fn in (('x198', recover_x198), ('x190', X190.recover_x190)):
                t0 = time.process_time()
                try:
                    r = V93.run_slice(lambda: fn(cnf), 120.0)
                    st = 'ok'
                except (V93.Slice, TimeoutError):
                    r, st = None, 'budget'
                row[name] = dict(cpu=round(time.process_time() - t0, 2), status=st, recall=r is not None and (r[0], r[1], list(r[2])) == (s, t, Ru))
            big.append(row)
            print(json.dumps(row), flush=True)
    out['table_large'] = big
    # 3 X162's 90 renamed chains: identical output to X190, CPU
    same, rows = 0, []
    for kind, s, t, tag, R, cnf in X184.x162_inputs():
        t0 = time.process_time()
        a = recover_x198(cnf)
        ca = time.process_time() - t0
        t0 = time.process_time()
        b = X190.recover_x190(cnf)
        cb = time.process_time() - t0
        same += a == b
        rows.append(dict(kind=kind, s=s, t=t, R=tag, cpu_x198=round(ca, 3), cpu_x190=round(cb, 3), identical=a == b, recall=a is not None and a[:3] == (s, t, R)))
    out['x162'] = dict(n=len(rows), identical=same, recall=sum(r['recall'] for r in rows), cpu_x198=round(sum(r['cpu_x198'] for r in rows), 1),
                       cpu_x190=round(sum(r['cpu_x190'] for r in rows), 1))
    (OUT / 'x162.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    print(json.dumps(out['x162']), flush=True)
    # 4 X190's perturbation set: identical output to X190 on every perturbed source (so X190's 0 false accepts carries over)
    ident, n = 0, 0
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
                        n += 1
                        ident += recover_x198(bad) == X190.recover_x190(bad)
    out['perturbations'] = dict(n=n, identical_to_x190=ident)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'ab4'}, indent=1))


if __name__ == '__main__':
    run()
