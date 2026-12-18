"""Recount archived comparisons and identify every AS10-eligible AR6 source."""
import hashlib
from fractions import Fraction
from itertools import product
import json

from replay import RESULTS, decisions, rows, selected
from experiments import claude_ak11_route_audit as ak11


def inventory():
    ar6, as10, counts = selected()
    census = {}
    manifest_rows = {}
    for family in {row['family'] for row in rows('ar6-v7k24')} - {'AK11'}:
        paths = list(RESULTS.glob(f'{family.lower()}-*/manifest.json'))
        assert len(paths) == 1, (family, paths)
        manifest_rows[family] = {r['name']: r for r in json.loads(paths[0].read_bytes())}
    random_rows = {}
    for r in ak11.sources():
        if r['kind']=='random':
            data = r['raw']
            digest = hashlib.sha256(data).hexdigest()
            hdr = next(line.split() for line in data.splitlines() if line.startswith(b'p cnf '))
            random_rows[digest[:16]] = dict(sha256=digest, clauses=int(hdr[3]), truth=r['truth'])
    manifest_rows['AK11'] = random_rows
    for row in rows('ar6-v7k24'):
        if row['run']:
            continue
        meta = manifest_rows[row['family']][row['name']]
        assert meta['sha256'][:16]==row['name'] and meta['truth']==row['truth']
        n = meta['clauses'] if 'clauses' in meta else meta['n_clauses']
        census[meta['sha256']] = n
    assert len(census)==134
    large = {h:n for h,n in sorted(census.items()) if n > 100_000}
    assert {h[:16] for h in large}==as10-{'magic6'}
    fixed = json.loads((RESULTS/'aq8-magic-lux/run.json').read_bytes())
    assert fixed['source'] not in {h[:16] for h in census}
    for r in rows('as10-up-front-100k'):
        expected = fixed['clauses'] if r['name']=='magic6' else manifest_count(large,r['name'])
        assert expected==r['up']['clauses'] and expected>100_000
    history = {}
    first_run = {outcome: {'SAT':0,'UNSAT':0} for outcome in ('union','remainder')}
    for r in rows('ar6-v7k24'):
        b, c = decisions(r, ('v7k23','v7k24'))
        if not r['run']:
            group = first_run['union' if b or c else 'remainder']
            group['SAT' if r['truth'] else 'UNSAT'] += 1
        if r['name'] in ar6:
            history.setdefault(r['name'],[]).append(dict(run=r['run'] or 'first',
                arm_order=[k for k in r if k in ('v7k23','v7k24')], baseline=b, candidate=c))
    return dict(counts, ar6_difference_history=history, ar6_unrepeated=len(census)-len(history),
                ar6_first_by_truth=first_run, sources=len(census), over_threshold=large, extra_aq8=fixed['source'],
                extra_aq8_clauses=fixed['clauses'], ar6_retimed=sorted(ar6))


def manifest_count(large, label):
    return next(count for h,count in large.items() if h.startswith(label))


def exact_control():
    feasible = []
    for bits in product((0,1), repeat=3):
        mass = sum(a*b for a,b in zip(bits,(1,2,4)))
        if mass <= Fraction(3,2):
            feasible.append(bits)
    assert feasible==[(0,0,0),(1,0,0)]
    excess = 7-Fraction(3,2)
    return dict(feasible=feasible, minimum_objective=-max(a+4*b+16*c for a,b,c in feasible),
                excess=str(excess),scaled_excess_at_23=str(excess/2**23))


if __name__=='__main__':
    print(json.dumps(dict(ledger=inventory(),literature=exact_control()),indent=2))
