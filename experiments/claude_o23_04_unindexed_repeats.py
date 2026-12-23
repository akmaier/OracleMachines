"""O23-04: the thirty qualifying repeats without an indexed witness (25 T19-23, 5 K20-20).
Inputs (read only): N23-09's records (the 30 rows marked 'none located'), resolved to their own log positions with
M23-07's resolve; the producers' code at their result commits (git show); an enumerated list of deposit indexes;
O23-02's provenance of the 252 indexed entries; and, for one demonstration, the unchanged verify_model on two deposited
models of 02583.
  rows       each repeat's own log row: tag (as the producer formed it), result, replay label, CPU readings and every
             64-hex string in the row, classed as the input digest or other;
  producer   code snippets asserted at the result commit: where the witness was written (WORK/certs/<tag>.*), that
             same-tag files were unlinked before the call, that the replay read the file by name, and that no witness
             digest was recorded;
  deposits   the enumerated indexes searched for the two runs' names and for each repeat's tag (word-bounded); any hit is
             listed with the run it is filed under;
  elsewhere  per original, the indexed qualifying calls from O23-02 and their distinct witness bytes;
  identity   why another call cannot authenticate a repeat: tag reuse across runs, per-arm and per-run differences in
             witness bytes, and two different models of 02583 that the unchanged checker both accepts.
Scope: the files listed in DEPOSITS and the two logs; no repository-wide scan, no host or scratch path.
Output: experiments/results/o23-04-unindexed-repeats/repeats.json
Run from the repository root: python3 -m experiments.claude_o23_04_unindexed_repeats
Written by Opus (Claude Opus 5.5) for todo.md task O23-04.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from experiments.claude_m23_07_call_identity import resolve
from experiments.claude_n23_01_digest_validation import Store

R = Path('experiments/results')
OUT = Path('experiments/results/o23-04-unindexed-repeats')
LOGS = {'t19-15-23/run.json': ('T19-23', 'ad0395385'), 'k20-20-exit-records/runs.jsonl': ('K20-20', '04466ac3d')}
DEPOSITS = ['i22-05-aggregate-index/index.json', 'd20-05-replay-index/index.json', 'd20-01-inventory/inventory.json',
            'd21-01-deposit/manifest.json', 'd21-05-y2018-deposit/index.json', 'e21-01-timer-deposit/index.json',
            'k22-04-dec14-index/index.json', 'k22-07-deposit-audit', 'l22-10-deposit-reconcile', 'm23-03-historical-ledger']
PRODUCER = {
    'T19-23': [('experiments/claude_t19_15_23.py', ["certs = work / 'certs'", "AE6.call(MOD[arm], src, certs, tag)",
                                                    "R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')",
                                                    "f'{i}_{j}'"]),
               ('experiments/claude_ae6_v7k25a.py', ["for q in Path(d).glob(f'{name}.*'):", "q.unlink()"]),
               ('experiments/claude_x207_replay_v8.py', ["m = certs / f'{name}.model.json'", "VM.verify(sys.argv[1])"])],
    'K20-20': [('experiments/claude_k20_20_exit_records.py', ["certs = work / 'certs'", "for q in Path(certs).glob(f'{tag}.*'):",
                                                             "q.unlink()", 'tag = f"{r[\'id\']}__{a}"', "replay(certs, tag)"]),
               ('experiments/claude_k20_22_replay_cpu.py', ["c, m = certs / f'{name}.cert.json', certs / f'{name}.model.json'"])],
}
HEX = re.compile(r'[0-9a-f]{64}')


def git_show(rev, path):
    return subprocess.run(['git', 'show', f'{rev}:{path}'], capture_output=True, text=True, check=True).stdout


def hexes(o, path='$'):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from hexes(v, f'{path}.{k}')
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from hexes(v, f'{path}[{i}]')
    elif isinstance(o, str) and HEX.fullmatch(o):
        yield path, o


def deposit_texts():
    for d in DEPOSITS:
        p = R / d
        files = [p] if p.is_file() else sorted(q for q in p.rglob('*.json*') if q.is_file())
        for f in files:
            yield str(f.relative_to(R)), f.read_text()


def verify_model(cnf, model):
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / 'w.cnf').write_bytes(cnf)
        (Path(tmp) / 'w.model.json').write_bytes(model)
        p = subprocess.run([sys.executable, '-I', str(Path('verifier/verify_model.py').resolve()), 'w.model.json'],
                           cwd=tmp, capture_output=True, text=True, timeout=300)
    assert not p.stderr
    rec, total = map(json.loads, p.stdout.splitlines())
    return dict(exit=p.returncode, verified=rec['verified'], total=total)


def main():
    recs = [r for r in json.loads((R / 'n23-09-timing-records/records.json').read_bytes())['records']
            if r['witness'] == 'none located']
    assert len(recs) == 30
    w6 = {r['id']: r['bytes_sha256'] for r in map(json.loads, (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines())}
    rows = []
    for e in recs:
        name, pos = e['at'].split(' ', 1)
        run, commit = LOGS[name]
        raw = resolve(str(R / name), pos)
        tag = f"{raw['id']}_{raw['run']}" if run == 'T19-23' else f"{raw['id']}__{raw['arm']}"
        src = w6[raw['id']]
        assert src == e['source'] and raw['result'] == 'certified' and raw['replay'] == 'model:ok'
        hs = [dict(field=p, kind='the input digest' if h == src else 'other') for p, h in hexes(raw)]
        rows.append(dict(run=run, at=e['at'], id=raw['id'], arm=raw['arm'], tag=tag, source=src,
                         result_commit=commit, worker=e['worker'], checker_cpu=e['checker_cpu'], replay=raw['replay'],
                         digests_in_row=hs, witness_digest_in_row=any(x['kind'] == 'other' for x in hs)))
    assert Counter(r['run'] for r in rows) == {'T19-23': 25, 'K20-20': 5}
    assert not any(r['witness_digest_in_row'] for r in rows)
    producer = {}
    for run, items in PRODUCER.items():
        commit = next(c for n, (r, c) in LOGS.items() if r == run)
        ev = []
        for path, snippets in items:
            text = git_show(commit, path)
            missing = [s for s in snippets if s not in text]
            assert not missing, (run, path, missing)
            ev.append(dict(module=path, snippets=snippets))
        producer[run] = dict(result_commit=commit, evidence=ev,
                             reading='the worker writes WORK/certs/<tag>.model.json on the host, same-tag files are unlinked '
                                     'before each call, the replay opens the file by name; no witness digest is recorded')
    # deposits
    tags = sorted({r['tag'] for r in rows})
    tag_re = {t: re.compile(r'(?<![\w])' + re.escape(t) + r'(?![\w])') for t in tags}
    run_re = re.compile(r'T19-23|T19-15|t19-15-23|K20-20|k20-20')
    scope, hits = [], []
    for f, text in deposit_texts():
        scope.append(f)
        names = sorted(set(run_re.findall(text)))
        found = {t: len(rx.findall(text)) for t, rx in tag_re.items() if rx.search(text)}
        if names or found:
            hits.append(dict(file=f, run_names=names, tags=found))
    # indexed units filed under the same tag by other runs
    units = defaultdict(list)
    for u in json.loads((R / 'd20-05-replay-index/index.json').read_bytes())['units']:
        units[u['tag']].append(u['run'])
    for r in json.loads((R / 'i22-05-aggregate-index/index.json').read_bytes())['rows']:
        for x in r['refs']:
            units[x['call']].append(x['run'])
    for r in rows:
        r['same_tag_filed_under'] = sorted(set(units.get(r['tag'], [])))
        r['filed_under_own_run'] = r['run'] in r['same_tag_filed_under']
    # evidence elsewhere
    prov = json.loads((R / 'o23-02-bundle-provenance/provenance.json').read_bytes())
    by_src = defaultdict(list)
    for x in prov['entries']:
        by_src[x['source']].append(x)
    elsewhere = []
    for src in sorted({r['source'] for r in rows}):
        xs = by_src[src]
        wit = Counter()
        for x in xs:
            k = 'model.json' if 'model.json' in x['bundle'] else 'cert.json'
            wit[x['bundle'][k]] += 1
        rr = [r for r in rows if r['source'] == src]
        elsewhere.append(dict(source=src, id=rr[0]['id'], repeats=dict(Counter(r['run'] for r in rr)),
                              repeat_arms=sorted({r['arm'] for r in rr}),
                              indexed_qualifying_calls=sorted(f"{x['run']} {x['call']}" for x in xs),
                              distinct_witnesses={k[:16]: n for k, n in sorted(wit.items())},
                              witness_by_arm={a: sorted({(x['bundle'].get('model.json') or x['bundle'].get('cert.json'))[:16]
                                                         for x in xs if x['call'].endswith('_' + a)}) for a in
                                              sorted({x['call'].rsplit('_', 1)[-1] for x in xs})}))
    # identity demonstration: two deposited models of 02583, both accepted on the same input
    store = Store()
    src02583 = next(e['source'] for e in elsewhere if e['id'] == '02583')
    idx = {(x['run'], x['call']): x for r in json.loads((R / 'i22-05-aggregate-index/index.json').read_bytes())['rows'] for x in r['refs']}
    demo = []
    cnf = None
    for key in [('S19-02', '02583__v7k23'), ('S19-02', '02583__v7k25')]:
        x = idx[key]
        cnf = cnf or store.get(x['deposits']['cnf'][-1])
        m = store.get(x['deposits']['model.json'][-1])
        demo.append(dict(call=' '.join(key), model=x['roles']['model.json'], checker=verify_model(cnf, m)))
    assert demo[0]['model'] != demo[1]['model'] and all(d['checker']['verified'] for d in demo)
    summary = dict(
        repeats=len(rows), by_run=dict(Counter(r['run'] for r in rows)),
        originals=len({r['source'] for r in rows}),
        witness_digest_in_own_row=sum(r['witness_digest_in_row'] for r in rows),
        input_digest_in_own_row=sum(any(x['kind'] == 'the input digest' for x in r['digests_in_row']) for r in rows),
        filed_under_own_run=sum(r['filed_under_own_run'] for r in rows),
        tag_also_filed_under_other_runs={r['run'] + ' ' + r['tag']: r['same_tag_filed_under'] for r in rows if r['same_tag_filed_under']},
        deposit_scope=scope, deposit_hits=hits,
        elsewhere=[dict(id=e['id'], repeats=e['repeats'], indexed_calls=len(e['indexed_qualifying_calls']),
                        distinct_witnesses=len(e['distinct_witnesses'])) for e in elsewhere],
        demonstration=demo)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'repeats.json').write_text(json.dumps(dict(summary=summary, producer=producer, rows=rows, elsewhere=elsewhere),
                                                 indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
