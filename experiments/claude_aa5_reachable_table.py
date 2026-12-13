"""AA5: compressing Y11's boundary table to the reachable states (growing-family bound).

Y11's chain G(s, t, R): t gadgets out = in + 1 + c (mod 2^s), x_0 = 0, end x_t not in R. Y11's rule computes the gadget's
dense boundary table once: 4^s conditioned CDCL solves. The chain only reaches {t, ..., 2t} mod 2^s, at most t + 1
states. Here:
  direct     successor enumeration from the reachable set: for every v in S_(j-1) and c in {0, 1}, the layer's clauses
             with in = v, c fixed are unit-propagated (occurrence lists built once per layer shape); a full output
             assignment without conflict is the successor. Work: 2 |S_(j-1)| propagations per level.
  encodings  'table': Y11's explicit truth-table gadget (2 s 2^s clauses per layer, Y11.build unchanged);
             'adder': a ripple adder for out = in + 1 + c (bit 0: out_0 = not(in_0 xor c), carry_1 = in_0 or c; bit b > 0:
             out_b = in_b xor carry_b, carry_(b+1) = in_b and carry_b; the last carry dropped): 4 + 3 clauses per bit,
             7 s per layer, plus s - 1 carry variables per layer
For each (encoding, s, t, R): the reachable sets S_j are compared with the closed form {j, ..., 2j} mod 2^s at every j;
the verdict (S_t not contained in R) with the truth from the closed form; for SAT a model glued backwards from the
successor links and checked against every clause of the original CNF. Dense-table solves (4^s) and their CPU are
measured for s <= 7 on the table encoding (Y11.rule). Sizes: s = 1..7 with t = s and t = 2s, and larger widths
s = 10, 12, 16 (adder; table only where the input stays below 4 MB) with t = 32, 64.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aa5_reachable_table
Written by Opus (Claude Opus 5.5) for todo.md task AA5.
"""
from collections import defaultdict
import json
from pathlib import Path
import random
import time

import experiments.claude_w6_cold_union as W6
import experiments.claude_y11_recursive_rule as Y11

OUT = Path('experiments/results/aa5-reachable-table')


def adder_build(s, t, R):
    """Variables: x_j bit b = j s + b + 1 (j = 0..t), c_j, then carries; same interface as Y11.build."""
    x = lambda j, b: j * s + b + 1
    c = lambda j: (t + 1) * s + j
    base = (t + 1) * s + t
    car = lambda j, b: base + (j - 1) * (s - 1) + b          # carry into bit b (b = 1..s-1) of layer j
    eq = lambda j, v: [(-x(j, b) if (v >> b) & 1 else x(j, b)) for b in range(s)]
    cnf = [(-x(0, b),) for b in range(s)]
    for j in range(1, t + 1):
        a, o, cc = (lambda b: x(j - 1, b)), (lambda b: x(j, b)), c(j)
        # out_0 = not(a_0 xor c): out_0 <-> (a_0 <-> c)
        cnf += [(-o(0), -a(0), cc), (-o(0), a(0), -cc), (o(0), a(0), cc), (o(0), -a(0), -cc)]
        if s > 1:
            k = car(j, 1)                                    # carry_1 = a_0 or c
            cnf += [(-a(0), k), (-cc, k), (a(0), cc, -k)]
        for b in range(1, s):
            k = car(j, b)
            cnf += [(-o(b), a(b), k), (-o(b), -a(b), -k), (o(b), -a(b), k), (o(b), a(b), -k)]   # out_b = a_b xor k
            if b + 1 < s:
                k2 = car(j, b + 1)                           # carry_(b+1) = a_b and k
                cnf += [(-k2, a(b)), (-k2, k), (k2, -a(b), -k)]
    for r in R:
        cnf.append(tuple(eq(t, r)))
    return cnf, x, c, eq


class Layer:
    """Unit propagation over one layer's clauses (in, c, out and internal variables), occurrence lists built once."""

    def __init__(self, clauses):
        self.clauses = clauses
        self.occ = defaultdict(list)
        for i, cl in enumerate(clauses):
            for l in cl:
                self.occ[-l].append(i)

    def up(self, units):
        val, q = {}, []
        for l in units:
            val[abs(l)] = l > 0
            q.append(l)
        while q:
            l = q.pop()
            for i in self.occ[l]:
                free, nfree, sat = None, 0, False
                for y in self.clauses[i]:
                    v = val.get(abs(y))
                    if v is None:
                        nfree += 1
                        free = y
                    elif v == (y > 0):
                        sat = True
                        break
                if sat:
                    continue
                if nfree == 0:
                    return None
                if nfree == 1:
                    val[abs(free)] = free > 0
                    q.append(free)
        return val


def direct(enc, s, t, R):
    """Successor enumeration on the original clauses of each layer; returns reachable sets, links and counts."""
    build = Y11.build if enc == 'table' else adder_build
    cnf, x, c, eq = build(s, t, R)
    t0 = time.process_time()
    layers = defaultdict(list)
    xvar = {x(j, b): j for j in range(t + 1) for b in range(s)}
    xvar.update({c(j): j for j in range(1, t + 1)})
    if enc == 'adder':                                         # carry variables of layer j (see adder_build)
        base = (t + 1) * s + t
        xvar.update({base + (j - 1) * (s - 1) + b: j for j in range(1, t + 1) for b in range(1, s)})
    for cl in cnf[s:len(cnf) - len(R)]:                       # gadget clauses, assigned to the layer of their latest variable
        js = {xvar[abs(l)] for l in cl}
        layers[max(js)].append(cl)
    S, links, props = [{0}], [None], 0
    for j in range(1, t + 1):
        L = Layer(layers[j])
        nxt, link = set(), {}
        for v in S[-1]:
            for e in (0, 1):
                props += 1
                units = [-l for l in eq(j - 1, v)] + [c(j) if e else -c(j)]
                val = L.up(units)
                if val is None or any(x(j, b) not in val for b in range(s)):
                    continue                                  # conflict or undetermined: no successor recorded
                w = sum(1 << b for b in range(s) if val[x(j, b)])
                nxt.add(w)
                link.setdefault(w, (v, e, val))
        S.append(nxt)
        links.append(link)
    cpu = time.process_time() - t0
    return cnf, x, c, S, links, props, cpu


def check(enc, s, t, R):
    cnf, x, c, S, links, props, cpu = direct(enc, s, t, R)
    closed_ok = all(S[j] == {(j + i) % (2 ** s) for i in range(j + 1)} for j in range(t + 1))
    truth = not {(t + i) % (2 ** s) for i in range(t + 1)} <= set(R)
    sat = not S[t] <= set(R)
    model_ok = None
    if sat:
        w = min(S[t] - set(R))
        asg = {}
        for j in range(t, 0, -1):
            v, e, val = links[j][w]
            asg.update(val)
            w = v
        for b in range(s):
            asg.setdefault(x(0, b), False)
        model_ok = all(any(asg.get(abs(l)) == (l > 0) for l in cl) for cl in cnf)
    return dict(encoding=enc, s=s, t=t, R_size=len(R), clauses=len(cnf), input_bytes=len(W6.dimacs([list(cl) for cl in cnf]).encode()),
                reachable_max=max(len(x_) for x_ in S), propagations=props, direct_cpu=round(cpu, 4), closed_form_ok=closed_ok,
                verdict_ok=sat == truth, sat=sat, model_ok=model_ok)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random('aa5')
    rows = []
    cases = [(s, t) for s in range(1, 8) for t in (s, 2 * s)] + [(s, t) for s in (10, 12, 16) for t in (32, 64)]
    with (OUT / 'run.jsonl').open('w') as f:
        for s, t in cases:
            reach = sorted({(t + i) % (2 ** s) for i in range(t + 1)})
            for kind in ('sat', 'unsat'):
                R = reach[:-1] if kind == 'sat' else reach          # SAT: one reachable endpoint allowed; UNSAT: all forbidden
                for enc in ('table', 'adder'):
                    if enc == 'table' and 2 * t * s * 2 ** s > 400000:
                        continue
                    r = check(enc, s, t, R)
                    if enc == 'table' and s <= 7:
                        info, _ = Y11.rule(s, t, R)
                        r.update(dense_solves=info['table_solves'], dense_cpu=round(info['cpu'], 4), dense_verdict_ok=info['sat'] == r['sat'])
                    rows.append(dict(r, kind=kind))
                    f.write(json.dumps(rows[-1]) + '\n')
                    print(json.dumps(rows[-1]), flush=True)
    s_ = dict(runs=len(rows), all_closed_form=all(r['closed_form_ok'] for r in rows), all_verdicts=all(r['verdict_ok'] for r in rows),
              all_models=all(r['model_ok'] for r in rows if r['sat']), dense_agree=all(r.get('dense_verdict_ok', True) for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s_, rows=rows), indent=1))
    print(json.dumps(s_, indent=1))


if __name__ == '__main__':
    main()
