"""Reconcile saved results with the component receipts. No search or time imputation."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
R = ROOT / 'experiments/results'


def read(path, directory=R):
    f, = directory.glob(path)
    if f.suffix == '.jsonl':
        return list(map(json.loads, f.read_text().splitlines()))
    return json.loads(f.read_bytes())


def keyed(rows, key='id'):
    table = {r[key]: r for r in rows}
    assert len(table) == len(rows)
    return table


def ledger():
    ledger = read('e21-06-*/ledger.json')['rows']
    assert len(ledger) == len({(r['run'], r['call']) for r in ledger}) == 290
    receipts = {}
    for run, folder in [('D17-01','d17-01-ag1-repeats'), ('D17-02','d17-02-budget'),
                        ('S19-02','s19-02-quiet'), ('R19-02','r19-02-low-load')]:
        for row in read(folder+'/runs.jsonl'):
            pair = 'p'+str(row['pair']) if 'pair' in row else ''
            key = run, '_'.join([row['id'],pair,row['arm']])
            assert key not in receipts
            receipts[key] = row
    timed = {}
    counts = {}
    successes = {}
    fits = set()
    for r in ledger:
        key = r['run'], r['call']
        if r['credit']:
            assert r['fresh_result'] == 'accepted'
            digest = r['files']['cnf']['sha256']
            answer = 'SAT' if 'model.json' in r['files'] else 'UNSAT'
            assert successes.setdefault(digest, answer) == answer
        if key not in receipts:
            assert r['timing_method']['checker'] == 'not recorded'
            continue
        row = receipts[key]
        assert row['result'] == ('certified' if r['credit'] else 'timeout')
        cnt = counts.setdefault(r['run'], Counter())
        cnt['indexed'] += 1
        if row.get('checker_cpu') is None:
            assert not r['credit'] and r['recorded_status'] == 'timeout artifact'
            cnt['timeout'] += 1
            continue
        assert r['credit'] and row['replay'] == ('model:ok' if answer == 'SAT' else 'cert:ok')
        total = round(row.get('worker_cpu',row.get('cpu'))+row['checker_cpu'],3)
        timed['/'.join(key)] = total
        cnt['timed'] += 1
        if total <= 10:
            cnt['fits'] += 1
            fits.add(digest)
    assert set(timed) == {'/'.join(k) for k,v in receipts.items() if v.get('checker_cpu') is not None}
    assert len(successes)==218 and len(timed)==53
    assert sum(row['credit'] for row in ledger)==280
    assert sum(c['indexed'] for c in counts.values())==62
    assert sum(c['timeout'] for c in counts.values())==9
    assert sum(v<=10 for v in timed.values())==41
    return successes, fits, dict(per_run=counts, checker_cpu_missing=len(ledger)-len(timed),
                                  timed=len(timed), totals=timed, fit_calls=sum(v<=10 for v in timed.values()))


def combine(original, fits):
    by_id = keyed([r for r in read('y3-identity-join/sources.jsonl') if r['panel']=='w6'])
    by_hash = keyed(list(by_id.values()), 'byte_sha256')
    misses = keyed([r for r in read('x251-php-table/w6/run.jsonl') if r['v7k17']['result']=='timeout'])
    assert len(by_hash)==3500 and len(misses)==41
    assert all(by_id[i]['byte_sha256']==r['bytes_sha256'] for i,r in misses.items())
    def profile(files):
        inside = {h:a for h,a in files.items() if h in by_hash}
        assert all((a=='SAT') is by_hash[h]['truth'] for h,a in inside.items())
        covered = sorted(by_hash[h]['id'] for h in inside if by_hash[h]['id'] in misses)
        return dict(total=Counter(files.values()), W6=Counter(inside.values()), outside=len(files)-len(inside),
                    earlier_misses=covered)
    first = profile(original)
    assert len(first['earlier_misses'])==15
    fit_ids = sorted(by_hash[h]['id'] for h in fits)
    assert set(fit_ids) <= set(first['earlier_misses'])
    early = keyed(read('d21-05-*/index.json')['ids'])
    deposit = read('e21-01-*/index.json')
    later = keyed(deposit['k20_22_y2018'])
    sample = read('cnf-opus-dec20-c7-audit/audit.json')['original_sample_sha256_via_manifest']
    assert set(sample)==set(later)==set(early)
    assert not early['02780']['files'] and early['02780']['recorded_result']=='timeout'
    checks = read('e21-02-*/run.json')['rows']
    controls = keyed(read('r19-08-skyscrapers9/manifest.json'), 'name')
    base = {r['name']+'_'+str(r['run']):r for r in read('k20-21-r1908-fresh/run.json')['rows']}
    union = original.copy()
    additions, overlap, differences = {}, {}, {}
    for source, entries in [('k20-22-y2018',later),('k20-21',keyed(deposit['k20_21'],'tag'))]:
        replay = keyed(checks[source], 'record')
        assert set(replay)==set(entries)
        files = {}
        for tag,r in entries.items():
            f = {role:v['sha256'] for role,v in r['files'].items()}
            h = f['cnf']
            assert h == r['original_sha256'] and replay[tag]['agree']
            a = 'SAT' if 'model.json' in f else 'UNSAT'
            assert replay[tag]['verdict']==a and files.setdefault(h,a)==a
            if source=='k20-21':
                assert h==controls[r['name']]['sha256']
                assert f['model.json' if a=='SAT' else 'cert.json']==base[tag]['witness_sha256']
            else:
                assert sample[tag]==h and by_hash[h]['id']==tag
                prev = {role:v['sha256'] for role,v in early[tag]['files'].items()}
                if prev!=f:
                    differences[tag] = sorted(k for k in prev.keys()|f.keys() if prev.get(k)!=f.get(k))
        overlap[source] = len(union.keys() & files.keys())
        additions[source] = Counter(a for h,a in files.items() if h not in union)
        for h,a in files.items():
            assert union.setdefault(h,a)==a
    assert first['total']==dict(SAT=123, UNSAT=95) and first['W6']==dict(SAT=122, UNSAT=92)
    assert overlap=={'k20-22-y2018':199, 'k20-21':3}
    assert differences=={'02156':['model.json'], '02780':['cert.json','cnf']}
    assert Counter(original[h] for h in fits)==dict(SAT=7, UNSAT=5)
    assert set(first['earlier_misses'])-set(fit_ids)=={'02298','02798','02870'}
    last = profile(union)
    assert last['total']==dict(SAT=124, UNSAT=96) and last['W6']==dict(SAT=122, UNSAT=93)
    assert last['earlier_misses']==first['earlier_misses']
    return dict(first=first, fit_originals=Counter(original[h] for h in fits), fit_ids=fit_ids,
                outside_fit_set=sorted(set(first['earlier_misses'])-set(fit_ids)),
                overlap=overlap, additions=additions, union=last, sample_differences=differences)


def selected():
    remain = keyed([r for r in read('ag1-complement-ledger/ledger.jsonl') if r['role']=='complement'
                    and not (r['offline_decided'] or r['isolated_routes'] or r['portfolio_arms'])])
    rows = keyed(read('aj11-*/run.json')['rows'])
    assert len(rows)==15 and remain.keys()==rows.keys()
    hits = {}
    calls = []
    for i,r in rows.items():
        assert remain[i]['truth']==r['truth']
        for arm in ('v7k23','v7k23t','v7k25'):
            trial=r[arm]
            calls.append(trial)
            if trial['result']=='timeout':
                assert trial['answer'] is None
                continue
            assert trial['answer']==r['truth'] and trial['replay']=='cert:ok'
            hits[i,arm] = round(trial['cpu']+trial['checker_cpu'],3)
    assert hits=={('02894','v7k23'):13.586}
    data=read('z20-23-*/run.json')
    pairs=data['w2015']['pairs']
    before={(r['id'],r['arm']) for r in read('s19-02-quiet/runs.jsonl') if r.get('total_cpu',0)>10}
    assert len(pairs)==6 and before=={(r['id'],r['arm']) for r in pairs}
    rates=Counter()
    for r in pairs:
        assert r['replay']=='cert:ok' and r['answer'] is False
        costs=[r['checker_cpu']]
        if 'v4_fast' in r:
            assert r['v4_fast']['replay']=='cert:ok'
            costs.append(r['v4_fast']['checker_cpu'])
        assert r['total_fastest']==round(r['cpu']+min(costs),3)
        rates['v11']+=r['cpu']+costs[0]<=10
        rates['cheaper_observed']+=r['total_fastest']<=10
        rates['all_checks']+=r['cpu']+sum(costs)<=10
    return dict(AJ11=dict(calls=len(calls), low_load=sum(r['load']<4 for r in calls),
                         worker_hits=len(hits), combined_fits=sum(t<=10 for t in hits.values()),
                         combined_cpu_02894=hits['02894','v7k23']), Z20_23_six_pairs=rates)


def controls():
    counts = Counter()
    for scenario, reps in read('events.json',HERE)['scenarios'].items():
        assert len(reps)==3
        for rep in reps:
            events = keyed(rep['events'],'label')
            assert len({e['pid'] for e in events.values()})==len(events)
            for e in events.values():
                assert abs(e['wait4_cpu']-e['own_cpu'])<=.03+.05*max(e['wait4_cpu'],e['own_cpu'])
                counts['children']+=1
            for window in rep['intervals']:
                current=events[window['checker']]
                reaped={k for k,e in events.items() if current['start']<=e['reaped']<=current['reaped']}
                assert reaped==set(window['reaped_inside'])
                charge=sum(events[k]['wait4_cpu'] for k in reaped)
                assert abs(charge-window['delta'])<=.03+.05*max(window['delta'],charge)
                assert (len(reaped)>1)==(scenario=='overlap')
                assert window['S3']==(scenario!='overlap')
                counts['windows']+=1
                counts['overlapping_reaps']+=int(len(reaped)>1)
    pairs=read('e21-04-*/run.json')['rows']
    assert len(pairs)==229 and all(r['intact_accepted'] and r['mutant_rejected']
                                  and r['explicit'] and not r['mutant_traceback'] for r in pairs)
    counts['models']=sum(r['witness']=='model' for r in pairs)
    counts['certificates']=len(pairs)-counts['models']
    separate=read('k20-21-*/run.json')['rows']
    assert len(separate)==12 and len({r['name'] for r in separate})==4
    assert all(r['total']==round(r['cpu']+r['checker_cpu'],3)<=10 for r in separate)
    counts['separate_control_fits']=len(separate)
    return counts


def metadata():
    exposure=Counter()
    for data in read('e21-09-*/run.json')['paths'].values():
        if data['exposed']:
            exposure.update(data['affected_fields'])
    manifest=read('e21-12-*/index.json')
    paths={p for item in manifest['index'] for p in item['paths_resolve']}
    assert len(manifest['index'])==12 and all((ROOT/p).exists() for p in paths)
    p1={'V20-01','V20-15','V20-19','V20-22'}
    items=[x for x in read('d21-13-*/objects.json') if p1.intersection(x['rows'])]
    retained=read('e21-10-*/run.json')
    assert len(items)==retained['objects']
    assert sum(len(x['paths']) for x in items)==retained['paths']
    assert sum(x['n_paths'] for x in items)==retained['paths']+sum(
        x['seen']-x['listed'] for x in retained['baseline_paths_not_listed'])
    return dict(exposed=exposure, linked_paths=len(paths), priority_objects=len(items),
                listed_paths=retained['paths'], original_path_count=sum(x['n_paths'] for x in items))


def panels():
    rows=read('k20-13-*/run.json')['rows']
    assert len(keyed(rows,'sha256'))==24
    assert all(r['v7k59']['answer'] is r['truth'] is False and r['v7k59']['replay']=='cert:ok' for r in rows)
    old=sum(r['v7k23'].get('replay')=='cert:ok' for r in rows)
    other=read('k20-14-*/run.json')['rows']
    assert len(other)==24 and all(r['fires'] and not r['wrong'] for r in other)
    assert all(r['result']=='SAT' and r['model_checked'] if r['truth'] else r['result']=='declined' for r in other)
    return dict(K20_13=dict(reported=len(rows), reference=old), K20_14=Counter(r['result'] for r in other))


def compare(tree):
    for n in ('02','03','04','05','06','07','08','09'):
        path = 'e21-'+n+'-*/*.json'
        a,b = read(path),read(path,tree/'experiments/results')
        if n=='03':
            for report in (a,b):
                for ctl in report['controls'].values():
                    ctl.pop('detail',None)
        if n=='07':
            assert a['statements']==b['statements']
            continue
        if n=='09':
            assert a['paths']==b['paths']
            continue
        assert a==b, n


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    if len(sys.argv)>1:
        compare(Path(sys.argv[1]))
    original, fits, times=ledger()
    result=dict(times=times, union=combine(original,fits), selected=selected(), checks=controls(),
                metadata=metadata(), panel_receipts_only=panels())
    print(json.dumps(result,sort_keys=True,indent=2))
