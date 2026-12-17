"""Reconstruct finite-panel counts from source rows, and exercise the archived timers."""
import json
from collections import Counter
from fractions import Fraction
from itertools import product
from math import comb
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from experiments import claude_ag2_cap_ledger as ag2

RESULTS = ROOT / 'experiments/results'


def rows(name):
    return [json.loads(line) for line in (RESULTS / name).read_text().splitlines()]


def accepted(item, truth):
    if item['result'] != 'certified':
        return False
    assert item['answer'] is truth
    assert item['replay'] == ('model:ok' if truth else 'cert:ok')
    return True


def count_w6():
    prior = json.loads((RESULTS / 'cnf-opus-dec16-noon/audit.json').read_bytes())
    manifest = {r['id']: r for r in prior['partition']['w6_unresolved']}
    data = rows('ag1-complement-ledger/ledger.jsonl')
    panel = [r for r in data if r['role'] == 'complement']
    assert len(panel) == len(manifest) == len({r['sha256'] for r in panel}) == 41
    assert {r['id'] for r in panel} == set(manifest)
    arms = {a: set() for a in ('v7k23', 'v7k23t', 'v7k25')}
    for row in panel:
        src = manifest[row['id']]
        assert all(row[k] == src[k] for k in ('sha256','cell','truth'))
        for arm, ids in arms.items():
            if accepted(row['portfolio'][arm], row['truth']):
                ids.add(row['id'])
    baseline = arms['v7k23']
    candidate = arms['v7k25']
    union = set.union(*arms.values())
    return dict(by_arm={a:len(ids) for a,ids in arms.items()}, both=len(baseline & candidate),
                baseline_only=sorted(baseline-candidate), candidate_only=sorted(candidate-baseline),
                neither=len(panel)-len(baseline|candidate), three_arm_union=len(union),
                three_arm_remainder=len(panel)-len(union),
                union_truth=dict(Counter('SAT' if r['truth'] else 'UNSAT' for r in panel if r['id'] in union)))


def cap_check():
    old = rows('ac16-ordered-cells/run.jsonl')
    base = sum(r['member']['C4'] and r['member']['C5'] for r in old)
    later = rows('ag2-cap-ledger/ledger.jsonl')
    five = {r['id']:r for r in later if r['role']=='flagged' and r['membership_cap']==5}
    sixty = {r['id']:r for r in later if r['role']=='flagged' and r['membership_cap']==60}
    assert len(five) == 6 and five.keys() == sixty.keys()
    by_id = {r['id']:r for r in old}
    for name in five:
        assert by_id[name]['member']['C4'] and not by_id[name]['member']['C5']
        assert five[name]['member']['C5']=='cap' and sixty[name]['member']['C5']=='accept'
        assert five[name]['cell']==sixty[name]['cell']==by_id[name]['cell']=='C4'
    demo = ag2.demo()
    assert demo['old_identical'] and demo['new_distinct']
    return dict(historical_recorded=base, six_flagged_ids=sorted(five), after_rechecks=base+len(five),timer=demo)


def background_checks():
    tails = {}
    for left,right in [(6,0),(20,14)]:
        n = left+right
        p = min(1, 2*Fraction(sum(comb(n,k) for k in range(min(left,right)+1)),2**n))
        tails[f'{left}/{right}'] = float(p)
    values = list(product((False,True),repeat=3))
    assert all(((a and b) or (b and c)) == (b and (a or c)) for a,b,c in values)
    return dict(two_sided_mcnemar=tails, path_three_assignments=len(values),
                dropping_second_edge_changes=sum(((a and b) or (b and c)) != (a and b) for a,b,c in values))


if __name__ == '__main__':
    print(json.dumps(dict(ag1=count_w6(), ag2=cap_check(), literature=background_checks()),indent=2))
