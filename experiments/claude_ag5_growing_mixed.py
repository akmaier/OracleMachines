"""AG5: a growing mixed-chain family on which generic CDCL is PREDICTED to lose first -- prediction, rule and held-out
lengths FROZEN HERE, before any source of this panel is generated or solved.

Basis for the prediction (existing data only, AC14's ledger): at s = 5 the UNSAT presentations cost generic CDCL
0.15 s (t = 8) and 0.86 s (t = 16), the frozen rule 0.92 / 1.71 s. With 2^s > 2t + 1 the reachable set
S_t = {t .. 2t} is a proper interval, and refuting an end set R that covers exactly S_t plus 3 extras asks CDCL for a
counting argument (x_t = t + sum of t control bits) through t adder / table layers, while the rule's cost is
t * 2^(s+1) propagation probes.
Family (fixed here): s = 6 (64 values), patterns 'TA' alternating (mixed) and 'A' * t (all adder), lengths
  development   t = 8, 16 (seen sizes for the comparison of growth, not used to tune anything)
  held out      t = 24, 31 (2t + 1 <= 64, so S_t stays a proper interval)
SAT / UNSAT siblings by AC4's end_sets(s, t) (seed 'x150:{s}:{t}'); presentations canonical and signed (AB3.signed_perm,
seed 'ag5:perm:{s}:{t}:{pattern}:{tag}:{control}'); damaged interfaces at every length: 'rotated' (layer t // 2 + 1
reads x_(t // 2) rotated) and 'missing' (one clause of layer t // 2 + 1 dropped, seed 'ag5:drop:{s}:{t}:{tag}') on the
mixed pattern.
Arms (AC14's arm runner, unchanged): 'full' = AC4's frozen rule, 'generic' = V89 CDCL; one 10 s CPU slice each, every
SAT / UNSAT result checked on the source (model evaluation / check_rup); result 'timeout' only on slice expiry.
PREDICTION (frozen): on the held-out lengths, generic CDCL's UNSAT CPU grows faster with t than the rule's, and at
t = 31 generic CDCL exceeds the 10 s slice on at least one UNSAT presentation that the rule decides within it; SAT
presentations are decided by both. Falsified if CDCL decides every held-out UNSAT presentation within 10 s.
Before solving, AG6's uniqueness_check must pass on all sources (no repeated bytes or clause sets).
Reported: per (t, pattern, tag, presentation, control) both arms' results and CPU; intersections (both / rule only /
CDCL only / neither) by distinct source bytes and by logical presentation pairs; the damaged controls separately.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ag5_growing_mixed
Written by Opus (Claude Opus 5.5) for todo.md task AG5.
"""
import hashlib
import json
from multiprocessing import Pool
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/ag5-growing-mixed')
S = 6
DEV = (8, 16)
HELD = (24, 31)


def patterns(t):
    return {'mixed': ('TA' * t)[:t], 'adder': 'A' * t}


def items():
    out = []
    for t in DEV + HELD:
        for pname, pat in patterns(t).items():
            for tag in ('unsat', 'sat'):
                for pres in ('canonical', 'signed'):
                    out.append(dict(s=S, t=t, set='held_out' if t in HELD else 'dev', pname=pname, pattern=pat, tag=tag, pres=pres, control=None))
        for ctl in ('rotated', 'missing'):
            for tag in ('unsat', 'sat'):
                for pres in ('canonical', 'signed'):
                    out.append(dict(s=S, t=t, set='control', pname='mixed', pattern=patterns(t)['mixed'], tag=tag, pres=pres, control=ctl))
    return out


def build(it):
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_ac4_mixed_chain as M
    import experiments.claude_ac4_mixed_eval as E
    s, t, pat, tag, ctl = it['s'], it['t'], it['pattern'], it['tag'], it['control']
    St, Ru, Rs = E.end_sets(s, t)
    kw = {}
    if ctl == 'rotated':
        kw['rotate_at'] = t // 2
    elif ctl == 'missing':
        kw['drop'] = (t // 2 + 1, f'ag5:drop:{s}:{t}:{tag}')
    cnf, _, _ = M.mixed(s, t, pat, Ru if tag == 'unsat' else Rs, **kw)
    return cnf if it['pres'] == 'canonical' else AB3.signed_perm(cnf, f'ag5:perm:{s}:{t}:{pat}:{tag}:{ctl}')


def one(it):
    import experiments.claude_ac14_mixed_ablation as AC14
    import experiments.claude_ag6_presentation_audit as AG6
    cnf = build(it)
    row = dict(it, sha256=hashlib.sha256(AG6.enc(cnf)).hexdigest(), clauses=len(cnf))
    for a in ('full', 'generic'):
        row[a] = AC14.arm(a, cnf)
    return row


def main():
    import experiments.claude_ag6_presentation_audit as AG6
    OUT.mkdir(parents=True, exist_ok=True)
    its = items()
    AG6.uniqueness_check(((it['t'], it['pattern'], it['tag'], it['pres'], it['control']), build(it)) for it in its)
    load0 = os.getloadavg()
    with Pool(3, maxtasksperchild=1) as pool:
        rows = []
        for r in pool.imap(one, its):
            rows.append(r)
            print(json.dumps({k: r[k] for k in ('t', 'pname', 'tag', 'pres', 'control', 'full', 'generic')}), flush=True)
    ok = lambda r, a: r[a]['result'] in ('SAT', 'UNSAT')
    pos = [r for r in rows if r['control'] is None]

    def inter(rs):
        cells = dict(both=0, rule_only=0, cdcl_only=0, neither=0)
        for r in rs:
            f, g = ok(r, 'full'), ok(r, 'generic')
            cells['both' if f and g else 'rule_only' if f else 'cdcl_only' if g else 'neither'] += 1
        return cells
    byte_rep = {}
    for r in pos:
        byte_rep.setdefault(r['sha256'], r)
    s = dict(presentations=len(rows), distinct_bytes=len({r['sha256'] for r in rows}),
             by_length={t: dict(logical_pairs=inter([r for r in pos if r['t'] == t]),
                                unsat_cpu=dict(rule=max(r['full']['cpu'] for r in pos if r['t'] == t and r['tag'] == 'unsat'),
                                               cdcl=max(r['generic']['cpu'] for r in pos if r['t'] == t and r['tag'] == 'unsat')))
                        for t in DEV + HELD},
             intersections_by_distinct_bytes=inter(byte_rep.values()),
             intersections_by_logical_pairs=inter(pos),
             controls=dict(rows=len(rows) - len(pos), outcomes={f"{r['control']}/{r['tag']}/{r['pres']}/t{r['t']}": (r['full']['result'], r['generic']['result']) for r in rows if r['control']}),
             wrong=[(r['t'], r['pname'], r['tag'], r['pres'], a) for r in pos for a in ('full', 'generic') if ok(r, a) and r[a]['result'] != r['tag'].upper()],
             prediction=dict(held_out_unsat_cdcl_timeouts_rule_decides=[(r['t'], r['pname'], r['pres']) for r in pos if r['t'] in HELD and r['tag'] == 'unsat'
                                                                       and r['generic']['result'] == 'timeout' and ok(r, 'full')]),
             load=[load0, os.getloadavg()])
    s['prediction']['holds'] = any(t == 31 for t, _, _ in s['prediction']['held_out_unsat_cdcl_timeouts_rule_decides'])
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
