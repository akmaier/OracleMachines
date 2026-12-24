"""T24-03: the 30 unsupported joins against genuine duplicates.
Inputs (read only): T24-02's table (the 30 positions without a same-batch reference); I22-05's index (pinned); the
inventories that hashed the four other-batch files (D20-01 for D17-02 and S19-02, D20-10 for S19-07 and its T19-24
rerun) and D20-05's unit index; the producing logs; the Dec 17 review's AG1 rows and evidence; D21-01's bundle; the
producers' work-directory code at their commits (snippets asserted).
Per affected input (the five SAT inputs with a T19-23 label and a K20-20 row):
  refs        the four I22-05 references with the same (source, label): run, producing row, work directory, the
              inventory that hashed the file (commit time; mtime where recorded), model digest and deposit location;
  kind        each reference as an independent production (its own worker call in its own directory, the file hashed
              by a later inventory), a copy (bytes taken from another file by digest) or a repeated check (a replay of
              bytes already checked); the deposit and the later replays are classified separately from the call;
  same bytes  every other indexed call on the input whose file has the same digest (other arms, D17-01 pairs, the Dec 17
              review's own AG1 call), so a digest cannot name one call;
  earliest    the first commit holding the digest and the first commit holding the bytes;
  open        what the records leave open: who last wrote a file hashed without mtime, and the unhashed T19-23 and
              K20-20 files.
Contrast 02156: the K20-22 and Y20-18 references share the label '02156' but carry different model digests; both are
own-batch productions and the (batch, producer tag) join picks one, the label join two.
No producer, solver or checker is run.
Output: experiments/results/t24-03-unsupported-joins/joins.json
Run from the repository root: python3 -m experiments.claude_t24_03_unsupported_joins
Written by Opus (Claude Opus 5.5) for todo.md task T24-03.
"""
from collections import defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tarfile

R = Path('experiments/results')
OUT = R / 't24-03-unsupported-joins'
PINS = {'t24-02-positions-table/positions.json': '110867f3cc8350914b0c4c37b3d0f21c4e31a81c7266bf17bab32c37beaf3c41',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba'}
# run -> (producing log, work directory, inventory that hashed the file, code evidence (path, commit, snippets))
RUNS = {
    'D17-02': ('d17-02-budget/runs.jsonl', 'SCRATCH/d1702', 'd20-01-inventory/inventory.json',
               ('experiments/claude_d20_01_inventory.py', '97c43c1b5', ["('D17-02', 'experiments/results/d17-02-budget/runs.jsonl', 'd1702')"])),
    'S19-02': ('s19-02-quiet/runs.jsonl', 'SCRATCH/t1924/d1702', 'd20-01-inventory/inventory.json',
               ('experiments/claude_d20_01_inventory.py', '97c43c1b5', ["('S19-02', 'experiments/results/s19-02-quiet/runs.jsonl', 't1924/d1702')"])),
    'S19-07': ('s19-07-wphp-sat/run.json', 'SCRATCH/s1907', 'd20-10-t1924-links/run.json',
               ('experiments/claude_d20_10_t1924_links.py', '650cd2768', ['S19-07 original SCRATCH/s1907, rerun SCRATCH/t1924/s1907'])),
    'T19-24-S19-07': ('t19-24-quiet/s19-07/run.json', 'SCRATCH/t1924/s1907', 'd20-10-t1924-links/run.json',
                      ('experiments/claude_t19_24_quiet_reruns.py', 'ce3bc2e98', ["S7.main(scratch, work / 's1907')"])),
}
WORKER_CLEARS = [('experiments/claude_d17_02_budget.py', 'e98aae10d', ["for q in Path(certs).glob(f'{tag}.*'):", 'q.unlink()']),
                 ('experiments/claude_t19_24_quiet_reruns.py', 'ce3bc2e98', ["D.main(scratch, work / 'd1702')"]),
                 ('experiments/claude_k20_20_exit_records.py', '04466ac3d',
                  ["def main(scratch, work):", "certs = work / 'certs'", 'python3 -m experiments.claude_k20_20_exit_records SCRATCH WORK'])]


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def first_commit(path):
    return git('log', '--diff-filter=A', '--format=%h %ad', '--date=format:%Y-%m-%d %H:%M', '--', str(path)).split('\n')[-2]


def read(p):
    b = (R / p).read_bytes()
    if p in PINS:
        assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b) if not p.endswith('.jsonl') else [json.loads(l) for l in b.decode().splitlines()]


def main():
    for path, commit, snippets in [v[3] for v in RUNS.values()] + WORKER_CLEARS:
        code = git('show', f'{commit}:{path}')
        assert all(s in code for s in snippets), path
    table = read('t24-02-positions-table/positions.json')['table']
    gaps = [r for r in table if r['roles'] is None]
    assert len(gaps) == 30
    index = read('i22-05-aggregate-index/index.json')['rows']
    by_src = {r['source']: r for r in index}
    d01 = read('d20-01-inventory/inventory.json')['rows']
    d10 = read('d20-10-t1924-links/run.json')['s19_07']
    units = read('d20-05-replay-index/index.json')['units']
    ag1 = read('cnf-opus-dec17-review/ag1.jsonl')
    ev = R / 'cnf-opus-dec17-review/evidence'
    with tarfile.open(R / 'd21-01-deposit/objects.tar.gz') as t:
        bundle = set(t.getnames())
    commits = {p: first_commit(R / p) for p in ['d20-01-inventory/inventory.json', 'd20-10-t1924-links/run.json',
                                                 'd20-05-replay-index/index.json', 'd21-01-deposit/objects.tar.gz',
                                                 'cnf-opus-dec17-review/ag1.jsonl'] + [v[0] for v in RUNS.values()]
               + ['k20-20-exit-records/runs.jsonl', 't19-15-23/run.json']}

    inputs = []
    for src in sorted({g['source'] for g in gaps}):
        row = by_src[src]
        wid = row['w6_id']
        label = f'{wid}__v7k25'
        pos = [g for g in gaps if g['source'] == src]
        assert {g['label'] for g in pos} == {label} and sorted(g['batch'] for g in pos) == ['K20-20'] + ['T19-23'] * 5
        refs = [x for x in row['refs'] if x['call'] == label and len(x['roles']) > 1]
        assert sorted(x['run'] for x in refs) == sorted(RUNS)
        digest = {x['roles']['model.json'] for x in refs}
        assert len(digest) == 1
        digest = digest.pop()
        out_refs = []
        for x in sorted(refs, key=lambda x: x['run']):
            log, work, inv, _ = RUNS[x['run']]
            raw = read(log)
            prod = [r for r in raw if r.get('id') == wid and r.get('arm') == 'v7k25']
            assert len(prod) == 1 and prod[0]['result'] == 'certified'
            if inv.startswith('d20-01'):
                hit, = [r for r in d01 if r['run'] == x['run'] and r['id'] == wid and r['arm'] == 'v7k25']
                assert hit['status'] == 'retained' and hit['files']['model.json']['sha256'] == digest
                mtime = None
            else:
                hit, = [r for r in d10 if r['id'] == wid and r['arm'] == 'v7k25']
                side = hit['original' if x['run'] == 'S19-07' else 'rerun']
                assert side['files']['model.json']['sha256'] == digest
                mtime = side['files']['model.json']['mtime']
                assert mtime.replace('T', ' ')[:16] <= ' '.join(commits[log].split()[1:]), (x['run'], mtime)
                if x['run'] == 'T19-24-S19-07':
                    assert hit['rerun_kind'] == 'fresh worker call (own process, own work directory)'
            unit, = [u for u in units if u['run'] == x['run'] and u['tag'] == label]
            assert unit['files']['model.json']['sha256'] == digest
            out_refs.append(dict(
                run=x['run'], ref=x['ref'], log=log, log_commit=commits[log],
                call=dict(result=prod[0]['result'], cpu=prod[0].get('worker_cpu', prod[0].get('cpu')),
                          replay=prod[0].get('replay')),
                work=f'{work}/certs/{label}.model.json', hashed_by=inv.split('/')[0], hashed_commit=commits[inv],
                mtime=mtime, deposit=x['deposits']['model.json'], recorded_result=x['result'],
                kind='independent production: own worker call in its own directory; file hashed after the call'))
        same = sorted(f"{u['run']} {u['tag']}" for u in units
                      if u['files'].get('model.json', {}).get('sha256') == digest and (u['run'], u['tag']) not in
                      {(x['run'], label) for x in refs})
        dec17 = []
        for p in sorted(ev.glob(f'{src}_*.model.json.gz')):
            if sha256(gzip.decompress(p.read_bytes())).hexdigest() == digest:
                arm = p.name[len(src) + 1:].split('.')[0]
                r17, = [r for r in ag1 if r['sha256'] == src and r['arm'] == arm]
                dec17.append(dict(file=str(p.relative_to(R)), arm=arm, result=r17['result'], cpu=r17['cpu'],
                                  commit=first_commit(p)))
        deposits = sorted({l for x in refs for l in x['deposits']['model.json']})
        in_bundle = digest in bundle
        assert in_bundle == (not dec17)
        earliest_bytes = [d['commit'] + ' ' + d['file'] for d in dec17] if dec17 else \
            [commits['d21-01-deposit/objects.tar.gz'] + ' d21-01-deposit/objects.tar.gz!' + digest]
        earliest_digest = (dec17[0]['commit'] + ' cnf-opus-dec17-review (bytes)') if dec17 else \
            (commits['d20-01-inventory/inventory.json'] + ' d20-01-inventory')
        inputs.append(dict(
            w6_id=wid, source=src, label=label, model=digest,
            gaps=dict(t19_23=[g['position'] for g in pos if g['batch'] == 'T19-23'],
                      k20_20=[g['position'] for g in pos if g['batch'] == 'K20-20']),
            refs=out_refs,
            deposit=dict(locations=deposits, kind='copy by digest: one object serves all four references',
                         earliest_digest=earliest_digest,
                         earliest_bytes=earliest_bytes),
            later_replays='E21-11 replays each D20-05 unit: four checker runs on one byte string (repeated checks, '
                          'not four witnesses)',
            same_bytes_other_calls=same, dec17_review_calls=dec17))

    # 02156: same label, different bytes
    row = next(r for r in index if r['w6_id'] == '02156')
    c = [x for x in row['refs'] if x['call'] == '02156' and len(x['roles']) > 1]
    timed = [r for r in table if r['source'] == row['source']]
    contrast = dict(
        source=row['source'], refs=[dict(run=x['run'], model=x['roles']['model.json'], result=x['result'],
                                         deposit=x['deposits']['model.json']) for x in c],
        timed_positions=[dict(position=r['position'], batch=r['batch'], tag=r['producer_tag'],
                              model=r['roles']['model.json'] if r['roles'] else None) for r in timed],
        label_join_candidates=len(c), label_join_digests=len({x['roles']['model.json'] for x in c}),
        batch_tag_join=[x['run'] for x in c if any(x['run'] == r['batch'] for r in timed)])
    assert contrast['label_join_digests'] == 2 and contrast['batch_tag_join'] == ['K20-22']

    summary = dict(
        positions=len(gaps), inputs=len(inputs), references=sum(len(i['refs']) for i in inputs),
        reference_kinds={'independent production': sum(len(i['refs']) for i in inputs), 'copy': 0, 'repeated check': 0},
        one_model_per_input=True,
        same_bytes_other_calls={i['w6_id']: len(i['same_bytes_other_calls']) + len(i['dec17_review_calls']) for i in inputs},
        earliest_bytes={i['w6_id']: i['deposit']['earliest_bytes'] for i in inputs},
        hashed=dict((r['run'], f"{r['hashed_by']} {r['hashed_commit']}" + (' (mtime recorded)' if r['mtime'] else ' (no mtime)'))
                    for r in inputs[0]['refs']),
        open=[
            'D20-01 recorded no mtime: the D17-02 and S19-02 files are the last write under their tag in SCRATCH/d1702 and '
            'SCRATCH/t1924/d1702 before 2026-12-20 13:56; D17-02 and T19-24 stage d1702 are the named writers; K20-20 '
            "(D17-02's driver, same tags) took its WORK directory as an argument that no committed record names",
            'the 25 T19-23 files (WORK/certs/<id>_<run>.model.json) and the 5 K20-20 files were never hashed or indexed; '
            'no record gives their bytes, so they are not inferred from the four references'],
        contrast_02156=dict(label_candidates=contrast['label_join_candidates'], digests=contrast['label_join_digests'],
                            batch_tag=contrast['batch_tag_join']))
    out = dict(summary=summary, inputs=inputs, contrast_02156=contrast, commits=commits)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'joins.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
