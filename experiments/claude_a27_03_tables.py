"""A27-03: make the four tables the coverage report links (L26-02 observations.csv; L26-03 inputs.csv,
memberships.csv, overruns.csv) checkable on their own.
Each table is rebuilt from its existing sources by running the module that wrote it (L26-02, L26-03; imported
unchanged and pinned, run in a subprocess with only its output directory redirected to a temporary directory), then
the table as found is compared with the rebuild row by row, keyed as follows:
  observations.csv  digest              id, verdict, call, call digest / class / section, mode, kind
  inputs.csv        digest              combination, verdict, id, category, reasons, over rows, unfinished rows
  memberships.csv   (digest, reason)    id, verdict, evidence
  overruns.csv      position            original, verdict, clock field, clock, checker, sum, original status
Per table: verified (every key once, every field equal; byte identity is reported separately, so a reordered but
otherwise equal table is verified with `bytes differ`), check failed (header, missing / extra / repeated keys, a
field that differs, an unreadable file) or unavailable (the file is absent, or the rebuild could not run, e.g. without
history). No case raises a traceback.
Exit 0 all four verified, 1 a table failed, 2 a table unavailable.
Outputs: experiments/results/a27-03-tables/{tables.csv, findings.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_a27_03_tables [--root DIR] [--out DIR] [--controls]
  --root  the directory holding the tables at their usual relative paths (default experiments/results)
Written by Opus (Claude Opus 5.5) for todo.md task A27-03.
"""
import argparse
import csv
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

MODULES = {'experiments/claude_l26_02_categories.py': 'f2cb89e89ae40c8375d638067a915f3c17df84875202fa8a32fb02d4919c959c',
           'experiments/claude_l26_03_exclusions.py': '3488cce4c8fd5b3176267fe678b45491d0f64c818a45df1c41993c4ecda9d08e'}
R = Path('experiments/results')
OUT = R / 'a27-03-tables'
# table -> (writer module, committed sha256, key columns)
TABLES = {
    'l26-02-categories/observations.csv': ('experiments.claude_l26_02_categories',
                                           '024081cff7299795541f0faef0ec13775d6b9b466e8e4a4901bc8ee190dccff3',
                                           ('digest',)),
    'l26-03-exclusions/inputs.csv': ('experiments.claude_l26_03_exclusions',
                                     '58f7b79335bc1e0c58143aac3fc5aa5c789a27451c506aacfbe550727d70891d', ('digest',)),
    'l26-03-exclusions/memberships.csv': ('experiments.claude_l26_03_exclusions',
                                          '32ab0ce46b6653eca611efd2abe57cfac1fc0dfe7a59a16d015d54aa00fc89d9',
                                          ('digest', 'reason')),
    'l26-03-exclusions/overruns.csv': ('experiments.claude_l26_03_exclusions',
                                       '79667d21040c7e3b85b03fa40f77ca2db125fdfc3517c51c6b440edf954014db',
                                       ('position',)),
}
RUN = ('import sys; from pathlib import Path; import importlib; m = importlib.import_module(sys.argv[1]); '
       'm.OUT = Path(sys.argv[2]); m.main()')


def rebuild(env=None):
    """({table: bytes or None}, {table: reason}) rebuilt by the writer modules, each on its own, in a temporary
    directory; a module that cannot run leaves its tables unrebuilt with the reason."""
    built, why = {}, {}
    tmp = Path(tempfile.mkdtemp(prefix='a27-03-')).resolve()
    try:
        for mod in dict.fromkeys(m for m, _, _ in TABLES.values()):
            mine = [t for t, (m, _, _) in TABLES.items() if m == mod]
            path = f"experiments/{mod.rsplit('.', 1)[1]}.py"
            if sha256(Path(path).read_bytes()).hexdigest() != MODULES[path]:
                built.update(dict.fromkeys(mine))
                why.update(dict.fromkeys(mine, f'{path} does not match its pin'))
                continue
            d = tmp / mod.rsplit('.', 1)[1]
            p = subprocess.run([sys.executable, '-B', '-c', RUN, mod, str(d)], capture_output=True, text=True,
                               env=env)
            for t in mine:
                if p.returncode:
                    last = (p.stderr.strip().splitlines() or ['?'])[-1].split(': Command')[0]
                    built[t], why[t] = None, f'{mod} could not rebuild (exit {p.returncode}: {last[:100]})'
                else:
                    built[t] = (d / Path(t).name).read_bytes()
        return built, why
    finally:
        shutil.rmtree(tmp)


def parse(b):
    text = b.decode()
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise ValueError('empty file')
    head, body = rows[0], rows[1:]
    bad = [i + 2 for i, r in enumerate(body) if len(r) != len(head)]
    if bad:
        raise ValueError(f'rows with {len(head)} fields expected, lines {bad[:5]}')
    return head, [dict(zip(head, r)) for r in body]


def compare(table, found, ref):
    """Findings for one table found on disk against its rebuild."""
    key = TABLES[table][2]
    rh, rrows = parse(ref)
    try:
        fh, frows = parse(found)
    except (ValueError, UnicodeDecodeError) as e:
        return [f'unreadable: {e}']
    if fh != rh:
        return [f'header {fh} differs from the rebuild {rh}']
    k = lambda r: ' | '.join(r[c] for c in key)  # noqa: E731
    want = {k(r): r for r in rrows}
    have = {}
    for r in frows:
        have.setdefault(k(r), []).append(r)
    out = [f'{x}: missing' for x in want if x not in have]
    out += [f'{x}: not in the rebuild' for x in have if x not in want]
    out += [f'{x}: {len(v)} rows' for x, v in have.items() if len(v) > 1]
    for x, rs in have.items():
        if x in want and len(rs) == 1:
            out += [f'{x} {c}: table {rs[0][c]!r}, rebuild {want[x][c]!r}' for c in rh if rs[0][c] != want[x][c]]
    return out


def judge(root, built, why):
    res = {}
    for t, (_, pin, key) in TABLES.items():
        p = root / t
        if not p.is_file():
            res[t] = dict(status='unavailable', findings=['file absent'], sha256='')
            continue
        b = p.read_bytes()
        h = sha256(b).hexdigest()
        if built[t] is None:
            res[t] = dict(status='unavailable', findings=[f'not verified: {why[t]}'], sha256=h)
            continue
        f = compare(t, b, built[t])
        res[t] = dict(status='check failed' if f else 'verified', findings=f, sha256=h, key=list(key),
                      bytes='identical to the rebuild' if b == built[t] else 'bytes differ',
                      committed=h == pin, rebuild_sha256=sha256(built[t]).hexdigest())
        if not f:
            res[t]['rows'] = len(parse(b)[1])
    return res


def exit_code(res):
    st = {r['status'] for r in res.values()}
    return 1 if 'check failed' in st else 2 if 'unavailable' in st else 0


def edit_rows(path, change):
    head, rows = parse(path.read_bytes())
    rows = change(rows) or rows
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=head, lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    path.write_text(buf.getvalue())


def controls(built):
    out = {}
    tmp = Path(tempfile.mkdtemp(prefix='a27-03c-')).resolve()
    try:
        def case(name, table=None, change=None, raw=None, remove=False):
            root = tmp / str(len(out))
            for t in TABLES:
                (root / t).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(R / t, root / t)
            if remove:
                (root / table).unlink()
            elif raw is not None:
                (root / table).write_bytes(raw((root / table).read_bytes()))
            elif change:
                edit_rows(root / table, change)
            res = judge(root, built, {})
            out[name] = dict(exit=exit_code(res), tables={t: dict(status=r['status'], findings=r['findings'][:4],
                                                                  **({'bytes': r['bytes']} if 'bytes' in r else {}))
                                                          for t, r in res.items() if table is None or t == table})

        def swap(field, ids, where=None):
            def change(rows):
                a, b = [next(r for r in rows if r['id'] == i and (where is None or where(r))) for i in ids]
                a[field], b[field] = b[field], a[field]
            return change
        obs, inp, mem, ovr = TABLES
        case('unchanged')
        case('observations: 02401 / 02583 paired <-> unpaired (review control)', obs, swap('kind', ('02401', '02583')))
        case('observations: verdicts of 02401 and an UNSAT input exchanged', obs,
             lambda rows: swap('verdict', ('02401', next(r['id'] for r in rows if r['verdict'] == 'UNSAT')))(rows))
        case('observations: one row removed', obs, lambda rows: rows[1:])
        case('observations: rows reversed (content unchanged)', obs, lambda rows: rows[::-1])
        case('inputs: combinations of a SAT and an UNSAT input exchanged (totals kept)', inp,
             lambda rows: swap('combination', (next(r['id'] for r in rows if r['verdict'] == 'SAT'
                                                    and r['combination'] == 'no timing row'),
                                               next(r['id'] for r in rows if r['verdict'] == 'UNSAT'
                                                    and r['combination'] != 'no timing row')))(rows))
        case('memberships: one membership duplicated', mem, lambda rows: rows + [dict(rows[0])])
        case('memberships: a reason renamed', mem,
             lambda rows: rows[0].update(reason='no timing row (renamed)'))
        case('memberships: evidence of an over-budget membership changed', mem,
             lambda rows: next(r for r in rows if r['reason'] == 'over 10 s').update(evidence='changed'))
        case('overruns: a sum changed (12.156 -> 12.157)', ovr,
             lambda rows: next(r for r in rows if r['sum'] == '12.156').update(sum='12.157'))
        case('overruns: an overrun moved to another original', ovr,
             lambda rows: rows[0].update(original='02830'))
        case('overruns: header column renamed', ovr, raw=lambda b: b.replace(b'clock_field', b'clock_name', 1))
        for t in TABLES:
            case(f'{t.split("/")[1]}: file absent', t, remove=True)
        case('memberships: truncated mid-row', mem, raw=lambda b: b[:len(b) // 2])
        case('inputs: not UTF-8', inp, raw=lambda b: b'\xff\xfe' + b)
        case('observations: empty file', obs, raw=lambda b: b'')
    finally:
        shutil.rmtree(tmp)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_a27_03_tables')
    ap.add_argument('--root', type=Path, default=R)
    ap.add_argument('--out', type=Path, default=OUT)
    ap.add_argument('--controls', action='store_true', help='also run the controls (writes controls.json)')
    a = ap.parse_args(argv)
    built, why = rebuild()
    res = judge(a.root, built, why)
    a.out.mkdir(parents=True, exist_ok=True)
    with (a.out / 'tables.csv').open('w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(['table', 'key', 'rows', 'status', 'bytes', 'sha256', 'committed', 'findings'])
        for t, r in res.items():
            w.writerow([t, '+'.join(r.get('key', [])), r.get('rows', ''), r['status'], r.get('bytes', ''),
                        r['sha256'], r.get('committed', ''), '; '.join(r['findings'][:5])])
    (a.out / 'findings.json').write_text(json.dumps(dict(task='A27-03', modules=MODULES, rebuild_errors=why,
                                                         tables=res), indent=1, sort_keys=True) + '\n')
    for t, r in res.items():
        print(t, r['status'], r.get('rows', ''), r.get('bytes', ''), r['findings'][:2])
    if a.controls:
        assert None not in built.values(), why
        ctl = controls(built)
        empty = Path(tempfile.mkdtemp(prefix='a27-03g-')).resolve()
        try:
            nb, nwhy = rebuild(env=dict(os.environ, GIT_DIR=str(empty)))
        finally:
            shutil.rmtree(empty)
        r2 = judge(R, nb, nwhy)
        ctl['committed tables, history unavailable (GIT_DIR empty)'] = dict(
            exit=exit_code(r2), tables={t: dict(status=r['status'], findings=r['findings']) for t, r in r2.items()})
        (a.out / 'controls.json').write_text(json.dumps(dict(task='A27-03', modules=MODULES, controls=ctl), indent=1,
                                                        sort_keys=True) + '\n')
        for n, c in ctl.items():
            print(f"{n}: exit {c['exit']}", {t.split('/')[1]: (v['status'], v['findings'][:1])
                                             for t, v in c['tables'].items()})
    return exit_code(res)


if __name__ == '__main__':
    sys.exit(main())
