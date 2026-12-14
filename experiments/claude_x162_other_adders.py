"""X162: other adder encodings for Y11's chain x_j = x_(j-1) + 1 + c_j, and whether X150's lemmas stay RUP through them.

AA5's ripple encoding (X150 / X154) computes carry_1 = a_0 or c and carry_(b+1) = a_b and carry_b, out_b = a_b xor
carry_b. Two other standard adder structures for the same function, same x / c numbering (x_j bit b = j s + b + 1,
c_j = (t + 1) s + j, x_0 = 0 by units, end clauses excluding R from x_t), internal variables numbered after:
  cla   2-level carry lookahead in groups of 4 bits. Since the addend above bit 0 is 0, generate is 0 and propagate is
        a_b: carry_1 = a_0 or c (as ripple); group propagate P_G = AND(a's of group G) (wide AND gate); group carry-in
        C_(G+1) = C_G and P_G (C_0's group carry-in is carry_1 for the group starting at bit 1); inside a group each
        carry_b = C_G and AND(a's of the group below b) as one wide AND gate; out_b = a_b xor carry_b
  csel  carry-select in blocks of 4 bits above bit 0: bit 0 and carry_1 as ripple; per block, s0_b <-> a_b (carry-in
        0), s1 by a ripple from carry-in 1 (s1 = a xor k1, k1_first = 1 folded: s1_first <-> -a_first,
        k1_(first+1) <-> a_first, k1_(b+1) = a_b and k1_b), out_b = mux(block carry-in; s1_b, s0_b),
        block carry-out = carry-in and AND(a's of block) (wide AND)
Checks per (encoding, s, t, R): the encoding agrees with the function (every layer, on all 2^s x 2 inputs for s <= 8,
on 256 random inputs above, by unit propagation from a full input to a full output); SAT: X150's x / c values extended
to the internal variables by unit propagation, checked on every clause; UNSAT: X150's lemma lines (over x variables
only) checked by check_rup on the new encoding, first failing lemma named; and on a renamed, sign-flipped, shuffled
copy (X154.rename) with the lemma lines mapped by the known renaming (RUP is renaming-invariant, so this checks the
mapping, not recovery).
blind: an encoding-agnostic recovery (recover_generic: x_0 from the units, then per layer c_j and x_j's bit order and
signs by unit-propagation probing) on renamed ripple / CLA / carry-select chains, the X150 answer mapped back and checked
on the renamed input (check_rup or the model), plus X154's three perturbations per input.
s = 4, 6, 8, 10, 12; t = 4, 16, 64; R as X150 / X154 (seed 'x150:<s>:<t>').
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x162_other_adders [blind]
Written by Opus (Claude Opus 5.5) for todo.md task X162.
"""
from collections import Counter
import json
from pathlib import Path
import random
import time

import experiments.claude_aa5_reachable_table as AA5
import experiments.claude_x150_adder_route as X150
import experiments.claude_x154_blind_adder as X154

import sys
sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/x162-other-adders')
G = 4
DENS = (0.1, 0.3, 0.5, 0.7, 0.9, 0.97)


def xor(o, a, k):
    return [(-o, a, k), (-o, -a, -k), (o, -a, k), (o, a, -k)]


def xnor(o, a, k):
    return [(-o, -a, k), (-o, a, -k), (o, a, k), (o, -a, -k)]


def and_(g, ins):
    return [(-g, i) for i in ins] + [tuple([g] + [-i for i in ins])]


def or_(g, ins):
    return [(g, -i) for i in ins] + [tuple([-g] + list(ins))]


def eqv(o, a):
    return [(-o, a), (o, -a)]


def mux(o, sel, hi, lo):
    return [(-sel, -hi, o), (-sel, hi, -o), (sel, -lo, o), (sel, lo, -o)]


def build(kind, s, t, R):
    x = lambda j, b: j * s + b + 1
    c = lambda j: (t + 1) * s + j
    nxt = [(t + 1) * s + t]

    def new():
        nxt[0] += 1
        return nxt[0]
    eq = lambda j, v: [(-x(j, b) if (v >> b) & 1 else x(j, b)) for b in range(s)]
    cnf = [(-x(0, b),) for b in range(s)]
    for j in range(1, t + 1):
        a, o, cc = (lambda b: x(j - 1, b)), (lambda b: x(j, b)), c(j)
        cnf += xnor(o(0), a(0), cc)
        if s == 1:
            continue
        k1 = new()
        cnf += or_(k1, [a(0), cc])
        if kind == 'cla':
            groups = [list(range(g, min(g + G, s))) for g in range(1, s, G)]
            cin = k1
            for gi, grp in enumerate(groups):
                for b in grp:
                    below = [a(i) for i in grp if i < b]
                    if below:
                        kb = new()
                        cnf += and_(kb, [cin] + below)
                    else:
                        kb = cin
                    cnf += xor(o(b), a(b), kb)
                if gi + 1 < len(groups):
                    pg = new()
                    cnf += and_(pg, [a(i) for i in grp])
                    cn = new()
                    cnf += and_(cn, [cin, pg])
                    cin = cn
        elif kind == 'csel':
            cin = k1
            blocks = [list(range(g, min(g + G, s))) for g in range(1, s, G)]
            for bi, blk in enumerate(blocks):
                kk = None
                for n_, b in enumerate(blk):
                    s0, s1 = new(), new()
                    cnf += eqv(s0, a(b))
                    if n_ == 0:
                        cnf += eqv(s1, -a(b))
                    else:
                        cnf += xor(s1, a(b), kk)
                    if n_ + 1 < len(blk):
                        k2 = new()
                        if n_ == 0:
                            cnf += eqv(k2, a(b))
                        else:
                            cnf += and_(k2, [a(b), kk])
                        kk = k2
                    cnf += mux(o(b), cin, s1, s0)
                if bi + 1 < len(blocks):
                    cn = new()
                    cnf += and_(cn, [cin] + [a(i) for i in blk])
                    cin = cn
        else:
            raise ValueError(kind)
    for r in R:
        cnf.append(tuple(eq(t, r)))
    return cnf, x, c, nxt[0]


def up(clauses, assign):
    val = dict(assign)
    changed = True
    while changed:
        changed = False
        for cl in clauses:
            if any(val.get(abs(l)) == (l > 0) for l in cl):
                continue
            free = [l for l in cl if abs(l) not in val]
            if not free:
                return None
            if len(free) == 1:
                val[abs(free[0])] = free[0] > 0
                changed = True
    return val


def layer_ok(kind, s, rng):
    """One layer (t = 1, R empty): unit propagation from (x_0 bits, c) gives x_1 = x_0 + 1 + c mod 2^s."""
    cnf, x, c, _ = build(kind, s, 1, [])
    body = cnf[s:]
    cases = [(v, e) for v in range(2 ** s) for e in (0, 1)] if s <= 8 else [(rng.randrange(2 ** s), rng.randrange(2)) for _ in range(256)]
    for v, e in cases:
        val = up(body, {**{x(0, b): bool((v >> b) & 1) for b in range(s)}, c(1): bool(e)})
        if val is None or any(x(1, b) not in val for b in range(s)):
            return False
        w = sum(val[x(1, b)] << b for b in range(s))
        if w != (v + 1 + e) % (2 ** s):
            return False
    return True


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for kind in ('cla', 'csel'):
        for s in (4, 6, 8, 10, 12):
            lok = layer_ok(kind, s, random.Random(f'x162:layer:{kind}:{s}'))
            for t in (4, 16, 64):
                St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)}) if t + 1 < 2 ** s else list(range(2 ** s))
                rng = random.Random(f'x150:{s}:{t}')
                extra = rng.sample([v for v in range(2 ** s) if v not in St], min(3, 2 ** s - len(St)))
                Ru = sorted(set(St) | set(extra))
                Rs = sorted(set(Ru) - {St[rng.randrange(len(St))]})
                for tag, R in (('unsat', Ru), ('sat', Rs)):
                    cnf, x, c, nv = build(kind, s, t, R)
                    nbytes = sum(len(' '.join(map(str, cl))) + 3 for cl in cnf)
                    row = dict(kind=kind, s=s, t=t, R=tag, vars=nv, clauses=len(cnf), bytes=nbytes, layer_ok=lok)
                    t0 = time.process_time()
                    verdict, cert, _ = X150.decide(s, t, R)
                    row['decide_cpu'] = round(time.process_time() - t0, 3)
                    row['verdict'] = verdict
                    row['correct'] = (verdict == 'SAT') == (tag == 'sat')
                    if verdict == 'SAT':
                        io = {v: b for v, b in cert.items() if v <= (t + 1) * s + t}
                        val = up(cnf, io)
                        row['checked'] = val is not None and all(any(val.get(abs(l)) == (l > 0) for l in cl) for cl in cnf)
                    else:
                        t1 = time.process_time()
                        ok, why = VC.check_rup(VC.normalize([list(cl) for cl in cnf]), cert)
                        row.update(checked=bool(ok), first_failure=why, cert_lines=len(cert), check_cpu=round(time.process_time() - t1, 3))
                        ren = X154.rename(cnf, f'x162:{kind}:{s}:{t}:{tag}')
                        rng2 = random.Random(f'x162:{kind}:{s}:{t}:{tag}')
                        n = max(abs(l) for cl in cnf for l in cl)
                        perm = list(range(1, n + 1))
                        rng2.shuffle(perm)
                        sg = {v: rng2.choice((1, -1)) for v in range(1, n + 1)}
                        rmap = {v: sg[v] * perm[v - 1] for v in range(1, n + 1)}
                        assert Counter(AA5_key(tuple(rmap[abs(l)] * (1 if l > 0 else -1) for l in cl)) for cl in cnf) == Counter(AA5_key(cl) for cl in ren)
                        lines = [[rmap[abs(l)] * (1 if l > 0 else -1) for l in ln] for ln in cert]
                        ok2, why2 = VC.check_rup(VC.normalize([list(cl) for cl in ren]), lines)
                        row.update(renamed_checked=bool(ok2), renamed_first_failure=why2)
                    rows.append(row)
                    print(json.dumps(row), flush=True)
    s = {}
    for kind in ('cla', 'csel'):
        rs = [r for r in rows if r['kind'] == kind]
        u = [r for r in rs if r['verdict'] == 'UNSAT']
        s[kind] = dict(inputs=len(rs), layer_ok=all(r['layer_ok'] for r in rs), correct=sum(r['correct'] for r in rs),
                       sat_checked=sum(r['checked'] for r in rs if r['verdict'] == 'SAT'), sat=sum(r['verdict'] == 'SAT' for r in rs),
                       unsat_rup=sum(r['checked'] for r in u), unsat=len(u), renamed_rup=sum(r.get('renamed_checked', False) for r in u),
                       failures=[(r['s'], r['t'], r['first_failure']) for r in u if not r['checked']],
                       max_check_cpu=max((r['check_cpu'] for r in u), default=None), max_bytes=max(r['bytes'] for r in rs))
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, summary=s), indent=1))
    print(json.dumps(s, indent=1))


def AA5_key(cl):
    return tuple(sorted(cl))




class Prop:
    """Unit propagation with occurrence lists; falsified clauses are reported as a conflict."""

    def __init__(self, clauses):
        self.cl = [tuple(c) for c in clauses]
        self.occ = {}
        for i, c in enumerate(self.cl):
            for l in c:
                self.occ.setdefault(-l, []).append(i)

    def run(self, assign):
        val = dict(assign)
        q = [v if b else -v for v, b in assign.items()]
        while q:
            l = q.pop()
            for i in self.occ.get(l, ()):
                c = self.cl[i]
                if any(val.get(abs(m)) == (m > 0) for m in c):
                    continue
                free = [m for m in c if abs(m) not in val]
                if not free:
                    return None
                if len(free) == 1:
                    val[abs(free[0])] = free[0] > 0
                    q.append(free[0])
        return val


def recover_generic(cnf, probes=96, seed='x162:probe'):
    """Encoding-agnostic: x_0 from the units; per layer, c_j and x_j's bits (order and sign) by unit-propagation
    probing: x_(j-1) set to random values (bit densities 0.1 to 0.97) and to 'all ones but one bit' / 'all ones', c_j to 0 / 1, x_j bit b = the one new variable whose value (or its negation)
    equals bit b of x_(j-1) + 1 + c_j on every probe. End clauses (width s, sharing their variable set with another
    width-s clause) and the units are left out of the probing. Returns (s, t, R, lit) with lit[('x', j, b)] and
    lit[('c', j)] the renamed literals of the template's positive literals, or None."""
    units = [c[0] for c in cnf if len(c) == 1]
    s = len(units)
    if s == 0:
        return None
    sets = Counter(frozenset(abs(l) for l in c) for c in cnf if len(c) == s)
    end = [c for c in cnf if len(c) == s and sets[frozenset(abs(l) for l in c)] >= 2]
    endset = set(map(tuple, end))
    body = [c for c in cnf if len(c) > 1 and tuple(c) not in endset]
    P = Prop(body)
    nbr = {}
    for c in body:
        for l in c:
            nbr.setdefault(abs(l), set()).update(abs(m) for m in c)
    rng = random.Random(seed)
    endsets = {frozenset(abs(l) for l in c) for c in end}

    def options(prev, order_known, used):
        out = []
        cands = sorted({w for p in prev for w in nbr.get(abs(p), ())} - used)
        for w in cands:
            for sg in (1, -1):
                L = sg * w
                trials = []
                ok = True
                # random probes, plus 'all ones but one bit' and 'all ones' for both c values: a carry into bit b
                # while bit b is 0 is what separates bit b from bit b + 1, and random probes rarely produce it
                fixed = [(z, e_) for z in list(range(s)) + [None] for e_ in (0, 1)]
                for k_ in range(probes + len(fixed)):
                    if k_ < probes:
                        dens = DENS[k_ % len(DENS)]                 # dense ones make long carry chains, sparse ones short
                        e = rng.randrange(2)
                        pick = lambda i_: rng.random() < dens
                    else:
                        z, e = fixed[k_ - probes]
                        pick = lambda i_, z=z: i_ != z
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
                    if val is None:
                        ok = False
                        break
                    trials.append((v, e, bits, val))
                if not ok:
                    continue
                new = set.intersection(*[set(t_[3]) for t_ in trials]) - used - {abs(p) for p in prev} - {w}
                order = list(prev) if order_known else []
                rest = [] if order_known else list(prev)
                outs, alts = [], []
                for b in range(s):
                    match = []
                    pool_a = [order[b]] if order_known else rest
                    for a in pool_a:
                        for o in new - {abs(x) for x in outs}:
                            for so in (1, -1):
                                good = True
                                for v, e, bits, val in trials:
                                    x = v if order_known else sum(bits[abs(q)] << i for i, q in enumerate(order + [a]))
                                    if (val[o] == (so > 0)) != ((((x + 1 + e) >> b) & 1) == 1):
                                        good = False
                                        break
                                if good:
                                    match.append((a, so * o))
                    if not match or len({a for a, _ in match}) != 1:
                        outs = None
                        break
                    # several matches for one bit are copies (equal on every probe: carry-select's carry-in-0 sums
                    # s0 <-> a of the next layer, or the next layer's high bits when its carry is decided); a copy is
                    # always propagated after its source, so the representative is the one assigned first
                    rank = {v_: i_ for i_, v_ in enumerate(trials[0][3])}
                    match.sort(key=lambda m: rank[abs(m[1])])
                    a = match[0][0]
                    if not order_known:
                        order.append(a)
                        rest.remove(a)
                    outs.append(match[0][1])
                    alts.append([ol for _, ol in match])
                if outs is not None:
                    out.append((L, order, outs, alts))
        return out

    def dfs(j, prev, order_known, used, lit):
        # c_j and x_j bit 0 are interchangeable for one layer's I/O (c <-> -out_0); the next layer (or, at the end,
        # the end clauses' variable set) decides, so every passing option is tried depth first
        opts = options(prev, order_known, used)
        if not opts:
            if j == 0:
                return None
            if endsets:                                    # the end clauses' variables: one copy per bit of x_t
                alts = lit.get(('alts', j), [[p] for p in prev])
                pick = None
                for es in endsets:
                    ch = [next((a for a in al if abs(a) in es), None) for al in alts]
                    if None not in ch and {abs(a) for a in ch} == es:
                        pick = ch
                        break
                if pick is None:
                    return None
                lit = dict(lit)
                for b, a in enumerate(pick):
                    lit[('x', j, b)] = a
            return j, lit
        for L, order, outs, alts in opts:
            lit2 = dict(lit)
            if j == 0:
                for b, p in enumerate(order):
                    lit2[('x', 0, b)] = p
            lit2[('c', j + 1)] = L
            for b, ol in enumerate(outs):
                lit2[('x', j + 1, b)] = ol
            lit2[('alts', j + 1)] = alts
            r = dfs(j + 1, outs, True, used | {abs(L)} | {abs(o) for o in outs}, lit2)     # copies stay free: they may be x_(j+1)
            if r:
                return r
        return None
    import sys as _sys
    _sys.setrecursionlimit(max(1000, _sys.getrecursionlimit()))
    r = dfs(0, [-u for u in units], False, {abs(u) for u in units}, {})
    if r is None:
        return None
    j, lit = r
    t = j
    if t < 1:
        return None
    xt = {abs(lit[('x', t, b)]): b for b in range(s)}
    R = set()
    for cl in cnf:
        if len(cl) == s and {abs(l) for l in cl} == set(xt):
            r = 0
            for l in cl:
                b = xt[abs(l)]
                if l == -lit[('x', t, b)]:
                    r |= 1 << b
            R.add(r)
    return s, t, sorted(R), lit


def blind(rows_out):
    """Renamed, sign-flipped, shuffled ripple / CLA / carry-select chains: recover blind, decide with X150, check the
    mapped certificate (check_rup) or the model extended by unit propagation, on the renamed input itself; and the
    three X154 perturbations of each (an accepted perturbation must still carry a checked certificate)."""
    import experiments.claude_aa16_fixed_scheme as AA16
    ctrl = Counter()
    for kind in ('ripple', 'cla', 'csel'):
        for s in (4, 6, 8, 10, 12):
            for t in (4, 16, 64):
                St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)}) if t + 1 < 2 ** s else list(range(2 ** s))
                rng = random.Random(f'x150:{s}:{t}')
                extra = rng.sample([v for v in range(2 ** s) if v not in St], min(3, 2 ** s - len(St)))
                Ru = sorted(set(St) | set(extra))
                Rs = sorted(set(Ru) - {St[rng.randrange(len(St))]})
                for tag, R in (('unsat', Ru), ('sat', Rs)):
                    orig = AA5.adder_build(s, t, R)[0] if kind == 'ripple' else build(kind, s, t, R)[0]
                    cnf = X154.rename(orig, f'x162:blind:{kind}:{s}:{t}:{tag}')
                    nbytes = sum(len(' '.join(map(str, cl))) + 3 for cl in cnf)
                    row = dict(kind=kind, s=s, t=t, R=tag, clauses=len(cnf), bytes=nbytes)
                    t0 = time.process_time()
                    rec = recover_generic(cnf)
                    row['recover_cpu'] = round(time.process_time() - t0, 3)
                    row['recovered'] = rec is not None
                    if rec:
                        row.update(answer_and_check(cnf, rec))
                        row['params_ok'] = rec[:3] == (s, t, R)
                    for pk in ('drop', 'flip', 'add'):
                        bad = AA16.perturb(cnf, pk, random.Random(f'x162:{kind}:{s}:{t}:{tag}:{pk}'))
                        g = recover_generic(bad)
                        res = 'declined' if g is None else ('checked' if answer_and_check(bad, g)['checked'] else 'unchecked')
                        row[pk] = res
                        ctrl[(pk, res)] += 1
                    rows_out.append(row)
                    print(json.dumps(row), flush=True)
    return ctrl


def answer_and_check(cnf, rec):
    s, t, R, lit = rec
    verdict, cert, _ = X150.decide(s, t, R)
    x = lambda j, b: j * s + b + 1
    c = lambda j: (t + 1) * s + j
    key = {x(j, b): ('x', j, b) for j in range(t + 1) for b in range(s)}
    key.update({c(j): ('c', j) for j in range(1, t + 1)})
    if verdict == 'SAT':
        A = {}
        for v, b in cert.items():
            if v in key:
                L = lit[key[v]]
                A[abs(L)] = b == (L > 0)
        val = Prop([cl for cl in cnf]).run(A)
        ok = val is not None and all(any(val.get(abs(l)) == (l > 0) for l in cl) for cl in cnf)
        return dict(verdict='SAT', checked=bool(ok))
    lines = [[lit[key[abs(l)]] * (1 if l > 0 else -1) for l in ln] for ln in cert]
    t1 = time.process_time()
    ok, why = VC.check_rup(VC.normalize([list(cl) for cl in cnf]), lines)
    return dict(verdict='UNSAT', checked=bool(ok), first_failure=why, cert_lines=len(lines), check_cpu=round(time.process_time() - t1, 3))


def main_blind():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    ctrl = blind(rows)
    s = {k: dict(inputs=sum(r['kind'] == k for r in rows), recovered=sum(r['recovered'] for r in rows if r['kind'] == k),
                 params_ok=sum(r.get('params_ok', False) for r in rows if r['kind'] == k), checked=sum(r.get('checked', False) for r in rows if r['kind'] == k),
                 max_recover_cpu=max(r['recover_cpu'] for r in rows if r['kind'] == k)) for k in ('ripple', 'cla', 'csel')}
    s['controls'] = {f'{a}:{b}': n for (a, b), n in sorted(ctrl.items())}
    (OUT / 'blind.json').write_text(json.dumps(dict(rows=rows, summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'blind':
        main_blind()
    else:
        main()

