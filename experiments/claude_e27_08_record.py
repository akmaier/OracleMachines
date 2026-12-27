"""E27-08: the 42 ledger rows with the reviewed counts and limits of E27-01 to E27-07, and one read-only check.
record.csv keeps, per row: group, denominator, explicit unit, total and split exactly as displayed (from the D27-08
record), the split state (a blank split stays blank), the identity it is counted by (a full log position for
positions, exit records and selected calls), the receipt scope, and then:
  total_basis     fresh             recounted here from a regenerated list or recount
                  partly inherited  regenerated, but resting partly on carried evidence (named in 'inherited')
  split_basis     fresh / partly inherited / unavailable (blank)
  regenerated_by  the check of --check that regenerates its list (below)
  interpretations the saved classification columns its recount rests on (E27-02)
  order_range     for the three first-entry rows, the range over all list orders and the membership count (E27-04)
  unresolved_ids  original IDs that stay unresolved for this row: the 4 copied comparators (located by E27-05, arm by
                  code only), the 22 X251 labels without a checked file, the 7 prior memberships
--check (read-only) reruns, in a temporary directory and with the producers unchanged:
  C27-03 rebuild    the fresh recount of 34 rows from I26-01, J26-02, I26-02, U24-08, I26-04 and the B27-03 exits
  D27-04 lists      the qualifying and strongest lists of the 215 timed originals (3 rows)
  D27-05 lists      the 215 selected calls and the union of positions (2 rows)
  D27-06 lists      the 107 reason memberships, 22 X251 labels and 23 change-log entries (3 rows)
  E27-04 orders     the order ranges, compared byte for byte with the committed outputs
  E27-06 changes    the 8 carried change-log entries, compared byte for byte
E27-05 is not rerun: it walks the history from HEAD (git log), which a moved copy without HEAD does not have; its
committed fields.csv is read as a saved output for the 4 unresolved comparator IDs. --check then compares every
displayed total (and every given split) of record.csv with the count of distinct identities
in its regenerated list, naming each row that conflicts, and rebuilds record.csv to compare it byte for byte.
Exit 1 if any disagreement, structural error or failure; otherwise 2 if any declared input is missing; otherwise 0.
Outputs: experiments/results/e27-08-record/{record.csv, summary.json, manifest.json, examples.json}
Run from the repository root with Git history available:
  python3 -B -m experiments.claude_e27_08_record --check   (read-only, about 5 s)
  python3 -B -m experiments.claude_e27_08_record           (record, trace and five isolated copies, about 1 min)
Written by Opus (Claude Opus 5.5) for todo.md task E27-08.
"""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

R = Path('experiments/results')
OUT = R / 'e27-08-record'
MODULES = {
    'experiments/claude_c27_03_trace.py': '78bad08f7b82feb5add18c4ea8ebfdd121f90fe0a943948ba90750d57d3e633a',
    'experiments/claude_d27_04_lists.py': '8766d789d35dea7069f036e8b92010d454d557f794b7596084bd160bc701e3cf',
    'experiments/claude_d27_05_calls.py': 'b9ad2d2c442c757ebf399d1c656957f690c656d03896fb122d150a074eacefdc',
    'experiments/claude_d27_06_origins.py': '9cad4c839f7eea8c071a282d605df2f4745258e94e64abb4983080c645be721e',
    'experiments/claude_e27_01_totals.py': '247d53e1886cbb5f1584af09b1231b7908d1b30d0f759c642c070b36221554e8',
    'experiments/claude_e27_04_orders.py': 'ee42bb4ef3a66bc1362bf41af3008ee7e1f037f094365781a6455c89a559b667',
    'experiments/claude_e27_06_changes.py': '82b7f1bf627fa32563067cb0942cf5ebb05fae40bf43755b99283ab946492373',
    'experiments/claude_a27_07_isolated.py': '2c14cdd71dfc531a7a0bf75ac74e8c207707349639387ad764a2582c3e92e2cb',
    'experiments/claude_l26_04_replay_scope.py': '2d51289d603dd8d822e1473aba60bee0247633982a0f68f5c49c8c97aee1467d'}
REDIRECT = ('import sys; from pathlib import Path; import importlib; m = importlib.import_module(sys.argv[1]); '
            'm.OUT = Path(sys.argv[2]); sys.exit(m.main())')
# check: (module, committed output directory, outputs, compare outputs byte for byte)
CHILDREN = {
    'C27-03 rebuild': ('experiments.claude_c27_03_trace', 'c27-03-trace', ('rows.csv',), False),
    'D27-04 lists': ('experiments.claude_d27_04_lists', 'd27-04-lists', ('originals.csv',), False),
    'D27-05 lists': ('experiments.claude_d27_05_calls', 'd27-05-calls', ('calls.csv', 'union.csv'), False),
    'D27-06 lists': ('experiments.claude_d27_06_origins', 'd27-06-origins',
                     ('memberships.csv', 'x251.csv', 'changes.csv'), False),
    'E27-04 orders': ('experiments.claude_e27_04_orders', 'e27-04-orders',
                      ('lists.csv', 'ranges.json', 'orders.json', 'controls.json'), True),
    'E27-06 changes': ('experiments.claude_e27_06_changes', 'e27-06-changes', ('entries.csv', 'summary.json'), True),
}
D27_08, E02_ROWS = 'd27-08-record/record.csv', 'e27-02-trace/rows.csv'
FQ, SA, SN = ('first qualifying record not on the selected call', 'strongest record on another call on the digest',
              'strongest record not a call row')
CMP, UNION = 'comparisons of the selected calls', 'selected, serial and paired positions, united by identity'
MEM, X251, LOG = 'reason memberships of the 97 exclusions', 'unresolved X251 labels', 'change log entries'
RANGE_KEY = {FQ: 'first_qualifying_elsewhere', SA: 'strongest_another_call', SN: 'strongest_not_a_call_row'}
RC = re.compile(r'^(\d+) \((\d*) / (\d*)\)$')


def table(path):
    return list(csv.DictReader(io.StringIO(Path(path).read_text())))


def declared():
    from experiments import claude_c27_03_trace as c3, claude_d27_04_lists as d4, claude_d27_05_calls as d5
    from experiments import claude_d27_06_origins as d6, claude_e27_06_changes as e6
    return ({'C27-03 rebuild': list(c3.SOURCES), 'D27-04 lists': list(d4.INPUTS), 'D27-05 lists': list(d5.INPUTS),
             'D27-06 lists': list(d6.INPUTS), 'E27-04 orders': list(d4.INPUTS),
             'E27-06 changes': list(e6.INPUTS)},
            {'D27-05 lists': [f'{c}:experiments/results/{p}' for p, c in d5.LOGS.items()],
             'D27-06 lists': [f'{d6.I26_07_COMMIT}:experiments/results/i26-07-corrected-tables/changes.csv']})


def fresh_counts(lists):
    """{denominator: (total, SAT, UNSAT, identity)} from the regenerated lists; '' where the list has no split."""
    from experiments import claude_e27_01_totals as e1
    out = {}
    for r in lists['C27-03 rebuild']['rows.csv']:
        m = RC.match(r['recount'])
        if m:
            out[r['denominator']] = (int(m[1]), '' if m[2] == '' else int(m[2]), '' if m[3] == '' else int(m[3]),
                                     f"C27-03 recount: {r['recount_from']}")
    for name, (child, lst, ident, test, *_r) in e1.ROWS.items():
        key = {'D27-04': 'D27-04 lists', 'D27-05': 'D27-05 lists'}[child]
        if key in lists:
            c = e1.count(lists[key][lst], ident, test)
            out[name] = (c['total'], c['SAT'], c['UNSAT'], f'{key} {lst}: distinct {ident}'
                         + (f", {len(c['repeated'])} repeated" if c['repeated'] else ''))
    if 'D27-06 lists' in lists:
        L = lists['D27-06 lists']
        m = {(r['id'], r['reason']) for r in L['memberships.csv']}
        out[MEM] = (len(m), '', '', 'D27-06 memberships.csv: distinct (id, reason)')
        x = {r['id']: r['label'] for r in L['x251.csv']}
        c = Counter(x.values())
        out[X251] = (len(x), c['SAT'], c['UNSAT'], 'D27-06 x251.csv: distinct id')
        ch = {(r['table'], r['key'], r['field']) for r in L['changes.csv']}
        out[LOG] = (len(ch), '', '', 'D27-06 changes.csv: distinct (table, key, field)')
    return out


def build(fresh):
    """record.csv rows: the D27-08 record with the E27 bases, interpretations, ranges and unresolved IDs."""
    d8 = table(R / D27_08)
    interp = {r['denominator']: r['saved_interpretations'] for r in table(R / E02_ROWS)}
    ranges = json.loads((R / 'e27-04-orders/ranges.json').read_text())
    copied = sorted(r['id'] for r in table(R / 'e27-05-copied/fields.csv'))
    mem = table(R / 'd27-06-origins/memberships.csv')
    x251 = sorted(r['id'] for r in table(R / 'd27-06-origins/x251.csv'))
    e6 = json.loads((R / 'e27-06-changes/summary.json').read_text())
    rows = []
    for r in d8:
        d = r['denominator']
        base = 'partly inherited' if d in (MEM, X251, LOG) else 'fresh'
        split_basis = 'unavailable (blank)' if r['split'].startswith('unavailable') else base
        inherited, unresolved, rng = '', '', ''
        if d == MEM:
            prior = sorted({x['id'] for x in mem if x['basis'] != 'raw'})
            inherited = '7 prior memberships carry P24-08 / X251 categories'
            unresolved = ' '.join(prior)
        elif d == X251:
            inherited = 'labels carried from the X251 table via D21-10; no checked file'
            unresolved = ' '.join(x251)
        elif d == LOG:
            inherited = ('10 entries located as corrected cells, not recounted; 2 editorial labels traced, not '
                         f"recounted (E27-06: {e6['status']})").replace("'", '')
        elif d == CMP:
            unresolved = ' '.join(sorted(set(copied)))
            inherited = 'the 4 copied comparators: run and position located (E27-05), arm by code only'
        if d in RANGE_KEY:
            g = ranges['ranges'][RANGE_KEY[d]]
            m = ranges['membership_counts_invariant'][RANGE_KEY[d]]
            rng = (f"saved order {g['saved_order']['total']}; any order {g['minimum']['total']} to "
                   f"{g['maximum']['total']}; membership {m['total']} ({m['SAT']} / {m['UNSAT']})")
        f = fresh.get(d)
        rows.append(dict(
            group=r['group'], denominator=d, unit=r['unit'], total=r['total'], SAT=r['SAT'], UNSAT=r['UNSAT'],
            split=r['split'], counted_by=r['counted_by'], total_basis=base, split_basis=split_basis,
            regenerated_by=(f[3] if f else 'none'), interpretations=interp.get(d, ''), order_range=rng,
            inherited=inherited, unresolved_ids=unresolved, receipt_scope=r['receipt_scope']))
    return rows


def write_csv(path, rows):
    b = io.StringIO()
    w = csv.DictWriter(b, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    path.write_text(b.getvalue())


def present(path):
    """A declared input is read, not only looked up, so that a trace of --check lists every one."""
    try:
        with open(path, 'rb') as fh:
            fh.read(1)
        return True
    except OSError:
        return False


def regenerate(st, quiet=False):
    files, hist = declared()
    lists = {}
    tmp = Path(tempfile.mkdtemp(prefix='e27-08c-')).resolve()
    try:
        for name, (mod, committed, outs, compare) in CHILDREN.items():
            miss = [f for f in files[name] if not present(R / f)]
            miss += [h for h in hist.get(name, []) if subprocess.run(['git', 'cat-file', '-e', h],
                                                                    capture_output=True).returncode]
            if compare:
                miss += [f'{committed}/{f}' for f in outs if not (R / committed / f).is_file()]
            if miss:
                st[name] = 'missing input'
                print(f"{name}: missing input | not run | missing: {', '.join(miss)}")
                continue
            q = subprocess.run([sys.executable, '-B', '-c', REDIRECT, mod, str(tmp / committed)], capture_output=True,
                               text=True)
            wrote = all((tmp / committed / f).is_file() for f in outs) and 'Traceback' not in q.stderr
            # C27-03 exits 1 when a row disagrees with its recount and still writes its rows
            if not wrote or q.returncode not in ((0, 1) if name == 'C27-03 rebuild' else (0,)):
                st[name] = 'missing input' if q.returncode == 2 else 'failure'
                tail = (q.stderr.strip().splitlines() or q.stdout.strip().splitlines() or [''])[-1]
                print(f'{name}: {st[name]} | exit {q.returncode} | {tail[:150]}')
                continue
            lists[name] = {f: table(tmp / committed / f) for f in outs if f.endswith('.csv')}
            diff = [f for f in outs if compare and (tmp / committed / f).read_bytes() != (R / committed / f)
                    .read_bytes()]
            st[name] = 'disagreement' if diff or q.returncode == 1 else 'ok'
            print(f"{name}: {st[name]} | exit {q.returncode} | "
                  + (f"outputs differ: {', '.join(diff)}" if diff else 'outputs identical' if compare else
                     f"regenerated: {', '.join(outs)}"))
    finally:
        shutil.rmtree(tmp)
    return lists


def check():
    st = {}
    try:
        bad = [p for p, h in MODULES.items() if not Path(p).is_file() or sha256(Path(p).read_bytes()).hexdigest() != h]
        if bad:
            st['pinned modules'] = 'missing input' if all(not Path(p).is_file() for p in bad) else 'disagreement'
            print(f"pinned modules: {st['pinned modules']} | {', '.join(bad)}")
            raise StopIteration
        lists = regenerate(st)
        fresh = fresh_counts(lists)
        rec_path = OUT / 'record.csv'
        if not rec_path.is_file():
            st['E27-08 record'] = 'missing input'
            print(f'E27-08 record: missing input | {rec_path}')
            raise StopIteration
        rec = table(rec_path)
        seen = Counter(r['denominator'] for r in rec)
        n_ok = n_unavail = 0
        for r in rec:
            d = r['denominator']
            if seen[d] != 1:
                st[f'row {d}'] = 'structural error'
                print(f'   {d}: structural error | row repeated')
                continue
            f = fresh.get(d)
            if f is None:
                st[f'row {d}'] = 'missing input'
                n_unavail += 1
                continue
            t, s, u = r['total'], r['SAT'], r['UNSAT']
            if not t.isdigit() or (s == '') != (u == '') or (s and not (s.isdigit() and u.isdigit())):
                st[f'row {d}'] = 'structural error'
                print(f'   {d}: structural error | total {t!r}, split {s!r} / {u!r}')
                continue
            why = []
            if int(t) != f[0]:
                why.append(f'total {t} vs regenerated {f[0]}')
            if s != '':
                if f[1] == '':
                    why.append(f'split {s} / {u} given, the regenerated list has none')
                elif (int(s), int(u)) != (f[1], f[2]):
                    why.append(f'split {s} / {u} vs regenerated {f[1]} / {f[2]}')
            if why:
                st[f'row {d}'] = 'disagreement'
                print(f"   {d}: disagreement | {'; '.join(why)} | {f[3]}")
            else:
                n_ok += 1
        print(f'displayed totals: {n_ok} of {len(rec)} rows agree with their regenerated lists'
              + (f'; {n_unavail} without a regenerated list' if n_unavail else ''))
        need = [D27_08, E02_ROWS, 'e27-04-orders/ranges.json', 'e27-05-copied/fields.csv',
                'd27-06-origins/memberships.csv', 'd27-06-origins/x251.csv', 'e27-06-changes/summary.json']
        miss = [f for f in need if not (R / f).is_file()]
        if miss or 'missing input' in st.values():
            miss = miss or [k for k, v in st.items() if v == 'missing input']
            st['E27-08 rebuild'] = 'missing input'
            print(f"E27-08 rebuild: missing input | not rebuilt | missing: {', '.join(miss)}")
        else:
            b = io.StringIO()
            rows = build(fresh)
            w = csv.DictWriter(b, fieldnames=list(rows[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
            same = b.getvalue() == rec_path.read_text()
            st['E27-08 rebuild'] = 'ok' if same else 'disagreement'
            print(f"E27-08 rebuild: {st['E27-08 rebuild']} | record.csv {'identical' if same else 'differs'}")
    except StopIteration:
        pass
    except Exception as e:  # report, never raise
        st['E27-08 reader'] = 'failure'
        print(f'E27-08 reader: failure | {type(e).__name__}: {e}')
    vals = set(st.values())
    for c in ('missing input', 'disagreement', 'structural error', 'failure'):
        print(f"{c}: {', '.join(k for k, v in st.items() if v == c) or 'none'}")
    code = 1 if vals & {'disagreement', 'structural error', 'failure'} else 2 if 'missing input' in vals else 0
    print(f'E27-08 final status: exit {code} (1 if any disagreement, structural error or failure; otherwise 2 if any '
          f'missing input; otherwise 0)')
    return code


# ---------- positive and negative examples in isolated copies ----------

def sub(path, old, new):
    t = path.read_text()
    assert t.count(old) == 1, (path, old, t.count(old))
    path.write_text(t.replace(old, new))


U = ',positions,332,,,'
EXAMPLES = {  # case: (edits, expected exit, required line prefixes)
    'complete (positive)': ([], 0, ['displayed totals: 42 of 42', 'E27-08 rebuild: ok']),
    'union 332 -> 333 in this record (negative)': (
        [('e27-08-record/record.csv', U, ',positions,333,,,')], 1,
        [f'   {UNION}: disagreement | total 333 vs regenerated 332']),
    'union 333 in this record and the D27-08 record it is built from (negative)': (
        [('e27-08-record/record.csv', U, ',positions,333,,,'), (D27_08, U, ',positions,333,,,')], 1,
        [f'   {UNION}: disagreement | total 333 vs regenerated 332', 'E27-08 rebuild: ok']),
    'reason memberships 107 -> 108 in this record (negative)': (
        [('e27-08-record/record.csv', ',reason memberships,107,', ',reason memberships,108,')], 1,
        [f'   {MEM}: disagreement | total 108 vs regenerated 107']),
    'declared input removed: u24-08 archive_table.json (negative)': (
        [('u24-08-archive-table/archive_table.json', None, None)], 2,
        ['D27-04 lists: missing input', 'E27-04 orders: missing input']),
}


def isolation():
    from experiments import claude_a27_07_isolated as a7
    from experiments import claude_l26_04_replay_scope as l4
    tracked = set(a7.git('ls-files', 'experiments').decode().split('\n'))
    assert 'experiments/claude_e27_08_record.py' in tracked, 'git add this module and its record before tracing'
    tmp = Path(tempfile.mkdtemp(prefix='e27-08-')).resolve()
    try:
        t = l4.traced(tmp, 'check', ['experiments.claude_e27_08_record', '--check'])
        cmds = sorted({' '.join(c) for x in (tmp / 'check.jsonl').read_text().splitlines()
                       for c in json.loads(x)['commands'] if c[:1] == ['git']})
        files = sorted(set(t['opened']) & tracked)
        kinds, _ = a7.objects(t['revisions'])
        manifest = dict(task='E27-08', command='python3 -B -m experiments.claude_e27_08_record --check',
                        exit=t['exit'], processes=t['processes'], count=len(files),
                        bytes=sum(Path(f).stat().st_size for f in files),
                        files={f: dict(bytes=Path(f).stat().st_size, blob=a7.blob(f)) for f in files},
                        revisions=t['revisions'],
                        objects={k: sum(v == k for v in kinds.values()) for k in ('commit', 'tree', 'blob')},
                        git_subcommands=t['git_subcommands'],
                        git_commands_needing_head_or_index=[c for c in cmds if any(
                            a.startswith('HEAD') for a in c.split()[1:]) or c.split()[1] in
                            ('ls-files', 'ls-tree', 'status', 'log', 'diff')], modules=MODULES)
        res = {}
        for n, (case, (edits, expect, need)) in enumerate(EXAMPLES.items()):
            first = tmp / 'built here' / str(n)
            work = first / 'checkout'
            for f in files:
                (work / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, work / f)
            for rel, old, new in edits:
                if old is None:
                    (work / R / rel).unlink()
                else:
                    sub(work / R / rel, old, new)
            db = first / 'history.git'
            a7.git('init', '--bare', '-q', str(db))
            a7.git('--git-dir', str(db), 'unpack-objects', '-q',
                   data=a7.git('pack-objects', '--stdout', data=('\n'.join(sorted(kinds)) + '\n').encode()))
            moved = tmp / 'moved elsewhere' / f'copy {n} (renamed)'
            moved.parent.mkdir(parents=True, exist_ok=True)
            first.rename(moved)
            work, db = moved / 'checkout', moved / 'history.git'
            env = {k: v for k, v in os.environ.items() if not k.startswith(('GIT_', 'PYTHON'))}
            env.update(GIT_DIR=str(db), GIT_NO_LAZY_FETCH='1')
            head = subprocess.run(['git', 'rev-parse', '--verify', '--quiet', 'HEAD'], cwd=work, env=env,
                                  capture_output=True).returncode == 0
            before = a7.hashes(work)
            p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_e27_08_record', '--check'], cwd=work,
                               env=env, capture_output=True, text=True)
            lines = p.stdout.splitlines()
            lost = [x for x in need if not any(y.startswith(x) for y in lines)]
            res[case] = dict(edits=[e[0] for e in edits], exit=p.returncode, expected_exit=expect, required=need,
                             lost=lost, head_resolves=head, index_exists=(db / 'index').exists(),
                             stderr_empty=not p.stderr.strip(), input_tree_preserved=a7.hashes(work) == before,
                             lines=lines)
            res[case]['ok'] = (p.returncode == expect and not lost and res[case]['stderr_empty'] and not head
                               and res[case]['input_tree_preserved'] and not res[case]['index_exists'])
            print(case, p.returncode, lost, file=sys.stderr, flush=True)
    finally:
        shutil.rmtree(tmp)
    return manifest, res


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_e27_08_record')
    ap.add_argument('--check', action='store_true', help='read-only check')
    ap.add_argument('--record-only', action='store_true', help='write record.csv and summary.json only')
    a = ap.parse_args(argv)
    if a.check:
        return check()
    st = {}
    lists = regenerate(st)
    assert set(st.values()) == {'ok'}, st
    fresh = fresh_counts(lists)
    rows = build(fresh)
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / 'record.csv', rows)
    disagree = [r['denominator'] for r in rows if int(r['total']) != fresh[r['denominator']][0]]
    summary = dict(
        task='E27-08', rows=len(rows), total_basis=dict(Counter(r['total_basis'] for r in rows)),
        split_basis=dict(Counter(r['split_basis'] for r in rows)),
        units=dict(Counter(r['unit'] for r in rows)), counted_by=dict(Counter(r['counted_by'] for r in rows)),
        rows_with_receipt_scope=sum(bool(r['receipt_scope']) for r in rows),
        rows_resting_on_saved_interpretations=sum(bool(r['interpretations']) for r in rows),
        rows_with_unresolved_ids={r['denominator']: len(r['unresolved_ids'].split()) for r in rows
                                  if r['unresolved_ids']},
        regenerated_by=dict(Counter(r['regenerated_by'].split(':')[0] for r in rows)),
        displayed_total_differs_from_regenerated=disagree,
        checks_rerun_by_check=list(CHILDREN), reproduce='python3 -B -m experiments.claude_e27_08_record --check',
        modules=MODULES)
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in summary.items() if k != 'modules'}, indent=1))
    if a.record_only:
        return 0 if not disagree else 1
    manifest, res = isolation()
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=1, sort_keys=True) + '\n')
    (OUT / 'examples.json').write_text(json.dumps(dict(task='E27-08', examples=res), indent=1, sort_keys=True) + '\n')
    print('manifest:', manifest['count'], 'files,', manifest['bytes'], 'B,', len(manifest['revisions']), 'references',
          manifest['objects'], '| needing HEAD or index:', manifest['git_commands_needing_head_or_index'])
    ok = not disagree and manifest['exit'] == 0 and not manifest['git_commands_needing_head_or_index']
    for k, r in res.items():
        ok &= r['ok']
        print('##', 'OK ' if r['ok'] else 'BAD', k, '| exit', r['exit'], '(expected', r['expected_exit'], ') lost',
              r['lost'])
        for line in r['lines']:
            if line.startswith(('   ', 'displayed', 'E27-08', 'D27-04', 'E27-04')) or 'missing input |' in line:
                print('   ', line[:200])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
