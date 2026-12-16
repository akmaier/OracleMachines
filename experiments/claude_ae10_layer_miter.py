"""AE10: AD8's miter decides AC4's layer interchangeability -- a table layer and an adder layer over the same increment
(x_out = x_in + 1 + c mod 2^s) are equivalent for every s <= 12, with a checked RUP refutation per s.

Layers (AC4.mixed with t = 1, one layer, no end clauses): inputs x_0 (s bits) and c_1 shared; outputs x_1 renamed apart
for the second layer (and the adder's carries above everything). Miter: for each output bit b a difference variable
d_b <-> (o_T,b xor o_A,b) (4 clauses) and the clause (d_1 v ... v d_s). UNSAT iff the two layers compute the same
function of (x_0, c_1) (both are functional: AC4). V89 CDCL decides; an UNSAT proof is checked by check_rup on the
miter; a SAT model gives a distinguishing pin (x_0, c), re-checked by evaluating both increments.
Control: a wrong table layer (one transition v -> v + 3 + e instead of v + 1 + e, v = 2^s - 1, e = 0): the miter must
be SAT with that pin.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ae10_layer_miter
Written by Opus (Claude Opus 5.5) for todo.md task AE10.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/ae10-layer-miter')


def table_layer(s, wrong=False):
    x = lambda j, b: j * s + b + 1
    c = 2 * s + 1
    out = []
    for v in range(2 ** s):
        eqv = [(-x(0, b) if (v >> b) & 1 else x(0, b)) for b in range(s)]
        for e in (0, 1):
            w = (v + 1 + e) % 2 ** s
            if wrong and v == 2 ** s - 1 and e == 0:
                w = (v + 3) % 2 ** s
            for b in range(s):
                out.append(tuple(eqv + [(-c if e else c), (x(1, b) if (w >> b) & 1 else -x(1, b))]))
    return out


def adder_layer(s, out_base, carry_base):
    """x_out bits renamed to out_base + b + 1, carries from carry_base."""
    import experiments.claude_ac4_mixed_chain as M
    cnf, x, c = M.mixed(s, 1, 'A', [])
    cnf = cnf[s:]                                          # drop the x_0 = 0 units
    top0 = 2 * s + 1
    def ren(l):
        v = abs(l)
        if s < v <= 2 * s:                                 # x_1 bits
            v = out_base + (v - s)
        elif v > top0:                                     # carries
            v = carry_base + (v - top0)
        return v if l > 0 else -v
    return [tuple(ren(l) for l in cl) for cl in cnf]


def miter(s, wrong=False):
    T = table_layer(s, wrong)
    out_base = 2 * s + 1
    A = adder_layer(s, out_base, out_base + s)
    top = max(abs(l) for cl in T + A for l in cl)
    cl = T + A
    ds = []
    for b in range(s):
        oT, oA, d = s + b + 1, out_base + b + 1, top + b + 1
        cl += [(-d, oT, oA), (-d, -oT, -oA), (d, -oT, oA), (d, oT, -oA)]
        ds.append(d)
    cl.append(tuple(ds))
    return cl


def main():
    import experiments.claude_v89_fast_cdcl as V89
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for s in range(1, 13):
        for wrong in (False, True):
            cnf = miter(s, wrong)
            t0 = time.process_time()
            st, ev = V89.cdcl([list(c) for c in cnf], Counter())
            t_solve = time.process_time() - t0
            t0 = time.process_time()
            if st == 'UNSAT':
                ok = bool(VC.check_rup(VC.normalize([list(c) for c in cnf]), ev)[0])
                pin = None
            else:
                v = sum(1 << b for b in range(s) if ev.get(b + 1))
                e = int(bool(ev.get(2 * s + 1)))
                good = (v + 1 + e) % 2 ** s
                bad = (v + 3) % 2 ** s if (v == 2 ** s - 1 and e == 0) else good
                ok = wrong and good != bad
                pin = dict(x=v, c=e)
            t_chk = time.process_time() - t0
            row = dict(s=s, wrong=wrong, clauses=len(cnf), result=st, checked=ok, pin=pin, lines=len(ev) if st == 'UNSAT' else None,
                       solve_cpu=round(t_solve, 4), check_cpu=round(t_chk, 4))
            rows.append(row)
            print(json.dumps(row), flush=True)
    s = dict(rows=rows, equivalent_checked=sum(1 for r in rows if not r['wrong'] and r['result'] == 'UNSAT' and r['checked']),
             wrong_distinguished=sum(1 for r in rows if r['wrong'] and r['result'] == 'SAT' and r['checked']),
             max_total_cpu=max(r['solve_cpu'] + r['check_cpu'] for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'rows'}))


if __name__ == '__main__':
    main()
