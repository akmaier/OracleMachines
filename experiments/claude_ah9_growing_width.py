"""AH9: AG5's reverse prediction -- growing WIDTH s at fixed length t = 4. PREDICTION, RULE AND HELD-OUT WIDTHS FROZEN
HERE, BEFORE ANY SOURCE OF THIS PANEL IS GENERATED OR SOLVED.

Basis (existing data only): AG5 found the rule losing first when t grows at s = 6 (its UNSAT certificate grows as
t * 2^s); AG13 / AH8 found AC4 exponential in s on table-free adders while the adder recogniser decides them, and AG13's
wide adders (s = 8 .. 14, t = 4) were refuted by AC4 only up to s = 8. Generic CDCL's cost on the end-set refutation
(x_t outside an interval of 2^s values) is expected to grow with s through the counting argument over s-bit adders.
Family (fixed here): t = 4, patterns 'TATA' (mixed) and 'AAAA' (all adder); widths
  development  s = 6, 8
  held out     s = 10, 12
SAT / UNSAT siblings by AC4's end_sets(s, 4); presentations canonical and signed (AB3.signed_perm, seed
'ah9:perm:{s}:{pattern}:{tag}').
Arms, one 10 s CPU slice each (AG2's slice semantics), every decision checked on the source:
  combined  AH8's rule: AG13's guard -> AC4, else the signed adder recogniser (X154 + AB3, lifted and checked)
  generic   V89 CDCL (AC14's arm runner)
PREDICTION (frozen): on the held-out widths, generic CDCL exceeds the slice on at least one UNSAT presentation that the
combined rule decides, and the combined rule decides every held-out UNSAT presentation. Falsified if CDCL decides every
held-out UNSAT presentation, or if the combined rule misses one.
AG6's uniqueness_check must pass before solving. Reported: per (s, pattern, tag, presentation) both arms; intersections
by distinct bytes and by logical pairs.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ah9_growing_width
Written by Opus (Claude Opus 5.5) for todo.md task AH9.
"""
import hashlib
import json
from multiprocessing import Pool
import os
from pathlib import Path

OUT = Path('experiments/results/ah9-growing-width')
DEV = (6, 8)
HELD = (10, 12)
T = 4


def items():
    return [dict(s=s, t=T, set='held_out' if s in HELD else 'dev', pattern=p, tag=tag, pres=pres)
            for s in DEV + HELD for p in ('TATA', 'AAAA') for tag in ('unsat', 'sat') for pres in ('canonical', 'signed')]


def build(it):
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_ac4_mixed_chain as M
    import experiments.claude_ac4_mixed_eval as E
    St, Ru, Rs = E.end_sets(it['s'], T)
    cnf, _, _ = M.mixed(it['s'], T, it['pattern'], Ru if it['tag'] == 'unsat' else Rs)
    return cnf if it['pres'] == 'canonical' else AB3.signed_perm(cnf, f"ah9:perm:{it['s']}:{it['pattern']}:{it['tag']}")


def one(it):
    import experiments.claude_ac14_mixed_ablation as AC14
    import experiments.claude_ag6_presentation_audit as AG6
    import experiments.claude_ah8_combined_rule as AH8
    cnf = build(it)
    return dict(it, sha256=hashlib.sha256(AG6.enc(cnf)).hexdigest(), clauses=len(cnf), combined=AH8.combined(cnf), generic=AC14.arm('generic', cnf))


def main():
    import experiments.claude_ag6_presentation_audit as AG6
    OUT.mkdir(parents=True, exist_ok=True)
    its = items()
    AG6.uniqueness_check(((it['s'], it['pattern'], it['tag'], it['pres']), build(it)) for it in its)
    load0 = os.getloadavg()
    with Pool(3, maxtasksperchild=1) as pool:
        rows = pool.map(one, its)
    ok = lambda r, a: r[a]['result'] in ('SAT', 'UNSAT') and (r[a].get('checked', True) is not False)

    def inter(rs):
        c = dict(both=0, rule_only=0, cdcl_only=0, neither=0)
        for r in rs:
            f, g = ok(r, 'combined'), ok(r, 'generic')
            c['both' if f and g else 'rule_only' if f else 'cdcl_only' if g else 'neither'] += 1
        return c
    held_unsat = [r for r in rows if r['s'] in HELD and r['tag'] == 'unsat']
    s = dict(presentations=len(rows), distinct_bytes=len({r['sha256'] for r in rows}),
             intersections_by_distinct_bytes=inter({r['sha256']: r for r in rows}.values()), intersections_by_logical_pairs=inter(rows),
             by_width={s_: inter([r for r in rows if r['s'] == s_]) for s_ in DEV + HELD},
             wrong=[(r['s'], r['pattern'], r['tag'], r['pres'], a) for r in rows for a in ('combined', 'generic') if ok(r, a) and r[a]['result'] != r['tag'].upper()],
             prediction=dict(cdcl_timeout_rule_decides=[(r['s'], r['pattern'], r['pres']) for r in held_unsat if not ok(r, 'generic') and ok(r, 'combined')],
                             rule_missed_held_unsat=[(r['s'], r['pattern'], r['pres'], r['combined']['result']) for r in held_unsat if not ok(r, 'combined')]),
             rows=[(r['s'], r['pattern'], r['tag'], r['pres'], r['clauses'], r['combined']['result'], r['combined'].get('via'), r['combined']['cpu'],
                    r['generic']['result'], r['generic']['cpu']) for r in rows],
             load=[load0, os.getloadavg()])
    s['prediction']['holds'] = bool(s['prediction']['cdcl_timeout_rule_decides']) and not s['prediction']['rule_missed_held_unsat']
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'rows'}, indent=1))
    for r in s['rows']:
        print(r)


if __name__ == '__main__':
    main()
