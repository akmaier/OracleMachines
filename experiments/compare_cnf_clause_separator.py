#!/usr/bin/env python3
"""Truth-table versus clause separator messages, using the same elimination planner."""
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
from experiments import cnf_clause_separator as e
from experiments import compare_cnf_boolean_separator as previous

PARENT=Path('experiments/results/cnf-boolean-separator')
FILES=('experiments/cnf_clause_separator.py','experiments/compare_cnf_clause_separator.py',
       'experiments/validate_cnf_clause_separator.py','solver/test_cnf_clause_separator.py')
sha,load,encode,write,binding,bound,rss=(previous.sha,previous.load,previous.encode,previous.write,previous.binding,previous.bound,previous.rss)
ARMS=('table','clause')
GROUPS=('external','regression','exposed-controls','exposed-interface-controls','exposed-boolean-controls','fresh-controls')


def freeze(out):
    out.mkdir(exist_ok=True);assert not (out/'protocol.json').exists()
    parent=load(PARENT/'checkpoint.json');sources={**parent['source_fingerprints'],**{f:sha(f) for f in FILES}}
    for f,h in sources.items():assert sha(f)==h,f
    write(out/'protocol.json',dict(parent=binding(PARENT/'checkpoint.json'),parent_manifest=binding(PARENT/'manifest.json'),
        old_panel=binding(PARENT/'panel.json'),source_fingerprints=sources,seed=2026112919,sizes=[12,24,36,48],
        shapes=['wide-pair','wide-refutation','window-edit','random-3cnf'],orders=[list(ARMS),list(reversed(ARMS))],
        limits=dict(table_states=e.prior.STATE_LIMIT,table_bag_states=e.prior.BAG_LIMIT,order_pair_tests=e.ORDER_LIMIT,
                    clause_work=e.WORK_LIMIT,clause_pairs_per_message=e.PAIR_LIMIT,clause_retained_units=e.MESSAGE_LIMIT),
        prior_proof_hashes=[hashlib.sha256(b.encode()).hexdigest() for b in re.findall(r'\\begin\{proof\}.*?\\end\{proof\}',Path('paper/bounded_domain_sat_and_amortized_reasoning.tex').read_text(),re.S)],
        scope='All 110 prior cases remain exposed. Sixteen signed sparse controls generated only after scientific-source/protocol freeze, without outcome filtering: paired wide clauses, unit-refuted wide pairs, window clauses with a positive wide edit, and unconditioned random 3-CNF at four clauses per variable. Same min-fill planner and ordering cap; designed controls, not a representative SAT distribution.',
        accounting='Two opposite-order fresh construction processes per arm and four constructor-disabled fresh replay processes. Discovery includes internal checking. Extra checking, encoding/gzip/write, ordering, width, reserved resolution work, retained clauses/literals, RSS and process startup charged separately. No presolver, fallback or labels. No OS cache flush. Earlier acquisition/storage, panel generation and independent audits are additional. Symbolic and table caps are different work units, not matched CPU budgets.',
        limitations='Standard exact existential resolution changes only message representation, not full Boolean semantics. Clause growth can be exponential. Graph construction and min-fill are inherited and can stop even on trivial wide clauses. Clause budgets conservatively reserve all cross-pair output including tautologies/duplicates before construction. Verification checks all pairs independently. No general speedup, cross-edit cache, production dispatcher or polynomial unrestricted-SAT claim.'))


def make_panel(p):
    rows=[{**r,'group':'exposed-boolean-controls' if r['group']=='fresh-controls' else r['group']} for r in bound(p['old_panel'])]
    rng=random.Random(p['seed'])
    for n in p['sizes']:
        for shape in p['shapes']:
            if shape in ('wide-pair','wide-refutation'):
                source=[[1]+list(range(2,n+1)),[-1]+list(range(2,n+1))]
                if shape=='wide-refutation':source += [[-v] for v in range(2,n+1)]
            elif shape=='window-edit':
                source=[[rng.choice((-1,1))*v for v in range(i,i+4)] for i in range(1,n-2) for _ in range(2)]
                source += [list(range(1,n+1)),[1],[2]]
            else:
                source=[[rng.choice((-1,1))*v for v in rng.sample(range(1,n+1),3)] for _ in range(4*n)]
            names=rng.sample(range(100001,10000000),n)
            mapping={v:rng.choice((-1,1))*names[v-1] for v in range(1,n+1)}
            source=[[mapping[abs(v)]*(1 if v>0 else -1) for v in c] for c in source]
            for c in source:rng.shuffle(c)
            rng.shuffle(source)
            rows.append(dict(id=f'clause-fresh-{n}-{shape}',group='fresh-controls',shape=shape,source=source))
    return rows

def panel(out):
    assert not (out/'panel.json').exists();write(out/'panel.json',make_panel(load(out/'protocol.json')))


def obtain(source,arm,counts):return (e.discover if arm=='clause' else e.prior.discover)(source,counts)


def check(source,proof,arm,counts):
    if proof is None:return dict(answer=None,model=None)
    return (e.check if arm=='clause' else e.prior.check)(source,proof,counts)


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
    with patch.object(e,'discover',side_effect=AssertionError),patch.object(e,'project',side_effect=AssertionError), \
         patch.object(e,'partition',side_effect=AssertionError),patch.object(e.prior,'discover',side_effect=AssertionError), \
         patch.object(e.prior.prior,'min_fill',side_effect=AssertionError),patch.object(e.prior,'make_table',side_effect=AssertionError):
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
