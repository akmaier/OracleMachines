"""AH8: AG13's guard combined with an adder-chain recogniser -- does it keep every one of AC4's checked decisions on
AG13's panel and still decline nonmembers in O(m)?

Combined rule (one 10 s CPU slice, AG2's slice semantics):
  1. guard (AG13): s * 2^(s+1) <= m  -> AC4's rule (recognize_mixed, decide, check)
  2. guard fails -> the signed all-adder recogniser: X154.recover + AB3.check_syntactic (template bijection, clause
     multiset, X150.decide lifted to the source: model evaluated / RUP refutation checked); accept only with bijection,
     multiset and a lifted, checked decision
  3. otherwise decline
Arms on AG13's panel (same sources, same seeds): 'ac4' (AG13's numbers are recomputed here) and 'combined'.
Reported: per group, checked decisions, losses / gains against AC4, caps, CPU; nonmember CPU (the recogniser runs only
when the guard fails, so its cost on nonmembers is reported separately).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ah8_combined_rule W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task AH8.
"""
import json
from multiprocessing import Pool
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/ah8-combined-rule')


def combined(cnf):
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
    sys.path.insert(0, 'verifier')
    import experiments.claude_ag13_table_width_guard as AG13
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
    return dict(it, ac4=AG13.arm('ac4', cnf), combined=combined(cnf))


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
        s[g] = dict(n=len(rs), decided={a: sum(dec(r, a) for r in rs) for a in ('ac4', 'combined')},
                    losses=[key(r) for r in rs if dec(r, 'ac4') and not dec(r, 'combined')],
                    gains=[key(r) for r in rs if dec(r, 'combined') and not dec(r, 'ac4')],
                    via={v: sum(1 for r in rs if dec(r, 'combined') and r['combined'].get('via') == v) for v in ('ac4', 'adder')},
                    caps={a: sum(r[a]['result'] == 'cap' for r in rs) for a in ('ac4', 'combined')},
                    cpu_total={a: round(sum(r[a]['cpu'] for r in rs), 2) for a in ('ac4', 'combined')},
                    cpu_max={a: max(r[a]['cpu'] for r in rs) for a in ('ac4', 'combined')},
                    wrong={a: sum(1 for r in rs if dec(r, a) and r.get('tag') and r[a]['result'] != r['tag'].upper()) for a in ('ac4', 'combined')})
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
