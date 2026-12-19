"""D17-06: how much C4 / C5 overlap is certain with AC16's historical five-second C5 deadline? Rebuilt directly from
AC16's ledger (experiments/results/ac16-ordered-cells/run.jsonl, 3,576 rows) without AG2's code:
  * possible caps: every non-member membership test whose recorded CPU reached the deadline (>= 4.95 s), for every
    cell, plus the distribution of non-member CPU just below it (4.0-4.95 s, 1-4 s) -- AC16's timer writes a cap as
    member: false, so only the CPU can separate a cap from a completed decline;
  * C4 n C5 certain = rows with both memberships true; possible = certain + C4 members whose C5 test is a possible cap;
  * the sixty-second follow-up: AG2's ag2-cap-ledger/ledger.jsonl rows for the same names (5 s and 60 s results);
  * the fast true decline: the C5 non-member with the smallest recorded CPU among C4 members, and AG2's fast-miss row.
Run from the repository root: python3 -m experiments.claude_d17_06_c5_deadline
Written by Opus (Claude Opus 5.5) for todo.md task D17-06.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path

OUT = Path('experiments/results/d17-06-c5-deadline')
DEADLINE = 5.0


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    p = Path('experiments/results/ac16-ordered-cells/run.jsonl')
    rows = [json.loads(l) for l in p.open()]
    caps, near = [], Counter()
    for r in rows:
        for c, m in r['member'].items():
            t = r['mcpu'].get(c, 0)
            if not m and t >= DEADLINE - 0.05:
                caps.append((r['id'], c, t))
            elif not m:
                near[c + (':4.0-4.95' if t >= 4.0 else ':1-4' if t >= 1.0 else '')] += t >= 1.0
    c5caps = sorted(i for i, c, _ in caps if c == 'C5')
    both = sorted(r['id'] for r in rows if r['member']['C4'] and r['member']['C5'])
    possible = sorted(set(both) | {r['id'] for r in rows if r['member']['C4'] and r['id'] in c5caps})
    ag2 = {}
    for l in open('experiments/results/ag2-cap-ledger/ledger.jsonl'):
        r = json.loads(l)
        ag2.setdefault(r['id'], []).append(dict(cap=r['membership_cap'], C5=r['member']['C5'], cpu=r['mcpu']['C5'], role=r.get('role')))
    fast = min((r for r in rows if r['member']['C4'] and not r['member']['C5']), key=lambda r: r['mcpu']['C5'])
    out = dict(ledger=str(p), ledger_sha256=hashlib.sha256(p.read_bytes()).hexdigest(), rows=len(rows),
               possible_caps_all_cells=caps, c5_possible_caps=c5caps,
               non_member_cpu_1s_plus={k: v for k, v in sorted(near.items()) if v},
               c4_and_c5=dict(certain=len(both), possible_upper=len(possible), bounds=[len(both), len(possible)]),
               sixty_second_followup={i: ag2.get(i.split(':', 1)[1] if i.startswith('w6:') else i, ag2.get(i)) for i in c5caps},
               fast_true_decline=dict(id=fast['id'], c5_cpu=fast['mcpu']['C5']),
               ag2_fast_miss={k: v for k, v in ag2.items() if any(x['role'] == 'fast_miss' or x['role'] == 'fast miss' for x in v)})
    (OUT / 'summary.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1)[:3000])


if __name__ == '__main__':
    main()
