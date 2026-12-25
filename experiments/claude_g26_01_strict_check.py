"""G26-01: a strict, read-only check of the F25-08 companion.
The F25-08 command (reviewed at b4260b3de) printed OK on four malformed copies (midnight review): a repeated
`total_value` header, a surplus cell in row 02582, a repeated JSON key and an extra key with a null value, because
csv.DictReader and json.loads drop or merge such structure before any comparison. This module keeps the F25-08
recomputation (imported unchanged, sha256 pinned) and validates structure before it maps a single field:
  companion.csv  strict UTF-8 (no BOM, no NUL), csv.reader with strict quoting; the header must equal the 26 F25-08
                 columns exactly, in order and without repeats; every row must have exactly 26 cells; the
                 (position, source) keys must be unique and equal the 215 recomputed keys; then every cell must equal
                 its recomputed value as a string.
  summary.json   strict UTF-8, no NaN / Infinity; a repeated key at any depth is rejected while parsing; every
                 object must have exactly the recomputed keys; every value must have the recomputed type (int counts,
                 never bool or float; str sums; dict sections) and value.
Validation (read-only; writes nothing, use python3 -B to skip bytecode caches):
  python3 -B -m experiments.claude_g26_01_strict_check --check [DIR]
DIR defaults to the F25-08 output directory; it prints OK and exits 0, or prints each error and exits 1.
The build runs the command on disposable copies (the seven midnight cases, short rows, a repeated nested key, a float
replacing a count and a few more) next to the F25-08 command, and asserts that the originals are unchanged.
Output: experiments/results/g26-01-strict-check/controls.json
Run from the repository root: python3 -B -m experiments.claude_g26_01_strict_check
Written by Opus (Claude Opus 5.5) for todo.md task G26-01.
"""
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from experiments import claude_f25_08_companion as f8

F25_08 = ('experiments/claude_f25_08_companion.py', 'eb56947f141d46c8742e56dcecab5dcc1a7a415947dd86d87f92682fc7e4567e')
REVIEWED = {'companion.csv': '1f4c207368c9c15e6da95316fc72e47182a79d16c8304993a1b8c3a7b3276cb4',
            'summary.json': '5569b70e83467619811ed1d70ebc38efe15b595d1a8939ab2adf92c0d2f6a7ce',
            'check.json': 'b1922cb040c3cd90be02e8923ae9c8dc5729f967fc5d5fd649c9ed69d23144c8'}
MIDNIGHT = Path('experiments/results/cnf-opus-dec26-midnight-review')
MIDNIGHT_PINS = {'controls.py': '272954f631c5056f0578eead2f90842b7056c21836186743040faf402b5f3d32',
                 'controls.json': '6228518a2e3920a1eeb6e46791c8bafcd8d6681f09b29b3a58afd7316e955187'}
OUT = Path('experiments/results/g26-01-strict-check')
KEY = ('position', 'source')


class Strict(Exception):
    pass


def text(path):
    b = path.read_bytes()
    if b.startswith(b'\xef\xbb\xbf'):
        raise Strict(f'{path.name}: byte order mark')
    if b'\x00' in b:
        raise Strict(f'{path.name}: NUL byte')
    try:
        return b.decode('utf-8')
    except UnicodeDecodeError as e:
        raise Strict(f'{path.name}: not UTF-8 ({e.reason} at byte {e.start})')


def no_repeats(pairs):
    keys = [k for k, _ in pairs]
    repeated = sorted({k for k in keys if keys.count(k) > 1})
    if repeated:
        raise Strict(f'summary.json: repeated key {repeated[0]!r} in an object with keys {keys}')
    return dict(pairs)


def constant(name):
    raise Strict(f'summary.json: non-finite number {name}')


def read_summary(path):
    try:
        return json.loads(text(path), object_pairs_hook=no_repeats, parse_constant=constant)
    except ValueError as e:
        raise Strict(f'summary.json: not JSON ({e})')


def read_companion(path):
    """Rows as lists of cells, after the header and every width are checked; nothing is mapped by name."""
    try:
        cells = list(csv.reader(io.StringIO(text(path), newline=''), strict=True))
    except csv.Error as e:
        raise Strict(f'companion.csv: not CSV ({e})')
    if not cells:
        raise Strict('companion.csv: empty')
    header, body = cells[0], cells[1:]
    errors = []
    if header != f8.COLUMNS:
        repeated = sorted({c for c in header if header.count(c) > 1})
        missing = [c for c in f8.COLUMNS if c not in header]
        extra = [c for c in header if c not in f8.COLUMNS]
        errors.append(f'companion.csv header: {len(header)} columns, expected {len(f8.COLUMNS)}'
                      + (f'; repeated {repeated}' if repeated else '') + (f'; missing {missing}' if missing else '')
                      + (f'; unknown {extra}' if extra else '')
                      + ('; order differs' if not (repeated or missing or extra) else ''))
    for i, row in enumerate(body, start=2):
        if len(row) != len(f8.COLUMNS):
            errors.append(f'companion.csv line {i}: {len(row)} cells, expected {len(f8.COLUMNS)}'
                          + (f' (row {row[2]})' if len(row) > 2 else ''))
    if errors:
        raise Strict('\n'.join(errors))
    return body


def compare(got, want, path, errors):
    """Exact keys and exact types (bool is not int, float is not int) at every depth."""
    if type(got) is not type(want):
        errors.append(f'summary {path}: {type(got).__name__} {got!r}, recomputed {type(want).__name__} {want!r}')
    elif isinstance(want, dict):
        for k in sorted(set(got) - set(want)):
            errors.append(f'summary {path}.{k}: unexpected key, value {got[k]!r}')
        for k in sorted(set(want) - set(got)):
            errors.append(f'summary {path}.{k}: missing, recomputed {want[k]!r}')
        for k in sorted(set(got) & set(want)):
            compare(got[k], want[k], f'{path}.{k}', errors)
    elif got != want:
        errors.append(f'summary {path}: {got!r}, recomputed {want!r}')


def validate(directory, rows=None):
    if rows is None:
        assert sha256(Path(F25_08[0]).read_bytes()).hexdigest() == F25_08[1]
        rows = f8.compute(f8.sources())
    want = f8.summarize(rows)
    errors = []
    try:
        body = read_companion(directory / 'companion.csv')
    except (Strict, OSError) as e:
        errors.append(str(e))
        body = None
    if body is not None:
        index = [f8.COLUMNS.index(k) for k in KEY]
        keys = [tuple(row[i] for i in index) for row in body]
        got = dict(zip(keys, body))
        for k in sorted({k for k in keys if keys.count(k) > 1}):
            errors.append(f'companion.csv: key {k[0]!r} appears {keys.count(k)} times')
        expected = {tuple(r[k] for k in KEY): r for r in rows}
        for k in sorted(set(got) - set(expected)):
            errors.append(f'companion.csv: unexpected row {k[0]!r} ({got[k][2]})')
        for k, r in sorted(expected.items()):
            if k not in got:
                errors.append(f"companion.csv: row {r['id']} ({k[0]}) missing")
                continue
            for c, v in zip(f8.COLUMNS, got[k]):
                if v != r[c]:
                    errors.append(f"row {r['id']} cell {c}: {v!r}, recomputed {r[c]!r}")
    try:
        compare(read_summary(directory / 'summary.json'), want, 'summary', errors)
    except (Strict, OSError) as e:
        errors.append(str(e))
    return errors


# ---- controls on disposable copies -------------------------------------------------------------------------------

def midnight(name, sheet, summary, t, col):
    """The seven cases of the midnight review's controls.py, built the same way (csv.writer, \\r\\n endings)."""
    rows = [r[:] for r in sheet]
    if name == 'duplicate total header':
        for i, row in enumerate(rows):
            row.insert(col, '12.156' if i == t else row[col])
    elif name == 'extra cell in 02582':
        rows[t].append('12.156')
    elif name == 'changed total in 02582':
        rows[t][col] = '12.156'
    elif name == 'duplicate summary key':
        assert summary.count('"originals": 215') == 1
        summary = summary.replace('"originals": 215', '"originals": 216, "originals": 215')
    elif name == 'extra null key':
        summary = summary.replace('{', '{"extra": null,', 1)
    elif name == 'changed original count':
        summary = summary.replace('"originals": 215', '"originals": 216')
    else:
        assert name == 'unchanged'
    buf = io.StringIO()
    csv.writer(buf).writerows(rows)
    return buf.getvalue(), summary


def further(name, csv_text, summary):
    """Further cases on the reviewed bytes; each changes exactly the named thing."""
    lines = csv_text.split('\n')
    t = next(i for i, l in enumerate(lines) if l.split(',')[2:3] == ['02582'])
    if name == 'short row 02582 (last cell dropped)':
        lines[t] = lines[t].rsplit(',', 1)[0]
    elif name == 'short row 02582 (two adjacent cells merged)':
        a = lines[t].index(',8.317,')
        lines[t] = lines[t][:a] + lines[t][a + 1:]
    elif name == 'short header (last column dropped)':
        lines[0] = lines[0].rsplit(',', 1)[0]
    elif name == 'blank line before the last row':
        lines.insert(len(lines) - 2, '')
    elif name == 'repeated row 02582':
        lines.insert(t + 1, lines[t])
    elif name == 'columns swapped (clock_value, checker_value)':
        def swap(cells):
            a, b = f8.COLUMNS.index('clock_value'), f8.COLUMNS.index('checker_value')
            cells[a], cells[b] = cells[b], cells[a]
            return cells
        buf = io.StringIO()
        csv.writer(buf, lineterminator='\n').writerows(swap(r) for r in csv.reader(io.StringIO(csv_text)))
        lines = buf.getvalue().split('\n')
    elif name == 'duplicate nested key (sums.component_sum_all)':
        old = '"component_sum_all": "641.535"'
        assert summary.count(old) == 1
        summary = summary.replace(old, '"component_sum_all": "999.999",\n  ' + old)
    elif name == 'float replacing a count (originals 215.0)':
        summary = summary.replace('"originals": 215', '"originals": 215.0')
    elif name == 'float replacing a nested count (verdict.SAT 123.0)':
        summary = summary.replace('"SAT": 123', '"SAT": 123.0')
    elif name == 'bool replacing a count (exit_recorded.no true)':
        summary = summary.replace('"no": 215', '"no": true')
    elif name == 'number replacing a printed sum (checker_value_all 60.981)':
        summary = summary.replace('"checker_value_all": "60.981"', '"checker_value_all": 60.981')
    elif name == 'missing key (sums.total_value_logged)':
        summary = summary.replace('  "total_value_logged": "624.804"\n', '').replace(
            '"component_sum_serial": "118.030",', '"component_sum_serial": "118.030"')
    elif name == 'NaN replacing a count (rows)':
        summary = summary.replace('"rows": 215', '"rows": NaN')
    elif name == 'byte order mark on summary.json':
        summary = '﻿' + summary
    else:
        raise KeyError(name)
    return '\n'.join(lines), summary


FURTHER = ['short row 02582 (last cell dropped)', 'short row 02582 (two adjacent cells merged)',
           'short header (last column dropped)', 'blank line before the last row', 'repeated row 02582',
           'columns swapped (clock_value, checker_value)', 'duplicate nested key (sums.component_sum_all)',
           'float replacing a count (originals 215.0)', 'float replacing a nested count (verdict.SAT 123.0)',
           'bool replacing a count (exit_recorded.no true)',
           'number replacing a printed sum (checker_value_all 60.981)', 'missing key (sums.total_value_logged)',
           'NaN replacing a count (rows)', 'byte order mark on summary.json']
MIDNIGHT_CASES = ['unchanged', 'changed total in 02582', 'changed original count', 'duplicate total header',
                  'extra cell in 02582', 'duplicate summary key', 'extra null key']


def command(module, directory):
    p = subprocess.run([sys.executable, '-B', '-m', module, '--check', str(directory)],
                       capture_output=True, text=True)
    assert not p.stderr, p.stderr
    return dict(rc=p.returncode, output=p.stdout.strip().replace(str(directory), '<copy>').splitlines())


def main():
    if '--check' in sys.argv:
        i = sys.argv.index('--check')
        directory = Path(sys.argv[i + 1]) if len(sys.argv) > i + 1 else f8.OUT
        errors = validate(directory)
        print('OK' if not errors else '\n'.join(errors))
        sys.exit(1 if errors else 0)

    assert sha256(Path(F25_08[0]).read_bytes()).hexdigest() == F25_08[1]
    watched = {str(f8.OUT / f): h for f, h in REVIEWED.items()}
    watched.update({str(MIDNIGHT / p): h for p, h in MIDNIGHT_PINS.items()})
    for p, h in watched.items():
        assert sha256(Path(p).read_bytes()).hexdigest() == h, p
    csv_text = (f8.OUT / 'companion.csv').read_text()
    summary = (f8.OUT / 'summary.json').read_text()
    sheet = list(csv.reader(io.StringIO(csv_text)))
    t = next(i for i, r in enumerate(sheet) if r[2] == '02582')
    col = sheet[0].index('total_value')
    assert sheet[t][col] == '8.317'
    recorded = json.loads((MIDNIGHT / 'controls.json').read_text())

    on_outputs = dict(strict=command('experiments.claude_g26_01_strict_check', f8.OUT),
                      f25_08=command('experiments.claude_f25_08_companion', f8.OUT))
    assert on_outputs['strict'] == dict(rc=0, output=['OK']) == on_outputs['f25_08']
    cases = [('midnight', n, midnight(n, sheet, summary, t, col)) for n in MIDNIGHT_CASES]
    cases += [('further', n, further(n, csv_text, summary)) for n in FURTHER]
    results = []
    for group, name, (c, s) in cases:
        tmp = Path(tempfile.mkdtemp(prefix='g26-01-'))
        try:
            (tmp / 'companion.csv').write_text(c, newline='')
            (tmp / 'summary.json').write_text(s)
            changed = [f for f, x in (('companion.csv', c), ('summary.json', s))
                       if x != {'companion.csv': csv_text, 'summary.json': summary}[f]]
            res = dict(group=group, case=name, files_changed=changed,
                       strict=command('experiments.claude_g26_01_strict_check', tmp),
                       f25_08=command('experiments.claude_f25_08_companion', tmp))
        finally:
            shutil.rmtree(tmp)
        if group == 'midnight':
            # the F25-08 command still gives exactly what the midnight review recorded
            assert dict(code=res['f25_08']['rc'], output='\n'.join(res['f25_08']['output'])) == recorded[name], name
        expect = 0 if name == 'unchanged' else 1
        assert res['strict']['rc'] == expect and res['strict']['output'] != ['OK'] or expect == 0, res
        results.append(res)

    for p, h in watched.items():
        assert sha256(Path(p).read_bytes()).hexdigest() == h, p
    out = dict(task='G26-01', module=dict(zip(('path', 'sha256'), F25_08)),
               command='python3 -B -m experiments.claude_g26_01_strict_check --check [DIR]',
               originals_unchanged=watched, on_outputs=on_outputs, controls=results,
               tally=dict(cases=len(results),
                          strict_rejects=sum(r['strict']['rc'] == 1 for r in results),
                          f25_08_ok_on_malformed=[r['case'] for r in results
                                                  if r['case'] != 'unchanged' and r['f25_08']['rc'] == 0]))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'controls.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    for r in results:
        print(f"{r['strict']['rc']} {r['f25_08']['rc']}  {r['case']}: {' | '.join(r['strict']['output'])[:150]}")
    print(out['tally'])


if __name__ == '__main__':
    main()
