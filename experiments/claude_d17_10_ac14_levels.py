"""D17-10: how much do signed presentations change AC14's reported denominator? Reconciles AC14's 452 presentations,
the distinct byte strings among them and the logical generator settings, and reports each per-arm count (and the union
over AC14's four arms) at all three levels.
Sources: regenerated exactly as AC14's `one` does (AC4's run.jsonl parameters; M.mixed; signed presentations by
AB3.signed_perm with AC4's seed), serialised with AC17.dimacs; clause counts asserted against the ledger.
Levels and grouping:
  presentation  one AC14 row (452)
  bytes         sha256 of the DIMACS bytes; a byte string counts as decided by an arm if any of its rows was decided,
                and rows sharing bytes are checked to have the same arm results
  setting       (s, t, pattern, tag, control) -- the generator setting without the presentation (canonical / signed);
                reported both as 'any presentation decided' and 'every presentation decided'
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_d17_10_ac14_levels
Written by Opus (Claude Opus 5.5) for todo.md task D17-10.
"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path

OUT = Path('experiments/results/d17-10-ac14-levels')
ARMS = ('full', 'no_interface', 'no_reach', 'generic')


def main():
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ac4_mixed_chain as M
    import experiments.claude_ac4_mixed_eval as E
    OUT.mkdir(parents=True, exist_ok=True)
    src = [json.loads(l) for l in open('experiments/results/ac4-mixed-chain/run.jsonl')]
    rows = [json.loads(l) for l in open('experiments/results/ac14-mixed-ablation/run.jsonl')]
    assert len(src) == len(rows) == 452
    dec = lambda r, a: r[a]['result'] in ('SAT', 'UNSAT')
    for k, (r, a) in enumerate(zip(src, rows)):
        s, t, pat, tag, pres, ctl = r['s'], r['t'], r['pattern'], r['tag'], r['pres'], r['control']
        assert (a['s'], a['t'], a['pattern'], a['tag'], a['pres'], a['control']) == (s, t, pat, tag, pres, ctl)
        St, Ru, Rs = E.end_sets(s, t)
        kw = {}
        if ctl == 'rotated':
            kw['rotate_at'] = t // 2
        elif ctl == 'missing':
            kw['drop'] = (t // 2 + 1, f'ac4:drop:{s}:{t}:{tag}')
        cnf, _, _ = M.mixed(s, t, pat, Ru if tag == 'unsat' else Rs, **kw)
        x = cnf if pres == 'canonical' else AB3.signed_perm(cnf, f'ac4:perm:{s}:{t}:{pat}:{tag}:{ctl}')
        assert len(x) == r['clauses']
        a['sha256'] = hashlib.sha256(AC17.dimacs(x)).hexdigest()
    byb = defaultdict(list)
    bys = defaultdict(list)
    for a in rows:
        byb[a['sha256']].append(a)
        bys[(a['s'], a['t'], a['pattern'], a['tag'], a['control'])].append(a)
    inconsistent = [h for h, g in byb.items() if len({tuple(dec(r, x) for x in ARMS) for r in g}) > 1]
    shared = {h: [(r['k'], r['pres'], r['control']) for r in g] for h, g in byb.items() if len(g) > 1}
    lvl = {}
    for name, groups in (('presentation', [[r] for r in rows]), ('bytes', list(byb.values())), ('setting', list(bys.values()))):
        d = {a: sum(any(dec(r, a) for r in g) for g in groups) for a in ARMS}
        d['union_of_arms'] = sum(any(dec(r, a) for r in g for a in ARMS) for g in groups)
        out = dict(denominator=len(groups), any_member_decided=d)
        if name == 'setting':
            out['every_member_decided'] = {a: sum(all(dec(r, a) for r in g) for g in groups) for a in ARMS}
            out['group_sizes'] = sorted({len(g) for g in groups})
        lvl[name] = out
    res = dict(levels=lvl, byte_groups_with_several_rows=shared, inconsistent_byte_groups=inconsistent,
               presentations=dict((p, sum(r['pres'] == p for r in rows)) for p in ('canonical', 'signed')))
    (OUT / 'summary.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
