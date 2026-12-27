"""E27-01: compare the five ledger totals that D27-04 and D27-05 recount directly with their regenerated lists.
The three list rows (originals, from D27-04's originals.csv) and the two call rows (selected calls from D27-05's
calls.csv, positions from its union.csv) are regenerated in a temporary directory by running D27-04 and D27-05
unchanged. The observed count of each row is the number of distinct identities in the regenerated list (an original
id; a selected call's full log position; a union position), with the SAT / UNSAT split taken from the list. A list
whose identities repeat is a structural error.
Each saved reference is compared on its own and never used as the expected answer:
  C27-03 trace     c27-03-trace/rows.csv
  D27-08 record    d27-08-record/record.csv
  source           b27-05-classes/summary.json (list rows) or b27-03-ledger/ledger.csv (call rows)
  recount summary  d27-04-lists/summary.json or d27-05-calls/summary.json (the committed recount totals)
  committed list   the committed originals.csv, calls.csv or union.csv, counted by distinct identity
The total is compared always; SAT and UNSAT only where the reference gives a split. A blank split is kept blank and
reported as 'split unavailable', never read as 0.
Statuses: ok; disagreement; structural error (a value that is not a non-negative integer, a half split, a key or
row absent, repeated identities); missing input (a declared file or history object absent); failure (a child exits
non-zero). Exit: 1 if any disagreement, structural error or failure; otherwise 2 if any missing input; otherwise 0.
Outputs: experiments/results/e27-01-totals/{observed.csv, comparisons.csv, summary.json, manifest.json,
controls.json}
Run from the repository root with Git history available:
  python3 -B -m experiments.claude_e27_01_totals --check   (read-only, about 1 s)
  python3 -B -m experiments.claude_e27_01_totals           (outputs, trace and nine isolated copies, about 15 s)
Written by Opus (Claude Opus 5.5) for todo.md task E27-01.
"""
import argparse
from collections import Counter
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
OUT = R / 'e27-01-totals'
MODULES = {'experiments/claude_d27_04_lists.py': '8766d789d35dea7069f036e8b92010d454d557f794b7596084bd160bc701e3cf',
           'experiments/claude_d27_05_calls.py': 'b9ad2d2c442c757ebf399d1c656957f690c656d03896fb122d150a074eacefdc',
           'experiments/claude_a27_07_isolated.py': '2c14cdd71dfc531a7a0bf75ac74e8c207707349639387ad764a2582c3e92e2cb',
           'experiments/claude_l26_04_replay_scope.py': '2d51289d603dd8d822e1473aba60bee0247633982a0f68f5c49c8c97aee1467d'}
REDIRECT = ('import sys; from pathlib import Path; import importlib; m = importlib.import_module(sys.argv[1]); '
            'm.OUT = Path(sys.argv[2]); sys.exit(m.main())')
CHILDREN = {'D27-04': ('experiments.claude_d27_04_lists', 'd27-04-lists', 'originals.csv'),
            'D27-05': ('experiments.claude_d27_05_calls', 'd27-05-calls', 'calls.csv union.csv')}
TRACE, RECORD = 'c27-03-trace/rows.csv', 'd27-08-record/record.csv'
B05, B03 = 'b27-05-classes/summary.json', 'b27-03-ledger/ledger.csv'
FQ, SA, SN = ('first qualifying record not on the selected call', 'strongest record on another call on the digest',
              'strongest record not a call row')
CMP, UNION = 'comparisons of the selected calls', 'selected, serial and paired positions, united by identity'
# row: (child, list file, identity column, member test, source key path, recount summary key path)
ROWS = {
    FQ: ('D27-04', 'originals.csv', 'id', lambda r: r['first_qualifying'] != 'selected call',
         ['qualifying_record_is_selected', 'False'], ['recount', 'by_first_entry', 'first_qualifying_elsewhere']),
    SA: ('D27-04', 'originals.csv', 'id', lambda r: r['first_strongest'] == 'another call on the digest',
         ['strongest_where', 'another call on the digest'], ['recount', 'by_first_entry', 'strongest_another_call']),
    SN: ('D27-04', 'originals.csv', 'id', lambda r: r['first_strongest'] == 'not a call row',
         ['strongest_where', 'not a call row of the 480'], ['recount', 'by_first_entry', 'strongest_not_a_call_row']),
    CMP: ('D27-05', 'calls.csv', 'selected', lambda r: True, None, ['comparisons', 'total']),
    UNION: ('D27-05', 'union.csv', 'position', lambda r: True, None, ['union', 'total']),
}
UNITS = {FQ: 'originals', SA: 'originals', SN: 'originals', CMP: 'selected calls', UNION: 'positions'}


def table(path):
    return list(csv.DictReader(io.StringIO(Path(path).read_text())))


def declared():
    from experiments import claude_d27_04_lists as d4, claude_d27_05_calls as d5
    return ({'D27-04': list(d4.INPUTS), 'D27-05': list(d5.INPUTS)},
            {'D27-05': [f'{c}:experiments/results/{p}' for p, c in d5.LOGS.items()]})


def count(rows, ident, test):
    """Distinct identities among the members, with their verdict split; repeated identities are reported."""
    mem = [r for r in rows if test(r)]
    ids = [r[ident] for r in mem]
    rep = sorted(k for k, v in Counter(ids).items() if v > 1)
    v = {}
    for r in mem:
        v.setdefault(r[ident], r.get('verdict', ''))
    c = Counter(v.values())
    has = bool(rows) and 'verdict' in rows[0]  # a list without verdicts gives no split, never 0 / 0
    return dict(total=len(v), rows=len(mem), SAT=c['SAT'] if has else '', UNSAT=c['UNSAT'] if has else '',
                repeated=rep)


def integer(x):
    if isinstance(x, bool):
        return None
    if isinstance(x, int):
        return x if x >= 0 else None
    if isinstance(x, str) and x.isdigit():
        return int(x)
    return None


def dig(d, path):
    for k in path:
        if not isinstance(d, dict) or k not in d:
            return KeyError
        d = d[k]
    return d


def references(name, root=R):
    """Each saved reference of a row as (reference, file, value or exception); value is a dict of strings/ints."""
    child, lst, ident, test, src_key, sum_key = ROWS[name]
    committed = {'D27-04': 'd27-04-lists', 'D27-05': 'd27-05-calls'}[child]
    out = []
    for ref, f in (('C27-03 trace', TRACE), ('D27-08 record', RECORD)):
        p = root / f
        if not p.is_file():
            out.append((ref, f, FileNotFoundError))
            continue
        hit = [r for r in table(p) if r['denominator'] == name]
        out.append((ref, f, hit[0] if len(hit) == 1 else KeyError))
    if src_key:
        p = root / B05
        out.append(('source', B05, dig(json.loads(p.read_text()), src_key) if p.is_file() else FileNotFoundError))
    else:
        p = root / B03
        hit = [r for r in table(p) if r['denominator'] == name] if p.is_file() else None
        out.append(('source', B03, FileNotFoundError if hit is None else hit[0] if len(hit) == 1 else KeyError))
    f = f'{committed}/summary.json'
    p = root / f
    v = dig(json.loads(p.read_text()), sum_key) if p.is_file() else FileNotFoundError
    out.append(('recount summary', f, {'total': v} if not isinstance(v, (dict, type)) else v))
    f = f'{committed}/{lst}'
    p = root / f
    out.append(('committed list', f, count(table(p), ident, test) if p.is_file() else FileNotFoundError))
    return out


def compare(obs, ref):
    """Status and the differing fields of one saved reference against the observed count."""
    if ref is FileNotFoundError:
        return 'missing input', 'file absent', ''
    if ref is KeyError or not isinstance(ref, dict):
        return 'structural error', 'row or key absent', ''
    if ref.get('repeated'):
        return 'disagreement', f"repeated identities: {', '.join(ref['repeated'][:3])}", 'split given'
    tot = integer(ref.get('total'))
    if tot is None:
        return 'structural error', f"total {ref.get('total')!r} is not a non-negative integer", ''
    s, u = ref.get('SAT', ''), ref.get('UNSAT', '')
    blank = (s in ('', None)) and (u in ('', None))
    diffs = [f"total {tot} vs observed {obs['total']}"] if tot != obs['total'] else []
    if blank:
        split = 'split unavailable'
    elif (s in ('', None)) != (u in ('', None)) or integer(s) is None or integer(u) is None:
        return 'structural error', f'half or invalid split {s!r} / {u!r}', 'split unusable'
    else:
        split = 'split given'
        si, ui = integer(s), integer(u)
        if obs['SAT'] == '':
            return 'disagreement', f'split {si} / {ui} given, but the regenerated list has no verdicts', split
        if si + ui != tot:
            diffs.append(f'split {si} / {ui} does not add to {tot}')
        if (si, ui) != (obs['SAT'], obs['UNSAT']):
            diffs.append(f"split {si} / {ui} vs observed {obs['SAT']} / {obs['UNSAT']}")
    return ('disagreement' if diffs else 'ok'), '; '.join(diffs), split


def check(write_to=None):
    st, obs_rows, cmp_rows = {}, [], []
    try:
        bad = [p for p, h in MODULES.items() if not Path(p).is_file() or sha256(Path(p).read_bytes()).hexdigest() != h]
        if bad:
            st['pinned modules'] = 'missing input' if all(not Path(p).is_file() for p in bad) else 'disagreement'
            print(f"pinned modules: {st['pinned modules']} | {', '.join(bad)}")
            raise StopIteration
        files, hist = declared()
        tmp = Path(tempfile.mkdtemp(prefix='e27-01c-')).resolve()
        try:
            regen = {}
            for child, (mod, committed, outs) in CHILDREN.items():
                miss = [f for f in files[child] if not (R / f).is_file()]
                miss += [h for h in hist.get(child, []) if subprocess.run(
                    ['git', 'cat-file', '-e', h], capture_output=True).returncode != 0]
                if miss:
                    st[f'{child} regeneration'] = 'missing input'
                    print(f"{child} regeneration: missing input | not run | missing: {', '.join(miss)}")
                    continue
                q = subprocess.run([sys.executable, '-B', '-c', REDIRECT, mod, str(tmp / committed)],
                                   capture_output=True, text=True)
                if q.returncode != 0:
                    st[f'{child} regeneration'] = 'failure'
                    tail = (q.stderr.strip().splitlines() or [''])[-1]
                    print(f'{child} regeneration: failure | exit {q.returncode} | {tail[:160]}')
                    continue
                regen[child] = {f: table(tmp / committed / f) for f in outs.split()}
                print(f"{child} regeneration: ok | exit 0 | lists {', '.join(outs.split())} regenerated")
        finally:
            shutil.rmtree(tmp)
        for name, (child, lst, ident, test, *_) in ROWS.items():
            if child not in regen:
                st[name] = 'missing input' if st[f'{child} regeneration'] == 'missing input' else 'failure'
                print(f"{name}: {st[name]} | no regenerated list")
                continue
            obs = count(regen[child][lst], ident, test)
            row = dict(denominator=name, unit=UNITS[name], identity=ident, list=f'{child} {lst} (regenerated)',
                       observed_total=obs['total'], observed_SAT=obs['SAT'], observed_UNSAT=obs['UNSAT'],
                       list_rows=obs['rows'], repeated='|'.join(obs['repeated']))
            if name == UNION:
                u = regen[child][lst]
                row.update(selected=sum(r['selected'] == 'True' for r in u), serial=sum(r['serial'] == 'True' for r in u),
                           pair_sides=sum(r['pair_side'] == 'True' for r in u),
                           selected_and_pair_side=sum(r['selected'] == r['pair_side'] == 'True' for r in u))
            obs_rows.append(row)
            if obs['repeated']:
                st[f'{name} | regenerated list'] = 'structural error'
                print(f"{name} | regenerated list: structural error | repeated identities {obs['repeated'][:3]}")
            ref_st = []
            for ref, f, v in references(name):
                s, why, split = compare(obs, v)
                st[f'{name} | {ref}'] = s
                ref_st.append(s)
                shown = v if isinstance(v, dict) else {}
                cmp_rows.append(dict(denominator=name, reference=ref, file=f, saved_total=shown.get('total', ''),
                                     saved_SAT=shown.get('SAT', ''), saved_UNSAT=shown.get('UNSAT', ''),
                                     split=split, observed_total=obs['total'], observed_SAT=obs['SAT'],
                                     observed_UNSAT=obs['UNSAT'], status=s, detail=why))
                if s != 'ok':
                    print(f'   {name} | {ref}: {s} | {f} | {why}')
            worst = next((x for x in ('structural error', 'disagreement', 'missing input') if x in ref_st), 'ok')
            print(f"{name}: observed {obs['total']} ({obs['SAT']} / {obs['UNSAT']}) distinct {ident} | "
                  f"{sum(x == 'ok' for x in ref_st)} of {len(ref_st)} saved references ok"
                  + ('' if worst == 'ok' else f' | {worst}'))
    except StopIteration:
        pass
    except Exception as e:  # report, never raise
        st['E27-01 reader'] = 'failure'
        print(f'E27-01 reader: failure | {type(e).__name__}: {e}')
    vals = set(st.values())
    for cls in ('missing input', 'disagreement', 'structural error', 'failure'):
        print(f"{cls}: {', '.join(k for k, v in st.items() if v == cls) or 'none'}")
    code = 1 if vals & {'disagreement', 'structural error', 'failure'} else 2 if 'missing input' in vals else 0
    print(f'E27-01 final status: exit {code} (1 if any disagreement, structural error or failure; otherwise 2 if any '
          f'missing input; otherwise 0)')
    if write_to is not None:
        write_to.update(observed=obs_rows, comparisons=cmp_rows, statuses=st, exit=code)
    return code


# ---------- controls in isolated copies ----------

def sub(path, old, new, n=1):
    t = path.read_text()
    assert t.count(old) == n, (path, old, t.count(old))
    path.write_text(t.replace(old, new))


def jset(path, keys, value):
    d = json.loads(path.read_text())
    x = d
    for k in keys[:-1]:
        x = x[k]
    x[keys[-1]] = value
    path.write_text(json.dumps(d, indent=1, sort_keys=True) + '\n')


U332, U333 = ',positions,332,,,', ',positions,333,,,'
SA31 = ',originals,4,3,1,given,'
EDITS = {
    'trace 333': lambda w: sub(w / R / TRACE, U332, U333),
    'record 333': lambda w: sub(w / R / RECORD, U332, U333),
    'recount summary 333': lambda w: jset(w / R / 'd27-05-calls/summary.json', ['union', 'total'], 333),
    'trace split 2 / 2': lambda w: sub(w / R / TRACE, SA31, ',originals,4,2,2,given,'),
    'record split 2 / 2': lambda w: sub(w / R / RECORD, SA31, ',originals,4,2,2,given,'),
    'committed union: last position replaced by a repeat of the first': lambda w: (lambda p, L: p.write_text(
        '\n'.join(L[:-1] + [L[1]]) + '\n'))(w / R / 'd27-05-calls/union.csv',
                                           (w / R / 'd27-05-calls/union.csv').read_text().splitlines()),
    'u24-08 archive_table.json removed': lambda w: (w / R / 'u24-08-archive-table/archive_table.json').unlink(),
    'trace split blank -> 0 / 0 on the union row': lambda w: sub(w / R / TRACE, U332, ',positions,332,0,0,'),
}
CONTROLS = {  # case: (edits, expected exit, statuses that must appear)
    'complete': ((), 0, []),
    'one table: C27-03 trace 333': (('trace 333',), 1, [f'{UNION} | C27-03 trace: disagreement']),
    'one table: D27-08 record 333': (('record 333',), 1, [f'{UNION} | D27-08 record: disagreement']),
    'two tables: trace and record 333 (the afternoon control)': (
        ('trace 333', 'record 333'), 1, [f'{UNION} | C27-03 trace: disagreement',
                                         f'{UNION} | D27-08 record: disagreement']),
    'three saved totals 333 (trace, record, recount summary)': (
        ('trace 333', 'record 333', 'recount summary 333'), 1,
        [f'{UNION} | C27-03 trace: disagreement', f'{UNION} | D27-08 record: disagreement',
         f'{UNION} | recount summary: disagreement']),
    'preserved total 4, split 3 / 1 -> 2 / 2 in both tables': (
        ('trace split 2 / 2', 'record split 2 / 2'), 1, [f'{SA} | C27-03 trace: disagreement',
                                                        f'{SA} | D27-08 record: disagreement']),
    'preserved list length 332: committed union with one repeated position': (
        ('committed union: last position replaced by a repeat of the first',), 1,
        [f'{UNION} | committed list: disagreement']),
    'blank union split written as 0 / 0 in the trace': (
        ('trace split blank -> 0 / 0 on the union row',), 1, [f'{UNION} | C27-03 trace: disagreement']),
    'declared input removed: u24-08 archive_table.json': (
        ('u24-08 archive_table.json removed',), 2, ['D27-04 regeneration: missing input', f'{FQ}: missing input',
                                                     f'{CMP}: observed 215', f'{UNION}: observed 332']),
}


def isolation():
    from experiments import claude_a27_07_isolated as a7
    from experiments import claude_l26_04_replay_scope as l4
    tracked = set(a7.git('ls-files', 'experiments').decode().split('\n'))
    assert 'experiments/claude_e27_01_totals.py' in tracked, 'git add this module before tracing'
    tmp = Path(tempfile.mkdtemp(prefix='e27-01-')).resolve()
    try:
        t = l4.traced(tmp, 'check', ['experiments.claude_e27_01_totals', '--check'])
        cmds = sorted({' '.join(c) for x in (tmp / 'check.jsonl').read_text().splitlines()
                       for c in json.loads(x)['commands'] if c[:1] == ['git']})
        files = sorted(set(t['opened']) & tracked)
        kinds, _ = a7.objects(t['revisions'])
        manifest = dict(task='E27-01', command='python3 -B -m experiments.claude_e27_01_totals --check',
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
        for n, (case, (edits, expect, need)) in enumerate(CONTROLS.items()):
            first = tmp / 'built here' / str(n)
            work = first / 'checkout'
            for f in files:
                (work / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, work / f)
            for e in edits:
                EDITS[e](work)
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
            p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_e27_01_totals', '--check'], cwd=work,
                               env=env, capture_output=True, text=True)
            lines = p.stdout.splitlines()
            lost = [x for x in need if not any(y.strip().startswith(x) for y in lines)]
            res[case] = dict(edits=list(edits), exit=p.returncode, expected_exit=expect, required=need, lost=lost,
                             head_resolves=head, index_exists=(db / 'index').exists(),
                             stderr_empty=not p.stderr.strip(), input_tree_preserved=a7.hashes(work) == before,
                             lines=lines)
            res[case]['ok'] = (p.returncode == expect and not lost and res[case]['stderr_empty']
                               and res[case]['input_tree_preserved'] and not head and not res[case]['index_exists'])
            print(case, p.returncode, file=sys.stderr, flush=True)
    finally:
        shutil.rmtree(tmp)
    return manifest, res


def write_csv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    b = io.StringIO()
    w = csv.DictWriter(b, fieldnames=keys, lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    path.write_text(b.getvalue())


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_e27_01_totals')
    ap.add_argument('--check', action='store_true', help='read-only check')
    ap.add_argument('--outputs-only', action='store_true', help='write observed, comparisons and summary only')
    a = ap.parse_args(argv)
    if a.check:
        return check()
    got = {}
    code = check(got)
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / 'observed.csv', got['observed'])
    write_csv(OUT / 'comparisons.csv', got['comparisons'])
    summary = dict(task='E27-01', exit=code, rows=len(got['observed']), comparisons=len(got['comparisons']),
                   statuses=dict(Counter(r['status'] for r in got['comparisons'])),
                   split_states=dict(Counter(r['split'] for r in got['comparisons'])),
                   observed={r['denominator']: [r['observed_total'], r['observed_SAT'], r['observed_UNSAT']]
                             for r in got['observed']},
                   reproduce='python3 -B -m experiments.claude_e27_01_totals --check', modules=MODULES)
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    if a.outputs_only:
        return code
    manifest, res = isolation()
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(dict(task='E27-01', controls=res), indent=1, sort_keys=True) + '\n')
    print('manifest:', manifest['count'], 'files,', manifest['bytes'], 'B,', len(manifest['revisions']), 'references',
          manifest['objects'], '| needing HEAD or index:', manifest['git_commands_needing_head_or_index'])
    ok = code == 0 and manifest['exit'] == 0 and not manifest['git_commands_needing_head_or_index']
    for k, r in res.items():
        ok &= r['ok']
        print('##', 'OK ' if r['ok'] else 'BAD', k, '| exit', r['exit'], '(expected', r['expected_exit'], ') lost',
              r['lost'])
        for line in r['lines']:
            if not line.startswith(('D27-0',)) or 'missing' in line:
                print('   ', line[:200])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
