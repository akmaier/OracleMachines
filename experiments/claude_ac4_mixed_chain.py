"""AC4: a fixed rule for *mixed* increment chains (explicit-table and ripple-adder layers in one formula).

Generator (mixed(s, t, pattern, R)): AA5 / Y11's common interface -- x_j bit b = j s + b + 1 (j = 0..t), c_j =
(t + 1) s + j, x_0 = 0 by s units -- and layer j encoded as Y11's explicit table ('T': for every v, e and bit b the clause
not[x_(j-1) = v] or (c_j != e) or x_j bit b = bit b of v + 1 + e) or AA5's ripple adder ('A': x_j = x_(j-1) + 1 + c_j by
an XNOR / carry chain; carries numbered after all c's, per adder layer). End clauses not[x_t = r] for r in R.
Composition invariant: both encodings define exactly the graph of f(v, e) = v + 1 + e mod 2^s on (x_(j-1), c_j) -> x_j
(Y11 lists it; AA5's ripple computes it, X150), so the reachable sets are S_0 = {0}, S_j = f(S_(j-1) x {0, 1}) =
{j .. 2j} mod 2^s for every pattern, and the formula is SAT iff S_t is not a subset of R.

The rule (recognize_mixed; frozen with this commit, before any interface permutation is drawn). It never uses variable
numbers, signs, clause order or the layer encodings' syntax beyond the two facts noted:
  1. units -> x_0: B_0 = the unit variables, S_0 = {their forced assignment}; s = |B_0|.
  2. layer peel: C_j = unconsumed clauses that contain a variable of B_(j-1) and one outside it; Y = their other
     variables; closure = unconsumed clauses inside Y of width < s (an adder's carry links (-c v k_1), (-k_(b+1) v k_b);
     end clauses have width s, which keeps them out); if step 3 then finds no unique control, it is retried once with
     every unconsumed clause inside Y (needed at s = 2, where the carry link has width s; at a last adder layer of
     width 2 this retry swallows the end clauses, its probes conflict, and the rule declines).
  3. control: c_j = the unique variable of Y occurring in no clause outside the layer such that pinning B_(j-1) to any of
     the 2^s values and c_j to either value determines every variable of Y by unit propagation on the layer.
  4. interface: B_j = the variables of Y that occur in clauses outside the layer (next layer or end clauses), in a fixed
     order (ascending input ID); |B_j| = s, else decline.
  5. reachability: S_j = {propagated B_j : v in S_(j-1), e in {0, 1}}; a probe that leaves B_j unassigned or conflicts
     declines.
  6. after the last layer the unconsumed clauses must all be end clauses over exactly B_t (width s); otherwise decline.
Decision: SAT iff some w in S_t is not excluded by an end clause. Certificates, in the input's own literals:
  SAT    the path v_0 .. v_t, e_1 .. e_t back from w, every layer's variables set by propagation; checked on every clause
  UNSAT  per layer j and every w outside S_j: a prefix tree of RUP lemmas  not[x_j = w] or not[x_(j-1) prefix p], leaves
         at full v (v in S_(j-1): one propagation step through the layer; v outside: the previous layer's lemma), up to
         not[x_j = w]; then a prefix tree over x_t closing every w (end clause or lemma) down to the empty clause.
The checker is verify_certificate.check_rup on the input clauses (and clause evaluation for models), so any accepted
decision -- including on rotated or damaged controls -- is valid for the original bytes.
Written by Opus (Claude Opus 5.5) for todo.md task AC4.
"""
from collections import defaultdict
import random
import sys

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402


def mixed(s, t, pattern, R, rotate_at=None, drop=None):
    """pattern: string over 'TA' of length t. rotate_at = j0: layer j0 + 1 reads x_(j0)'s bits rotated by one.
    drop = (layer, seed): one clause of that layer removed. Returns cnf, x, c."""
    x = lambda j, b: j * s + b + 1
    c = lambda j: (t + 1) * s + j
    nxt = [(t + 1) * s + t]
    cnf = [(-x(0, b),) for b in range(s)]
    for j in range(1, t + 1):
        rot = rotate_at is not None and j == rotate_at + 1
        a = (lambda b, j=j: x(j - 1, (b + 1) % s)) if rot else (lambda b, j=j: x(j - 1, b))
        o, cc = (lambda b, j=j: x(j, b)), c(j)
        lay = []
        if pattern[j - 1] == 'T':
            for v in range(2 ** s):
                eqv = [(-a(b) if (v >> b) & 1 else a(b)) for b in range(s)]
                for e in (0, 1):
                    w = (v + 1 + e) % 2 ** s
                    for b in range(s):
                        lay.append(tuple(eqv + [(-cc if e else cc), (o(b) if (w >> b) & 1 else -o(b))]))
        else:
            def car(b, base=nxt[0]):
                return base + b
            lay += [(-o(0), -a(0), cc), (-o(0), a(0), -cc), (o(0), a(0), cc), (o(0), -a(0), -cc)]
            if s > 1:
                k = car(1)
                lay += [(-a(0), k), (-cc, k), (a(0), cc, -k)]
            for b in range(1, s):
                k = car(b)
                lay += [(-o(b), a(b), k), (-o(b), -a(b), -k), (o(b), -a(b), k), (o(b), a(b), -k)]
                if b + 1 < s:
                    k2 = car(b + 1)
                    lay += [(-k2, a(b)), (-k2, k), (k2, -a(b), -k)]
            nxt[0] += s - 1
        if drop is not None and drop[0] == j:
            lay.pop(random.Random(drop[1]).randrange(len(lay)))
        cnf += lay
    for r in R:
        cnf.append(tuple((-x(t, b) if (r >> b) & 1 else x(t, b)) for b in range(s)))
    return cnf, x, c


def propagate(clauses, A):
    A = dict(A)
    changed = True
    while changed:
        changed = False
        for cl in clauses:
            un, sat = None, False
            n = 0
            for l in cl:
                v = A.get(abs(l))
                if v is None:
                    un = l
                    n += 1
                elif v == (l > 0):
                    sat = True
                    break
            if sat:
                continue
            if n == 0:
                return None
            if n == 1:
                A[abs(un)] = un > 0
                changed = True
    return A


def assign(B, v):
    return {var: bool((v >> i) & 1) for i, var in enumerate(B)}


def neq(B, v, k=None):
    """clause body not[B prefix of length k = v's low k bits] (k = None: all)."""
    k = len(B) if k is None else k
    return [(-var if (v >> i) & 1 else var) for i, var in enumerate(B[:k])]


def recognize_mixed(cnf):
    cnf = [tuple(c) for c in cnf]
    units = [c[0] for c in cnf if len(c) == 1]
    if not units or len({abs(u) for u in units}) != len(units):
        return None, 'units'
    B = sorted(abs(u) for u in units)
    s = len(B)
    S = {sum(1 << i for i, var in enumerate(B) if var in units)}
    consumed = {i for i, c in enumerate(cnf) if len(c) == 1}
    occ = defaultdict(set)
    for i, c in enumerate(cnf):
        for l in c:
            occ[abs(l)].add(i)
    layers = []
    while True:
        Bs = set(B)
        Cj = {i for v in B for i in occ[v] if i not in consumed and any(abs(l) not in Bs for l in cnf[i])}
        if not Cj:
            break
        Y = {abs(l) for i in Cj for l in cnf[i]} - Bs
        K = {i for v in Y for i in occ[v] if i not in consumed and i not in Cj and all(abs(l) in Y for l in cnf[i])}
        for clo in ({i for i in K if len(cnf[i]) < s}, K):     # try width < s first, then every clause inside Y
            lay = Cj | clo
            inside = lambda v: occ[v] <= lay
            clauses = [cnf[i] for i in sorted(lay)]
            ctrl = []
            for y in sorted(v for v in Y if inside(v)):
                ok = True
                for v in range(2 ** s):
                    for e in (False, True):
                        A = assign(B, v)
                        A[y] = e
                        r = propagate(clauses, A)
                        if r is None or any(z not in r for z in Y):
                            ok = False
                            break
                    if not ok:
                        break
                if ok:
                    ctrl.append(y)
            if len(ctrl) == 1:
                break
        if len(ctrl) != 1:
            return None, f'control at layer {len(layers) + 1}: {len(ctrl)} candidates'
        cv = ctrl[0]
        nB = sorted(v for v in Y if not inside(v))
        if len(nB) != s:
            return None, f'interface at layer {len(layers) + 1}: {len(nB)} variables'
        trans = {}
        for v in S:
            for e in (0, 1):
                A = assign(B, v)
                A[cv] = bool(e)
                r = propagate(clauses, A)
                if r is None or any(z not in r for z in nB):
                    return None, f'probe at layer {len(layers) + 1}'
                trans[(v, e)] = (sum(1 << i for i, var in enumerate(nB) if r[var]), r)
        layers.append(dict(B=B, c=cv, nB=nB, clauses=clauses, S=S, trans=trans))
        consumed |= lay
        B, S = nB, {w for w, _ in trans.values()}
    rest = [cnf[i] for i in range(len(cnf)) if i not in consumed]
    if not layers or any(len(c) != s or {abs(l) for l in c} != set(B) for c in rest):
        return None, 'remainder'
    R = {sum(1 << i for i, var in enumerate(B) if -var in c) for c in rest}
    return dict(s=s, t=len(layers), layers=layers, B=B, S=S, R=R), 'ok'


def decide(rec):
    """Returns ('SAT', model) or ('UNSAT', lemma lines), in the input's literals."""
    s, layers, Bt, St, R = rec['s'], rec['layers'], rec['B'], rec['S'], rec['R']
    free = sorted(St - R)
    if free:
        w = free[0]
        model = {}
        for L in reversed(layers):
            v, e = next((v, e) for (v, e), (w2, _) in sorted(L['trans'].items()) if w2 == w)
            model.update(L['trans'][(v, e)][1])
            w = v
        return 'SAT', model
    lines = []
    for L in layers:
        B, nB, Sprev = L['B'], L['nB'], L['S']
        Snext = {w for w, _ in L['trans'].values()}
        for w in range(2 ** s):
            if w in Snext:
                continue
            head = neq(nB, w)
            for k in range(s, -1, -1):                     # prefix tree over x_(j-1): leaves (k = s) first
                for p in range(2 ** k):
                    if k == s and p not in Sprev and L is not layers[0]:
                        continue                         # covered by the previous layer's lemma not[x_(j-1) = p]
                    if k == s and L is layers[0] and p not in Sprev:
                        continue                         # x_0 != p is implied by the units
                    lines.append(head + neq(B, p, k))
    for k in range(s - 1, -1, -1):                          # close x_t: every full value is an end clause or a lemma
        for p in range(2 ** k):
            lines.append(neq(Bt, p, k))
    return 'UNSAT', lines


def check(cnf, verdict, ev):
    if verdict == 'SAT':
        return all(any(ev.get(abs(l)) == (l > 0) for l in c) for c in cnf)
    ok, _ = VC.check_rup(VC.normalize([list(c) for c in cnf]), ev)
    return bool(ok)
