#!/usr/bin/env python3
"""Independent clause-message projections, exact-prefix checks and retained lineage."""
from collections import Counter
from copy import deepcopy
from itertools import combinations, product
from pathlib import Path
import hashlib
import json
import random
import re
import statistics
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments import compare_cnf_clause_separator as s


def assignments(names):return [dict(zip(names,values)) for values in product((False,True),repeat=len(names))]


def satisfied(source,model):return all(any(model[abs(v)]==(v>0) for v in clause) for clause in source)


def semantic(out,name='semantic-audit.json'):
    counts=Counter();clauses=[[v*sign for v,sign in enumerate(signs,1) if sign] for signs in product((-1,0,1),repeat=2)]
    inputs=[[c for i,c in enumerate(clauses) if mask>>i&1] for mask in range(512)]
    clauses3=[[v*sign for v,sign in enumerate(signs,1) if sign] for signs in product((-1,0,1),repeat=3)]
    inputs += [list(rows) for n in range(4) for rows in combinations(clauses3,n)]
    rng=random.Random(846)
    for _ in range(64):
        mapping={v:rng.choice((-1,1))*w for v,w in zip((1,2,3),rng.sample(range(100,1000),3))}
        row=rng.sample(clauses3,rng.randrange(1,8));source=[[mapping[abs(v)]*(1 if v>0 else -1) for v in c] for c in row]
        inputs.append(source+source[:1]+[[1001,-1001]])
    for _ in range(128):
        n=rng.randrange(4,7);source=[]
        for _ in range(rng.randrange(1,18)):
            source.append([rng.choice((-1,1))*v for v in rng.sample(range(1,n+1),rng.randrange(1,n+1))])
        inputs.append(source)
    for source in inputs:
        truth=[a for a in assignments(sorted({abs(v) for c in source for v in c})) if satisfied(source,a)]
        proof,diag=s.e.discover(source);assert diag['syntax_covered'] and proof is not None
        got=s.e.check(source,proof);assert got['answer']==bool(truth)
        if got['model'] is not None:assert got['model'] in truth
        counts['sources']+=1
        for cap in (0,8):
            prefix,_=s.e.discover(source,work_limit=cap);got=s.e.check(source,prefix)
            if got['answer'] is not None:assert got['answer']==bool(truth)
            counts['budget_checks']+=1
        clauses,graph=s.e.prior.layout(source,Counter())
        raw=sorted({tuple(sorted(set(c))) for c in source if not any(-v in c for v in c)})
        assert list(clauses)==raw
        if () in raw:continue
        names=sorted(graph);all_models=assignments(names)
        for order in (names,list(reversed(names))):
            seps,children,buckets=s.e.prior.prepare(clauses,graph,order,Counter());rank={v:i for i,v in enumerate(order)}
            messages=[];subtrees=[]
            for i,v in enumerate(order):
                active=s.e.inputs(i,buckets,children,messages,Counter())
                message=s.e.project(s.e.partition(active,v,Counter()),Counter())
                inside={v}
                for child in children[i]:inside.update(subtrees[child])
                subtrees.append(inside)
                owned=[c for c in raw if min((abs(v) for v in c),key=rank.__getitem__) in inside]
                expected={tuple(a[w] for w in seps[i]) for a in all_models if satisfied(owned,a)}
                actual={tuple(a[w] for w in seps[i]) for a in all_models if satisfied(message,a)}
                assert actual==expected
                messages.append(message);counts['independent_message_projections']+=1
            for length in range(len(order)+1):
                candidate=dict(format=s.e.FORMAT,empty=False,order=order,messages=[[list(c) for c in m] for m in messages[:length]])
                got=s.e.check(source,candidate)
                expected=False if any(() in m for m in messages[:length]) else bool(truth) if length==len(order) else None
                assert got['answer'] is expected
                if got['answer'] is False:assert not truth
                if got['model'] is not None:assert got['model'] in truth
                counts['prefix_checks']+=1
    s.write(out/name,dict(passed=True,counts=dict(counts),scope='4008 CNFs: all 512 two-variable clause sets; 3304 three-variable sets of at most three clauses; 64 signed sparse mixtures with duplicates/tautologies; 128 random four-to-six-variable mixed-width CNFs. Complete and capped discovery, two reversed fixed orders, brute-force existential projection of every raw-clause subtree, and every message-prefix length.'))


def validate(out):
    started=time.perf_counter();p=s.load(out/'protocol.json');parent=s.bound(p['parent']);pv=s.load(s.PARENT/'validation.json')
    manifests=deepcopy(pv['parent_manifests']);pm=s.bound(p['parent_manifest'])
    manifests[p['parent_manifest']['path']]=dict(sha256=p['parent_manifest']['sha256'],artifacts_checked=len(pm['artifacts']))
    checked={};entries=0
    for path,item in manifests.items():
        assert s.sha(path)==item['sha256'],path
        artifacts=s.load(path)['artifacts'];assert len(artifacts)==item['artifacts_checked']
        for f,h in artifacts.items():
            if f not in checked:checked[f]=s.sha(f)
            assert checked[f]==h,f
        entries+=len(artifacts)
    for f,h in p['source_fingerprints'].items():assert s.sha(f)==h,f
    assert all(p['source_fingerprints'][f]==h for f,h in parent['source_fingerprints'].items())
    proof_hashes=[hashlib.sha256(b.encode()).hexdigest() for b in re.findall(r'\\begin\{proof\}.*?\\end\{proof\}',Path('paper/bounded_domain_sat_and_amortized_reasoning.tex').read_text(),re.S)]
    assert proof_hashes[:len(p['prior_proof_hashes'])]==p['prior_proof_hashes']
    publications={}
    for path in sorted(Path('publications/alphaxiv').glob('*/manifest.json')):
        artifacts=s.load(path)['artifacts']
        for f,h in artifacts.items():assert s.sha(f)==h,f
        publications[str(path)]=dict(sha256=s.sha(path),artifacts_checked=len(artifacts))
    rows=s.load(out/'panel.json');assert len(rows)==126 and rows==s.make_panel(p)
    assert [r['source'] for r in rows[:110]]==[r['source'] for r in s.bound(p['old_panel'])]
    reports={};replays={};timings={}
    for sample in s.load(out/'comparisons.json')['samples']:
        report=s.bound(sample['report']);arm=report['arm'];repeat=report['repeat']
        (reports if sample['action']=='worker' else replays)[arm,repeat]=report
        timings[sample['action'],arm,repeat]=sample['process_wall_seconds']
        assert [r['id'] for r in report['cases']]==[r['id'] for r in rows]
    summary={}
    for arm in s.ARMS:
        runs=[reports[arm,i] for i in (0,1)]
        for row,c0,c1 in zip(rows,runs[0]['cases'],runs[1]['cases']):
            for k in ('result','counts','verification_counts','diagnostic','json_bytes','gzip_bytes'):assert c0[k]==c1[k],(arm,row['id'],k)
            proof=s.read_certificate(c0['certificate']);assert proof==s.read_certificate(c1['certificate'])
            counts=Counter();reproduced,diag=s.obtain(row['source'],arm,counts)
            assert reproduced==proof and diag==c0['diagnostic'] and counts==c0['counts']
            counts=Counter();got=s.check(row['source'],proof,arm,counts)
            assert json.loads(s.encode(got))==c0['result'] and counts==c0['verification_counts']
            assert len(s.encode(proof).encode())==c0['json_bytes']
            assert Path(c0['certificate']['path']).stat().st_size==c0['gzip_bytes']
            if arm=='clause':assert diag['syntax_covered']
        for i in (0,1):
            assert replays[arm,i]['constructors_disabled']
            for c,r in zip(runs[i]['cases'],replays[arm,i]['cases']):assert c['id']==r['id'] and c['result']==r['result'] and c['verification_counts']==r['counts']
        strata={}
        for group in s.GROUPS:
            cases=[c for c in runs[0]['cases'] if c['group']==group]
            strata[group]=dict(cases=len(cases),sat=sum(c['result']['answer'] is True for c in cases),
                unsat=sum(c['result']['answer'] is False for c in cases),unknown=sum(c['result']['answer'] is None for c in cases))
        phases={k:statistics.mean(sum(c['phases'][k] for c in r['cases']) for r in runs) for k in runs[0]['cases'][0]['phases']}
        summary[arm]=dict(strata=strata,phases=phases,json_bytes=sum(c['json_bytes'] for c in runs[0]['cases']),gzip_bytes=sum(c['gzip_bytes'] for c in runs[0]['cases']),
            peak_rss_bytes=max(r['peak_rss_bytes'] for r in runs),process_wall_seconds=statistics.mean(timings['worker',arm,i] for i in (0,1)),
            cold_worker_seconds=statistics.mean(replays[arm,i]['complete_seconds'] for i in (0,1)),cold_process_seconds=statistics.mean(timings['replay',arm,i] for i in (0,1)),
            cold_peak_rss_bytes=max(replays[arm,i]['peak_rss_bytes'] for i in (0,1)))
    overlaps={}
    for a,b in zip(reports['table',0]['cases'],reports['clause',0]['cases']):
        left=s.read_certificate(a['certificate']);right=s.read_certificate(b['certificate'])
        assert (left is None)==(right is None)
        if left is not None:assert left['order']==right['order']
    for group in s.GROUPS:
        counts=Counter()
        for a,b in zip(reports['table',0]['cases'],reports['clause',0]['cases']):
            if a['group']!=group:continue
            x=a['result']['answer'];y=b['result']['answer']
            if x is not None and y is not None:assert x==y
            counts['both' if x is not None and y is not None else 'table_only' if x is not None else 'clause_only' if y is not None else 'neither']+=1
        overlaps[group]=dict(counts)
    old=s.load(s.PARENT/'boolean-0/report.json')['cases']
    for before,after in zip(old,reports['table',0]['cases']):
        assert before['id']==after['id'] and before['result']==after['result'] and before['counts']==after['counts'] and before['diagnostic']==after['diagnostic']
    semantic=s.load(out/'semantic-audit.json');assert semantic['passed'] and semantic==s.load(out/'semantic-audit-reproduced.json')
    details=[dict(id=c['id'],group=c['group'],answer=c['result']['answer'],diagnostic=c['diagnostic']) for c in reports['clause',0]['cases']]
    analysis=dict(arms=summary,overlaps=overlaps,clause_details=details,accounting=p['accounting'],limitations=p['limitations'],prior_overall_coverage_unchanged=True,
        union_is_comparison_not_measured_dispatcher=True,identical_elimination_orders_checked=True)
    s.write(out/'analysis.json',analysis)
    cp=deepcopy(parent);cp.update(parent_checkpoint=p['parent'],source_fingerprints=p['source_fingerprints'])
    cp['clause_separator']={k:s.binding(out/(k+'.json')) for k in ('protocol','panel','comparisons','analysis','semantic-audit')}
    assert all(cp[k]==v for k,v in parent.items() if k not in ('parent_checkpoint','source_fingerprints'))
    s.write(out/'checkpoint.json',cp)
    s.write(out/'validation.json',dict(passed=True,parent_manifests=manifests,prior_artifacts_unchanged=entries,unique_prior_artifacts_checked=len(checked),
        source_fingerprints=p['source_fingerprints'],publications_unchanged=publications,prior_proofs_preserved=len(p['prior_proof_hashes']),current_proofs=len(proof_hashes),
        prior_structural_union_unchanged=True,constructed_union_unchanged=True,preserved_tables=pv['preserved_tables'],complete_seconds=time.perf_counter()-started))


def manifest(out):s.write(out/'manifest.json',dict(artifacts={str(f):s.sha(f) for f in sorted(out.rglob('*')) if f.is_file() and f.name!='manifest.json'}))


if __name__=='__main__':
    action=sys.argv[1];out=Path(sys.argv[2])
    if action=='semantic':semantic(out,sys.argv[3] if len(sys.argv)>3 else 'semantic-audit.json')
    else:globals()[action](out)
