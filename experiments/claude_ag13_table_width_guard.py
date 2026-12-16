"""AG13: one full transition table bounds a mixed chain's width by the logarithm of its size; a cheap guard derived from
it, and AC4's rule with and without the guard under the same clock.

Size implication (proved in the result doc, checked here on every generated member): Y11's explicit table layer has one
clause per (value v in [0, 2^s), control e in {0, 1}, output bit b < s), i.e. exactly s * 2^(s+1) clauses; so a chain
with at least one table layer has m >= s * 2^(s+1) clauses, hence s <= log2(m) - 1 - log2(s) < log2(m).
Guard (O(m), before any probe): s = the number of unit-clause variables (AC4's step 1: B_0); pass iff
s * 2^(s+1) <= m, else decline. Every member with a table passes. After the guard, AC4's probing costs at most
2^(s+1) unit propagations per layer, each over <= m clauses, over <= m layers: <= m^3 / s clause visits on any input
(member or not) -- a polynomial bound on every failed candidate.
Arms, one 10 s CPU slice each (AG2's slice: accept / decline / cap / error), decisions checked by AC4's check:
  ac4       AC4's frozen rule (recognize_mixed, decide)
  guarded   the guard, then AC4's rule
Panel: (a) members with >= 1 table layer -- AC4's ledger positives whose pattern contains 'T' (dev + untouched, canonical
and signed) and AG5's s = 6 mixed chains; (b) all-adder members (no table) -- AC4's 'A' * t positives, AG5's s = 6 adders,
and wide adders s = 8, 10, 12, 14 at t = 4 (SAT / UNSAT, canonical / signed); (c) nonmembers -- AG1's 41 complement
sources and 100 random W6 sources (seed 'ag13:w6').
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ag13_table_width_guard W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task AG13.
"""
import json
from multiprocessing import Pool
import os
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/ag13-table-width-guard')


def guard(cnf):
    s = len({abs(c[0]) for c in cnf if len(c) == 1})
    return s >= 1 and s * 2 ** (s + 1) <= len(cnf), s


def arm(name, cnf):
    import experiments.claude_ac4_mixed_chain as M
    import experiments.claude_ag2_cap_ledger as AG2

    def go():
        if name == 'guarded':
            ok, s = guard(cnf)
            if not ok:
                return ('declined_by_guard', None)
        rec, why = M.recognize_mixed(cnf)
        if rec is None:
            return ('declined', None)
        v, ev = M.decide(rec)
        return (v, bool(M.check(cnf, v, ev)))
    st, val, cpu = AG2.slice(go, 10.0)
    if st == 'accept':
        v, ok = val
        return dict(result=v if ok in (True, None) else f'{v}_unchecked', checked=ok, cpu=cpu)
    return dict(result=st, cpu=cpu)


def build_items(w6):
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_ac4_mixed_chain as M
    import experiments.claude_ac4_mixed_eval as E
    out = []
    for r in map(json.loads, open('experiments/results/ac4-mixed-chain/run.jsonl')):
        if r['control'] is not None:
            continue
        grp = 'a_table' if 'T' in r['pattern'] else 'b_adder'
        out.append(dict(group=grp, src='ac4', s=r['s'], t=r['t'], pattern=r['pattern'], tag=r['tag'], pres=r['pres']))
    for r in map(json.loads, open('experiments/results/ag5-growing-mixed/run.jsonl')):
        if r['control'] is None:
            out.append(dict(group='a_table' if 'T' in r['pattern'] else 'b_adder', src='ag5', s=r['s'], t=r['t'], pattern=r['pattern'], tag=r['tag'], pres=r['pres']))
    for s in (8, 10, 12, 14):
        for tag in ('unsat', 'sat'):
            for pres in ('canonical', 'signed'):
                out.append(dict(group='b_adder', src='wide', s=s, t=4, pattern='AAAA', tag=tag, pres=pres))
    audit = json.load(open('experiments/results/cnf-opus-dec16-noon/audit.json'))['partition']['w6_unresolved']
    ids = [u['id'] for u in audit]
    srcs = sorted(s['id'] for s in json.loads((Path(w6) / 'sources.json').read_text()))
    ids += random.Random('ag13:w6').sample(sorted(set(srcs) - set(ids)), 100)
    out += [dict(group='c_nonmember', src='w6', id=i, path=str(Path(w6) / 'src' / f'{i}.cnf')) for i in ids]
    return out


def one(it):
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
    t0 = time.process_time()
    g, s = guard(cnf)
    gcpu = round(time.process_time() - t0, 5)
    tables = it.get('pattern', '').count('T')
    row = dict(it, m=len(cnf), s_units=s, guard_pass=g, guard_cpu=gcpu, table_layers=tables,
               table_bound_holds=(len(cnf) >= s * 2 ** (s + 1)) if tables else None)
    for a in ('ac4', 'guarded'):
        row[a] = arm(a, cnf)
    return row


def main(w6):
    OUT.mkdir(parents=True, exist_ok=True)
    its = build_items(w6)
    load0 = os.getloadavg()
    with Pool(3, maxtasksperchild=4) as pool:
        rows = pool.map(one, its)
    dec = lambda r, a: r[a]['result'] in ('SAT', 'UNSAT') and r[a].get('checked')
    s = dict(load=[load0, os.getloadavg()])
    for g in ('a_table', 'b_adder', 'c_nonmember'):
        rs = [r for r in rows if r['group'] == g]
        s[g] = dict(n=len(rs), guard_pass=sum(r['guard_pass'] for r in rs), guard_cpu_max=max(r['guard_cpu'] for r in rs),
                    table_bound_violations=sum(1 for r in rs if r['table_bound_holds'] is False),
                    decided={a: sum(dec(r, a) for r in rs) for a in ('ac4', 'guarded')},
                    lost_by_guard=[(r.get('s'), r.get('t'), r.get('pattern'), r.get('tag'), r.get('pres'), r['ac4']['result']) for r in rs if dec(r, 'ac4') and not dec(r, 'guarded')],
                    gained_by_guard=[(r.get('id') or (r['s'], r['t'], r['pattern'], r['tag'], r['pres'])) for r in rs if dec(r, 'guarded') and not dec(r, 'ac4')],
                    caps={a: sum(r[a]['result'] == 'cap' for r in rs) for a in ('ac4', 'guarded')},
                    cpu_total={a: round(sum(r[a]['cpu'] for r in rs), 2) for a in ('ac4', 'guarded')},
                    cpu_max={a: max(r[a]['cpu'] for r in rs) for a in ('ac4', 'guarded')},
                    wrong={a: sum(1 for r in rs if dec(r, a) and r.get('tag') and r[a]['result'] != r['tag'].upper()) for a in ('ac4', 'guarded')})
    s['wide_adders'] = [(r['s'], r['tag'], r['pres'], r['m'], r['guard_pass'], r['ac4']['result'], r['ac4']['cpu'], r['guarded']['result'], r['guarded']['cpu'])
                        for r in rows if r.get('src') == 'wide']
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
