"""E25-04: the one answer that only the K20-22 y2018 bundle holds (02780, UNSAT).
  check       the selected cnf and certificate are read from e21-01-timer-deposit/k20-22-y2018.tar.gz, their digests
              compared with the C25-07 manifest, and the unchanged verifier/verify_certificate_v11.py is run as the
              Dec 23 noon receipt ran it (w.cnf and w.cert.json in a temporary directory);
  holders     every member of the 45 I22-05 deposits whose content is either digest (the morning review's content,
              re-read here for this one bundle), and every member name in the bundle containing the id or a 16-hex
              prefix of either digest;
  references  every occurrence of the full digests, their 16-hex prefixes and the id in the non-deposit files of
              D25-02's 103-file recovery list and in its nine history blobs: JSON paths for JSON / JSONL, line and
              column for CSV. The id counts only as a whole JSON string token or a whole CSV field;
  time        the archive table's timing class and records, the clock positions recorded by D25-04 and the I22-05
              calls with their statuses;
  alternate   the accepted sets of the morning review, the early review's alternatives, the other locations in the
              manifest and the D21-05 objects: none offers a second set or copy.
Control: a temporary copy of the certificate without its first pigeon group is not accepted by v11.
No reconstruction, producer, solver or new proof. Nothing outside this task's output directory is written.
Output: experiments/results/e25-04-single-copy-02780/single_copy.json
Run from the repository root: python3 -m experiments.claude_e25_04_single_copy_02780
Written by Opus (Claude Opus 5.5) for todo.md task E25-04.
"""
from contextlib import redirect_stdout
import csv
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
OUT = R / 'e25-04-single-copy-02780'
ID = '02780'
BUNDLE = R / 'e21-01-timer-deposit/k20-22-y2018.tar.gz'
D21_05 = R / 'd21-05-y2018-deposit/objects.tar.gz'
PINS = {'cnf-opus-dec25-morning-review/audit.py': 'c2c0a0b6a6ddcc9173ce205889e3cc16f1333e20d52ff4df8ea7e3966943d770',
        'cnf-opus-dec25-morning-review/audit.json': '0606b3885fadbd470e862bbffcf0fdd932384edbff54389b97990a59699ab111',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'd25-02-recovery-export/recovery_export.json':
            '2dd9117769c0ff8985ebcb04762ea13eaf67dbdd35b30098c6db64cbf27ffb44',
        'd25-02-recovery-export/recovery_files.txt': '334c94622b0d33a129aba92c97b2e6d2bf3480b43284833e25737174b5d5913d',
        'cnf-opus-dec25-early-review/audit.json': '48751580c9e983c6482b01a4b9de22b80b41e8914d50cd68e6d7b11638f086b6',
        'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4'}


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def body(data):
    return gzip.decompress(data) if data.startswith(b'\x1f\x8b') else data


def walk(x, path, hit):
    if isinstance(x, dict):
        for k in sorted(x):
            for kind in hit(k):
                yield f'{path} key {k!r}', kind
            yield from walk(x[k], f'{path}[{k!r}]', hit)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from walk(v, f'{path}[{i}]', hit)
    elif isinstance(x, str):
        for kind in hit(x):
            yield path, kind


def run_v11(cnf, cert):
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / 'w.cnf').write_bytes(cnf)
        (Path(tmp) / 'w.cert.json').write_bytes(cert)
        p = subprocess.run([sys.executable, '-I', str(Path.cwd() / 'verifier/verify_certificate_v11.py'),
                            'w.cert.json'], cwd=tmp, capture_output=True, text=True, timeout=600)
    out = (p.stdout + p.stderr).strip()
    return dict(rc=p.returncode, output=out.splitlines()[-1][:160] if out else '',
                result='accepted' if p.returncode == 0 and out == 'ACCEPT' else 'not accepted')


def main():
    stream = io.StringIO()
    pinned('cnf-opus-dec25-morning-review/audit.py')
    with redirect_stdout(stream):
        morning = runpy.run_path(str(R / 'cnf-opus-dec25-morning-review/audit.py'))
    assert stream.getvalue().encode() == pinned('cnf-opus-dec25-morning-review/audit.json')
    entry = next(e for e in json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest'] if e['id'] == ID)
    roles = {r: x['sha256'] for r, x in entry['set']['roles'].items()}
    C, W = roles['cnf'], roles['cert.json']
    assert entry['verdict'] == 'UNSAT' and set(roles) == {'cnf', 'cert.json'}
    assert entry['set']['verifier'] == 'verifier/verify_certificate_v11.py'
    assert entry['other_accepted_sets'] == 0 and all(not x['other_locations'] for x in entry['set']['roles'].values())

    # check
    names = {}
    with tarfile.open(BUNDLE, 'r|*') as t:
        for item in t:
            if item.isfile():
                names[item.name] = t.extractfile(item).read()
    data = {r: body(names[entry['set']['roles'][r]['member']]) for r in roles}
    assert all(sha256(data[r]).hexdigest() == roles[r] for r in roles)
    cert = json.loads(data['cert.json'])
    assert cert['cnf_sha256'] == C and 'proof' not in cert
    check = run_v11(data['cnf'], data['cert.json'])
    assert check['result'] == 'accepted', check

    # holders across the 45 deposits
    holders = {r: sorted([str(Path(p).relative_to(R)), m] for p, m in morning['members'][d]) for r, d in roles.items()}
    assert all(len(v) == 1 and v[0][0] == str(BUNDLE.relative_to(R)) for v in holders.values())
    same_content = {r: sorted(n for n, b in names.items() if sha256(body(b)).hexdigest() == d) for r, d in roles.items()}
    assert same_content == {r: [entry['set']['roles'][r]['member']] for r in roles}
    name_hits = sorted(n for n in names if ID in n or C[:16] in n or W[:16] in n)
    assert name_hits == sorted(entry['set']['roles'][r]['member'] for r in roles)
    d21 = set()
    with tarfile.open(D21_05, 'r|*') as t:
        for item in t:
            if item.isfile():
                d21.add(sha256(body(t.extractfile(item).read())).hexdigest())
    assert C not in d21 and W not in d21
    deposits45 = {str(p) for p in morning['paths']}

    # references
    tokens = {'cnf digest': C, 'certificate digest': W}

    def hit(s):
        out = []
        for label, d in tokens.items():
            if d in s:
                out.append(f'{label} (full)')
            elif d[:16] in s:
                out.append(f'{label} (16-hex prefix only)')
        if re.search(rf'(?<![0-9A-Za-z_.]){ID}(?![0-9A-Za-z.])', s) and not re.fullmatch(r'[0-9 .-]+', s.strip()) \
                or s == ID:
            out.append('id')
        return out

    def scan(label, text):
        refs = []
        if label.endswith('.json'):
            try:
                refs = [dict(at=p, kind=k) for p, k in walk(json.loads(text), '$', hit)]
            except json.JSONDecodeError:
                refs = None
        if label.endswith('.jsonl'):
            for n, line in enumerate(text.splitlines(), 1):
                if line.strip():
                    refs += [dict(at=f'line {n} {p}', kind=k) for p, k in walk(json.loads(line), '$', hit)]
        elif label.endswith('.csv'):
            for n, row in enumerate(csv.reader(io.StringIO(text)), 1):
                for i, cell in enumerate(row):
                    for k in hit(cell):
                        if k != 'id' or cell == ID:
                            refs.append(dict(at=f'line {n} column {i + 1}', kind=k))
        elif not refs and not label.endswith(('.json', '.jsonl')):
            refs = [dict(at=f'line {n}', kind=f'{lab} (full)') for n, line in enumerate(text.splitlines(), 1)
                    for lab, d in tokens.items() if d in line]
        return refs

    recovery = pinned('d25-02-recovery-export/recovery_files.txt').decode().split()
    references = {}
    for f in recovery:
        if f in deposits45:
            continue
        refs = scan(f, Path(f).read_text(errors='replace'))
        if refs:
            references[f] = refs
    history = {}
    for r in json.loads(pinned('d25-02-recovery-export/recovery_export.json'))['history_references']:
        text = subprocess.run(['git', 'cat-file', 'blob', r['blob']], capture_output=True, text=True,
                              check=True).stdout
        refs = scan(r['path'], text)
        if refs:
            history[f"{r['rev']}:{r['path']}"] = refs
    kinds = {}
    for group in (references, history):
        for f, refs in group.items():
            for x in refs:
                kinds.setdefault(x['kind'], set()).add(f)
    prefix_only = {f: [x['at'] for x in refs if 'prefix only' in x['kind']]
                   for f, refs in {**references, **history}.items() if any('prefix only' in x['kind'] for x in refs)}

    # time and alternates
    row = next(r for r in json.loads(pinned('u24-08-archive-table/archive_table.json'))['rows'] if r['source'] == C)
    index = next(r for r in json.loads((R / 'i22-05-aggregate-index/index.json').read_text())['rows']
                 if r['source'] == C)
    calls = [dict(run=x['run'], call=x['call'], status=x['status'], timeout=x['timeout'],
                  roles=sorted(x['roles']), result=x['result']) for x in index['refs']]
    early = json.loads(pinned('cnf-opus-dec25-early-review/audit.json'))
    alternates = [a for a in early['checked_alternatives'] if a['source'] == C]
    sets = sorted(sorted(k) for k in morning['answers'][C])
    assert len(sets) == 1 and not alternates and len(morning['replay'][C]) == 1

    # control: certificate without its first pigeon group
    bad = dict(cert, pigeons=cert['pigeons'][1:])
    control = run_v11(data['cnf'], json.dumps(bad).encode())
    assert control['result'] == 'not accepted'

    result = dict(
        task='E25-04', inputs=PINS, id=ID, source=C, verdict='UNSAT',
        roles={r: dict(sha256=d, deposit=str(BUNDLE.relative_to(R)), member=entry['set']['roles'][r]['member'],
                       stored_bytes=len(names[entry['set']['roles'][r]['member']]))
               for r, d in roles.items()},
        certificate=dict(format=cert['format'], kind=cert['kind'], names_external_proof=False,
                         pigeon_groups=len(cert['pigeons'])),
        check=dict(verifier='verifier/verify_certificate_v11.py', invocation='python3 -I <verifier> w.cert.json',
                   receipt=f"{entry['set']['receipt']['file']} {entry['set']['receipt']['path']}", **check),
        holders_in_45_deposits=holders, bundle_members=len(names), members_with_same_content=same_content,
        bundle_member_names_matching_id_or_prefix=name_hits, in_d21_05=False,
        references={f: refs for f, refs in sorted(references.items())},
        history_references=history,
        reference_files_by_kind={k: len(v) for k, v in sorted(kinds.items())},
        prefix_only_aliases=prefix_only,
        time=dict(timed=entry['timed'], timeout_only=entry['timeout_only'], timing=row['timing'],
                  qualifying_class=row['qualifying_class'], qualifying_records=row['qualifying_records'],
                  strongest_class=row['strongest_class'], strongest_records=row['strongest_records'],
                  invocations=row['invocations'], i22_05_calls=calls),
        alternate=dict(accepted_sets=len(sets), early_review_alternatives=0, manifest_other_locations=0,
                       d21_05_holds_cnf=False, d21_05_holds_certificate=False, replay_sets=len(morning['replay'][C])),
        control=dict(change='certificate without its first pigeon group', **control))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'single_copy.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps(result, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
