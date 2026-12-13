"""X154: blind recovery of renamed and sign-flipped adder chains, so that X150's route applies.

Input: AA5.adder_build(s, t, R) under a seeded variable permutation, random sign flips and clause shuffling.
Recovery (syntactic; no numbering assumed):
  gates   XOR triples: 3 variables carrying 4 ternary clauses; 2-input gates: an output g with binary clauses {g, x},
          {g, y} and a ternary clause on {g, x, y} (AND / OR differ only by signs, and the role fixes which)
  x_0     the s unit clauses; template literal -x_0[b] = the unit literal
  layer j given x_(j-1) (for j = 1 the bit order of x_0 is still unknown):
          bit 0 = the x_(j-1) variable whose fresh XOR triple {o, a, c} contains a variable c that is no gate's output
          (for s = 1, the triple's other two variables are o and c: o is the one used again later)
          carry_1 = gate(a_0, c); bit b >= 1: the fresh XOR triple containing carry_b and an x_(j-1) variable a_b
          gives o_b, carry_(b+1) = gate(a_b, carry_b) (no carry out of bit s - 1)
          signs: OR / AND gate binary clauses give the carry's and c's literal from the known input literal; an XOR
          clause gives o's literal from the known input literals (out_0 = not(a xor c), out_b = a xor carry)
  t       layers continue while the current x has a fresh triple; R = the values excluded by width-s clauses over x_t
Acceptance: the template adder_build(s, t, R) mapped through the recovered literal map must equal the input as a clause
multiset (so a wrong recovery can only decline). The route then decides with X150 on the template and maps the
certificate (RUP lines) or model back; both are checked on the renamed input itself.
Inputs: s = 2, 4, 6, 8, 10, 12; t = 4, 16, 64; UNSAT and SAT R as X150; each renamed with seed 'x154:<s>:<t>:<tag>'.
Non-members (renamed member, then perturbed): one clause dropped, one literal flipped, one random clause added; and
Y11's table encoding renamed. An accepted perturbation must rebuild equal (another member).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x154_blind_adder
Written by Opus (Claude Opus 5.5) for todo.md task X154.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import time

import experiments.claude_aa16_fixed_scheme as AA16
import experiments.claude_aa5_reachable_table as AA5
import experiments.claude_x150_adder_route as X150
import experiments.claude_y11_recursive_rule as Y11

import sys
sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/x154-blind-adder')
key = AA16.key


def rename(cnf, seed):
    rng = random.Random(seed)
    n = max(abs(l) for c in cnf for l in c)
    perm = list(range(1, n + 1))
    rng.shuffle(perm)
    sg = {v: rng.choice((1, -1)) for v in range(1, n + 1)}
    out = [tuple(sg[abs(l)] * perm[abs(l) - 1] * (1 if l > 0 else -1) for l in c) for c in cnf]
    rng.shuffle(out)
    return out


def recover(cnf):
    units = [c[0] for c in cnf if len(c) == 1]
    s = len(units)
    if s == 0:
        return None
    by_vars = defaultdict(list)
    for c in cnf:
        by_vars[frozenset(abs(l) for l in c)].append(c)
    xor = [vs for vs, cl in by_vars.items() if len(vs) == 3 and len(cl) == 4 and all(len(c) == 3 for c in cl)]
    tri_of = defaultdict(list)
    for vs in xor:
        for v in vs:
            tri_of[v].append(vs)
    gate = {}                                              # frozenset(inputs) -> output
    outs = set()
    for vs, cl in by_vars.items():
        if len(vs) != 3 or len(cl) != 1:
            continue
        for g in vs:
            x, y = sorted(vs - {g})
            if by_vars.get(frozenset((g, x))) and by_vars.get(frozenset((g, y))):
                gate[frozenset((x, y))] = g
                outs.add(g)
    m = {}                                                 # template var -> renamed literal (template +v = m[v])
    lit_of = lambda v: m[v]

    def bin_clause(a, b):
        cl = by_vars.get(frozenset((a, b)))
        return cl[0] if cl and len(cl[0]) == 2 else None

    def lit_in(c, v):
        return next(l for l in c if abs(l) == v)
    used = set()
    prev = [abs(u) for u in units]                          # x_0 vars, order unknown
    xs = []                                                # recovered x_j var lists in bit order
    sign0 = {abs(u): -u for u in units}                    # template +x0 literal = -unit
    j = 0
    order_known = False
    while True:
        cand = [vs for v in prev for vs in tri_of[v] if not (vs & used) and len(vs & set(prev)) == 1]
        if not cand:
            break
        j += 1
        if s == 1:
            a0 = prev[0]
            T = cand[0]
            rest = sorted(T - {a0})
            later = [v for v in rest if any(vs is not T and not (vs & used) for vs in tri_of[v])] or [v for v in rest if any(len(c) == s and abs(c[0]) == v for c in cnf if len(c) == 1)]
            o = later[0] if later else rest[0]
            c = next(v for v in rest if v != o)
            bits_in, carries, outs_j = [a0], [], [o]
        else:
            if not order_known:
                bit0 = None
                for a in prev:
                    for T in tri_of[a]:
                        if T & used:
                            continue
                        rest = T - {a}
                        if len(rest & set(prev)) == 0 and any(v not in outs and frozenset((a, v)) in gate for v in rest):
                            bit0 = (a, T)
                if bit0 is None:
                    return None
                a0, T = bit0
            else:
                a0 = prev[0]
                T = next((vs for vs in tri_of[a0] if not (vs & used) and len(vs & set(prev)) == 1), None)
                if T is None:
                    return None
            rest = T - {a0}
            c = next((v for v in rest if frozenset((a0, v)) in gate and v not in outs), None)
            if c is None:
                return None
            o = next(v for v in rest if v != c)
            bits_in, carries, outs_j = [a0], [], [o]
            k = gate[frozenset((a0, c))]
            for b in range(1, s):
                T = next((vs for vs in tri_of[k] if not (vs & used) and len(vs & set(prev)) == 1 and vs not in (T,)), None)
                if T is None:
                    return None
                a = next(iter(T & set(prev)))
                o_b = next(iter(T - {a, k}))
                bits_in.append(a)
                carries.append(k)
                outs_j.append(o_b)
                if b + 1 < s:
                    k2 = gate.get(frozenset((a, k)))
                    if k2 is None:
                        return None
                    k = k2
        if j == 1:
            xs.append(bits_in)
            for b, v in enumerate(bits_in):
                m[('x', 0, b)] = sign0[v]
        elif bits_in != xs[-1]:
            return None
        order_known = True
        A = lambda b: m[('x', j - 1, b)]
        # signs: carry_1 = a0 or c  (template (-a0 v k1), (-c v k1), (a0 v c v -k1)); carries b+1 = a_b and k_b
        if s > 1:
            k1 = carries[0]
            cl = bin_clause(abs(A(0)), k1)
            if cl is None or lit_in(cl, abs(A(0))) != -A(0):
                return None
            m[('k', j, 1)] = lit_in(cl, k1)
            cl = bin_clause(c, k1)
            if cl is None or lit_in(cl, k1) != m[('k', j, 1)]:
                return None
            m[('c', j)] = -lit_in(cl, c)
            for b in range(1, s - 1):
                kb, kn = carries[b - 1], carries[b]
                cl = bin_clause(abs(A(b)), kn)
                if cl is None or lit_in(cl, abs(A(b))) != A(b):
                    return None
                m[('k', j, b + 1)] = -lit_in(cl, kn)
        else:
            m[('c', j)] = c                                # s = 1: free sign, checked by the rebuild
        # outputs from one XOR clause each
        for b in range(s):
            a_v = abs(A(b))
            o_v = outs_j[b]
            other = c if b == 0 else carries[b - 1]
            ref = m[('c', j)] if b == 0 else m[('k', j, b)]
            cl = by_vars[frozenset((a_v, o_v, other))][0]
            ta = 1 if lit_in(cl, a_v) == A(b) else -1
            tc = 1 if lit_in(cl, other) == ref else -1
            if b == 0:
                to = 1 if ta == tc else -1
            else:
                to = -1 if ta == tc else 1
            lo = lit_in(cl, o_v)
            m[('x', j, b)] = lo if to == 1 else -lo
        used |= set(bits_in) | {c} | set(carries)
        xs.append(outs_j)
        prev = outs_j
    t = j
    if t < 1:
        return None
    xt = {abs(m[('x', t, b)]): b for b in range(s)}
    R = set()
    for cl in cnf:
        if len(cl) == s and {abs(l) for l in cl} == set(xt):
            r = 0
            for l in cl:
                b = xt[abs(l)]
                if l == -m[('x', t, b)]:                   # template literal -x_t[b]: bit b of r is 1
                    r |= 1 << b
            R.add(r)
    R = sorted(R)
    tmpl, x, cc, eq = AA5.adder_build(s, t, R)
    base = (t + 1) * s + t
    tv = {}
    for jj in range(t + 1):
        for b in range(s):
            tv[x(jj, b)] = m.get(('x', jj, b))
    for jj in range(1, t + 1):
        tv[cc(jj)] = m.get(('c', jj))
        for b in range(1, s):
            tv[base + (jj - 1) * (s - 1) + b] = m.get(('k', jj, b))
    if any(v is None for v in tv.values()):
        return None
    mapped = [tuple(tv[abs(l)] * (1 if l > 0 else -1) for l in c) for c in tmpl]
    if Counter(map(key, mapped)) != Counter(map(key, cnf)):
        return None
    return s, t, R, tv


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
                orig, *_ = AA5.adder_build(s, t, R)
                cnf = rename(orig, f'x154:{s}:{t}:{tag}')
                nbytes = sum(len(' '.join(map(str, c))) + 3 for c in cnf)
                t0 = time.process_time()
                rec = recover(cnf)
                t_rec = time.process_time() - t0
                row = dict(s=s, t=t, R=tag, clauses=len(cnf), bytes=nbytes, recovered=rec is not None, recover_cpu=round(t_rec, 4))
                if rec:
                    s_, t_, R_, tv = rec
                    row['params_ok'] = (s_, t_, R_) == (s, t, R)
                    verdict, cert, _ = X150.decide(s_, t_, R_)
                    if verdict == 'SAT':
                        model = {abs(tv[v]): (val if tv[v] > 0 else not val) for v, val in cert.items() if v in tv}
                        checked = all(any(model.get(abs(l), False) == (l > 0) for l in cl) for cl in cnf)
                    else:
                        lines = [[tv[abs(l)] * (1 if l > 0 else -1) for l in ln] for ln in cert]
                        t1 = time.process_time()
                        checked, _ = VC.check_rup(VC.normalize([list(c) for c in cnf]), lines)
                        row['check_cpu'] = round(time.process_time() - t1, 3)
                        row['cert_lines'] = len(lines)
                    row.update(verdict=verdict, correct=(verdict == 'SAT') == (tag == 'sat'), checked=bool(checked))
                for kind in ('drop', 'flip', 'add'):
                    bad = AA16.perturb(cnf, kind, random.Random(f'x154:{s}:{t}:{tag}:{kind}'))
                    g = recover(bad)
                    res = 'rejected' if g is None else 'member'           # recover() only accepts on rebuild equality
                    ctrl[(kind, res)] += 1
                    row[kind] = res
                tab = rename(Y11.build(s, t, R)[0], f'x154:tab:{s}:{t}:{tag}')
                row['table'] = 'rejected' if recover(tab) is None else 'accepted'
                ctrl[('table', row['table'])] += 1
                rows.append(row)
                print(json.dumps(row), flush=True)
    s = dict(inputs=len(rows), recovered=sum(r['recovered'] for r in rows), params_ok=sum(r.get('params_ok', False) for r in rows),
             correct=sum(r.get('correct', False) for r in rows), checked=sum(r.get('checked', False) for r in rows),
             controls={f'{k}:{v}': n for (k, v), n in sorted(ctrl.items())}, max_recover_cpu=max(r['recover_cpu'] for r in rows),
             max_bytes=max(r['bytes'] for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
