"""Audit archived receipts and file identities only. No solver or search."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
R = ROOT / 'experiments/results'


def read(pattern):
    path, = R.glob(pattern)
    if path.suffix == '.jsonl':
        return list(map(json.loads, path.read_text().splitlines()))
    return json.loads(path.read_bytes())


def keyed(rows, key):
    result = {r[key]: r for r in rows}
    assert len(result) == len(rows)
    return result


def compare(tree):
    for n in ('01', '02', '03', '04', '05', '07', '09', '10'):
        for f in R.glob('f21-' + n + '-*/*.json'):
            a = json.loads(f.read_bytes())
            b = json.loads((tree / f.relative_to(ROOT)).read_bytes())
            if f.name == 'clone.json':
                assert b.pop('head') == 'd0cc5076b'
                a.pop('head')
            assert a == b, f
    path = R / 'e21-02-timer-validate/run.json'
    assert path.read_bytes() == (tree / path.relative_to(ROOT)).read_bytes()


def receipt_partition():
    src = keyed(read('x253-heldout13/j3/run.jsonl'), 'id')
    ids = {x['sha256'] for x in src.values()}
    assert len(ids) == len(src) == 208
    w6 = {r['byte_sha256'] for r in read('y3-identity-join/sources.jsonl') if r['panel']=='w6'}
    assert ids.isdisjoint(w6) and ids.isdisjoint(x['source'] for x in read('f21-04-*/inventory.json')['originals'])
    rows = read('aj5-hashseed-audit/run.jsonl')
    assert len(rows) == 624
    arms = ('v7k23r2', 'v7k23')
    outcomes = defaultdict(set)
    costs = []
    unlabelled = 0
    partitions = []
    for rnd in range(3):
        table = keyed([r for r in rows if r['round']==rnd], 'id')
        assert table.keys() == src.keys()
        groups = defaultdict(Counter)
        for k,r in table.items():
            assert r['truth'] is src[k]['truth']
            answered = []
            for arm in arms:
                c = r[arm]
                assert 'checker_cpu' not in c
                outcomes[k,arm].add((c['result'], c['answer'], c['route']))
                if c['result'] == 'timeout':
                    assert c['answer'] is None and not c.get('replay')
                    continue
                assert c['result']=='certified' and type(c['answer']) is bool
                assert c['replay'] == ('model:ok' if c['answer'] else 'cert:ok')
                assert r['truth'] is None or c['answer'] is r['truth']
                unlabelled += r['truth'] is None
                answered.append(arm)
                if c['cpu'] > 10:
                    costs.append([rnd, k, arm, c['cpu']])
            assert len({r[a]['answer'] for a in answered}) <= 1
            label = r[answered[0]]['answer'] if answered else r['truth']
            group = 'both' if len(answered)==2 else (answered[0]+'_only' if answered else 'neither')
            groups[group][{True:'SAT', False:'UNSAT', None:'unlabelled'}[label]] += 1
        partitions.append(dict(groups))
    assert all(len(s)==1 for s in outcomes.values())
    assert partitions[0] == partitions[1] == partitions[2]
    assert partitions[0] == {'both':{'SAT':79, 'UNSAT':102},'v7k23_only':{'SAT':1},
                             'v7k23r2_only':{'UNSAT':2},'neither':{'SAT':2, 'UNSAT':12, 'unlabelled':10}}
    assert unlabelled == 234 and costs == [[2,'wphp__sinz_3_116','v7k23r2',10.002]]
    return dict(per_round=partitions[0], calls=len(rows)*2, rounds=3, worker_over_10s_among_completions=costs,
                completions_without_prior_label=unlabelled, checker_readings=0, matched_W6=0)


def archives():
    earlier = read('cnf-opus-dec21-evening-review/audit.json')
    inv = keyed(read('f21-04-*/inventory.json')['originals'], 'source')
    w6 = {r['byte_sha256']:r['id'] for r in read('y3-identity-join/sources.jsonl') if r['panel']=='w6'}
    report = read('f21-10-*/run.json')
    kt = {(x['name']+'_'+str(x['run'])):x for x in read('k20-21-*/run.json')['rows']}
    exposed = keyed(read('k20-22-*/run.json')['y2018']['rows'], 'id')
    assert len(kt) == 12 and len(exposed) == 200
    totals = earlier['times']['totals']
    seen, fits, files = set(), set(), set()
    counts = Counter()
    for h,o in inv.items():
        assert w6.get(h) == o['w6_id'] and len(o['labels'])==1
        for t in o['trials']:
            dep, run, tag = t['deposit'], t['run'], t['call']
            key = (run,tag)
            assert key not in seen
            seen.add(key)
            if t['status'] != 'success':
                counts[t['status']] += 1
                continue
            assert t['label']==o['labels'][0]
            files.add((h,tuple(sorted((k,v['sha256']) for k,v in t['witnesses'].items()))))
            if dep=='K20-22':
                x = exposed[tag]
                counts['threaded'] += 1
                assert x['result']=='certified' and x['checker_cpu'] is not None
                continue
            if dep=='K20-21':
                x = kt[tag]
                assert x['result']=='certified' and x['witness_sha256'] in {v['sha256'] for v in t['witnesses'].values()}
                total = round(x['cpu']+x['checker_cpu'],3)
            else:
                total = totals.get(run+'/'+tag)
            if total is None:
                counts['unmeasured'] += 1
            elif total > 10:
                counts['over'] += 1
            else:
                counts['fit'] += 1
                fits.add(h)
    assert len(seen)==sum(counts.values())==502
    assert counts==dict(fit=53, over=12, threaded=200, unmeasured=227,
                        **{'timeout artifact':9, 'timeout, no file':1})
    by_panel = {name:Counter(inv[h]['labels'][0] for h in fits if (h in w6)==inside)
                for name,inside in [('W6',True), ('outside',False)]}
    assert by_panel=={'W6':dict(SAT=7,UNSAT=5),'outside':dict(SAT=2,UNSAT=2)}
    assert sorted(w6[h] for h in fits if h in w6)==earlier['union']['fit_ids']
    assert report['combined_fit_originals']['n']==len(fits)==16
    cross = Counter()
    unmatched = []
    for r in read('f21-06-*/run.json')['rows']:
        if r['result']!='certified':
            continue
        f = r['files']
        key = f['cnf']['sha256'], tuple(sorted((k,v['sha256']) for k,v in f.items() if k!='cnf'))
        if key in files:
            cross[r['run']] += 1
        else:
            unmatched.append(r['tag'])
    assert cross=={'Z20-23/W20-15':6,'Z20-23/W20-16':12} and len(unmatched)==4
    return dict(calls=counts, original_fits=by_panel, later_success_matching_files=cross,
                later_success_no_bundle=sorted(unmatched))


def metadata():
    deps=read('f21-09-*/deps.json')['deps']
    assert len(deps)==31 and all(sha256((ROOT/p).read_bytes()).hexdigest()==v for p,v in deps.items())
    control=R / 'e21-11-offline-check/expected.json'
    assert str(control.relative_to(ROOT)) not in deps
    extra=sorted(str(p.relative_to(ROOT)) for p in (R/'cnf-opus-dec17-review/evidence').glob('*.gz')
                 if str(p.relative_to(ROOT)) not in deps)
    assert len(extra)==10
    manifest=read('f21-12-*/index.json')
    paths={p for item in manifest['index'] for p in item['paths_resolve']}
    assert len(paths)==36 and all((ROOT/p).exists() for p in paths)
    records=read('f21-11-*/run.json')['k20_13']
    tags=[r for r in records if r['recorded']=='certified']
    assert len(tags)==41 and all(r['recheck']=='ok' and len(r['witness']['cert.json'])==16 for r in tags)
    base={o['sha256']:o for o in read('d21-13-*/objects.json')
          if {'V20-01','V20-15','V20-19','V20-22'}.intersection(o['rows'])}
    claimed=keyed(read('f21-08-*/run.json')['objects'],'sha256')
    all_names=set()
    for h,o in base.items():
        names=o['paths']+claimed.get(h,{}).get('recovered_paths',[])
        assert len(names)==len(set(names))==o['n_paths'] and all_names.isdisjoint(names)
        all_names.update(names)
    assert len(all_names)==680
    return dict(expected_json_sha256=sha256(control.read_bytes()).hexdigest(), additional_gzip_paths=extra,
                host_path_names=len(all_names), host_cert_prefixes=len(tags), index_paths=len(paths))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    if len(sys.argv)>1:
        compare(Path(sys.argv[1]))
    print(json.dumps(dict(archives=archives(), AJ5=receipt_partition(), metadata=metadata()), indent=2, sort_keys=True))
