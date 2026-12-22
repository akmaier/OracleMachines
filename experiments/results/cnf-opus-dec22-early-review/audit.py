"""Reconcile archived evidence. Run at repository root with Python assertions enabled."""
from collections import Counter
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
R = ROOT / 'experiments/results'
sys.path.insert(0, str(ROOT))
from experiments.claude_d21_14_deposit_portability import check


def read(pattern):
    path, = R.glob(pattern)
    if path.suffix == '.jsonl':
        return list(map(json.loads, path.read_text().splitlines()))
    return json.loads(path.read_bytes())


def keyed(rows, field):
    d = {r[field]: r for r in rows}
    assert len(d) == len(rows)
    return d


def bundle(pattern, entries, digest):
    path, = R.glob(pattern)
    blob = path.read_bytes()
    sizes = {e['sha256']:e['size'] for e in entries}
    ok, reason = check(blob, sizes, digest)
    assert ok, reason
    with tarfile.open(fileobj=io.BytesIO(blob), mode='r:gz') as f:
        data = {m.name:f.extractfile(m).read() for m in f.getmembers()}
    assert data.keys()==sizes.keys() and all(sha256(b).hexdigest()==h for h,b in data.items())
    return data


def x253():
    original = keyed(read('x253-heldout13/j3/run.jsonl'), 'id')
    calls = {(r['round'],r['id'],a):r[a] for r in read('aj5-hashseed-audit/run.jsonl')
             for a in ('v7k23r2','v7k23')}
    inventory = read('g22-01-*/inventory.jsonl')
    assert len(calls)==len(inventory)==1248
    reports = {}
    seen = set()
    for r in inventory:
        key = r['round'],r['source'],r['arm']
        assert key not in seen
        seen.add(key)
        trial = calls[key]
        assert all(r.get(k)==trial.get(k) for k in ('answer','result','replay','cpu','route'))
        assert r['source_role']['sha256_now']==original[r['source']]['sha256']
        assert not r['witness_role']['files_now']
        if trial['result']=='certified':
            assert reports.setdefault(r['source'],trial['answer']) is trial['answer']
    assert len(reports)==184
    m = read('g22-01-*/manifest.json')
    bundle('g22-01-*/focus-sources.tar.gz',m['members'],m['bundle_sha256'])
    assert all(original[r['source']]['sha256']==r['sha256'] for r in m['members'])
    d = read('g22-11-*/deposit.json')
    data = bundle('g22-11-*/bundles.tar.gz',
                  [f for r in d['entries'] for f in r['files'].values()],d['bundle_sha256'])
    checked = {}
    for entry in d['entries']:
        k = entry['source']
        assert original[k]['sha256']==entry['files']['cnf']['sha256']
        sat = entry['kind']=='model'
        with tempfile.TemporaryDirectory() as tmp:
            for f in entry['files'].values():
                assert Path(f['name']).name==f['name']
                (Path(tmp)/f['name']).write_bytes(data[f['sha256']])
            file = Path(tmp)/entry['files'][entry['kind']+'.json']['name']
            assert json.loads(file.read_bytes())['cnf_sha256']==original[k]['sha256']
            if sat:
                from verifier import verify_model
                valid, why = verify_model.verify(str(file))
                assert valid, why
            else:
                pr = subprocess.run([sys.executable,'verifier/verify_certificate_v11.py',str(file)],
                                    capture_output=True,text=True,timeout=90,check=True)
                assert pr.stdout.strip().splitlines()[-1]=='ACCEPT'
        assert (k in reports)==entry['aj5_reported'] and reports.get(k,sat) is sat
        checked[k] = sat
    new = checked.keys()-reports.keys()
    assert new=={'random3__164_15','random3__200_22','random3__200_24'}
    assert all(original[k]['truth'] is None and not checked[k] for k in new)
    assert set(checked)&set(reports)=={'random3__200_0'} and checked['random3__200_0']
    assert set(read('g22-11-*/run.json')['uncovered_ids'])==reports.keys()-checked.keys()
    rest = Counter(str(original[k]['truth']) for k in original.keys()-reports.keys()-new)
    assert rest=={'True':2,'False':12,'None':7}
    return ({original[k]['sha256']:('SAT' if sat else 'UNSAT') for k,sat in checked.items()},
            dict(replayed=checked, matched_reports=1, reports_without_deposited_witness=183,
                 neither_report_nor_deposited_witness=dict(SAT=rest['True'],UNSAT=rest['False'],unknown=rest['None'])))


def role_set(files):
    return tuple(sorted((k,v['sha256']) for k,v in files.items()))


def recount(extra):
    inv=keyed(read('f21-04-*/inventory.json')['originals'],'source')
    w6=keyed([r for r in read('y3-identity-join/sources.jsonl') if r['panel']=='w6'],'byte_sha256')
    misses={r['bytes_sha256'] for r in read('x251-php-table/w6/run.jsonl') if r['v7k17']['result']=='timeout'}
    assert len(misses)==41 and misses <= w6.keys()
    def profile(s):
        assert all(w6[h]['truth'] is (s[h]=='SAT') for h in s.keys()&w6.keys())
        return dict(total=Counter(s.values()), W6=Counter(s[h] for h in s.keys()&w6.keys()),
                    earlier_misses=Counter(s[h] for h in s.keys()&misses))
    sources = {h:o['labels'][0] for h,o in inv.items()}
    files = set()
    for h,o in inv.items():
        for t in o['trials']:
            if t['status']=='success':
                files.add(role_set(dict(t['witnesses'],cnf={'sha256':h})))
    assert len(sources)==220 and len(files)==238
    before=profile(sources)
    later=read('g22-02-*/manifest.json')['calls']
    ref={(r['run'],r['tag']):role_set(r['files']) for r in read('f21-06-*/run.json')['rows']}
    assert all(ref[t['run'],t['call']]==role_set(t['files']) for t in later)
    for t in later:
        if t['cls']=='success':
            files.add(role_set(t['files']))
    z=read('g22-06-*/run.json')['rows']
    assert len(z)==21
    for t in z:
        roles=tuple(sorted(t['role_set'].items()))
        assert roles in files and ref['Z20-23/'+t['scenario'],t['call']]==roles
        assert all(roles[:i]+roles[i+1:] not in files for i in range(len(roles)))
    old={(r['source_tag'],r['arm']):r for r in read('f21-11-*/run.json')['k20_13']}
    panel=read('g22-04-*/manifest.json')['calls']
    for r in panel:
        prev=old[r['source_tag'],r['arm']]
        assert r['source']['sha256']==prev['source_sha256']==r['files']['cnf']['sha256']
        assert all(r['files'][k]['sha256'].startswith(v) for k,v in prev['witness'].items())
    for name,rows in [('02',later),('04',panel)]:
        checklog=read('g22-'+name+'-*/clone.json')['calls']
        assert set(checklog)=={r['call'] for r in rows}
        for v in checklog.values():
            primary=v if name=='04' else v['verify_certificate_v11']
            assert primary==dict(rc=0,out='ACCEPT')
            if 'verify_certificate_v4_fast' in v:
                fast=v['verify_certificate_v4_fast']
                assert fast['rc']==0 and json.loads(fast['out'])==dict(total=1,failed=0)
    def add(rows):
        hashes={r['files']['cnf']['sha256'] for r in rows}
        assert all(sources.setdefault(h,'UNSAT')=='UNSAT' for h in hashes)
        return len(hashes)
    assert add([t for t in later if t['cls']=='success'])==2
    assert add(panel)==29 and len(panel)==41
    assert extra.keys().isdisjoint(sources)
    sources.update(extra)
    credited=profile(sources)
    assert credited['total']=={'SAT':125,'UNSAT':130} and credited['W6']=={'SAT':122,'UNSAT':94}
    assert credited['earlier_misses']=={'SAT':7,'UNSAT':9}
    present=set(sources)
    assert add([t for t in later if t['cls']!='success'])==3
    late=sorted(w6[h]['id'] for h in sources.keys()-present)
    assert late==['02498','02902']
    fit={r['source'] for r in read('g22-10-*/run.json')['rows'] if r['w6_id']}
    assert len(fit)==12 and fit<=misses&present
    no_fit=sorted(w6[h]['id'] for h in (misses & present) - fit)
    assert no_fit==['02298','02798','02870','02894']
    call=keyed(read('aj11-*/run.json')['rows'],'id')['02894']['v7k23']
    assert call['replay']=='cert:ok' and (call['cpu'],call['checker_cpu'])==(9.771,3.815)
    remaining=Counter('SAT' if w6[h]['truth'] else 'UNSAT' for h in misses-sources.keys())
    assert remaining=={'SAT':9,'UNSAT':14}
    return dict(previous=before, excluding_timeout_only=credited, including_timeout_only=profile(sources),
                timeout_only=late, Z20_23_links=len(z), K20_13_originals=29,
                earlier_misses_without_fit=no_fit, earlier_misses_fitting=len(fit),
                earlier_misses_without_evidence=remaining)


def portable():
    deps=read('g22-03-*/deps.json')
    groups=read('g22-03-*/joint.json')
    for f in deps['required']+deps['merely_read']:
        assert sha256((ROOT/f['path']).read_bytes()).hexdigest()==f['sha256']
    listed={x['path'] for x in deps['merely_read']}
    selected=set(groups['minimal_portable_set'])
    assert len(selected)==31 and len(deps['required'])==29
    assert {x['path'] for x in deps['required']} <= selected
    required,optional=[],[]
    for g in groups['groups']:
        for p in g['files']:
            assert sha256(gzip.decompress((ROOT/p).read_bytes())).hexdigest()==g['content_sha256']
            listed.remove(p)
        if g['removing_the_group']['ok']:
            assert not selected.intersection(g['files'])
            optional.append(len(g['files']))
        else:
            assert len(selected.intersection(g['files']))==1
            required.append(len(g['files']))
    assert not listed and required==[2,2] and sorted(optional)==[1,1,1,1,1,3]
    return dict(individually_required=29, interchangeable_pair_sizes=required, optional_group_sizes=sorted(optional))


def binding():
    fits={(r['run'],r['call']) for r in read('f21-01-*/run.json')['rows'] if r['fit']}
    controls={f"{r['name']}_{r['run']}":r for r in read('k20-21-*/run.json')['rows']}
    index=keyed(read('e21-01-*/index.json')['k20_21'],'tag')
    assert len(fits)==41 and len(controls)==12 and controls.keys()==index.keys()
    tally=Counter()
    originals={}
    by_label={}
    with tarfile.open(R/'e21-01-timer-deposit/k20-21.tar.gz') as arc:
        for o in read('f21-04-*/inventory.json')['originals']:
            h=o['source']
            for t in o['trials']:
                call=t['call']
                key=t['run'],call
                files=t['witnesses']
                if key in fits:
                    fits.remove(key)
                    assert t['deposit']=='D20' and files
                    assert all('after the call' in v['first_measured'] for v in files.values())
                    category='after'
                elif t['deposit']=='K20-21':
                    c=controls.pop(call)
                    assert c['total']<=10 and c['fits_10s'] and index[call]['original_sha256']==h
                    assert role_set(index[call]['files'])==role_set(dict(files,cnf={'sha256':h}))
                    role='model.json' if c['truth'] else 'cert.json'
                    digest=c['witness_sha256']
                    assert files[role]['sha256']==digest
                    raw=arc.extractfile(digest).read()
                    assert sha256(raw).hexdigest()==digest
                    if c['truth']:
                        assert set(files)=={role}
                        category='all'
                    else:
                        assert set(files)=={role,'rup'}
                        assert b'.rup' in raw and files['rup']['sha256'].encode() not in raw
                        assert 'after the call' in files['rup']['first_measured']
                        category='json_only'
                else:
                    continue
                assert t['status']=='success'
                tally[category]+=1
                assert originals.setdefault(h,category)==category
                by_label[h]=t['label']
    assert not fits and not controls
    assert tally=={'all':6,'json_only':6,'after':41}
    assert Counter(originals.values())=={'all':2,'json_only':2,'after':12}
    g=read('g22-10-*/run.json')
    assert {r['source']:r['label'] for r in g['rows']}==by_label
    assert g['summary']['originals_with_execution_bound_trial_anywhere']==4
    return dict(trials=tally, originals=Counter(originals.values()), labels=Counter(by_label.values()))


def receipts():
    out={}
    for panel,arm in [('x255','v7k22c'),('x259','v7k22d')]:
        rows=read(panel+'-*/panels.jsonl')
        cells={}
        for r in rows:
            cell=cells.setdefault((r['set'],r['id']),{})
            assert r['run'] not in cell
            cell[r['run']]=tuple(r[k]['result']=='certified' for k in (arm,'v7k22g'))
        assert len(cells)==270
        counts=Counter()
        for cell in cells.values():
            a,b=cell['']
            assert set(cell)==({''} if a==b else {'','_r0','_r1'})
            name='both' if a and b else 'candidate' if a else 'reference' if b else 'neither'
            counts[name if len(set(cell.values()))==1 else 'inconsistent']+=1
        out[panel]=counts
    assert out['x255']==dict(both=176,neither=90,candidate=3,inconsistent=1)
    assert out['x259']==dict(both=147,neither=93,candidate=3,reference=27)
    rows=keyed(read('x255-*/w6/run.jsonl'),'id')
    w6=keyed([r for r in read('y3-identity-join/sources.jsonl') if r['panel']=='w6'],'id')
    assert rows.keys()==w6.keys()
    for k,r in rows.items():
        assert r['bytes_sha256']==w6[k]['byte_sha256'] and r['truth'] is w6[k]['truth']
        for a in ('v7k18a','v7k17'):
            if r[a]['result']=='certified':
                assert r[a]['answer'] is r['truth']
    for strict in (False,True):
        a,b=[{i for i,r in rows.items() if r[k]['result']=='certified' and
              (not strict or r[k]['cpu']<=10)} for k in ('v7k18a','v7k17')]
        assert len(a)==3470 and b-a=={'02798','02804'} and a-b==({'02535'} if strict else set())
        out['W6_strict_worker' if strict else 'W6_reported']=dict(
            candidate=len(a),reference=len(b),both=len(a&b),union=len(a|b),
            neither=Counter('SAT' if rows[k]['truth'] else 'UNSAT' for k in rows.keys()-(a|b)))
    idx=read('g22-12-*/index.json')['index']
    assert len(idx)==12 and all(row['command'] for row in idx)
    paths=[k for row in idx for k in row['paths_resolve']]
    assert all((ROOT/p).exists() for p in paths)
    out['index_paths']=len(paths)
    return out


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    extra, aj5=x253()
    print(json.dumps(dict(X253=aj5, archives=recount(extra), portable=portable(),
                          binding=binding(), receipts=receipts()),indent=2,sort_keys=True))
