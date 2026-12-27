"""D27-08: the checked record after D27-03 to D27-07.
record.csv keeps every one of the 42 ledger rows of the C27-03 trace with its unit, total and split as given, the
split state (given / given, both zero / unavailable, blank, never read as 0), how it is now recounted, where the
recount lives, what it still inherits, and, for position and exit rows, the identity they are counted by (the full log
position) and the scope of the receipt table (the 282 in-budget positions on checked originals; outside them receipt
coverage is unknown, not absent).
Recount status of a row:
  recounted       recounted from primary tables (C27-03, D27-03, D27-04, D27-05)
  partly inherited  the count is derived again from earlier records, but part of its evidence is carried, not
                    re-derived (D27-06: P24-08 categories, X251 labels, eight located change-log entries)
Ties: the five groups of rows with identical unit, total and split, and the six groups with identical total and split
when the unit is dropped, are checked by identity. Each tied row's member set (original ids, selected calls or exit
positions) is rebuilt from primary tables; a tie is resolved by identity when the sets differ, and is a tie of the same
population when they are equal (then only the key's meaning tells the rows apart).
--check (read-only): preflight of every declared input and history object of D27-03 to D27-06; each is rerun with its
outputs redirected to a temporary directory and compared byte for byte with the committed ones; the record is rebuilt
and compared. Exit 1 if any disagreement or failure; otherwise 2 if any declared input is missing; otherwise 0.
The build also traces --check (L26-04) and runs it in three moved copies without HEAD or index (A27-07 helpers): the
complete copy (positive example, exit 0), one recounted value edited in a committed D27-04 output (negative example,
exit 1) and one declared input removed (negative example, exit 2).
Outputs: experiments/results/d27-08-record/{record.csv, ties.json, summary.json, manifest.json, examples.json}
Run from the repository root with Git history available:
  python3 -B -m experiments.claude_d27_08_record --check     (read-only, about 15 s)
  python3 -B -m experiments.claude_d27_08_record             (record, trace and three isolated copies, about 2 min)
Written by Opus (Claude Opus 5.5) for todo.md task D27-08.
"""
import argparse
from collections import Counter, defaultdict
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

R = Path('experiments/results')
OUT = R / 'd27-08-record'
MODULES = {'experiments/claude_d27_03_joins.py': '17edc8224fc8dc8e8865ddef27e0a78dad384ea4d20a749b86b8ccea5f225f10',
           'experiments/claude_d27_04_lists.py': '8766d789d35dea7069f036e8b92010d454d557f794b7596084bd160bc701e3cf',
           'experiments/claude_d27_05_calls.py': 'b9ad2d2c442c757ebf399d1c656957f690c656d03896fb122d150a074eacefdc',
           'experiments/claude_d27_06_origins.py': '9cad4c839f7eea8c071a282d605df2f4745258e94e64abb4983080c645be721e',
           'experiments/claude_a27_07_isolated.py': '2c14cdd71dfc531a7a0bf75ac74e8c207707349639387ad764a2582c3e92e2cb',
           'experiments/claude_l26_04_replay_scope.py': '2d51289d603dd8d822e1473aba60bee0247633982a0f68f5c49c8c97aee1467d'}
CHILDREN = {'D27-03 joins': ('experiments.claude_d27_03_joins', 'd27-03-joins',
                             ('exits.csv', 'joins.csv', 'summary.json', 'controls.json')),
            'D27-04 lists': ('experiments.claude_d27_04_lists', 'd27-04-lists',
                             ('originals.csv', 'summary.json', 'controls.json')),
            'D27-05 calls': ('experiments.claude_d27_05_calls', 'd27-05-calls', ('calls.csv', 'union.csv',
                                                                                'summary.json')),
            'D27-06 origins': ('experiments.claude_d27_06_origins', 'd27-06-origins',
                               ('memberships.csv', 'x251.csv', 'changes.csv', 'summary.json'))}
REDIRECT = ('import sys; from pathlib import Path; import importlib; m = importlib.import_module(sys.argv[1]); '
            'm.OUT = Path(sys.argv[2]); sys.exit(m.main())')
TRACE = 'c27-03-trace/rows.csv'
# rows C27-03 could trace only to their key, and where they are recounted now
NOW = {
    'first qualifying record not on the selected call': ('recounted', 'D27-04', 'd27-04-lists/summary.json',
                                                         'order-dependent: 0 by membership'),
    'strongest record on another call on the digest': ('recounted', 'D27-04', 'd27-04-lists/summary.json', ''),
    'strongest record not a call row': ('recounted', 'D27-04', 'd27-04-lists/summary.json', ''),
    'comparisons of the selected calls': ('recounted', 'D27-05', 'd27-05-calls/summary.json',
                                          'kinds by the H26-07 rule; 4 copied comparators unresolved'),
    'selected, serial and paired positions, united by identity': ('recounted', 'D27-05',
                                                                  'd27-05-calls/summary.json', ''),
    'reason memberships of the 97 exclusions': ('partly inherited', 'D27-06', 'd27-06-origins/summary.json',
                                                '7 prior memberships carry P24-08 categories'),
    'unresolved X251 labels': ('partly inherited', 'D27-06', 'd27-06-origins/summary.json',
                               'labels carried from the X251 table via D21-10; no checked file'),
    'change log entries': ('partly inherited', 'D27-06', 'd27-06-origins/summary.json',
                           '8 of 23 entries located, not recounted'),
}
SCOPE_282 = 'receipt table covers the 282 in-budget positions on checked originals; outside them unknown, not absent'


def table(rel):
    return list(csv.DictReader(io.StringIO((R / rel).read_text())))


def jread(rel):
    return json.loads((R / rel).read_text())


# ---------- the record ----------

def record():
    rows = table(TRACE)
    assert len(rows) == 42
    out = []
    for r in rows:
        d = r['denominator']
        if d in NOW:
            status, by, where, note = NOW[d]
        else:
            status, by, where, note = 'recounted', 'C27-03', f"{r['recount_from']}", ''
            assert r['recount'], d
        identity = ('full log position' if r['unit'] in ('positions', 'exit records') else
                    'selected call (full log position)' if r['unit'] == 'selected calls' else
                    'input digest' if r['unit'] in ('originals', 'inputs', 'labels', 'reason memberships') else
                    r['unit'])
        scope = (SCOPE_282 if any(k in d for k in ('receipt', 'R2', 'R3', 'R4', 'verified')) else '')
        out.append(dict(group=r['group'], denominator=d, unit=r['unit'], total=r['total'], SAT=r['SAT'],
                        UNSAT=r['UNSAT'], split=r['split'], source=r['source'], key=r['key'], status=status,
                        recounted_by=by, recount_where=where, note=note, counted_by=identity, receipt_scope=scope))
    return out


# ---------- ties by identity ----------

def members():
    """Member sets, rebuilt from primary tables, for every row that takes part in a tie."""
    u = {r['source']: r for r in table('u24-08-archive-table/archive_table.csv')}
    j = {r['source']: r for r in table('j26-02-selected-times/originals.csv')}
    pos = table('i26-01-log-sections/positions.csv')
    rel = {r['position']: r['relation'] for r in table('i26-02-verified-vs-selected/positions.csv')}
    timed = {h for h, r in j.items() if r['timing_call']}
    sel = {h: j[h]['timing_call'] for h in timed}
    bydig = defaultdict(list)
    for p in pos:
        bydig[p['digest']].append(p)
    ex = table('d27-03-joins/exits.csv')
    ids = lambda hs: sorted(u[h]['id'] for h in hs)
    same = 'verified, selected files, selected call'
    m = {
        'checked originals': ids(u),
        'input evidence classes of the checked originals': ids(h for h in u if u[h]['strongest_class']),
        'checked originals with a qualifying in-budget call': ids(timed),
        'R1 at least one in-budget position': ids(h for h in u if any(p['position'] in rel for p in bydig[h])),
        'R2 an own-file verified receipt on an in-budget position': ids(
            h for h in u if any(rel.get(p['position'], '').startswith('verified, selected files')
                                for p in bydig[h])),
        'timed originals by checker reading': ids(h for h in timed if j[h]['timing'].startswith('within 10 s, ')),
        'comparisons of the selected calls': sorted(r['id'] for r in table('d27-05-calls/calls.csv')),
        '... with a single observation': ids(h for h in timed if len(bydig[h]) == 1),
        'worker digest measured later, same-call receipt': ids(
            h for h in timed if u[h]['qualifying_class'] == 'worker digest in its witness, measured later'
            and rel.get(sel[h]) == same),
        'pre-call table and check, receipt by identical content': ids(
            h for h in timed if u[h]['qualifying_class'] == 'pre-call table and check'
            and rel.get(sel[h]) == 'verified, selected files, another call with identical bytes'),
        'first qualifying record not on the selected call':
            jread('d27-04-lists/summary.json')['recount']['by_first_entry']['first_qualifying_elsewhere']['ids'],
        'exits killed by signal 24 after a final certified event': sorted(
            r['position'] for r in ex if r['final'] == 'certified' and r['returncode'] != '0'),
        'R4 a clean exit on the selected call': sorted(
            r['id'] for r in ex if r['clean'] == 'True' and r['position'] in {sel[h] for h in timed}),
        "R4' a receipt and a clean exit on any one call":
            jread('d27-03-joins/summary.json')['joint_clean_exit_and_same_call_receipt_by_key'][
                'log+line+digest (full position, input checked)'],
        'originals lost for a wrong answer': sorted(
            r['id'] for r in ex if r['answer'] and r['answer'] != r['verdict']),
    }
    return m


def ties(rec):
    m = members()
    out = {}
    for name, keyf in (('within unit', lambda r: (r['unit'], r['total'], r['SAT'], r['UNSAT'])),
                       ('without unit', lambda r: (r['total'], r['SAT'], r['UNSAT']))):
        g = defaultdict(list)
        for r in rec:
            g[keyf(r)].append(r)
        groups = []
        for k, rs in g.items():
            if len(rs) < 2:
                continue
            sets = {r['denominator']: m[r['denominator']] for r in rs}
            for r in rs:
                assert len(sets[r['denominator']]) == int(r['total']), (r['denominator'], len(sets[r['denominator']]))
            units = sorted({r['unit'] for r in rs})
            distinct = len({json.dumps(s) for s in sets.values()})
            verdict = ('units differ' if len(units) > 1 and distinct == len(rs) else
                       'resolved by identity' if distinct == len(rs) else
                       'same population' if distinct == 1 else 'partly resolved')
            if len(units) > 1 and distinct < len(rs):
                verdict = 'units differ; ' + verdict
            groups.append(dict(value=list(k), rows=[r['denominator'] for r in rs], units=units,
                               distinct_member_sets=distinct, verdict=verdict,
                               members={d: (s if len(s) <= 5 else f'{len(s)} members, sha256 '
                                            + sha256(json.dumps(s).encode()).hexdigest()[:16])
                                        for d, s in sets.items()}))
        out[name] = groups
    return out


def build():
    rec = record()
    t = ties(rec)
    st = Counter(r['status'] for r in rec)
    split = Counter(r['split'] for r in rec)
    summary = dict(task='D27-08', rows=len(rec), status=dict(st), by=dict(Counter(r['recounted_by'] for r in rec)),
                   split_states=dict(split),
                   blank_never_zero=all(r['SAT'] == '' and r['UNSAT'] == '' for r in rec
                                        if r['split'].startswith('unavailable')),
                   units=dict(Counter(r['unit'] for r in rec)),
                   counted_by=dict(Counter(r['counted_by'] for r in rec)),
                   rows_limited_by_receipt_scope=sum(bool(r['receipt_scope']) for r in rec),
                   ties={k: dict(groups=len(v), rows=sum(len(g['rows']) for g in v),
                                 verdicts=dict(Counter(g['verdict'] for g in v))) for k, v in t.items()},
                   reproduce='python3 -B -m experiments.claude_d27_08_record --check',
                   open_from_d27_07=['a missing source reads as a disagreement in D27-02',
                                     'an edit to the saved C27-08 report is invisible beside a field error'])
    return rec, t, summary


def write(d, rec, t, summary):
    d.mkdir(parents=True, exist_ok=True)
    b = io.StringIO()
    w = csv.DictWriter(b, fieldnames=list(rec[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rec)
    (d / 'record.csv').write_text(b.getvalue())
    (d / 'ties.json').write_text(json.dumps(dict(task='D27-08', ties=t), indent=1, sort_keys=True) + '\n')
    (d / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')


# ---------- the read-only check ----------

HISTORY = ['04466ac3d35db96c4b22fa077e583b23905baa88:experiments/results/k20-20-exit-records/runs.jsonl']


def declared():
    """Every declared input of D27-03 to D27-06 and the history objects they read."""
    from experiments import claude_d27_03_joins as d3, claude_d27_04_lists as d4, claude_d27_05_calls as d5
    from experiments import claude_d27_06_origins as d6
    files = {'D27-03 joins': list(d3.PINS), 'D27-04 lists': list(d4.INPUTS), 'D27-05 calls': list(d5.INPUTS),
             'D27-06 origins': list(d6.INPUTS)}
    hist = {'D27-05 calls': [f'{c}:experiments/results/{p}' for p, c in d5.LOGS.items()],
            'D27-06 origins': [f'{d6.I26_07_COMMIT}:experiments/results/i26-07-corrected-tables/changes.csv']}
    return files, hist


def check():
    st = {}
    try:
        bad = [p for p, h in MODULES.items() if not Path(p).is_file() or sha256(Path(p).read_bytes()).hexdigest() != h]
        if bad:
            st['pinned modules'] = 'missing input' if all(not Path(p).is_file() for p in bad) else 'disagreement'
            print(f"pinned modules: {st['pinned modules']} | {', '.join(bad)}")
            raise StopIteration
        files, hist = declared()
        tmp = Path(tempfile.mkdtemp(prefix='d27-08c-')).resolve()
        try:
            for name, (mod, committed, outs) in CHILDREN.items():
                miss = [f for f in files[name] if not (R / f).is_file()]
                miss += [h for h in hist.get(name, []) if subprocess.run(
                    ['git', 'cat-file', '-e', h], capture_output=True).returncode != 0]
                miss += [f'{committed}/{f}' for f in outs if not (R / committed / f).is_file()]
                if miss:
                    st[name] = 'missing input'
                    print(f"{name}: missing input | not run | missing: {', '.join(miss)}")
                    continue
                out = tmp / committed
                q = subprocess.run([sys.executable, '-B', '-c', REDIRECT, mod, str(out)], capture_output=True,
                                   text=True)
                if q.returncode != 0 or 'Traceback' in q.stderr:
                    st[name] = 'failure'
                    tail = (q.stderr.strip().splitlines() or [''])[-1]
                    print(f'{name}: failure | exit {q.returncode} | {tail[:160]}')
                    continue
                diff = [f for f in outs if (out / f).read_bytes() != (R / committed / f).read_bytes()]
                st[name] = 'disagreement' if diff else 'ok'
                print(f"{name}: {st[name]} | exit 0 | outputs {'differ: ' + ', '.join(diff) if diff else 'identical'}")
        finally:
            shutil.rmtree(tmp)
        need = [TRACE, 'u24-08-archive-table/archive_table.csv', 'j26-02-selected-times/originals.csv',
                'i26-01-log-sections/positions.csv', 'i26-02-verified-vs-selected/positions.csv',
                'd27-03-joins/exits.csv', 'd27-03-joins/summary.json', 'd27-04-lists/summary.json',
                'd27-05-calls/calls.csv'] + [f'd27-08-record/{f}' for f in ('record.csv', 'ties.json',
                                                                              'summary.json')]
        miss = [f for f in need if not (R / f).is_file()]
        if miss:
            st['D27-08 record'] = 'missing input'
            print(f"D27-08 record: missing input | not rebuilt | missing: {', '.join(miss)}")
        else:
            tmp = Path(tempfile.mkdtemp(prefix='d27-08r-')).resolve()
            try:
                write(tmp, *build())
                diff = [f for f in ('record.csv', 'ties.json', 'summary.json')
                        if (tmp / f).read_bytes() != (OUT / f).read_bytes()]
            finally:
                shutil.rmtree(tmp)
            st['D27-08 record'] = 'disagreement' if diff else 'ok'
            print(f"D27-08 record: {st['D27-08 record']} | "
                  f"{'differs: ' + ', '.join(diff) if diff else 'record, ties and summary identical'}")
    except StopIteration:
        pass
    except Exception as e:  # report, never raise
        st['D27-08 reader'] = 'failure'
        print(f'D27-08 reader: failure | {type(e).__name__}: {e}')
    vals = set(st.values())
    for cls in ('missing input', 'disagreement', 'failure'):
        print(f"{cls}: {', '.join(k for k, v in st.items() if v == cls) or 'none'}")
    code = 1 if vals & {'disagreement', 'failure'} else 2 if 'missing input' in vals else 0
    print(f'D27-08 final status: exit {code} (1 if any disagreement or failure; otherwise 2 if any missing input; '
          f'otherwise 0)')
    return code


# ---------- positive and negative examples in isolated copies ----------

EXAMPLES = {
    'complete (positive)': (None, 0),
    'D27-04 recount edited: strongest_another_call total 4 -> 5 in the committed summary (negative)': ('edit', 1),
    'declared input removed: u24-08-archive-table/archive_table.json (negative)': ('remove', 2),
}


def isolation():
    from experiments import claude_a27_07_isolated as a7
    from experiments import claude_l26_04_replay_scope as l4
    tracked = set(a7.git('ls-files', 'experiments').decode().split('\n'))
    assert 'experiments/claude_d27_08_record.py' in tracked, 'git add this module and its outputs before tracing'
    tmp = Path(tempfile.mkdtemp(prefix='d27-08-')).resolve()
    try:
        t = l4.traced(tmp, 'check', ['experiments.claude_d27_08_record', '--check'])
        cmds = sorted({' '.join(c) for x in (tmp / 'check.jsonl').read_text().splitlines()
                       for c in json.loads(x)['commands'] if c[:1] == ['git']})
        files = sorted(set(t['opened']) & tracked)
        kinds, _ = a7.objects(t['revisions'])
        manifest = dict(task='D27-08', command='python3 -B -m experiments.claude_d27_08_record --check',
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
        for n, (case, (edit, expect)) in enumerate(EXAMPLES.items()):
            first = tmp / 'built here' / str(n)
            work = first / 'checkout'
            for f in files:
                (work / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, work / f)
            if edit == 'edit':
                p = work / R / 'd27-04-lists/summary.json'
                d = json.loads(p.read_text())
                d['recount']['by_first_entry']['strongest_another_call']['total'] = 5
                p.write_text(json.dumps(d, indent=1, sort_keys=True) + '\n')
            elif edit == 'remove':
                (work / R / 'u24-08-archive-table/archive_table.json').unlink()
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
            p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_d27_08_record', '--check'], cwd=work,
                               env=env, capture_output=True, text=True)
            res[case] = dict(exit=p.returncode, expected_exit=expect, head_resolves=head,
                             index_exists=(db / 'index').exists(), stderr_empty=not p.stderr.strip(),
                             traceback='Traceback' in p.stderr, lines=p.stdout.splitlines(),
                             input_tree_preserved=a7.hashes(work) == before)
            print(case, p.returncode, file=sys.stderr, flush=True)
    finally:
        shutil.rmtree(tmp)
    return manifest, res


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_d27_08_record')
    ap.add_argument('--check', action='store_true', help='read-only check')
    ap.add_argument('--record-only', action='store_true', help='write record.csv, ties.json and summary.json only')
    a = ap.parse_args(argv)
    if a.check:
        return check()
    rec, t, summary = build()
    write(OUT, rec, t, summary)
    print(json.dumps(summary, indent=1))
    if a.record_only:
        return 0
    manifest, res = isolation()
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=1, sort_keys=True) + '\n')
    (OUT / 'examples.json').write_text(json.dumps(dict(task='D27-08', examples=res), indent=1, sort_keys=True) + '\n')
    print('manifest:', manifest['count'], 'files,', manifest['bytes'], 'B,', len(manifest['revisions']), 'references',
          manifest['objects'], '| needing HEAD or index:', manifest['git_commands_needing_head_or_index'])
    ok = manifest['exit'] == 0 and not manifest['git_commands_needing_head_or_index']
    for k, r in res.items():
        good = (r['exit'] == r['expected_exit'] and r['stderr_empty'] and r['input_tree_preserved']
                and not r['head_resolves'] and not r['index_exists'])
        ok &= good
        print('##', 'OK ' if good else 'BAD', k, '| exit', r['exit'])
        for line in r['lines']:
            print('   ', line)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
