"""F25-01: corrected digest columns for the 282 qualifying positions.
E25-06's fields.csv kept one `exec_input_digest` column, filled from the top-level `sha256` only; the five K20-20 rows
carry their input digest inside the final event (`exit.last_event.sha256`) and were left blank. This module re-reads
every position from its original log (each log equal to the history revision D25-02 recorded) and keeps every full
sha256 found in the row in its own column, with its JSON path inside the row:
  top-level input   `$.sha256`                  (D17-01, R19-02)
  nested input      `$.exit.last_event.sha256`  (K20-20)
  witness           `$.witness_sha256`          (K20-21; a model for SAT, a certificate for UNSAT)
Any other 64-hex string anywhere in a row is an error. K20-21's 16-hex `name` is recorded as a name prefix, not a digest.
Each digest is related to the archive: an input digest to the manifest's cnf role (the source), a witness digest to the
Dec 23 evening review's retained record of the same run, tag and input, and to the selected set. For certificates the
retained proof digest is listed as supplied later, since the log has none. Positions without a retained record are
listed as unmatched with whatever the log identifies.
The validator applies semantic rules only (input fields must equal the source cnf; top-level and nested inputs must
agree; a witness field must equal a model or certificate of the same original, never its input; no stray digests).
Controls run on disposable copies of the original log files: a wrong nested digest, a top-level input conflicting with
the nested one, a witness digest substituted for an input and an input digest substituted for a witness.
E25-06's files are pinned and not rewritten. No producer, solver or checker is run.
Outputs: experiments/results/f25-01-digest-columns/{digest_columns.csv, digests.json}
Run from the repository root: python3 -m experiments.claude_f25_01_digest_columns
Written by Opus (Claude Opus 5.5) for todo.md task F25-01.
"""
from collections import Counter
import copy
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

R = Path('experiments/results')
OUT = R / 'f25-01-digest-columns'
PINS = {'e25-06-exit-witness/fields.csv': '4fabb9d31d35fa527154bfa05bcee414d987d707ed05e2bec5fcc6feda3e6e78',
        'e25-05-timing-companion/positions.csv': '44a78233072e9070d4dc9c698f3a2aa11d68033e8de62d614eb97f08e18988dc',
        'e25-05-timing-companion/timing_companion.csv':
            '00b463cd4ba026a816e16a610001266a1076937b6ce72be66f6c7eae0f227e58',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'cnf-opus-dec23-evening-review/audit.json': 'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2',
        'cnf-opus-dec25-evening-review/audit.json': '3edb6e4956ad2566d3043301f5765d11e04e85c2fb2b2c220744adb468cf1cd2',
        'd25-02-recovery-export/recovery_export.json':
            '2dd9117769c0ff8985ebcb04762ea13eaf67dbdd35b30098c6db64cbf27ffb44'}
FIELDS = {'$.sha256': 'top_input', '$.exit.last_event.sha256': 'nested_input', '$.witness_sha256': 'witness'}
HEX64 = re.compile(r'^[0-9a-f]{64}$')


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def table(p, key):
    rows = list(csv.DictReader(io.StringIO(pinned(p).decode())))
    out = {r[key]: r for r in rows}
    assert len(out) == len(rows)
    return out


def parse(log, data):
    """Rows of one log, keyed by position as E25-05 names them."""
    if log.endswith('.jsonl'):
        return {f'{log} line {i} $': json.loads(x) for i, x in enumerate(data.splitlines(), 1)}
    obj = json.loads(data)
    label, rows = (('y2018.rows', obj['y2018']['rows']) if 'y2018' in obj else
                   ('T19-23', obj['T19-23']) if 'T19-23' in obj else ('rows', obj['rows']))
    return {f'{log} $.{label}[{i}]': r for i, r in enumerate(rows)}


def walk(x, path='$'):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from walk(v, f'{path}.{k}')
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from walk(v, f'{path}[{i}]')
    else:
        yield path, x


class Archive:
    def __init__(self):
        self.manifest = {m['source']: m for m in json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']}
        verified = json.loads(pinned('cnf-opus-dec23-evening-review/audit.json'))['verified']
        self.retained = {(v['run'], v['call'], v['hashes']['cnf']): (i, v) for i, v in enumerate(verified)}
        assert len(self.retained) == len(verified) == 252 and len(self.manifest) == 312
        self.cnf_runs = Counter(v['hashes']['cnf'] for v in verified)


def derive(row, pos, arc):
    """Digest columns of one position and the semantic errors found in its row."""
    src = pos['source']
    m = arc.manifest[src]
    roles = {a: b['sha256'] for a, b in m['set']['roles'].items()}
    wrole = 'model.json' if m['verdict'] == 'SAT' else 'cert.json'
    errors = []
    found = {}
    for path, v in walk(row):
        if isinstance(v, str) and HEX64.match(v):
            if path not in FIELDS:
                errors.append(f'full digest at unexpected field {path}')
            else:
                found[FIELDS[path]] = (path, v)
    top, nested, wit = (found.get(k, ('', ''))[1] for k in ('top_input', 'nested_input', 'witness'))
    rec = arc.retained.get((pos['run'], pos['tag'], src))
    later = rec[1]['hashes'] if rec else {}
    for name, d in (('top-level input', top), ('nested input', nested)):
        if d and d != src:
            what = [r for r, h in {**roles, **later}.items() if h == d and r != 'cnf']
            errors.append(f'{name} {d[:12]}… is ' + (f'the {what[0]} digest, not the input' if what else
                                                      'not the source cnf'))
    if top and nested and top != nested:
        errors.append('top-level and nested input digests conflict')
    if wit:
        if wit in (src, roles['cnf']):
            errors.append('witness field holds the input digest')
        elif not later or later.get(wrole) != wit:
            errors.append(f'witness {wit[:12]}… is not the retained {wrole} of this run and tag')
    name = row.get('name', '')
    prefix = ''
    if re.fullmatch(r'[0-9a-f]{16}', str(name)):
        prefix = name
        if not src.startswith(name):
            errors.append('16-hex name is not a prefix of the source')
    col = dict(
        position=pos['position'], id=pos['id'], log=pos['log'], run=pos['run'], tag=pos['tag'], cls=pos['cls'],
        verdict=m['verdict'],
        top_input_field=found.get('top_input', ('',))[0], top_input_sha256=top,
        top_input_vs_source=('equal' if top == src else 'different') if top else 'not logged',
        nested_input_field=found.get('nested_input', ('',))[0], nested_input_sha256=nested,
        nested_input_vs_source=('equal' if nested == src else 'different') if nested else 'not logged',
        input_logged=('top-level' if top else 'nested' if nested else 'none'),
        name_prefix=prefix, name_prefix_of_source=('yes' if prefix and src.startswith(prefix) else '') if prefix else '',
        witness_field=found.get('witness', ('',))[0], witness_role=wrole if wit else '', witness_sha256=wit,
        witness_vs_retained=('equal' if later.get(wrole) == wit else 'different') if wit else 'not logged',
        witness_vs_selected=('equal' if roles.get(wrole) == wit else 'different') if wit else 'not logged',
        proof_sha256_later=later.get('rup', '') if wit else '',
        later_record=f'cnf-opus-dec23-evening-review/audit.json $.verified[{rec[0]}]' if rec else '',
        matched='retained' if rec else 'unmatched',
        retained_elsewhere=str(arc.cnf_runs[src] if not rec else ''))
    return col, errors


def build(raw, positions, arc):
    cols, errs = [], {}
    for loc in sorted(positions, key=lambda k: (positions[k]['log'], int(re.findall(r'\d+', k)[-1]))):
        c, e = derive(raw[loc], positions[loc], arc)
        cols.append(c)
        if e:
            errs[loc] = e
    return cols, errs


def logs_from(root, logs):
    raw = {}
    for log in logs:
        raw.update(parse(log, (root / log).read_bytes()))
    return raw


def main():
    positions = table('e25-05-timing-companion/positions.csv', 'position')
    chosen = table('e25-05-timing-companion/timing_companion.csv', 'match_position')
    old = table('e25-06-exit-witness/fields.csv', 'position')
    evening = json.loads(pinned('cnf-opus-dec25-evening-review/audit.json'))
    arc = Archive()
    logs = sorted({p['log'] for p in positions.values()})
    assert len(logs) == 8 and len(positions) == 282
    history = json.loads(pinned('d25-02-recovery-export/recovery_export.json'))['history_references']
    log_pins = {}
    for log in logs:
        e, = [v for v in history if v['path'] == str(R / log)]
        data = (R / log).read_bytes()
        assert data == subprocess.run(['git', 'show', f"{e['commit']}:{R / log}"], capture_output=True,
                                      check=True).stdout, log
        log_pins[log] = sha256(data).hexdigest()
    assert log_pins == evening['log_sha256']
    raw = logs_from(R, logs)
    cols, errs = build(raw, positions, arc)
    assert not errs, errs
    by = {c['position']: c for c in cols}

    # counts the task names
    top = [c for c in cols if c['top_input_sha256']]
    nested = [c for c in cols if c['nested_input_sha256']]
    wit = [c for c in cols if c['witness_sha256']]
    assert len(top) == 9 and all(c['top_input_vs_source'] == 'equal' and c['matched'] == 'retained' for c in top)
    assert len(nested) == 5 and all(c['nested_input_vs_source'] == 'equal' and c['matched'] == 'unmatched'
                                    and c['run'] == 'K20-20' for c in nested)
    assert not any(c['top_input_sha256'] and c['nested_input_sha256'] for c in cols)
    assert len(wit) == 12 and all(c['witness_vs_retained'] == 'equal' for c in wit)
    assert Counter(c['witness_role'] for c in wit) == {'model.json': 6, 'cert.json': 6}
    assert all(bool(c['proof_sha256_later']) == (c['witness_role'] == 'cert.json') for c in wit)
    assert Counter(c['cls'] for c in wit) == evening['logged_witness_classes']
    assert all((c['witness_vs_selected'] == 'equal') == (c['cls'] != 'different_set') for c in wit)
    assert [dict(position=c['position'], id=c['id'], input_sha256=c['nested_input_sha256']) for c in
            sorted(nested, key=lambda c: c['id'])] == evening['nested_input_digests']
    category = Counter(('logged witness' if c['witness_sha256'] else 'top-level input only' if c['top_input_sha256']
                        else 'nested input only' if c['nested_input_sha256'] else 'no full digest')
                       + (', retained' if c['matched'] == 'retained' else ', unmatched') for c in cols)
    assert category == evening['positions']
    sel = Counter(('logged witness' if by[k]['witness_sha256'] else 'top-level input only'
                   if by[k]['top_input_sha256'] else 'no full digest') + ', retained' for k in chosen)
    assert sel == evening['selected_calls']
    prefixes = [c for c in cols if c['name_prefix']]
    assert len(prefixes) == 12 and all(c['name_prefix_of_source'] == 'yes' for c in prefixes)

    # the correction against E25-06's columns
    diff = Counter()
    for c in cols:
        o = old[c['position']]
        assert o['exec_input_digest'] == c['top_input_sha256'] and o['exec_witness_digest'] == c['witness_sha256']
        assert (o['later_record'] or '') == c['later_record']
        if c['nested_input_sha256']:
            assert o['exec_input_digest'] == '' and o['exec_input_digest_vs_source'] == 'not logged'
            diff['nested input digest blank in E25-06'] += 1
    assert diff == {'nested input digest blank in E25-06': 5}

    unmatched = [c for c in cols if c['matched'] == 'unmatched']
    assert len(unmatched) == 30
    unmatched_rows = [dict(position=c['position'], id=c['id'], run=c['run'], tag=c['tag'], verdict=c['verdict'],
                           logged=c['input_logged'] if c['input_logged'] != 'none' else 'no full digest',
                           input_sha256=c['nested_input_sha256'] or c['top_input_sha256'],
                           retained_records_for_input_in_other_runs=int(c['retained_elsewhere'])) for c in unmatched]

    # controls on disposable copies of the original logs
    def control(log, loc, change, label):
        tmp = Path(tempfile.mkdtemp(prefix='f25-01-'))
        try:
            dst = tmp / log
            dst.parent.mkdir(parents=True)
            shutil.copyfile(R / log, dst)
            rows = parse(log, dst.read_bytes())
            row = copy.deepcopy(rows[loc])
            change(row)
            if log.endswith('.jsonl'):
                lines = dst.read_bytes().splitlines()
                lines[int(loc.split()[-2]) - 1] = json.dumps(row).encode()
                dst.write_bytes(b'\n'.join(lines) + b'\n')
            else:
                obj = json.loads(dst.read_bytes())
                i = int(re.findall(r'\[(\d+)\]', loc)[-1])
                (obj['y2018']['rows'] if 'y2018' in obj else obj['T19-23'] if 'T19-23' in obj else obj['rows'])[i] = row
                dst.write_text(json.dumps(obj))
            craw = logs_from(tmp, [log])
            ccols, cerrs = build(craw, {k: v for k, v in positions.items() if v['log'] == log}, arc)
            assert (R / log).read_bytes() == subprocess.run(['git', 'show', f'HEAD:{R / log}'], capture_output=True,
                                                            check=True).stdout
        finally:
            shutil.rmtree(tmp)
        assert list(cerrs) == [loc], cerrs
        return dict(control=label, position=loc, result='rejected', errors=cerrs[loc])

    k20 = nested[0]['position']
    k21 = next(c for c in wit if c['witness_role'] == 'model.json')
    d17 = next(c for c in top if c['log'].startswith('d17-01'))
    other = sorted(s for s in arc.manifest if s != positions[k20]['source'])[0]
    d17_model = arc.manifest[positions[d17['position']]['source']]['set']['roles']['model.json']['sha256']

    def wrong_nested(r):
        r['exit']['last_event']['sha256'] = other

    def conflicting(r):
        r['sha256'] = other

    def witness_as_input(r):
        r['sha256'] = d17_model

    def input_as_witness(r):
        r['witness_sha256'] = positions[k21['position']]['source']

    controls = [control(positions[k20]['log'], k20, wrong_nested, 'wrong nested input digest'),
                control(positions[k20]['log'], k20, conflicting, 'top-level input conflicting with the nested one'),
                control(d17['log'], d17['position'], witness_as_input, 'model digest substituted for the input'),
                control(k21['log'], k21['position'], input_as_witness, 'input digest substituted for the witness')]
    assert any('conflict' in e for e in controls[1]['errors'])
    assert any('model.json digest, not the input' in e for e in controls[2]['errors'])
    assert controls[3]['errors'] == ['witness field holds the input digest']

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'digest_columns.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, list(cols[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(cols)
    result = dict(
        task='F25-01', inputs=PINS, log_sha256=log_pins,
        fields={v: k for k, v in FIELDS.items()},
        counts=dict(top_level_input=len(top), nested_input=len(nested), witness=len(wit),
                    witness_roles=dict(Counter(c['witness_role'] for c in wit)),
                    witness_classes=dict(Counter(c['cls'] for c in wit)),
                    certificates_with_proof_digest_only_later=sum(bool(c['proof_sha256_later']) for c in wit),
                    name_prefixes=len(prefixes), positions=dict(category),
                    chosen_calls=dict(sel)),
        digests=[dict(position=c['position'], id=c['id'], field=c[f + '_field'], sha256=c[f + '_sha256'],
                      kind=f if f != 'witness' else c['witness_role'],
                      equals=('source cnf' if f != 'witness' else
                              'retained ' + c['witness_role'] + (', selected' if c['witness_vs_selected'] == 'equal'
                                                                  else ', not selected')),
                      later_record=c['later_record'] or 'none')
                 for f in ('top_input', 'nested_input', 'witness') for c in cols if c[f + '_sha256']],
        unmatched=unmatched_rows,
        correction_of_e25_06=dict(diff),
        controls=controls)
    (OUT / 'digests.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(counts=result['counts'], controls=[c['control'] for c in controls]), indent=1))


if __name__ == '__main__':
    main()
