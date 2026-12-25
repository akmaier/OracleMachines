"""E25-02: what the two archive deposits outside the backup option still protect.
The afternoon review counts 118 loss pairs (file, original) for the 43-deposit option against 116 for the 45-deposit
archive. This script traces the two extra pairs to their roles:
  trace     for every original, the files whose single omission leaves it without a checked answer (the afternoon
            review's sole-holder rule), once from E25-01's members.tsv (43 files) and once from the morning review's
            content (45 files); the pairs present only for the 43 must be exactly two;
  roles     for each pair: the original, the lost file, the role it is the sole holder of in the option, the archive
            file that holds another copy or another accepted set, and the receipt of the set that survives;
  recovery  in a temporary directory holding copies of every deposit file that holds a role of that original except
            the lost one, the roles are taken by digest from the remaining copies and the original checker is run as
            the receipt ran it;
  without   the same, with only the option's files: the role has no holder, so the set is unavailable;
  other     the files that stay critical for the same original in the full archive; each is dropped in turn (and,
            for 02807, both models together) and every accepted set is retried: none is available.
Control: the surviving 02807 model with an empty true list (all variables false) is not accepted by verify_model.py.
No producer or solver is run. Nothing outside this task's output directory is written.
Output: experiments/results/e25-02-extra-losses/extra_losses.json
Run from the repository root: python3 -m experiments.claude_e25_02_extra_losses
Written by Opus (Claude Opus 5.5) for todo.md task E25-02.
"""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tarfile
import tempfile

R = Path('experiments/results')
OUT = R / 'e25-02-extra-losses'
PINS = {'cnf-opus-dec25-morning-review/audit.py': 'c2c0a0b6a6ddcc9173ce205889e3cc16f1333e20d52ff4df8ea7e3966943d770',
        'cnf-opus-dec25-morning-review/audit.json': '0606b3885fadbd470e862bbffcf0fdd932384edbff54389b97990a59699ab111',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'cnf-opus-dec25-afternoon-review/audit.json':
            '03e152615a90db92f6a9176d17f4b9a652a1a5f265359df189d110381e7061ca',
        'cnf-opus-dec25-early-review/audit.json': '48751580c9e983c6482b01a4b9de22b80b41e8914d50cd68e6d7b11638f086b6',
        'e25-01-backup-index/members.tsv': '9ea227530fc054add161b22e2a8758324b04fbf0a2bff939d85e6d574e55e483',
        'e25-01-backup-index/deposits.tsv': 'd3aab72afce415fc1dcda1f47379a6d9f601abf342d4e3aa10635fce8c9fdf82'}
ROOT = Path.cwd().resolve()


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def read_tsv(b):
    head, *body = b.decode().splitlines()
    keys = head.split('\t')
    return [dict(zip(keys, line.split('\t'))) for line in body]


def body(data):
    return gzip.decompress(data) if data.startswith(b'\x1f\x8b') else data


def critical(copies, files, keys):
    """files whose single omission leaves none of the keys available"""
    sole = []
    for key in keys:
        holders = [copies.get(d, set()) & files for _, d in key]
        if all(holders):
            sole.append({next(iter(s)) for s in holders if len(s) == 1})
    assert sole
    return set.intersection(*sole)


def extract(path, member):
    if member is None:
        return path.read_bytes()
    with tarfile.open(path, 'r|*') as t:
        for item in t:
            if item.name == member:
                return t.extractfile(item).read()
    raise KeyError(member)


def run(kind, roles, receipt_row=None, ident=None, verifier=None):
    """roles: role -> bytes (absent roles are not written); returns accepted / unavailable / not accepted"""
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        if kind == 'proofs':
            (base / 'proofs').mkdir()
            names = {'cnf': f'proofs/{ident}.cnf', 'rup': f'proofs/{ident}.rup.gz'}
            for k, b in roles.items():
                (base / names[k]).write_bytes(gzip.compress(b, mtime=0) if k == 'rup' else b)
            (base / 'check_saved.py').write_bytes((ROOT / verifier).read_bytes())
            code = ('import json,runpy,sys; sys.path.insert(0, sys.argv[1]); '
                    'print(json.dumps(runpy.run_path("check_saved.py")["check"](json.loads(sys.argv[2]))))')
            p = subprocess.run([sys.executable, '-I', '-c', code, str(ROOT), json.dumps(receipt_row)], cwd=tmp,
                               capture_output=True, text=True, timeout=600)
        else:
            for k, b in roles.items():
                (base / ('w.' + k)).write_bytes(b)
            p = subprocess.run([sys.executable, '-I', str(ROOT / verifier), 'w.model.json'], cwd=tmp,
                               capture_output=True, text=True, timeout=600)
    out = (p.stdout + p.stderr).strip().replace(str(Path(tmp).resolve()), '<tmp>').replace(tmp, '<tmp>')
    out = re.sub(r'"(cpu|seconds|time|elapsed)": [0-9.e-]+', r'"\1": "(not kept)"', out)
    if p.returncode == 0 and (out == 'ACCEPT' or '"failed": 0}' in out or '"positive": true' in out):
        res = 'accepted'
    elif 'FileNotFoundError' in out or 'No such file' in out:
        res = 'unavailable'
    else:
        res = 'not accepted'
    lines = out.splitlines()
    return dict(result=res, rc=p.returncode, output=[x[:200] for x in (lines[:1] + lines[1:][-1:])])


def main():
    stream = io.StringIO()
    pinned('cnf-opus-dec25-morning-review/audit.py')
    with redirect_stdout(stream):
        morning = runpy.run_path(str(R / 'cnf-opus-dec25-morning-review/audit.py'))
    assert stream.getvalue().encode() == pinned('cnf-opus-dec25-morning-review/audit.json')
    manifest = {e['source']: e for e in json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']}
    afternoon = json.loads(pinned('cnf-opus-dec25-afternoon-review/audit.json'))
    early = json.loads(pinned('cnf-opus-dec25-early-review/audit.json'))
    members = read_tsv(pinned('e25-01-backup-index/members.tsv'))
    option = {d['path'] for d in read_tsv(pinned('e25-01-backup-index/deposits.tsv'))}
    accepted = {h: set(v) for h, v in morning['answers'].items()}
    selected = {h: tuple(sorted((k, x['sha256']) for k, x in e['set']['roles'].items())) for h, e in manifest.items()}
    name = {h: e['id'] for h, e in manifest.items()}

    # trace: pairs in the option but not in the archive
    c43 = defaultdict(set)
    where43 = defaultdict(set)
    for m in members:
        c43[m['content_sha256']].add(m['deposit'])
        where43[m['content_sha256']].add((m['deposit'], None if m['member'] == '-' else m['member']))
    c45 = {d: {str(R / f) for f in fs} for d, fs in morning['copies'].items()}
    where45 = {d: {(str(p), m) for p, m in ms} for d, ms in morning['members'].items()}
    f45 = {str(R / str(Path(p).relative_to(R))) for p in map(str, morning['paths'])}
    assert option < f45 and len(f45 - option) == 2
    crit43 = {h: critical(c43, option, keys) for h, keys in accepted.items()}
    crit45 = {h: critical(c45, f45, keys) for h, keys in accepted.items()}
    n43 = sum(map(len, crit43.values()))
    n45 = sum(map(len, crit45.values()))
    assert (n43, n45) == (118, 116)
    assert all(crit45[h] <= crit43[h] for h in accepted)
    extra = sorted((name[h], f, h) for h in accepted for f in crit43[h] - crit45[h])
    assert [(i, str(Path(f).relative_to(R))) for i, f, _ in extra] == [
        ('02807', 'cnf-opus-dec17-review/evidence/'
                  '1eff9688fed841678da9b540ce94839e2ff82e0691c52a14e2557ae30a28f8da_v7k25.model.json.gz'),
        ('random3__200_2', 'cnf-opus-dec16-noon/proofs/random3__200_2.cnf')]
    assert {str(Path(f).relative_to(R)): 1 for _, f, _ in extra} == afternoon['two_deposit_extra_losses']
    loss_counts = {str(Path(f).relative_to(R)): dict(
        option=sorted(name[h] for h in accepted if f in crit43[h]),
        archive=sorted(name[h] for h in accepted if f in crit45[h])) for _, f, _ in extra}
    pairs_inputs43 = Counter(h for h in accepted if crit43[h])
    pairs_inputs45 = Counter(h for h in accepted if crit45[h])
    assert len(pairs_inputs43) == len(pairs_inputs45) == 105

    alt_receipt = {a['checked']['hashes']['model.json']: a for a in early['checked_alternatives']
                   if a['checked']['label'] == 'SAT'}
    proof_rows = [json.loads(s) for s in (R / 'cnf-opus-dec16-noon/proof-audit.jsonl').read_text().splitlines()]
    results = {}
    tmp = Path(tempfile.mkdtemp(prefix='e25-02-'))
    for ident, lost, h in extra:
        e = manifest[h]
        sel = selected[h]
        lost_roles = [r for r, d in sel if lost in c43[d] and len(c43[d] & option) == 1]
        assert len(lost_roles) == 1
        role = lost_roles[0]
        digest = dict(sel)[role]
        # files of the archive that hold any role of any accepted set of this original
        holders = sorted({f for key in accepted[h] for _, d in key for f in c45[d]})
        outside = sorted(set(holders) - option)
        assert len(outside) == 1
        # copies in a temporary directory, without the lost file
        copy = tmp / ident
        for f in holders:
            if f != lost:
                q = copy / f
                q.parent.mkdir(parents=True, exist_ok=True)
                q.write_bytes(Path(f).read_bytes())

        def available(d, files):
            for f, m in sorted(where45[d], key=lambda x: (x[0], x[1] or '')):
                if f in files and (copy / f).exists():
                    data = extract(copy / f, m)
                    assert sha256(body(data)).hexdigest() == d
                    return body(data), (f, m)
            return None, None

        def attempt(key, files):
            roles, used = {}, {}
            for r, d in key:
                data, loc = available(d, files)
                if data is not None:
                    roles[r] = data
                    used[r] = dict(deposit=str(Path(loc[0]).relative_to(R)), member=loc[1], sha256=d)
            if e['set']['part'] == 'proofs':
                row = next(x for x in proof_rows if x['id'] == ident)
                out = run('proofs', roles, row, ident, e['set']['verifier'])
            else:
                out = run('model', roles, verifier=e['set']['verifier'])
            if len(roles) < len(key):
                assert out['result'] == 'unavailable', out
            return dict(roles_from=used, missing=sorted(r for r, _ in key if r not in roles), **out)

        files45 = set(holders) - {lost}
        files43 = files45 & option
        rec = {}
        for key in sorted(accepted[h]):
            label = 'selected' if key == sel else 'alternate'
            rec[label] = dict(archive_without_lost=attempt(key, files45), option_without_lost=attempt(key, files43))
        ok = [k for k, v in rec.items() if v['archive_without_lost']['result'] == 'accepted']
        assert ok and all(v['option_without_lost']['result'] == 'unavailable' for v in rec.values())

        # what stays critical in the full archive, and what is lost with it
        others = sorted(crit45[h])
        assert others and lost not in others
        after = {}
        for o in others:
            files = set(holders) - {o}
            got = {('selected' if key == sel else 'alternate'): attempt(key, files)['result'] for key in sorted(accepted[h])}
            assert set(got.values()) == {'unavailable'}
            after[str(Path(o).relative_to(R))] = dict(
                role=sorted({r for key in accepted[h] for r, d in key if o in c45[d]}), sets=got)
        if len(accepted[h]) > 1:   # both witnesses lost together
            wit = {f for key in accepted[h] for r, d in key if r != 'cnf' for f in c45[d]}
            files = set(holders) - wit
            got = {('selected' if key == sel else 'alternate'): attempt(key, files)['result'] for key in sorted(accepted[h])}
            assert set(got.values()) == {'unavailable'}
            after['both witness files: ' + ', '.join(sorted(Path(f).name for f in wit))] = dict(role=['model.json'],
                                                                                                  sets=got)
        surviving = 'alternate' if 'alternate' in ok else 'selected'
        if surviving == 'alternate':
            alt_key = next(k for k in accepted[h] if k != sel)
            a = alt_receipt[dict(alt_key)['model.json']]
            receipt = dict(file='experiments/results/cnf-opus-dec25-early-review/audit.json',
                           path=f"$.checked_alternatives[id={a['id']}]", run=a['run'], call=a['call'])
            set_desc = dict(alt_key)
        else:
            receipt = {k: e['set']['receipt'][k] for k in ('file', 'path', 'run', 'call', 'check_record')
                       if k in e['set']['receipt']}
            set_desc = dict(sel)
        results[ident] = dict(
            source=h, verdict=e['verdict'], lost_file=str(Path(lost).relative_to(R)), lost_role=role,
            lost_role_sha256=digest, lost_role_holders_in_archive=[dict(deposit=str(Path(f).relative_to(R)), member=m) for f, m in sorted(where45[digest],
                                                                                   key=lambda x: (x[0], x[1] or ''))],
            protecting_file=str(Path(outside[0]).relative_to(R)),
            protection='another copy of the same role' if digest in {d for k in accepted[h] for r, d in k
                                                                    if outside[0] in c45[d]} else
                       'another accepted set',
            surviving_set=surviving, surviving_set_roles=set_desc, surviving_receipt=receipt,
            recovery=rec, critical_in_option=sorted(str(Path(f).relative_to(R)) for f in crit43[h]),
            critical_in_archive=sorted(str(Path(f).relative_to(R)) for f in crit45[h]),
            unavailable_after_other_critical_loss=after)

    # control: the surviving 02807 model, altered
    h = next(h for h, i in name.items() if i == '02807')
    alt_key = dict(next(k for k in accepted[h] if k != selected[h]))
    model = body(Path(next(f for f in c45[alt_key['model.json']])).read_bytes())
    cnf = body(Path(next(f for f in c45[alt_key['cnf']])).read_bytes())
    m = json.loads(model)
    assert m['format'] == 'oracle-model-1' and m['cnf_sha256'] == alt_key['cnf'] and m['true']
    flipped = dict(m, true=[])
    control = run('model', {'cnf': cnf, 'model.json': json.dumps(flipped).encode()},
                  verifier=manifest[h]['set']['verifier'])
    assert control['result'] == 'not accepted', control
    tmp_files = sorted(str(p.relative_to(tmp)) for p in tmp.rglob('*') if p.is_file())
    for p in sorted(tmp.rglob('*'), reverse=True):
        p.unlink() if p.is_file() else p.rmdir()
    tmp.rmdir()

    result = dict(task='E25-02', inputs=PINS, loss_pairs=dict(option=n43, archive=n45),
                  inputs_at_risk=dict(option=len(pairs_inputs43), archive=len(pairs_inputs45)),
                  extra_pairs=results, losses_of_the_two_files=loss_counts,
                  control=dict(change='02807 alternate model with an empty true list (every variable false), hash field kept',
                               **control),
                  temporary_copies=len(tmp_files))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'extra_losses.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps(result, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
