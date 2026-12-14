"""AB3: recover the compact adder-chain decomposition under signed variable permutations, with interface controls.

Two recoverers, both blind (no map, no generator label):
  syntactic  X154.recover: gate shapes of AA5's ripple encoding, layer by layer, bit order from the carry chain
  probing    X184.recover_fast: encoding-agnostic unit-propagation probing of x_j / c_j (X162 / X184)
Evidence per recovered input:
  bijection  the returned map tv (template variable -> renamed literal) covers every template variable once, its
             variables are exactly the input's variables (a signed bijection); for the probing recoverer, whose map covers
             x / c only, the full map is completed by unit propagation and then required to be a bijection too
  multiset   the template AA5.adder_build(s, t, R) mapped through tv equals the input as a clause multiset
  lift       X150.decide(s, t, R): a SAT model mapped back and checked on every input clause, or the UNSAT lemma lines
             mapped back and checked by check_rup on the input; both truth values (each member has a SAT and an UNSAT R)
Inputs:
  positives    X150's 36 members (s = 2 .. 12, t = 4, 16, 64, UNSAT / SAT R), each under a seeded signed permutation and
               clause shuffle ('ab3:<s>:<t>:<tag>')
  reversals    held out from the recoverers' design (all are still signed permutations of members): bit order reversed
               (x_j bit b <-> bit s - 1 - b), layer order reversed (x_j <-> x_(t-j), c_j <-> c_(t+1-j)), and every x
               variable complemented (the chain then reads as x_j = x_(j-1) - 1 - c_j from x_0 = all ones); then renamed
  coupled      a member plus equivalences x_j[b] <-> x_(j+2)[b] for one j and every b (a non-chain CNF with chain parts)
  interface    'right-looking local match': every layer is a correct AA5 adder layer, but layer j + 1 reads x_j's bits
               through a fixed non-identity permutation (cross-wired), for one j; locally every gate matches
Non-members must be declined (or, if a recoverer returns a decomposition, its multiset check must fail).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ab3_signed_recovery
Written by Opus (Claude Opus 5.5) for todo.md task AB3.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_aa5_reachable_table as AA5
import experiments.claude_x150_adder_route as X150
import experiments.claude_x154_blind_adder as X154
import experiments.claude_x162_other_adders as X162
import experiments.claude_x184_fast_recovery as X184

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/ab3-signed-recovery')
key = X150.key


def signed_perm(cnf, seed):
    rng = random.Random(seed)
    n = max(abs(l) for c in cnf for l in c)
    perm = list(range(1, n + 1))
    rng.shuffle(perm)
    sg = {v: rng.choice((1, -1)) for v in range(1, n + 1)}
    out = [tuple(sg[abs(l)] * perm[abs(l) - 1] * (1 if l > 0 else -1) for l in c) for c in cnf]
    rng.shuffle(out)
    return out


def relabel(cnf, f):
    return [tuple(f(l) for l in c) for c in cnf]


def reversal(kind, s, t, R):
    cnf, x, c, _ = AA5.adder_build(s, t, R)
    if kind == 'bits':
        mp = {x(j, b): x(j, s - 1 - b) for j in range(t + 1) for b in range(s)}
    elif kind == 'layers':
        mp = {x(j, b): x(t - j, b) for j in range(t + 1) for b in range(s)}
        mp.update({c(j): c(t + 1 - j) for j in range(1, t + 1)})
        base = (t + 1) * s + t
        for j in range(1, t + 1):
            for b in range(1, s):
                mp[base + (j - 1) * (s - 1) + b] = base + (t - j) * (s - 1) + b
    else:                                                  # complement every x variable
        xs = {x(j, b) for j in range(t + 1) for b in range(s)}
        return relabel(cnf, lambda l: -l if abs(l) in xs else l)
    return relabel(cnf, lambda l: mp.get(abs(l), abs(l)) * (1 if l > 0 else -1))


def coupled(s, t, R):
    cnf, x, c, _ = AA5.adder_build(s, t, R)
    j = t // 2
    extra = [cl for b in range(s) for cl in ((-x(j, b), x(j + 2, b)), (x(j, b), -x(j + 2, b)))]
    return cnf + extra


def interface(s, t, R):
    """AA5's chain, but layer j0 + 1 reads x_(j0)'s bits through a rotation: each layer is a correct adder layer."""
    j0 = t // 2
    cnf, x, c, eq = AA5.adder_build(s, t, R)
    rot = lambda b: (b + 1) % s
    a_new = {x(j0, b): x(j0, rot(b)) for b in range(s)}
    out = []
    layer_vars = None
    for cl in cnf:
        out.append(cl)
    # rebuild layer j0 + 1 with permuted inputs: replace occurrences of x_(j0) variables in clauses that also mention
    # x_(j0 + 1) or c_(j0 + 1) / that layer's carries
    base = (t + 1) * s + t
    lay = {x(j0 + 1, b) for b in range(s)} | {c(j0 + 1)} | {base + j0 * (s - 1) + b for b in range(1, s)}
    res = []
    for cl in cnf:
        if any(abs(l) in lay for l in cl):
            cl = tuple(a_new.get(abs(l), abs(l)) * (1 if l > 0 else -1) for l in cl)
        res.append(cl)
    return res


def bijection(tv, cnf):
    vs = {abs(l) for c in cnf for l in c}
    img = [abs(v) for v in tv.values()]
    return len(img) == len(set(img)) and set(img) == vs and len(tv) == len(vs)


def check_syntactic(cnf, rec):
    s, t, R, tv = rec
    tmpl = AA5.adder_build(s, t, R)[0]
    mapped = [tuple(tv[abs(l)] * (1 if l > 0 else -1) for l in c) for c in tmpl]
    multiset = Counter(map(key, mapped)) == Counter(map(key, cnf))
    verdict, cert, _ = X150.decide(s, t, R)
    if verdict == 'SAT':
        model = {abs(tv[v]): (val if tv[v] > 0 else not val) for v, val in cert.items() if v in tv}
        lifted = all(any(model.get(abs(l), False) == (l > 0) for l in cl) for cl in cnf)
    else:
        lines = [[tv[abs(l)] * (1 if l > 0 else -1) for l in ln] for ln in cert]
        lifted, _ = VC.check_rup(VC.normalize([list(c) for c in cnf]), lines)
    return dict(bijection=bijection(tv, cnf), multiset=multiset, verdict=verdict, lifted=bool(lifted))


def full_map_probing(cnf, rec):
    """Complete X184's x / c map to every template variable: carry b of layer j = the input variable that unit
    propagation fixes to the template's carry value on every probe of the layer ('all ones but bit z' and all ones / zeros for both c, 12 seeded random)."""
    s, t, R, lit = rec
    tm, x, c, _ = AA5.adder_build(s, t, R)
    base = (t + 1) * s + t
    tv = {x(j, b): lit[('x', j, b)] for j in range(t + 1) for b in range(s)}
    tv.update({c(j): lit[('c', j)] for j in range(1, t + 1)})
    if s > 1:
        xt_in = {abs(tv[x(t, b)]) for b in range(s)}
        xt_tm = {x(t, b) for b in range(s)}
        end = lambda cl, xs: len(cl) == s and {abs(l) for l in cl} <= xs       # R's end clauses stay out of the probes
        P = X162.Prop([cl for cl in cnf if len(cl) > 1 and not end(cl, xt_in)])
        PT = X162.Prop([cl for cl in tm if len(cl) > 1 and not end(cl, xt_tm)])
        known = {abs(v) for v in tv.values()}
        for j in range(1, t + 1):
            cands = None
            rng = random.Random(f'ab3:carry:{j}')
            full = (1 << s) - 1                            # 'all ones but bit z' make carry b distinct from carry b + 1
            probes = [(full ^ (1 << z), e) for z in range(s) for e in (0, 1)] + [(full, 0), (full, 1), (0, 0), (0, 1)]
            probes += [(rng.randrange(1 << s), rng.randrange(2)) for _ in range(12)]
            for vbits, e in probes:
                A = {abs(tv[x(j - 1, b)]): ((vbits >> b) & 1 == 1) == (tv[x(j - 1, b)] > 0) for b in range(s)}
                A[abs(tv[c(j)])] = (e == 1) == (tv[c(j)] > 0)
                At = {x(j - 1, b): (vbits >> b) & 1 == 1 for b in range(s)}
                At[c(j)] = e == 1
                val, vt = P.run(A), PT.run(At)
                if val is None or vt is None:
                    return None
                sig = {}
                for b in range(1, s):
                    tvar = base + (j - 1) * (s - 1) + b
                    sig[b] = vt.get(tvar)
                if cands is None:
                    cands = {b: {(v, 1) for v in val if v not in known} | {(v, -1) for v in val if v not in known} for b in range(1, s)}
                for b in range(1, s):
                    cands[b] = {(v, sg) for v, sg in cands[b] if v in val and (val[v] == (sg > 0)) == sig[b]}
            for b in range(1, s):
                if len(cands[b]) != 1:
                    return None
                v, sg = next(iter(cands[b]))
                tv[base + (j - 1) * (s - 1) + b] = sg * v
                known.add(v)
    return s, t, R, tv


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []

    def handle(kind, label, cnf, member):
        row = dict(kind=kind, label=label, clauses=len(cnf), member=member)
        for name, fn in (('syntactic', X154.recover), ('probing', X184.recover_fast)):
            t0 = time.process_time()
            try:
                rec = fn(cnf)
            except Exception as e:
                rec = None
                row[f'{name}_error'] = repr(e)[:120]
            cpu = time.process_time() - t0
            if rec is not None and name == 'probing':
                rec = full_map_probing(cnf, rec)
            r = dict(recovered=rec is not None, cpu=round(cpu, 3))
            if rec is not None:
                r.update(check_syntactic(cnf, rec))
                r['params'] = [rec[0], rec[1]]
            row[name] = r
        rows.append(row)
        print(json.dumps(row), flush=True)
    for s in (2, 4, 6, 8, 10, 12):
        for t in (4, 16, 64):
            St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)}) if t + 1 < 2 ** s else list(range(2 ** s))
            rng = random.Random(f'x150:{s}:{t}')
            extra = rng.sample([v for v in range(2 ** s) if v not in St], min(3, 2 ** s - len(St)))
            Ru = sorted(set(St) | set(extra))
            Rs = sorted(set(Ru) - {St[rng.randrange(len(St))]})
            for tag, R in (('unsat', Ru), ('sat', Rs)):
                cnf = AA5.adder_build(s, t, R)[0]
                handle('positive', f'{s}_{t}_{tag}', signed_perm(cnf, f'ab3:{s}:{t}:{tag}'), True)
                if t == 16:
                    for rk in ('bits', 'layers', 'complement'):
                        handle(f'reversal_{rk}', f'{s}_{t}_{tag}', signed_perm(reversal(rk, s, t, R), f'ab3:rev:{rk}:{s}:{t}:{tag}'), True)
                    handle('coupled', f'{s}_{t}_{tag}', signed_perm(coupled(s, t, R), f'ab3:cpl:{s}:{t}:{tag}'), False)
                    handle('interface', f'{s}_{t}_{tag}', signed_perm(interface(s, t, R), f'ab3:ifc:{s}:{t}:{tag}'), False)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))

    def full(r, name):
        x = r[name]
        return x['recovered'] and x.get('bijection') and x.get('multiset') and x.get('lifted')
    s = {}
    for kind in sorted({r['kind'] for r in rows}):
        rs = [r for r in rows if r['kind'] == kind]
        s[kind] = {name: dict(n=len(rs), recovered=sum(r[name]['recovered'] for r in rs), bijection=sum(bool(r[name].get('bijection')) for r in rs),
                              multiset=sum(bool(r[name].get('multiset')) for r in rs), lifted=sum(bool(r[name].get('lifted')) for r in rs),
                              full=sum(bool(full(r, name)) for r in rs), max_cpu=max(r[name]['cpu'] for r in rs),
                              sat_full=sum(bool(full(r, name)) for r in rs if r['label'].endswith('sat') and not r['label'].endswith('unsat')),
                              unsat_full=sum(bool(full(r, name)) for r in rs if r['label'].endswith('unsat')))
                   for name in ('syntactic', 'probing')}
    s['false_accepts'] = [(r['kind'], r['label'], name) for r in rows if not r['member'] for name in ('syntactic', 'probing') if r[name].get('multiset')]
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
