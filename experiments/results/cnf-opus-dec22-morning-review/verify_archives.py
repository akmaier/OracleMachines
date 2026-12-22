"""Verify the three cited deposits from their own members. Run from the repository root."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

R = Path('experiments/results')
sys.path.insert(0, str(Path.cwd()))
from verifier import verify_model

ARCHIVES = [
    'cnf-opus-dec16-noon/paired-evidence.tar.gz',
    'cnf-opus-dec16-review/ripple-replays.tar.gz',
    'g22-11-aj5-replication/bundles.tar.gz',
]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def members(path):
    out = {}
    with tarfile.open(R / path, 'r:gz') as archive:
        for member in archive:
            name = member.name
            assert member.isfile() and name not in out and Path(name).name == name
            out[name] = archive.extractfile(member).read()
    return out


def restore(path):
    data = members(path)
    if path != ARCHIVES[-1]:
        return data, {name: name for name in data}
    index = json.loads((R / path).with_name('deposit.json').read_bytes())
    assert sha((R / path).read_bytes()) == index['bundle_sha256']
    names = {}
    for entry in index['entries']:
        for role in entry['files'].values():
            name, digest = role['name'], role['sha256']
            assert Path(name).name == name and names.setdefault(name, digest) == digest
            assert sha(data[digest]) == digest and len(data[digest]) == role['size']
    assert set(names.values()) == data.keys()
    return {n: data[h] for n, h in names.items()}, names


def check(path, data, name, original):
    model = name.endswith('.model.json')
    obj = json.loads(data[name])
    assert obj['format'].startswith('oracle-model-' if model else 'oracle-cert-')
    source = name.rsplit('.', 2)[0] + '.cnf'
    h = sha(data[source])
    assert obj['cnf_sha256'] == h
    row = original[h]
    assert row['truth'] is None or row['truth'] is model
    required = [source, name]
    if 'proof' in obj:
        assert Path(obj['proof']).name == obj['proof']
        required.append(obj['proof'])
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp)
        for n in required:
            (dest / n).write_bytes(data[n])
        witness = str(dest / name)
        if model:
            ok, reason = verify_model.verify(witness)
            assert ok, reason
            true = set(obj['true'])
            assert all(any((v > 0) == (abs(v) in true) for v in clause)
                       for clause in verify_model.read_dimacs(data[source]))
        else:
            p = subprocess.run([sys.executable, 'verifier/verify_certificate_v11.py', witness],
                               check=True, capture_output=True, timeout=300, text=True)
            assert p.stdout.strip().splitlines()[-1] == 'ACCEPT' and not p.stderr
    return dict(id=row['id'], source=h, archive=str(R / path), format=obj['format'],
                verdict='SAT' if model else 'UNSAT',
                witness=sha(data[name]), proof=sha(data[required[2]]) if len(required) == 3 else None)


def main():
    manifest = (R / 'x253-heldout13/j3/run.jsonl').read_text().splitlines()
    original = {r['sha256']: r for r in map(json.loads, manifest)}
    assert len(original) == len(manifest) == 208
    scope = json.loads((R / 'h22-04-x253-scope/scope.json').read_bytes())
    expected = Counter((r['id'], *c['witness']) for r in scope['rows'] for c in r['candidates'])
    hashes = {(r['id'], *w['where']): w['sha256'] for r in scope['rows'] for w in r['witnesses']}
    receipts = []
    observed = Counter()
    coverage = {}
    for path in ARCHIVES:
        data, names = restore(path)
        keys = set()
        for name in sorted(data):
            if name.endswith(('.model.json', '.cert.json')):
                r = check(path, data, name, original)
                r['member'] = names[name]
                key = r['id'], r['archive'], names[name]
                assert hashes[key] == r['witness']
                observed[key] += 1
                keys.add(r['id'])
                receipts.append(r)
        coverage[path] = keys
    assert len(receipts) == len(hashes) == 92 and observed == expected
    a, b, c = coverage.values()
    assert [len(a), len(b), len(c)] == [39, 4, 4]
    assert a & c == {'random3__200_0'} and not b & (a | c)
    assert a | b | c == set(scope['summary']['complete'])
    print(json.dumps(dict(candidates=receipts, counts=Counter(r['verdict'] for r in receipts),
                          shared=sorted(a & c), distinct=len(a | b | c)), indent=2, sort_keys=True))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
