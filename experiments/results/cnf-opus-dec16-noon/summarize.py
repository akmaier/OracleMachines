"""Recount the published review tables from per-source records."""
from collections import Counter
from pathlib import Path
import json

here=Path(__file__).resolve().parent
def rows(name):
    return [json.loads(l) for l in (here/name).read_text().splitlines()]

def main():
    proofs=rows('proof-audit.jsonl')
    controls=json.loads((here/'proof-checks.json').read_text())
    assert {p['sha256'] for p in proofs}=={p['sha256'] for p in controls}
    assert len(controls)==12 and all(all(c[k] for k in ('positive','sat_control_rejected','bare_empty_rejected')) for c in controls)
    arms=rows('paired.jsonl')
    first=[r for r in arms if r['run']=='']
    sat={r['sha256'] for r in first if r['v7k23'].get('replay')=='model:ok'}
    unsat={r['sha256'] for r in proofs}
    assert len(sat)==38 and len(unsat)==12 and not sat&unsat and len(first)==len(sat|unsat)==50
    for r in arms:
        for a in ('v7k22','v7k23'):
            if r[a]['result']=='certified':
                assert r[a]['answer']==(r['sha256'] in sat)
    receipts=json.loads((here/'paired-receipts.json').read_text())
    assert len(receipts)==sum(r[a]['result']=='certified' for r in arms for a in ('v7k22','v7k23'))==80
    chain=rows('chains.jsonl')
    unique={r['sha256']:r for r in chain}
    def totals(rs,a):return Counter(r[a]['result'] for r in rs)
    def stats(rs):return {a:totals(rs,a) for a in ('full','no_interface','no_reach','generic')}
    assert all(r[a]['result']==v for r in chain for a,v in r['archived_results'].items())
    clock=rows('ac3-replay.jsonl')
    members=[r for r in clock if r['src']=='ab3' and r['member']]
    assert len(members)==72
    summary=dict(random_truth=dict(SAT=len(sat),UNSAT=len(unsat)),rup_lines=sum(p['lines'] for p in proofs),
                 raw_under_ten=[p['id'] for p in proofs if p['discovery_cpu']+p['check_cpu']<10],
                 paired_receipts=len(receipts),presentations=len(chain),distinct_bytes=len(unique),
                 chain_presentation_outcomes=stats(chain),chain_unique_outcomes=stats(unique.values()),
                 ab3={a:dict(outcomes=totals(members,a),max_total=max(r[a]['total'] for r in members)) for a in ('syntactic','probing')})
    print(json.dumps(summary,indent=2,sort_keys=True))
if __name__=='__main__':
    main()
