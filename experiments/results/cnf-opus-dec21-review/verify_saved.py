"""Replay the matching D20 evidence using only files in this checkout."""
from collections import Counter
import contextlib
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile

RESULTS = Path(__file__).resolve().parent.parent
ROOT = RESULTS.parents[1]
sys.path.insert(0, str(ROOT))
from experiments import claude_d20_05_replay_index as replay


def read(name):
    return json.loads((RESULTS / name).read_bytes())


def restore(objects, needed):
    # No reconstruction of solver output. Use exact, independently hashed bytes.
    locations = {}

    def add(data, label):
        digest = sha256(data).hexdigest()
        if digest in needed and digest not in locations:
            (objects / digest).write_bytes(data)
            locations[digest] = label

    for f in sorted(replay.EVID.glob('*.gz')):
        add(gzip.decompress(f.read_bytes()), str(f))
    archive = Path('experiments/results/cnf-opus-dec14-review/source-witnesses.tar.gz')
    with tarfile.open(archive) as tf:
        add(tf.extractfile('02582.cnf').read(), str(archive) + '!02582.cnf')
    source = Path('experiments/results/w44-bubble-proof/certs/bubble_3_64.cnf')
    add(source.read_bytes(), str(source))
    return locations


def run(root):
    with contextlib.redirect_stdout(io.StringIO()):
        replay.verify(root)
    return json.loads((replay.OUT / 'verify.json').read_bytes())


def signature(unit):
    files = {k: v['sha256'] for k, v in unit['files'].items()}
    if unit['source_tracked']:
        assert 'cnf' not in files
        files['cnf'] = unit['source_tracked']['sha256']
    return tuple(sorted(files.items()))


def recorded_successes():
    # An index entry can be a leftover artifact after the worker missed its deadline.
    completed = set()
    for r in read('d20-01-inventory/inventory.json')['rows']:
        if r['recorded_result'] == 'certified':
            completed.add((r['run'], r['id'] + '__' + r['arm']))
    for r in read('d20-02-r1902-receipts/run.json')['rows']:
        if r['recorded'] == 'certified':
            completed.add(('R19-02', f"{r['id']}_p{r['pair']}_{r['arm']}"))
    originals = [json.loads(l) for l in (RESULTS / 'd17-01-ag1-repeats/runs.jsonl').read_text().splitlines()]
    for r in originals:
        if r['result'] == 'certified':
            completed.add(('D17-01', f"{r['id']}_p{r['pair']}_{r['arm']}"))
    for r in read('d20-04-r1901-receipts/run.json')['rows']:
        assert r['replay'] == 'cert:ok'
        completed.add(('R19-01', f"d9748eb30378b8eb__{r['arm']}__{r['round']}"))
    links = read('d20-10-t1924-links/run.json')
    for r in links['s19_07']:
        for k, run_name in (('original', 'S19-07'), ('rerun', 'T19-24-S19-07')):
            if r[k]['result'] == 'certified':
                completed.add((run_name, r['id'] + '__' + r['arm']))
    for r in links['r19_08']:
        if r['rerun']['result'] == 'certified':
            completed.add(('T19-24-R19-08', r['name']))
    return completed


def check(tmp):
    archived = read('d20-05-replay-index/index.json')
    replay.OUT = tmp / 'receipts'
    with contextlib.redirect_stdout(io.StringIO()):
        replay.build()
    assert json.loads((replay.OUT / 'index.json').read_bytes()) == archived
    units = archived['units']
    keys = {(u['run'], u['tag']) for u in units}
    success = recorded_successes()
    assert len(keys) == len(units) == 90 and len(success) == 81 and success < keys
    needed = {f['sha256'] for u in units for f in u['files'].values()}
    assert len(needed) == 52 and set(archived['objects'].values()) - needed == {sha256(b'').hexdigest()}
    obj = tmp / 'objects'
    obj.mkdir()
    baseline = run(tmp)
    assert baseline['accepted'] == 0 and not baseline['negative_controls_ok']
    locations = restore(obj, needed)
    result = run(tmp)
    assert result['distinct_checks'] == 32 and result['accepted'] == 28
    assert all(v['accepted'] is None for v in result['negative_controls'].values())

    counts, recovered, sigs, cnfs = {}, [], set(), set()
    for u, row in zip(units, result['rows'], strict=True):
        k = u['run'], u['tag']
        assert k == (row['run'], row['tag'])
        count = counts.setdefault(k[0], Counter())
        count['indexed'] += 1
        count['reported_success'] += int(k in success)
        if not row['accepted']:
            assert 'materialise:' in row['reason'] and 'No such file' in row['reason']
            continue
        sig = signature(u)
        sigs.add(sig)
        cnfs.add(dict(sig)['cnf'])
        count['replayed'] += 1
        count['replayed_success'] += int(k in success)
        recovered.append(dict(run=k[0], tag=k[1], recorded_success=k in success, files=dict(sig)))
    assert len(set(map(signature, units))) == 30
    assert len(needed - locations.keys()) == 42
    assert (len(sigs), len(cnfs), sum(r['recorded_success'] for r in recovered)) == (4, 3, 24)

    # The producer's original negative controls need the missing archive.
    # Instead corrupt one object and swap two available input files.
    proof = next(u for u in units if u['tag'] == '02870_p0_v7k23')
    model = next(u for u in units if u['tag'] == '02807__v7k25')
    replay.materialise(proof, obj, tmp)
    swapped = tmp / (proof['tag'] + '.cnf')
    swapped.write_bytes((obj / model['files']['cnf']['sha256']).read_bytes())
    passed, reason = replay.check(tmp, proof['tag'], proof['witness'])
    assert not passed and 'hash mismatch' in reason
    replay.materialise(model, obj, tmp)
    file = tmp / (model['tag'] + '.model.json')
    altered = json.loads(file.read_bytes())
    altered['true'] = []
    file.write_text(json.dumps(altered))
    passed, why = replay.check(tmp, model['tag'], model['witness'])
    assert not passed and 'falsified' in why
    (obj / model['files']['model.json']['sha256']).write_bytes(b'{}')
    try:
        replay.materialise(model, obj, tmp)
    except ValueError as exc:
        assert 'does not match its digest' in str(exc)
    else:
        raise AssertionError('Changed object passed digest check')
    return dict(by_run=counts, recovered=recovered, locations=locations, missing=sorted(needed-locations.keys()),
                normalized_inputs=len(set(map(signature, units))), distinct_replayed=len(sigs),
                source_count=len(cnfs), original_controls='missing inputs',
                rejected=dict(swapped_source=reason, false_model=why, changed_object=True))


if __name__ == '__main__':
    if not __debug__ or Path.cwd() != ROOT:
        raise RuntimeError('Run at the repository root with assertions enabled')
    with tempfile.TemporaryDirectory() as work:
        print(json.dumps(check(Path(work)), sort_keys=True, indent=2))
