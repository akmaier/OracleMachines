#!/usr/bin/env python3
"""Exact lazy summaries, unchanged certificates and retained lineage."""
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
from experiments import compare_cnf_lazy_separator as s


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
        old,od=s.e.prior.discover(source);assert old==proof and all(diag[k]==v for k,v in od.items())
        counts['identical_default_proofs']+=1
        got=s.e.check(source,proof);assert got['answer']==bool(truth)
        if got['model'] is not None:assert got['model'] in truth
        counts['sources']+=1
        for cap in (0,8):
            prefix,pd=s.e.discover(source,work_limit=cap,state_limit=cap,conversion_limit=cap);old,od=s.e.prior.discover(source,work_limit=cap,state_limit=cap,conversion_limit=cap)
            assert prefix==old and all(pd[k]==v for k,v in od.items());got=s.e.check(source,prefix)
            if got['answer'] is not None:assert got['answer']==bool(truth)
            counts['budget_checks']+=1
        clauses,graph=s.e.prior.prior.prior.layout(source,Counter())
        raw=sorted({tuple(sorted(set(c))) for c in source if not any(-v in c for v in c)})
        assert list(clauses)==raw
        if () in raw:continue
        names=sorted(graph);all_models=assignments(names)
        for order in (names,list(reversed(names))):
            seps,children,buckets=s.e.prior.prior.prior.prepare(clauses,graph,order,Counter());rank={v:i for i,v in enumerate(order)}
            for phase in (0,1):
                messages=[];relations=[];subtrees=[]
                for i,v in enumerate(order):
                    active,debit=s.e.prior.cnf_inputs(i,buckets,children,seps,messages,Counter())
                    stats,charge=s.e.summary(i,v,buckets,children,seps,messages,Counter())
                    assert debit==charge and stats==s.e.prior.estimates(active,v,Counter())[1:]
                    counts['summary_checks']+=1
                    kind='table' if (i+phase)%2 else 'clause'
                    if kind=='table':
                        data=s.e.prior.make_table(i,order,seps,buckets,children,messages,relations,Counter())
                        relation={tuple(row) for row in data}
                    else:
                        active,_=s.e.prior.cnf_inputs(i,buckets,children,seps,messages,Counter())
                        data=[list(c) for c in s.e.prior.prior.project(s.e.prior.prior.partition(active,v,Counter()),Counter())];relation=None
                    for child in children[i]:
                        counts['interface_'+messages[child]['kind']+'_to_'+kind]+=1
                    inside={v}
                    for child in children[i]:inside.update(subtrees[child])
                    subtrees.append(inside)
                    owned=[c for c in raw if min((abs(v) for v in c),key=rank.__getitem__) in inside]
                    expected={tuple(a[w] for w in seps[i]) for a in all_models if satisfied(owned,a)}
                    actual=relation if kind=='table' else {tuple(a[w] for w in seps[i]) for a in all_models if satisfied(data,a)}
                    assert actual==expected
                    messages.append(dict(kind=kind,data=data));relations.append(relation);counts['independent_message_projections']+=1
                for length in range(len(order)+1):
                    candidate=dict(format=s.e.FORMAT,empty=False,order=order,messages=messages[:length])
                    got=s.e.check(source,candidate)
                    false=any(not m['data'] if m['kind']=='table' else [] in m['data'] for m in messages[:length])
                    expected=False if false else bool(truth) if length==len(order) else None
                    assert got['answer'] is expected
                    if got['answer'] is False:assert not truth
                    if got['model'] is not None:assert got['model'] in truth
                    counts['prefix_checks']+=1
    summary_audit(counts)
    s.write(out/name,dict(passed=True,counts=dict(counts),scope='4008 CNFs: all 512 two-variable clause sets; 3304 three-variable sets of at most three clauses; 64 signed sparse mixtures with duplicates/tautologies; 128 random four-to-six-variable mixed-width CNFs. Complete and capped discovery, two reversed fixed orders with both alternating representation phases, brute-force existential projection of every raw-clause subtree, both cross-format interfaces, and every message-prefix length. Every default/capped payload and old diagnostic matches eager discovery. Each fixed-order summary matches explicit construction. Additional exhaustive two-variable relation pairs check overlaps, scope permutations, distinct scopes and neutral pivots, with explicit-clause subsets and varied caps.'))


def summary_audit(counts):
    values=list(product((False,True),repeat=2))
    relations=[[list(r) for i,r in enumerate(values) if mask>>i&1] for mask in range(16)]
    clauses=[tuple(sorted((a*2,b*3))) for a,b in product((-1,1),repeat=2)]
    for left,right in product(relations,repeat=2):
        for shape in ('same','reverse','different','neutral'):
            seps=[[2,3],[3,2] if shape=='reverse' else [2,4] if shape=='different' else [2,3],[]]
            pivot=5 if shape=='neutral' else 2
            ms=[dict(kind='table',data=left),dict(kind='table',data=right)]
            for mask in range(16):
                buckets=[[],[],[c for i,c in enumerate(clauses) if mask>>i&1]];children=[[],[],[0,1]]
                active,debit=s.e.prior.cnf_inputs(2,buckets,children,seps,ms,Counter())
                stats,charge=s.e.summary(2,pivot,buckets,children,seps,ms,Counter())
                assert charge==debit and stats==s.e.prior.estimates(active,pivot,Counter())[1:]
                counts['synthetic_summary_checks']+=1
                for cap in (0,7,1000):
                    limits=dict(pair_limit=cap,work_limit=cap,message_limit=cap,bag_limit=cap,state_limit=cap)
                    spent=dict(work=0,storage=0,states=0)
                    old=s.e.prior.choose(active,pivot,16,spent,limits,Counter())[0]
                    assert s.e.choose(stats,16,spent,limits)==old
                    denied,c=s.e.summary(2,pivot,buckets,children,seps,ms,Counter(),cap)
                    assert c==debit and (denied is None)==(debit>cap)
                    counts['synthetic_budget_checks']+=1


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
    rows=s.load(out/'panel.json');assert len(rows)==158 and rows==s.make_panel(p)
    assert [r['source'] for r in rows[:142]]==[r['source'] for r in s.bound(p['old_panel'])]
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
            assert diag['syntax_covered']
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
    for a,b in zip(reports['eager',0]['cases'],reports['lazy',0]['cases']):
        for k in ('id','result','verification_counts','json_bytes','gzip_bytes'):assert a[k]==b[k],(a['id'],k)
        assert a['certificate']['sha256']==b['certificate']['sha256']
        assert s.read_certificate(a['certificate'])==s.read_certificate(b['certificate'])
        assert all(b['diagnostic'][k]==v for k,v in a['diagnostic'].items())
        d=b['diagnostic']
        assert d.get('conversion_units',0)==d.get('materialized_conversion_units',0)+d.get('avoided_conversion_units',0)
    old=s.load(s.PARENT/'mixed-0/report.json')['cases']
    for before,after in zip(old,reports['eager',0]['cases']):
        for k in ('id','result','counts','verification_counts','diagnostic','json_bytes','gzip_bytes'):assert before[k]==after[k],(before['id'],k)
        assert before['certificate']['sha256']==after['certificate']['sha256']
    semantic=s.load(out/'semantic-audit.json');assert semantic['passed'] and semantic==s.load(out/'semantic-audit-reproduced.json')
    details=[dict(id=c['id'],group=c['group'],answer=c['result']['answer'],diagnostic=c['diagnostic']) for c in reports['lazy',0]['cases']]
    analysis=dict(arms=summary,lazy_details=details,accounting=p['accounting'],limitations=p['limitations'],prior_overall_coverage_unchanged=True,
        identical_payloads_results_diagnostics_checked=True,identical_virtual_budgets=True,identical_check_counts=True,
        conversion_units={key:sum(c['diagnostic'].get(key,0) for c in reports['lazy',0]['cases']) for key in ('conversion_units','materialized_conversion_units','avoided_conversion_units')},
        work_counts={arm:dict(sum((Counter(c['counts']) for c in reports[arm,0]['cases']),Counter())) for arm in s.ARMS})
    s.write(out/'analysis.json',analysis)
    cp=deepcopy(parent);cp.update(parent_checkpoint=p['parent'],source_fingerprints=p['source_fingerprints'])
    cp['lazy_separator']={k:s.binding(out/(k+'.json')) for k in ('protocol','panel','comparisons','analysis','semantic-audit')}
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
