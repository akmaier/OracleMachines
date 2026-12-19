"""D17-P16 (A-C): the ag2-cap-ledger panel. A: AG2's 19 sources rebuilt with AG2.items() (AA5 adder chains, AB3 signed
permutations under AC4's and AG2's seeds, canonical siblings), hashed; the flagged and fast-miss rows' byte and clause
counts compared with AC16's ledger. B: AG2's 38 ledger rows (19 sources x caps 5 s and 60 s) reconciled: per cap the
memberships accept / decline / cap, cells, decisions. C: AG2 / AC16 emit no artifact file (AC16.decide checks its
witness in-process and returns (verdict, ok)); for the first and last source in hash order per verdict the decision is
reproduced with AG2.one at the 60 s cap and its in-process witness check recorded.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_d17_p16_ag2
Written by Opus (Claude Opus 5.5) for todo.md task D17-P16.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path

OUT = Path('experiments/results/d17-p16-ag2')


def main():
    import experiments.claude_ag2_cap_ledger as AG2
    OUT.mkdir(parents=True, exist_ok=True)
    its = AG2.items()
    ac16 = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/ac16-ordered-cells/run.jsonl')}
    A = []
    for sid, hx, truth, role in its:
        raw = bytes.fromhex(hx)
        h = hashlib.sha256(raw).hexdigest()
        a = dict(id=sid, role=role, truth=truth, sha256=h, bytes=len(raw), clauses=raw.count(b' 0\n'))
        if sid in ac16:
            a['ac16'] = dict(bytes=ac16[sid]['bytes'], clauses=ac16[sid]['clauses'], match=(ac16[sid]['clauses'] == a['clauses']))
        A.append(a)
    rows = [json.loads(l) for l in open('experiments/results/ag2-cap-ledger/ledger.jsonl')]
    B = {}
    for cap in (5.0, 60.0):
        rs = [r for r in rows if r['membership_cap'] == cap]
        B[str(cap)] = dict(rows=len(rs), c5=dict(Counter(r['member']['C5'] for r in rs)), cells=dict(Counter(r['cell'] for r in rs)),
                           decisions=dict(Counter(r['decision'] for r in rs)), unknown=sorted(r['id'] for r in rs if r['unknown']))
    B['ids_in_ledger_equal_items'] = sorted({r['id'] for r in rows}) == sorted(a['id'] for a in A)
    C = []
    byh = sorted(zip(A, its), key=lambda x: x[0]['sha256'])
    for v in (True, False):
        g = [x for x in byh if x[0]['truth'] is v]
        for a, it in ([g[0], g[-1]] if len(g) > 1 else g):
            r = AG2.one((it[0], it[1], it[2], 60.0))
            C.append(dict(id=a['id'], sha256=a['sha256'], verdict_expected='SAT' if v else 'UNSAT', cell=r['cell'], decision=r.get('decision'),
                          verdict=r.get('verdict'), witness_check='in-process (AC16.decide ok=True)' if r.get('decision') == 'accept' else r.get('decision'),
                          artifact_file=None))
            print(json.dumps(C[-1]), flush=True)
    res = dict(A=A, collisions=[h for h, c in Counter(a['sha256'] for a in A).items() if c > 1], B=B, C=C)
    (OUT / 'summary.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(dict(n=len(A), collisions=res['collisions'], ac16_match=[(a['id'], a.get('ac16', {}).get('match')) for a in A if 'ac16' in a], B=B), indent=1)[:2500])


if __name__ == '__main__':
    main()
