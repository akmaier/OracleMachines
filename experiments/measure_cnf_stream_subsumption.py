"""Run from the repository root with a new output directory."""
import gzip
import json
import random
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from experiments import cnf_stream_subsumption as method
from experiments import measure_cnf_storage_separator as historical
from solver.test_cnf_stream_subsumption import audit

io = historical.parent
PARENT = Path('experiments/results/cnf-storage-subsumption')
BASE = Path('experiments/results/cnf-storage-separator')
FILES = ['experiments/cnf_stream_subsumption.py', 'experiments/measure_cnf_stream_subsumption.py',
         'solver/test_cnf_stream_subsumption.py']


def panel():
    rows = historical.panel()
    rng = random.Random(2026112923)
    ids = {r['id'] for r in io.load(BASE/'storage-0.json')['cases'] if r['diag']['reason']=='actual-storage-limit'}
    for r in list(rows):
        if r['id'] in ids:
            names = sorted({abs(v) for c in r['source'] for v in c})
            names = dict(zip(names, rng.sample(range(100000,999999), len(names))))
            source = [[names[abs(v)] * (1 if v<0 else -1) for v in c] for c in r['source']]
            rng.shuffle(source)
            rows.append(dict(id='edit-'+r['id'], source=source, group='derived'))
    return rows


def persist(path, raw):
    payload = gzip.compress(io.encode(raw).encode(), mtime=0)
    if path.exists():
        assert path.read_bytes() == payload
    else:
        path.write_bytes(payload)
    return io.binding(path)


def worker(out, arm, repeat):
    protocol = io.load(out/'protocol.json')
    assert all(io.sha(f)==h for f,h in protocol['sources'].items())
    old = {r['id']:r for r in io.load(BASE/'storage-0.json')['cases']}
    cases = []
    for row in panel():
        start = time.perf_counter()
        if arm == 'storage':
            prefix, diag = method.base.discover(row['source'])
            suffix = []
        else:
            proof, diag = method.discover(row['source'])
            prefix = None if proof is None else proof['prefix']
            suffix = [] if proof is None else proof['suffix']
        discovery = time.perf_counter() - start
        check_counts = Counter()
        start = time.perf_counter()
        if arm == 'stream' and prefix is not None:
            verdict = method.check(row['source'], proof, check_counts)
        else:
            verdict = io.check(row['source'], prefix, 'lazy', check_counts)
        checking = time.perf_counter() - start
        start = time.perf_counter()
        key = row['id']
        if key in old:
            prefix_ref = old[key]['certificate']
            assert prefix == io.read_certificate(prefix_ref)
            if arm == 'storage':
                assert json.loads(io.encode(diag)) == old[key]['diag']
                assert json.loads(io.encode(verdict)) == old[key]['result']
        else:
            prefix_ref = persist(out / (key+'-base.json.gz'), prefix)
        suffix_ref = persist(out / (key+'-suffix.json.gz'), suffix) if suffix else None
        persistence = time.perf_counter() - start
        cases.append(dict(id=key, prefix=prefix_ref, suffix=suffix_ref, verdict=verdict, diag=diag,
                          check_counts=check_counts, discovery=discovery, checking=checking,
                          persistence=persistence))
    io.write(out/f'{arm}-{repeat}.json',dict(cases=cases,rss=io.rss()))


def replay(out):
    start = time.perf_counter()
    cases = io.load(out/'stream-0.json')['cases']
    with patch.object(method,'discover',side_effect=AssertionError), patch.object(method,'build',side_effect=AssertionError), \
         patch.object(method.base,'discover',side_effect=AssertionError):
        for row,c in zip(panel(),cases,strict=True):
            assert row['id']==c['id']
            prefix = io.read_certificate(c['prefix'])
            suffix = io.read_certificate(c['suffix']) if c['suffix'] else []
            counts = Counter()
            result = (dict(answer=None,model=None) if prefix is None else
                      method.check(row['source'],dict(format=method.FORMAT,prefix=prefix,suffix=suffix),counts))
            assert json.loads(io.encode(result)) == c['verdict'] and counts == c['check_counts']
    io.write(out/'replay.json',dict(cases=len(cases),seconds=time.perf_counter()-start,rss=io.rss()))


def run(out):
    out.mkdir()
    io.write(out/'protocol.json',dict(sources={p:io.sha(p) for p in FILES},seed=2026112923,
             parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
             base_run=io.binding(BASE/'storage-0.json'), base_manifest=io.binding(BASE/'manifest.json'),
             design='All 167 retained inputs plus one signed sparse renaming for each preceding actual overflow. Two opposite orders. No outcome filtering. Suffix reuses the checked mixed prefix and uses a separate 2M witness-lookup-unit allowance.'))
    wall = dict(storage=[],stream=[])
    for repeat, order in enumerate((('storage','stream'),('stream','storage'))):
        for arm in order:
            start = time.perf_counter()
            subprocess.run([sys.executable,'-m',__spec__.name,str(out),'worker',arm,str(repeat)],check=True)
            wall[arm].append(time.perf_counter()-start)
    subprocess.run([sys.executable,'-m',__spec__.name,str(out),'replay'],check=True)
    analysis = dict(arms={}, attempts=[], truth_audit=audit())
    for arm in wall:
        runs = [io.load(out/f'{arm}-{i}.json') for i in (0,1)]
        cases = runs[0]['cases']
        for a,b in zip(cases,runs[1]['cases'],strict=True):
            for k in ('id','prefix','suffix','verdict','diag','check_counts'):
                assert a[k]==b[k]
        analysis['arms'][arm] = dict(answers=Counter(str(c['verdict']['answer']) for c in cases),
            process_seconds=wall[arm],rss=max(r['rss'] for r in runs),
            gzip_bytes=sum(Path(ref['path']).stat().st_size for c in cases for ref in (c['prefix'],c['suffix']) if ref),
            means={k:sum(sum(c[k] for c in r['cases']) for r in runs)/2 for k in ('discovery','checking','persistence')})
    for a,b in zip(io.load(out/'storage-0.json')['cases'],io.load(out/'stream-0.json')['cases'],strict=True):
        assert a['id']==b['id'] and a['prefix']==b['prefix']
        if a['verdict']['answer'] is not None:
            assert not b['suffix'] and a['verdict']==b['verdict']
        if b['diag']['attempts']:
            analysis['attempts'].append(dict(id=b['id'],suffix=b['suffix'],diag=b['diag'],
                check_lookups=b['check_counts'].get('lookup_units',0),
                verify_peak=b['check_counts'].get('verify_peak_logical_units',0)))
    io.write(out/'analysis.json',analysis)
    protocol = io.load(out/'protocol.json')
    cp = io.bound(protocol['parent'])
    for key in ('parent_manifest','base_manifest'):
        for f,h in io.bound(protocol[key])['artifacts'].items():
            assert io.sha(f)==h
    cp['source_fingerprints'].update(protocol['sources'])
    assert all(io.sha(f)==h for f,h in cp['source_fingerprints'].items())
    cp.update(parent_checkpoint=protocol['parent'],stream_subsumption={
        k:io.binding(out/(k+'.json')) for k in ('protocol','analysis','replay')})
    io.write(out/'checkpoint.json',cp)
    io.write(out/'manifest.json',dict(artifacts={str(f):io.sha(f) for f in sorted(out.iterdir())}))


if __name__=='__main__':
    directory=Path(sys.argv[1])
    if len(sys.argv)==2:
        run(directory)
    elif sys.argv[2]=='worker':
        worker(directory,sys.argv[3],int(sys.argv[4]))
    elif sys.argv[2]=='replay':
        replay(directory)
