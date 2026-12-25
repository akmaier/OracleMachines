"""F25-08: one corrected timing companion for the 215 chosen calls, with a read-only validation command.
Each row is keyed by its match position and source digest and joins what F25-01 to F25-04 established:
  receipt (F25-04)  receipt run, call and path, and whether the receipt is the matched call;
  timing  (F25-02)  pooled flag, clock / checker / total under their source field names, the component sum;
  digests (F25-01)  which full digests the original row logs, and in which field;
  evidence (F25-03) the roles the set needs, how each is fixed (logged, via witness, later only), the exit record.
Every cell is recomputed from the raw logs (each equal to its D25-02 history revision) and the pinned archive records
(C25-07 manifest, Dec 23 noon replay, Dec 23 evening verified records, the K20-21 witness files); the four F25 outputs
must agree with the recomputation cell by cell. summary.json holds the counts and printed-decimal sums of the table.
Validation (read-only, writes nothing):
  python3 -m experiments.claude_f25_08_companion --check [DIR]
recomputes every row and every summary cell from the sources and compares them with DIR/companion.csv and
DIR/summary.json (default: this task's output directory); it prints OK or the differing cells and exits 0 or 1.
The build also tests it on a disposable copy with one incorrect summary cell (and one with one incorrect row cell).
E25 files are only read; their pins are asserted.
Outputs: experiments/results/f25-08-companion/{companion.csv, summary.json, check.json}
Run from the repository root: python3 -m experiments.claude_f25_08_companion
Written by Opus (Claude Opus 5.5) for todo.md task F25-08.
"""
from collections import Counter
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from experiments import claude_f25_02_timing_fields as f2
from experiments import claude_f25_03_call_evidence as f3
from experiments import claude_f25_04_receipt_links as f4

R = Path('experiments/results')
OUT = R / 'f25-08-companion'
PINS = {'e25-05-timing-companion/timing_companion.csv':
            '00b463cd4ba026a816e16a610001266a1076937b6ce72be66f6c7eae0f227e58',
        'e25-05-timing-companion/positions.csv': '44a78233072e9070d4dc9c698f3a2aa11d68033e8de62d614eb97f08e18988dc',
        'e25-06-exit-witness/fields.csv': '4fabb9d31d35fa527154bfa05bcee414d987d707ed05e2bec5fcc6feda3e6e78',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'cnf-opus-dec23-noon-review/replay.json': '9bf9c56cde0ee556bb7c96faebd497a7224dc5cfebdc3f8b8d174bc8b0165b10',
        'cnf-opus-dec23-evening-review/audit.json': 'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2',
        'd25-02-recovery-export/recovery_export.json':
            '2dd9117769c0ff8985ebcb04762ea13eaf67dbdd35b30098c6db64cbf27ffb44',
        'f25-01-digest-columns/digest_columns.csv': '16b9fd0244442c2d73058acaa06f419838253bc359e434c1226c536ac645a07c',
        'f25-02-timing-fields/companion_totals.csv': 'e54640ee008c38b14276a308b81eed09a82b132df90977519be609dd8916f7f6',
        'f25-03-call-evidence/call_evidence.csv': '04a11696606fbd20bc8dec658e5ee3edfbc4d38e33eb4071edb7df0ebd0a667a',
        'f25-04-receipt-links/receipt_links.csv': '402a10cbf7bbb8bfb7a058e4cfba89a5b1ffd67cb95a5960e0c223e17bc36e82'}
MODULES = {'experiments/claude_f25_02_timing_fields.py': '4db29e894f65de55174d53e09a1d63fedbfe6f147ddb5f0f89c2971fd649a1f3',
           'experiments/claude_f25_03_call_evidence.py': '2e8bce0d20dc7b44cab76145ce15ce4f152f2d361776e7e7a5862ea24ecb8134',
           'experiments/claude_f25_04_receipt_links.py': '8d63224edd87472a8c85a1b75b40e8b8bc059e7b80a57d03abacc5ebe799acde'}
E25_OUTPUTS = {'e25-05-timing-companion/companion.json': 'a3ae9f58f044a3690b4427cbf0380ab5342138980d31a29aa365108e57a74e32',
               'e25-06-exit-witness/exit_witness.json': 'ec0999c8d10b83e4db0d2c9f3c758f7681cc0992f5ac053d5eefd74afe39bfbc'}
DIGEST_FIELDS = (('top_input', ('sha256',)), ('nested_input', ('exit', 'last_event', 'sha256')),
                 ('witness', ('witness_sha256',)))
COLUMNS = ['position', 'source', 'id', 'verdict', 'match', 'match_run', 'match_tag', 'pooled', 'exit_recorded',
           'receipt_run', 'receipt_call', 'receipt_path', 'receipt_is_match', 'verified_record',
           'clock_field', 'clock_value', 'checker_value', 'total_field', 'total_value', 'component_sum',
           'logged_fields', 'roles_needed', 'input', 'witness', 'proof', 'evidence']


def pinned(p, pins=PINS):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == pins[p], p
    return b


def table(p):
    return list(csv.DictReader(io.StringIO(pinned(p).decode())))


def get(row, path):
    for k in path:
        if not isinstance(row, dict) or k not in row:
            return None
        row = row[k]
    return row


def sources():
    """Everything a row is recomputed from; asserts the pins and the history revisions of the logs."""
    for p, h in MODULES.items():
        assert sha256(Path(p).read_bytes()).hexdigest() == h, p
    for p in E25_OUTPUTS:
        pinned(p, E25_OUTPUTS)
    positions = {r['position']: r for r in table('e25-05-timing-companion/positions.csv')}
    e25 = table('e25-05-timing-companion/timing_companion.csv')
    manifest = {m['source']: m for m in json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']}
    replay = json.loads(pinned('cnf-opus-dec23-noon-review/replay.json'))
    verified = json.loads(pinned('cnf-opus-dec23-evening-review/audit.json'))
    history = json.loads(pinned('d25-02-recovery-export/recovery_export.json'))['history_references']
    raw = {}
    for log in sorted({p['log'] for p in positions.values()}):
        e, = [v for v in history if v['path'] == str(R / log)]
        data = (R / log).read_bytes()
        assert data == subprocess.run(['git', 'show', f"{e['commit']}:{R / log}"], capture_output=True,
                                      check=True).stdout, log
        raw.update(f2.parse(log, data))
    return dict(positions=positions, e25=e25, manifest=manifest, replay=replay, verified=verified, raw=raw)


def compute(src):
    """The 215 rows, recomputed from the raw logs and the archive records."""
    rows = []
    for c in src['e25']:
        loc, h = c['match_position'], c['source']
        p, m, r = src['positions'][loc], src['manifest'][h], src['raw'][loc]
        log = p['log']
        rec = f4.resolve_json(src['replay'], c['receipt_path'])
        v = f4.resolve_json(src['verified'], c['match_verified_record'].split(' ', 1)[1])
        sel = {a: b['sha256'] for a, b in m['set']['roles'].items()}
        assert rec['hashes'] == sel == v['hashes'] and rec['hashes']['cnf'] == h
        tag = f4.row_tag(r)
        assert (f4.RUNS[log.split('/')[0]], tag, v['run'], v['call']) == (p['run'], p['tag'], p['run'], p['tag'])
        assert r.get('id', r.get('name')) == m['id'] and r['result'] == 'certified'
        verdict = {'model:ok': 'SAT', 'cert:ok': 'UNSAT'}[r['replay']]
        t, errors = f2.fields(r, log)
        assert not errors, (loc, errors)
        logged = {name: get(r, path) for name, path in DIGEST_FIELDS if isinstance(get(r, path), str)}
        wrole = 'model.json' if 'model.json' in sel else 'cert.json'
        wfile = None
        if 'witness' in logged:
            role = m['set']['roles'][wrole]
            assert logged['witness'] == role['sha256']
            wfile = json.loads(f3.member_bytes(role))
        for k in ('top_input', 'nested_input'):
            assert logged.get(k, h) == h
        ev = f3.evidence(dict(top_input_sha256=logged.get('top_input', ''),
                              nested_input_sha256=logged.get('nested_input', ''),
                              witness_sha256=logged.get('witness', ''), name_prefix=''),
                         sel, wfile, v['hashes'], 'exit' in r)
        rows.append(dict(
            position=loc, source=h, id=m['id'], verdict=verdict, match=p['cls'], match_run=p['run'], match_tag=tag,
            pooled=p['clock'], exit_recorded=ev['exit_recorded'], receipt_run=rec['run'], receipt_call=rec['call'],
            receipt_path=c['receipt_path'],
            receipt_is_match='yes' if (rec['run'], rec['call']) == (p['run'], tag) else 'no: same tag, other run'
            if rec['call'] == tag else 'no',
            verified_record=c['match_verified_record'],
            clock_field=t['clock_field'], clock_value=t['clock_value'], checker_value=t['checker_value'],
            total_field=t['total_field'], total_value=t['total_value'], component_sum=t['component_sum'],
            logged_fields=';'.join(f"{k}={'$.' + '.'.join(dict(DIGEST_FIELDS)[k])}" for k in sorted(logged)) or 'none',
            roles_needed='+'.join(sorted(sel)), input=ev['input'], witness=ev['witness'], proof=ev['proof'],
            evidence=ev['evidence']))
    return rows


def summarize(rows):
    def dsum(key, pred=lambda r: True):
        return str(sum((Decimal(r[key]) for r in rows if r[key] and pred(r)), Decimal(0)))
    pooled = lambda r: r['pooled'].startswith('pooled')
    count = lambda k: dict(sorted(Counter(r[k] for r in rows).items()))
    return dict(rows=len(rows), originals=len({r['source'] for r in rows}),
                verdict=count('verdict'), match=count('match'), pooled=count('pooled'),
                exit_recorded=count('exit_recorded'), receipt_is_match=count('receipt_is_match'),
                total_field=count('total_field'), roles_needed=count('roles_needed'), input=count('input'),
                witness=count('witness'), proof=count('proof'), evidence=count('evidence'),
                logged_fields=count('logged_fields'),
                sums=dict(component_sum_all=dsum('component_sum'),
                          component_sum_pooled=dsum('component_sum', pooled),
                          component_sum_serial=dsum('component_sum', lambda r: not pooled(r)),
                          total_value_logged=dsum('total_value'),
                          clock_value_all=dsum('clock_value'), checker_value_all=dsum('checker_value')))


def validate(directory):
    """Read-only: recompute rows and summary from the sources and compare with directory's files."""
    src = sources()
    rows = compute(src)
    want = summarize(rows)
    errors = []
    try:
        got = list(csv.DictReader((directory / 'companion.csv').open(newline='')))
        summary = json.loads((directory / 'summary.json').read_text())
    except (OSError, ValueError) as e:
        return [f'unreadable: {e}']
    if [list(g) for g in got[:1]] != [COLUMNS]:
        errors.append('companion.csv columns differ')
    by = {(g.get('position'), g.get('source')): g for g in got}
    if len(by) != len(got) or len(got) != len(rows):
        errors.append(f'companion.csv has {len(got)} rows, expected {len(rows)} distinct')
    for r in rows:
        g = by.get((r['position'], r['source']))
        if g is None:
            errors.append(f"row {r['id']} ({r['position']}) missing")
            continue
        for k in COLUMNS:
            if g.get(k) != r[k]:
                errors.append(f"row {r['id']} cell {k}: {g.get(k)!r}, recomputed {r[k]!r}")

    def walk(a, b, path):
        if isinstance(b, dict):
            for k in sorted(set(a) | set(b) if isinstance(a, dict) else b):
                walk(a.get(k) if isinstance(a, dict) else None, b.get(k), f'{path}.{k}')
        elif a != b:
            errors.append(f'summary {path}: {a!r}, recomputed {b!r}')
    walk(summary, want, 'summary')
    return errors


def main():
    if '--check' in sys.argv:
        i = sys.argv.index('--check')
        directory = Path(sys.argv[i + 1]) if len(sys.argv) > i + 1 else OUT
        errors = validate(directory)
        print('OK' if not errors else '\n'.join(errors))
        sys.exit(1 if errors else 0)

    src = sources()
    rows = compute(src)
    # the four F25 outputs agree with the recomputation, by position and source digest
    f1 = {r['position']: r for r in table('f25-01-digest-columns/digest_columns.csv')}
    t2 = {r['match_position']: r for r in table('f25-02-timing-fields/companion_totals.csv')}
    e3 = {r['position']: r for r in table('f25-03-call-evidence/call_evidence.csv')}
    l4 = {r['match_position']: r for r in table('f25-04-receipt-links/receipt_links.csv')}
    for r in rows:
        loc = r['position']
        a, b, c, d = f1[loc], t2[loc], e3[loc], l4[loc]
        assert a['id'] == b['id'] == c['id'] == d['id'] == r['id'] and b['source'] == d['source'] == r['source']
        assert c['cnf_sha256'] == r['source'] and c['chosen'] == 'yes'
        assert ';'.join(k for k in ('top_input', 'nested_input', 'witness') if a[k + '_sha256']) == \
            ';'.join(x.split('=')[0] for x in r['logged_fields'].split(';') if x != 'none')
        for k in ('pooled', 'clock_field', 'clock_value', 'checker_value', 'total_field', 'total_value',
                  'component_sum', 'match', 'match_run', 'match_tag'):
            assert b[k] == r[k], (loc, k)
        for k in ('input', 'witness', 'proof', 'evidence', 'exit_recorded'):
            assert c[k] == r[k], (loc, k)
        assert (d['receipt_run'], d['receipt_call'], d['receipt_path'], d['verified_record']) == \
            (r['receipt_run'], r['receipt_call'], r['receipt_path'], r['verified_record'])
        assert (d['receipt_vs_match'] == 'same call') == (r['receipt_is_match'] == 'yes')
    summary = summarize(rows)
    assert summary['total_field'] == {'components only': 3, 'total': 203, 'total_cpu': 9}
    assert summary['evidence'] == {'complete in log': 2, 'input in log only': 3, 'no role in log': 208,
                                   'witness in log, external proof later': 2}
    assert summary['roles_needed'] == {'cert.json+cnf': 40, 'cert.json+cnf+rup': 52, 'cnf+model.json': 123}
    assert summary['receipt_is_match'] == {'no: same tag, other run': 2, 'yes': 213}
    assert summary['verdict'] == {'SAT': 123, 'UNSAT': 92} and summary['rows'] == summary['originals'] == 215

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'companion.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, COLUMNS, lineterminator='\n')
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r['id'], r['position'])))
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')

    # the validation command, as a user would run it, on the outputs and on disposable copies
    def command(directory):
        p = subprocess.run([sys.executable, '-m', 'experiments.claude_f25_08_companion', '--check', str(directory)],
                           capture_output=True, text=True)
        out = p.stdout.strip().replace(str(directory), '<copy>')
        return dict(rc=p.returncode, output=out.splitlines())

    before = {f: sha256((OUT / f).read_bytes()).hexdigest() for f in ('companion.csv', 'summary.json')}
    ok = command(OUT)
    assert ok == dict(rc=0, output=['OK'])
    controls = []
    for label, change in (
            ('summary cell total_field.total 203 -> 204', ('summary.json', lambda s: s.replace(
                '"total": 203', '"total": 204'))),
            ('row cell total_value of 02582 8.317 -> 12.156', ('companion.csv', lambda s: s.replace(
                ',total_cpu,8.317,', ',total_cpu,12.156,')))):
        tmp = Path(tempfile.mkdtemp(prefix='f25-08-'))
        try:
            for f in ('companion.csv', 'summary.json'):
                shutil.copyfile(OUT / f, tmp / f)
            name, fn = change
            text = (tmp / name).read_text()
            assert fn(text) != text and fn(text).count('\n') == text.count('\n')
            (tmp / name).write_text(fn(text))
            res = command(tmp)
        finally:
            shutil.rmtree(tmp)
        assert res['rc'] == 1 and len(res['output']) == 1, res
        controls.append(dict(control=label, **res))
    after = {f: sha256((OUT / f).read_bytes()).hexdigest() for f in ('companion.csv', 'summary.json')}
    assert before == after
    check = dict(task='F25-08', inputs=PINS, modules=MODULES, e25_outputs_unchanged=E25_OUTPUTS,
                 outputs=after, command='python3 -m experiments.claude_f25_08_companion --check [DIR]',
                 on_outputs=ok, controls=controls,
                 agreement='F25-01, F25-02, F25-03 and F25-04 agree with the recomputation for all 215 rows')
    (OUT / 'check.json').write_text(json.dumps(check, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(summary=summary, controls=controls), indent=1))


if __name__ == '__main__':
    main()
