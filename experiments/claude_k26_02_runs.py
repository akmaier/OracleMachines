"""K26-02 runs: the file-list check (experiments.claude_k26_02_file_list) on I26-07, the K26-01 companion and copies.
Every case runs in process under an audit hook that records each file opened inside the copy or the source root, so
a file-list failure can be shown to occur before any listed file is read. Each copy's bytes and the real I26-07
directory are hashed before and after. The eight afternoon change-log edits are re-implemented line for line from
experiments/results/cnf-opus-dec26-afternoon-review/controls.py (that script runs the J26-07 reader on import; it is
pinned and left unchanged). Source-dependency cases use a temporary root holding copies of the 13 inputs. The CLI is
also run as a subprocess for each exit code, including INCOMPLETE from a moved sparse checkout with one input removed.
Outputs: experiments/results/k26-02-file-list/runs.json
Run from the repository root: python3 -B -m experiments.claude_k26_02_runs
Written by Opus (Claude Opus 5.5) for todo.md task K26-02.
"""
from collections import Counter
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from experiments import claude_k26_02_file_list as k2

R = Path('experiments/results')
SRC = R / 'i26-07-corrected-tables'
K1 = R / 'k26-01-complete-changes'
OUT = R / 'k26-02-file-list'
AFTERNOON = R / 'cnf-opus-dec26-afternoon-review/controls.py'
PINS = {'experiments/claude_k26_02_file_list.py': None,  # filled from the file; recorded in runs.json
        str(AFTERNOON): 'e86298c636c52a1638124edfaea698f9070aae1c243dac5198cb80e1d35e666d',
        str(K1 / 'changes.csv'): '5774895a6e286e56ffa27d8833c3f8282bebe14882674bdd60e9a11491a9662e',
        str(K1 / 'tables.json'): '12b376bd50b1b6f8e3850a1fd99b0e0becd0194c05c2cda2088f1cd6ede75aab'}

OPENED = []
WATCH = []


def hook(event, args):
    if event == 'open' and WATCH and isinstance(args[0], (str, bytes, os.PathLike)):
        p = os.path.abspath(os.fsdecode(args[0]))
        for base in WATCH:
            if p.startswith(base + os.sep):
                OPENED.append(os.path.relpath(p, base))


sys.addaudithook(hook)


def digests(d):
    return {str(p.relative_to(d)): sha256(p.read_bytes()).hexdigest() for p in sorted(Path(d).rglob('*'))
            if p.is_file()}


def load(d):
    return json.loads((d / 'tables.json').read_text())


def dump(d, t, sort=True):
    (d / 'tables.json').write_text(json.dumps(t, sort_keys=sort, indent=1) + '\n')


def afternoon_edit(directory, case):
    """Line for line the afternoon review's copy_edit (root = experiments/results)."""
    path = directory / "changes.csv"
    manifest = directory / "tables.json"
    data = json.loads(manifest.read_bytes())
    with path.open(newline="") as f:
        names, *rows = csv.reader(f, strict=True)
    if case == "remove input digest":
        del data["inputs"]["h26-04-union-by-log/union.json"]
    elif case == "remove output digest":
        del data["files"]["changes.csv"]
    elif case == "change task label":
        data["task"] = "H26-08"
    elif case == "shift one count between fields":
        by_field = data["changes"]["by_field"]
        by_field["h26-08-coverage-table/coverage.csv comparison_observation"] -= 1
        by_field["h26-08-coverage-table/coverage.csv timing_missing"] += 1
    elif case == "swap two source explanations":
        assert rows[0][-1] != rows[-1][-1]
        rows[0][-1], rows[-1][-1] = rows[-1][-1], rows[0][-1]
    elif case == "stale output digest":
        data["files"]["changes.csv"] = "0" * 64
    elif case == "replace one corrected value":
        target, = [r for r in rows if r[2] == "rows.total"]
        assert target[4] == "480"
        target[4] = "481"
    elif case == "complete all six omissions":
        with (R / "j26-06-change-log/differences.csv").open(newline="") as f:
            for r in csv.DictReader(f):
                if r["logged"] == "no":
                    rows.append([r[k] for k in ("table", "key", "field", "frozen", "corrected_or_rebuilt")]
                                + ["J26-06 reconciliation of r1901 and T19-15"])
        assert len(rows) == 23
        data["changes"] = dict(total=len(rows), by_source=Counter(r[-1] for r in rows),
                               by_field=Counter(r[0] + " " + r[2] for r in rows))
    else:
        raise ValueError(case)
    if case in ("swap two source explanations", "replace one corrected value", "complete all six omissions"):
        with path.open("w", newline="") as f:
            csv.writer(f).writerows([names, *rows])
        data["files"][path.name] = sha256(path.read_bytes()).hexdigest()
    manifest.write_text(json.dumps(data, sort_keys=True, indent=1) + "\n")


def reorder_rows(d, name):
    p = d / name
    with p.open(newline='') as f:
        names, *recs = list(csv.reader(f))
    with p.open('w', newline='') as f:
        csv.writer(f, lineterminator='\n').writerows([names, *reversed(recs)])
    t = load(d)
    t['files'][name] = sha256(p.read_bytes()).hexdigest()
    dump(d, t)


def main():
    for p, h in PINS.items():
        if h is not None:
            assert sha256(Path(p).read_bytes()).hexdigest() == h, p
    ref = k2.reference()
    assert len(ref['inputs']) == 13 and len(ref['outputs']) == 5 and ref['task'] == 'I26-07'
    real = digests(SRC)
    tmp = Path(tempfile.mkdtemp(prefix='k26-02-')).resolve()
    src_root = tmp / 'sources'
    for n in ref['inputs']:
        (src_root / n).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(R / n, src_root / n)
    runs = []
    listed = set(ref['outputs']) | set(ref['inputs'])
    try:
        def case(group, name, expect, stage, edit=None, base=SRC, root=None, wanted=()):
            d = tmp / f'case{len(runs)}' / 'tables'
            shutil.copytree(base, d)
            if base == SRC and group == 'complete':
                for f in ('changes.csv', 'tables.json'):
                    shutil.copyfile(K1 / f, d / f)
            r = root or src_root
            if edit:
                edit(d, r)
            before, before_root = digests(d), digests(r)
            OPENED.clear()
            WATCH[:] = [str(d), str(r.resolve())]
            verdict, findings, last = k2.check(d, ref, root=r)
            WATCH.clear()
            opened = sorted(set(OPENED))
            assert digests(d) == before and digests(r) == before_root, name
            assert (verdict, last) == (expect, stage), (name, verdict, last, findings)
            for w in wanted:
                assert any(w in f for f in findings), (name, w, findings)
            if last in ('manifest', 'file list'):
                assert set(opened) <= {'tables.json'}, (name, opened)
            runs.append(dict(group=group, case=name, verdict=verdict, stage=last, findings=findings,
                             listed_files_opened=sorted(set(opened) & listed),
                             files_opened=len(opened)))

        def tj(fn):
            def edit(d, r):
                t = load(d)
                fn(t)
                dump(d, t)
            return edit

        # positives
        case('positive', 'I26-07 unchanged', 'OK', 'digests')
        case('complete', 'K26-01 companion (I26-07 data CSVs + 23-entry changes.csv and tables.json)', 'OK', 'digests')
        case('positive', 'manifest keys in reverse order, written unsorted', 'OK', 'digests',
             edit=lambda d, r: dump(d, {k: (dict(reversed(list(v.items()))) if k in ('inputs', 'files') else v)
                                        for k, v in reversed(list(load(d).items()))}, sort=False))
        case('positive', 'coverage.csv rows reversed, digest refreshed', 'OK', 'digests',
             edit=lambda d, r: reorder_rows(d, 'coverage.csv'))

        # file list: missing and surplus names, task
        first_in = sorted(ref['inputs'])[0]
        case('file list', 'input key removed (H26-04 union.json)', 'INVALID', 'file list',
             edit=tj(lambda t: t['inputs'].pop('h26-04-union-by-log/union.json')),
             wanted=["inputs: missing 'h26-04-union-by-log/union.json'"])
        case('file list', 'output key removed (changes.csv)', 'INVALID', 'file list',
             edit=tj(lambda t: t['files'].pop('changes.csv')), wanted=["files: missing 'changes.csv'"])
        case('file list', 'surplus input key for a file that does not exist', 'INVALID', 'file list',
             edit=tj(lambda t: t['inputs'].update({'h26-99-none/none.csv': '0' * 64})),
             wanted=["inputs: surplus 'h26-99-none/none.csv'"])
        case('file list', 'surplus output key', 'INVALID', 'file list',
             edit=tj(lambda t: t['files'].update({'extra.csv': '0' * 64})), wanted=["files: surplus 'extra.csv'"])
        case('file list', 'input key renamed (one missing, one surplus)', 'INVALID', 'file list',
             edit=tj(lambda t: t['inputs'].update({first_in + '.old': t['inputs'].pop(first_in)})),
             wanted=[f"inputs: missing '{first_in}'", f"inputs: surplus '{first_in}.old'"])
        case('file list', 'all five output keys removed', 'INVALID', 'file list',
             edit=tj(lambda t: t['files'].clear()))
        case('file list', 'inputs section absent', 'INVALID', 'file list', edit=tj(lambda t: t.pop('inputs')),
             wanted=['inputs: not an object'])
        case('file list', 'task H26-08', 'INVALID', 'file list', edit=tj(lambda t: t.update(task='H26-08')),
             wanted=["task: 'H26-08'"])
        case('file list', 'task absent', 'INVALID', 'file list', edit=tj(lambda t: t.pop('task')),
             wanted=["task: 'absent'"])
        case('file list', 'a listed output file deleted from the directory', 'INVALID', 'file list',
             edit=lambda d, r: (d / 'positions.csv').unlink(), wanted=["directory: missing 'positions.csv'"])
        case('file list', 'a surplus file in the directory', 'INVALID', 'file list',
             edit=lambda d, r: (d / 'notes.txt').write_text('x\n'), wanted=["directory: surplus 'notes.txt'"])
        case('file list', 'a digest that is not hex', 'INVALID', 'file list',
             edit=tj(lambda t: t['files'].update({'coverage.csv': 'F' * 64})),
             wanted=["files: 'coverage.csv' digest is not 64 lowercase hex"])
        case('manifest', 'repeated input name', 'INVALID', 'manifest',
             edit=lambda d, r: (d / 'tables.json').write_text((d / 'tables.json').read_text().replace(
                 '"inputs": {', '"inputs": {\n  "p24-08-unknowns/unknowns.json": "' + '0' * 64 + '",', 1)),
             wanted=['repeated JSON name'])
        case('manifest', 'truncated tables.json', 'INVALID', 'manifest',
             edit=lambda d, r: (d / 'tables.json').write_text((d / 'tables.json').read_text()[:300]))
        case('manifest', 'tables.json absent', 'INVALID', 'manifest',
             edit=lambda d, r: (d / 'tables.json').unlink())

        # digests, after the file list passed
        case('digests', 'stale output bytes (changes.csv edited, digest kept)', 'INVALID', 'digests',
             edit=lambda d, r: (d / 'changes.csv').write_text((d / 'changes.csv').read_text().replace('480', '481')),
             wanted=["files: 'changes.csv' listed"])
        case('digests', 'stale input digest in the manifest', 'INVALID', 'digests',
             edit=tj(lambda t: t['inputs'].update({'h26-04-union-by-log/union.json': '0' * 64})),
             wanted=["inputs: 'h26-04-union-by-log/union.json' listed 0000000000000000"])
        case('digests', 'two output digests exchanged', 'INVALID', 'digests',
             edit=tj(lambda t: t['files'].update({'coverage.csv': t['files']['positions.csv'],
                                                  'positions.csv': t['files']['coverage.csv']})))

        # source dependencies (temporary roots holding the 13 inputs)
        def missing_root(name, change):
            def edit(d, r):
                p = r / name
                if change == 'absent':
                    p.unlink()
                else:
                    p.write_bytes(p.read_bytes() + b'\n')
            return edit

        for label, change in (('absent', 'absent'), ('bytes changed', 'changed')):
            r2 = tmp / f'root-{change}'
            shutil.copytree(src_root, r2)
            case('sources', f'H26-04 union.json {label} in the source root', 'INCOMPLETE', 'sources', root=r2,
                 edit=missing_root('h26-04-union-by-log/union.json', change), wanted=['source: h26-04'])
        r3 = tmp / 'root-both'
        shutil.copytree(src_root, r3)
        case('sources', 'source absent and manifest key removed: the file list is reported first', 'INVALID',
             'file list', root=r3,
             edit=lambda d, r: ((r / 'h26-04-union-by-log/union.json').unlink(),
                                tj(lambda t: t['inputs'].pop('h26-04-union-by-log/union.json'))(d, r)))

        # the eight afternoon edits
        expected = {'complete all six omissions': ('OK', 'digests'),
                    'stale output digest': ('INVALID', 'digests'),
                    'replace one corrected value': ('OK', 'digests'),
                    'remove input digest': ('INVALID', 'file list'),
                    'remove output digest': ('INVALID', 'file list'),
                    'change task label': ('INVALID', 'file list'),
                    'shift one count between fields': ('OK', 'digests'),
                    'swap two source explanations': ('OK', 'digests')}
        for name, (v, s) in expected.items():
            case('afternoon', name, v, s, edit=lambda d, r, name=name: afternoon_edit(d, name))

        # the CLI as a subprocess: each exit code, including from a moved sparse checkout
        cli = []
        def run(name, args, expect, cwd=None, env=None):
            p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_k26_02_file_list', *args],
                               capture_output=True, text=True, cwd=cwd, env=dict(os.environ, **(env or {})))
            out = [x.replace(str(tmp), '<tmp>') for x in p.stdout.splitlines()]
            assert 'Traceback' not in p.stdout + p.stderr and p.returncode == expect, (name, p.returncode, out,
                                                                                      p.stderr[-600:])
            cli.append(dict(case=name, args=[a.replace(str(tmp), '<tmp>') for a in args], exit=p.returncode,
                            stdout=out))

        bad = tmp / 'cli-bad' / 'tables'
        shutil.copytree(SRC, bad)
        tj(lambda t: t['inputs'].pop('h26-04-union-by-log/union.json'))(bad, None)
        run('default invocation (I26-07)', [], 0)
        run('copy with a missing input key, --tables DIR', ['--tables', str(bad)], 1)
        run('the same copy, --tables=DIR', [f'--tables={bad}'], 1)
        run('unknown option', ['--table', str(SRC)], 3)
        run('directory that does not exist', ['--tables', str(tmp / 'none')], 3)
        sparse = tmp / 'sparse checkout'
        for f in [*k2.MODULES, 'experiments/claude_k26_02_file_list.py', *(str(R / n) for n in ref['inputs']),
                  *(str(SRC / n) for n in (*ref['outputs'], 'tables.json'))]:
            (sparse / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, sparse / f)
        run('moved sparse checkout with all sources', [], 0, cwd=sparse)
        (sparse / R / 'h26-04-union-by-log/union.json').unlink()
        run('moved sparse checkout, H26-04 union.json absent', [], 2, cwd=sparse)
        (sparse / 'experiments/claude_j26_04_summary.py').unlink()
        run('moved sparse checkout, J26-04 module absent', [], 2, cwd=sparse)
    finally:
        WATCH.clear()
        shutil.rmtree(tmp)
    assert digests(SRC) == real
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'runs.json').write_text(json.dumps(dict(
        task='K26-02', command='python3 -B -m experiments.claude_k26_02_file_list [--tables DIR]',
        command_sha256=sha256(Path('experiments/claude_k26_02_file_list.py').read_bytes()).hexdigest(),
        required=dict(task=ref['task'], inputs=sorted(ref['inputs']), outputs=list(ref['outputs']),
                      producer=k2.PRODUCER, producer_sha256=k2.MODULES[k2.PRODUCER]),
        i26_07_digests=real, i26_07_unchanged=True, runs=runs, cli=cli), indent=1, sort_keys=True) + '\n')
    for r in runs:
        print(f"{r['verdict']:10} {r['stage']:9} {r['group']:9} {r['case']} | opened listed: {r['listed_files_opened']}")
    for c in cli:
        print(c['exit'], c['case'])


if __name__ == '__main__':
    main()
