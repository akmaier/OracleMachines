"""AI7: a linear shape guard in front of AH8's adder recogniser.

Shape of an all-adder chain (AA5's ripple adder; measured on the template for s = 2 .. 8, t = 1 .. 4): s unit clauses (x_0),
per layer 2s - 2 binary and 5s - 1 ternary clauses, and e end clauses of width s (e <= 2^s). Guard (one pass over the
clauses, O(m)): s = number of unit clauses (distinct variables, s >= 2); every clause has width 1, 2, 3 or s; with c_w the
number of clauses of width w there is an integer t >= 1 and e in [0, 2^s] with
  s >= 4:  c_2 = t (2s - 2),      c_3 = t (5s - 1),      c_s = e
  s == 3:  c_2 = t (2s - 2),      c_3 = t (5s - 1) + e
  s == 2:  c_2 = t (2s - 2) + e,  c_3 = t (5s - 1)
Every all-adder chain satisfies it (by the template's counts; checked on every adder member of AH8's panel); signed
renaming and clause shuffles preserve widths and counts. Combined rule 'combined2' = AH8's rule with this guard before
the recogniser (guard fails -> decline at once).
Panel: AH8's (= AG13's) 553 sources; arms 'combined' (AH8) and 'combined2'; one 10 s slice each. Reported: decisions,
losses against AH8, nonmember CPU (max / total), guard pass counts per group.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ai7_adder_shape_guard W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task AI7.
"""
from collections import Counter
import json
from multiprocessing import Pool
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/ai7-adder-shape-guard')


def shape_guard(cnf):
    units = {abs(c[0]) for c in cnf if len(c) == 1}
    s = len(units)
    if s < 2 or sum(1 for c in cnf if len(c) == 1) != s:
        return False
    cw = Counter(len(c) for c in cnf)
    if any(w not in (1, 2, 3, s) for w in cw):
        return False
    a, b = 2 * s - 2, 5 * s - 1
    c2, c3 = cw.get(2, 0), cw.get(3, 0)
    if s >= 4:
        e = cw.get(s, 0)
        return c2 % a == 0 and c2 // a >= 1 and c3 == (c2 // a) * b and e <= 2 ** s
    if s == 3:
        t = c2 // a
        return c2 % a == 0 and t >= 1 and 0 <= c3 - t * b <= 2 ** s
    t = c3 // b
    return c3 % b == 0 and t >= 1 and 0 <= c2 - t * a <= 2 ** s


def combined2(cnf):
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_ac4_mixed_chain as M
    import experiments.claude_ag13_table_width_guard as AG13
    import experiments.claude_ag2_cap_ledger as AG2
    import experiments.claude_x154_blind_adder as X154

    def go():
        ok, s = AG13.guard(cnf)
        if ok:
            rec, why = M.recognize_mixed(cnf)
            if rec is None:
                return ('declined', None, 'ac4')
            v, ev = M.decide(rec)
            return (v, bool(M.check(cnf, v, ev)), 'ac4')
        if not shape_guard(cnf):
            return ('declined', None, 'shape_guard')
        rec = X154.recover(cnf)
        if rec is None:
            return ('declined', None, 'adder')
        chk = AB3.check_syntactic(cnf, rec)
        if chk['bijection'] and chk['multiset'] and chk['lifted']:
            return (chk['verdict'], True, 'adder')
        return ('declined', None, 'adder')
    st, val, cpu = AG2.slice(go, 10.0)
    if st == 'accept':
        v, ok, via = val
        return dict(result=v if ok in (True, None) else f'{v}_unchecked', checked=ok, via=via, cpu=cpu)
    return dict(result=st, cpu=cpu)


def one(it):
    import experiments.claude_ah8_combined_rule as AH8
    sys.path.insert(0, 'verifier')
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_ac4_mixed_chain as M
    import experiments.claude_ac4_mixed_eval as E
    import verify_model as VM
    if it['src'] == 'w6':
        cnf = [tuple(c) for c in VM.read_dimacs(Path(it['path']).read_bytes())]
    else:
        St, Ru, Rs = E.end_sets(it['s'], it['t'])
        cnf, _, _ = M.mixed(it['s'], it['t'], it['pattern'], Ru if it['tag'] == 'unsat' else Rs)
        if it['pres'] == 'signed':
            seed = (f"ac4:perm:{it['s']}:{it['t']}:{it['pattern']}:{it['tag']}:None" if it['src'] == 'ac4'
                    else f"ag5:perm:{it['s']}:{it['t']}:{it['pattern']}:{it['tag']}:None" if it['src'] == 'ag5'
                    else f"ag13:perm:{it['s']}:{it['tag']}")
            cnf = AB3.signed_perm(cnf, seed)
    t = time.process_time()
    g = shape_guard(cnf)
    gcpu = round(time.process_time() - t, 5)
    return dict(it, shape_guard=g, guard_cpu=gcpu, combined=AH8.combined(cnf), combined2=combined2(cnf))


def main(w6):
    import experiments.claude_ag13_table_width_guard as AG13
    OUT.mkdir(parents=True, exist_ok=True)
    its = AG13.build_items(w6)
    load0 = os.getloadavg()
    with Pool(3, maxtasksperchild=4) as pool:
        rows = pool.map(one, its)
    dec = lambda r, a: r[a]['result'] in ('SAT', 'UNSAT') and r[a].get('checked')
    s = dict(load=[load0, os.getloadavg()])
    for g in ('a_table', 'b_adder', 'c_nonmember'):
        rs = [r for r in rows if r['group'] == g]
        key = lambda r: r.get('id') or (r['s'], r['t'], r['pattern'], r['tag'], r['pres'])
        s[g] = dict(n=len(rs), shape_guard_pass=sum(r['shape_guard'] for r in rs),
                    shape_guard_pass_all_adder=sum(r['shape_guard'] for r in rs if r.get('pattern', '').strip('A') == ''),
                    all_adder=sum(1 for r in rs if r.get('pattern') and r['pattern'].strip('A') == ''),
                    guard_cpu_max=max(r['guard_cpu'] for r in rs),
                    decided={a: sum(dec(r, a) for r in rs) for a in ('combined', 'combined2')},
                    losses=[key(r) for r in rs if dec(r, 'combined') and not dec(r, 'combined2')],
                    gains=[key(r) for r in rs if dec(r, 'combined2') and not dec(r, 'combined')],
                    cpu_total={a: round(sum(r[a]['cpu'] for r in rs), 3) for a in ('combined', 'combined2')},
                    cpu_max={a: max(r[a]['cpu'] for r in rs) for a in ('combined', 'combined2')})
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
