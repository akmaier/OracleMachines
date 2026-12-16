"""AC14: do AC4's mixed-chain decisions reflect recognition or a generic solver? Four arms, ablating interface matching and
the reachability rule separately, on AC4's 452 sources in AC4's order, one 10 s CPU slice per arm and source (V93),
recognition + decision + certificate check all inside the slice.
  full          AC4's frozen rule: interface matching (layer peel, control, boundary by propagation) + reachability rule
  no_interface  no interface matching: the layers are read off the canonical numbering AA5 / Y11 use (x_0 = 1..s from
                the units' count, x_j bit b = js + b + 1, c_j = (t + 1)s + j, t from the end clauses' block), then the
                same reachability rule and certificates
  no_reach      AC4's interface matching as a gate (declines exactly where AC4 declines), decision by V89's CDCL on the
                whole formula (model, or its learned-clause RUP proof)
  generic       V89's CDCL alone, no recognition
A decision counts only if its certificate is checked on the presented clauses (model evaluation / check_rup).
Reported: decided sets per arm, every arm-intersection pattern (16 Venn cells) and the complement (decided by no arm),
split by truth (positives: AC4's tag; controls: the checked verdict of any arm, else unknown), and CPU per arm on
sources several arms decide (a cheaper decision on an already decided source is a cost result).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ac14_mixed_ablation
Written by Opus (Claude Opus 5.5) for todo.md task AC14.
"""
from collections import Counter, defaultdict
import json
from multiprocessing import Pool
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/ac14-mixed-ablation')
ARMS = ('full', 'no_interface', 'no_reach', 'generic')
CAP = 10.0


def canonical_rec(cnf):
    """AC4's decision input built from the canonical numbering instead of interface matching."""
    import experiments.claude_ac4_mixed_chain as M
    units = [c[0] for c in cnf if len(c) == 1]
    s = len(units)
    if s == 0 or {abs(u) for u in units} != set(range(1, s + 1)):
        return None
    blocks = [c for c in cnf if len(c) == s and len({(abs(l) - 1) // s for l in c}) == 1 and len(c) > 1 or (s == 1 and len(c) == 1 and abs(c[0]) > 1)]
    t = max(((abs(c[0]) - 1) // s for c in blocks), default=0)
    if t < 1:
        return None
    x = lambda j, b: j * s + b + 1
    cv = lambda j: (t + 1) * s + j
    end = [c for c in cnf if len(c) == s and {abs(l) for l in c} == {x(t, b) for b in range(s)}]
    endset = set(map(tuple, end))
    # clause -> layer: the largest x block among its x variables, else its c variable, else (carry link) via shared carry
    layer_of_var = {}
    for j in range(t + 1):
        for b in range(s):
            layer_of_var[x(j, b)] = ('x', j)
    for j in range(1, t + 1):
        layer_of_var[cv(j)] = ('c', j)
    lay = defaultdict(list)
    pending = []
    carry_layer = {}
    for c in cnf:
        if len(c) == 1 or tuple(c) in endset:
            continue
        js = [layer_of_var[abs(l)][1] for l in c if abs(l) in layer_of_var and layer_of_var[abs(l)][0] == 'x']
        cs = [layer_of_var[abs(l)][1] for l in c if abs(l) in layer_of_var and layer_of_var[abs(l)][0] == 'c']
        if cs:
            j = max(cs)                                    # a clause with c_j belongs to layer j
        elif js and max(js) == min(js):                    # one x block only (an adder input link): the next layer
            j = max(js) + 1 if max(js) < t else max(js)
        elif js:
            j = max(js)
        else:
            pending.append(c)
            continue
        lay[j].append(c)
        for l in c:
            if abs(l) not in layer_of_var:
                carry_layer[abs(l)] = j
    for c in pending:
        j = next((carry_layer[abs(l)] for l in c if abs(l) in carry_layer), None)
        if j is None:
            return None
        lay[j].append(c)
    S = {0 if units[0] < 0 else 1} if s == 1 else {sum(1 << b for b in range(s) if b + 1 in units)}
    layers = []
    for j in range(1, t + 1):
        B = [x(j - 1, b) for b in range(s)]
        nB = [x(j, b) for b in range(s)]
        clauses = lay[j]
        trans = {}
        for v in S:
            for e in (0, 1):
                A = M.assign(B, v)
                A[cv(j)] = bool(e)
                r = M.propagate(clauses, A)
                if r is None or any(z not in r for z in nB):
                    return None
                trans[(v, e)] = (sum(1 << i for i, var in enumerate(nB) if r[var]), r)
        layers.append(dict(B=B, c=cv(j), nB=nB, clauses=clauses, S=S, trans=trans))
        S = {w for w, _ in trans.values()}
    R = {sum(1 << i for i, var in enumerate(layers[-1]['nB']) if -var in c) for c in end}
    return dict(s=s, t=t, layers=layers, B=layers[-1]['nB'], S=S, R=R)


def arm(name, cnf):
    import experiments.claude_ac4_mixed_chain as M
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93

    def go():
        if name in ('full', 'no_reach'):
            rec, why = M.recognize_mixed(cnf)
            if rec is None:
                return 'declined', None
            if name == 'full':
                return M.decide(rec)
        elif name == 'no_interface':
            rec = canonical_rec(cnf)
            if rec is None:
                return 'declined', None
            return M.decide(rec)
        st, ev = V89.cdcl([list(c) for c in cnf], Counter())
        return st, (ev if st == 'UNSAT' else ev)
    t0 = time.process_time()
    try:
        res = V93.run_slice(lambda: (lambda v: (v[0], v[1], M.check(cnf, v[0], v[1]) if v[0] in ('SAT', 'UNSAT') else None))(go()), CAP)
    except (V93.Slice, TimeoutError):
        res = None
    except Exception as e:
        return dict(result=f'error {type(e).__name__}', cpu=round(time.process_time() - t0, 4))
    cpu = round(time.process_time() - t0, 4)
    if res is None:
        return dict(result='timeout', cpu=cpu)
    verdict, _, ok = res
    if verdict in ('SAT', 'UNSAT'):
        return dict(result=verdict if ok else f'{verdict}_unchecked', cpu=cpu)
    return dict(result=verdict, cpu=cpu)


def one(item):
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_ac4_mixed_chain as M
    k, r = item
    s, t, pat, tag, pres, ctl = r['s'], r['t'], r['pattern'], r['tag'], r['pres'], r['control']
    import experiments.claude_ac4_mixed_eval as E
    St, Ru, Rs = E.end_sets(s, t)
    R = Ru if tag == 'unsat' else Rs
    kw = {}
    if ctl == 'rotated':
        kw['rotate_at'] = t // 2
    elif ctl == 'missing':
        kw['drop'] = (t // 2 + 1, f'ac4:drop:{s}:{t}:{tag}')
    cnf, _, _ = M.mixed(s, t, pat, R, **kw)
    src = cnf if pres == 'canonical' else AB3.signed_perm(cnf, f'ac4:perm:{s}:{t}:{pat}:{tag}:{ctl}')
    assert len(src) == r['clauses']
    row = dict(k=k, s=s, t=t, pattern=pat, tag=tag, pres=pres, control=ctl, set=r['set'])
    for a in ARMS:
        row[a] = arm(a, src)
    return row


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    src = [json.loads(l) for l in open('experiments/results/ac4-mixed-chain/run.jsonl')]
    with Pool(3, maxtasksperchild=4) as pool:
        rows = []
        for row in pool.imap(one, list(enumerate(src))):
            rows.append(row)
            print(json.dumps(row), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    summarize(rows)


def summarize(rows):
    dec = lambda r, a: r[a]['result'] in ('SAT', 'UNSAT')
    for r in rows:
        v = {r[a]['result'] for a in ARMS if dec(r, a)}
        r['truth'] = r['tag'].upper() if r['control'] is None else (v.pop() if len(v) == 1 else ('conflict' if v else 'unknown'))
    venn = Counter()
    for r in rows:
        key = '+'.join(a for a in ARMS if dec(r, a)) or 'none'
        venn[(key, r['truth'])] += 1
    s = dict(n=len(rows),
             decided={a: dict(Counter(r['truth'] for r in rows if dec(r, a))) for a in ARMS},
             other={a: dict(Counter(r[a]['result'] for r in rows if not dec(r, a))) for a in ARMS},
             wrong={a: sum(1 for r in rows if dec(r, a) and r['truth'] in ('SAT', 'UNSAT') and r[a]['result'] != r['truth']) for a in ARMS},
             unchecked={a: sum(1 for r in rows if r[a]['result'].endswith('_unchecked')) for a in ARMS},
             venn={f'{k}|{t}': n for (k, t), n in sorted(venn.items())},
             complement=dict(Counter(r['truth'] for r in rows if not any(dec(r, a) for a in ARMS))),
             by_presentation={a: {p: sum(1 for r in rows if dec(r, a) and r['pres'] == p) for p in ('canonical', 'signed')} for a in ARMS},
             cpu_on_common={},
             conflicts=sum(r['truth'] == 'conflict' for r in rows))
    common = [r for r in rows if all(dec(r, a) for a in ARMS)]
    for a in ARMS:
        cs = sorted(r[a]['cpu'] for r in common)
        s['cpu_on_common'][a] = dict(n=len(cs), median=cs[len(cs) // 2] if cs else None, max=cs[-1] if cs else None, total=round(sum(cs), 2))
    gen_slow = [r for r in rows if dec(r, 'full') and (not dec(r, 'generic') or r['generic']['cpu'] > 10 * max(r['full']['cpu'], 0.001))]
    s['full_vs_generic'] = dict(full_only=sum(1 for r in rows if dec(r, 'full') and not dec(r, 'generic')),
                                generic_only=sum(1 for r in rows if dec(r, 'generic') and not dec(r, 'full')),
                                both=sum(1 for r in rows if dec(r, 'full') and dec(r, 'generic')),
                                full_10x_faster_or_only=len(gen_slow))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1:] == ['summarize']:
        summarize([json.loads(l) for l in open(OUT / 'run.jsonl')])
    else:
        main()
