#!/usr/bin/env python3
"""Deferred exact proposals versus eager mixed separator discovery."""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import gzip
import json
import hashlib
import random
import re
import subprocess
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments import cnf_lazy_separator as e
from experiments import compare_cnf_mixed_separator as previous

PARENT=Path('experiments/results/cnf-mixed-separator')
FILES=('experiments/cnf_lazy_separator.py','experiments/compare_cnf_lazy_separator.py',
       'experiments/validate_cnf_lazy_separator.py','solver/test_cnf_lazy_separator.py')
sha,load,encode,write,binding,bound,rss=(previous.sha,previous.load,previous.encode,previous.write,previous.binding,previous.bound,previous.rss)
ARMS=('eager','lazy')
GROUPS=('external','regression','exposed-controls','exposed-interface-controls','exposed-boolean-controls','exposed-clause-controls','exposed-mixed-controls','fresh-controls')


def freeze(out):
    out.mkdir(exist_ok=True);assert not (out/'protocol.json').exists()
    parent=load(PARENT/'checkpoint.json');sources={**parent['source_fingerprints'],**{f:sha(f) for f in FILES}}
    for f,h in sources.items():assert sha(f)==h,f
    write(out/'protocol.json',dict(parent=binding(PARENT/'checkpoint.json'),parent_manifest=binding(PARENT/'manifest.json'),
        old_panel=binding(PARENT/'panel.json'),source_fingerprints=sources,seed=2026112921,sizes=[10,12,14,16],
        shapes=['disjoint','bridge','shared','conflict'],wide_variables=32,orders=[list(ARMS),list(reversed(ARMS))],
        limits=dict(states=e.STATE_LIMIT,bag_states=e.BAG_LIMIT,order_pair_tests=e.ORDER_LIMIT,
                    clause_work=e.WORK_LIMIT,clause_pairs=e.PAIR_LIMIT,clause_retained_units=e.MESSAGE_LIMIT,conversion_units=e.CONVERSION_LIMIT),
        prior_proof_hashes=[hashlib.sha256(b.encode()).hexdigest() for b in re.findall(r'\\begin\{proof\}.*?\\end\{proof\}',Path('paper/bounded_domain_sat_and_amortized_reasoning.tex').read_text(),re.S)],
        scope='All 142 preceding cases remain exposed. Sixteen generated mixtures follow source/protocol freeze: independent random 3-CNF cores of 10,12,14,16 variables at four clauses per variable, each combined with a 32-variable wide clause, disjoint, bridged, with four shared interfaces, or with an inconsistent parity cycle. Signed sparse renaming, clause/literal shuffling, no labels supplied to discovery and no outcome filtering. Designed controls, not an external representative sample.',
        accounting='Two opposite-order fresh construction trials and four constructor-disabled process-cold replays. Same source, caps, exact decisions, virtual conversion debits and proof payloads required. Discovery includes internal checking and lazy summary work; extra checking, persistence, RSS and startup measured separately. Physical conversion units are counted separately from virtual budget debits. No OS cache flush. Earlier acquisition/storage, panel generation and independent audits are additional costs.',
        limitations='A constructor optimization only: the original budget is still debited even for unmaterialized proposals. Counting live-row intersections is charged. No new coverage, reclaimed-budget result, cross-edit cache, production default or efficient unrestricted-SAT claim. The identical checker still materializes accepted clause interfaces.'))



def make_panel(p):
    rows=[{**r,'group':'exposed-mixed-controls' if r['group']=='fresh-controls' else r['group']} for r in bound(p['old_panel'])]
    rng=random.Random(p['seed']);n=p['wide_variables']
    for k in p['sizes']:
        for shape in p['shapes']:
            source=[[rng.choice((-1,1))*v for v in rng.sample(range(1,k+1),3)] for _ in range(4*k)]
            source += [list(range(k+1,k+n+1))]
            if shape in ('bridge','conflict'):source += [[-k-1,1]]
            if shape=='shared':source += [[-k-1-i,1+i] for i in range(4)]
            if shape=='conflict':
                source += [c for v in range(1,k) for c in ([-v,v+1],[v,-v-1])]+[[k,1],[-k,-1]]
            names=rng.sample(range(100001,10000000),n+k)
            mapping={v:rng.choice((-1,1))*names[v-1] for v in range(1,n+k+1)}
            source=[[mapping[abs(v)]*(1 if v>0 else -1) for v in c] for c in source]
            for c in source:rng.shuffle(c)
            rng.shuffle(source)
            rows.append(dict(id=f'lazy-fresh-{k}-{shape}',group='fresh-controls',shape=shape,source=source))
    return rows


def panel(out):
    assert not (out/'panel.json').exists();write(out/'panel.json',make_panel(load(out/'protocol.json')))


def obtain(source,arm,counts):return (e.discover if arm=='lazy' else e.prior.discover)(source,counts)


def check(source,proof,arm,counts):
    return dict(answer=None,model=None) if proof is None else e.check(source,proof,counts)


def worker(out,arm,repeat):
    started=time.perf_counter();p=load(out/'protocol.json')
    for f in FILES:assert sha(f)==p['source_fingerprints'][f],f
    rows=load(out/'panel.json');directory=out/f'{arm}-{repeat}';directory.mkdir();cases=[]
    for row in rows:
        counts=Counter();start=time.perf_counter();proof,diag=obtain(row['source'],arm,counts);discovery=time.perf_counter()-start
        verification_counts=Counter();start=time.perf_counter();result=check(row['source'],proof,arm,verification_counts);verification=time.perf_counter()-start
        start=time.perf_counter();data=encode(proof).encode();encoding=time.perf_counter()-start
        start=time.perf_counter();compressed=gzip.compress(data,mtime=0);compression=time.perf_counter()-start
        path=directory/(row['id']+'.json.gz');start=time.perf_counter();path.write_bytes(compressed);writing=time.perf_counter()-start
        cases.append(dict(id=row['id'],group=row['group'],result=result,diagnostic=diag,counts=dict(counts),verification_counts=dict(verification_counts),
            certificate=binding(path),json_bytes=len(data),gzip_bytes=len(compressed),
            phases=dict(discovery_seconds=discovery,verification_seconds=verification,encoding_seconds=encoding,compression_seconds=compression,write_seconds=writing)))
    write(directory/'report.json',dict(arm=arm,repeat=repeat,cases=cases,complete_seconds=time.perf_counter()-started,peak_rss_bytes=rss()))


read_certificate=previous.read_certificate


def replay(out,arm,repeat):
    started=time.perf_counter();rows=load(out/'panel.json');report=load(out/f'{arm}-{repeat}'/'report.json');cases=[]
    with patch.object(e,'discover',side_effect=AssertionError),patch.object(e,'summary',side_effect=AssertionError), \
         patch.object(e,'choose',side_effect=AssertionError),patch.object(e.prior,'discover',side_effect=AssertionError), \
         patch.object(e.prior,'choose',side_effect=AssertionError),patch.object(e.prior,'make_table',side_effect=AssertionError), \
         patch.object(e.prior.prior,'discover',side_effect=AssertionError),patch.object(e.prior.prior,'project',side_effect=AssertionError), \
         patch.object(e.prior.prior.prior,'discover',side_effect=AssertionError),patch.object(e.prior.prior.prior,'make_table',side_effect=AssertionError), \
         patch.object(e.prior.prior.prior.prior,'min_fill',side_effect=AssertionError):
        for row,c in zip(rows,report['cases']):
            assert row['id']==c['id'];start=time.perf_counter();proof=read_certificate(c['certificate']);reading=time.perf_counter()-start
            counts=Counter();start=time.perf_counter();result=check(row['source'],proof,arm,counts);checking=time.perf_counter()-start
            assert json.loads(encode(result))==c['result'] and counts==c['verification_counts']
            cases.append(dict(id=row['id'],result=result,counts=dict(counts),read_seconds=reading,verification_seconds=checking))
    write(out/f'replay-{arm}-{repeat}.json',dict(arm=arm,repeat=repeat,cases=cases,constructors_disabled=True,complete_seconds=time.perf_counter()-started,peak_rss_bytes=rss()))


def run(out):
    samples=[]
    for action in ('worker','replay'):
        for repeat,order in enumerate(load(out/'protocol.json')['orders']):
            for arm in order:
                start=time.perf_counter();subprocess.run([sys.executable,__file__,action,str(out),arm,str(repeat)],check=True)
                path=out/f'{arm}-{repeat}'/'report.json' if action=='worker' else out/f'replay-{arm}-{repeat}.json'
                samples.append(dict(action=action,report=binding(path),process_wall_seconds=time.perf_counter()-start))
                print(action,arm,repeat,flush=True)
    write(out/'comparisons.json',dict(samples=samples))


if __name__=='__main__':
    action=sys.argv[1];out=Path(sys.argv[2])
    if action in ('worker','replay'):globals()[action](out,sys.argv[3],int(sys.argv[4]))
    else:globals()[action](out)
