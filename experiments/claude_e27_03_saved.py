"""E27-03: keep unavailable fields apart from real disagreements in the compact report.
The 90 field statuses of D27-02 are kept as they are (D27-02's resolver and C27-08's NUMBERS and TEMPLATE, imported
unchanged). The checks D27-02 runs first are run the same way: C27-07 --check, then C27-04, C27-05 and C27-06 with
redirected outputs.
The saved reports are then compared slot by slot and field by field, and only where the field resolved from its own
source (independent support):
  saved C27-08 report.md    each slot of the C27-08 TEMPLATE, parsed from the saved Markdown
  saved C27-08 report.json  numbers.<id>.value (the total, SAT, UNSAT or the value; compared as text, since it keeps
                            counts read from CSV as strings)
  saved D27-02 report.json  numbers.<id>.fields.<field>.value
A field that did not resolve (missing file, null, half split, ...) is 'not compared': the saved value is neither
confirmed nor counted as a disagreement. A saved value that differs from a resolved field is a named disagreement
(report, field, saved and resolved value). Text of the saved Markdown outside the slots that differs from the
TEMPLATE is a disagreement; a saved report that is absent is missing input; one that cannot be read is a structural
error. A zero is a value like any other and is compared.
Classes: field statuses as in D27-02 (missing file -> missing input; every other non-ok -> structural error); counts in
the rebuilt Markdown without a keyed source -> disagreement; saved reports as above; checks as they report.
Exit: 1 if any disagreement, structural error or failure; otherwise 2 if any missing input; otherwise 0.
Outputs: experiments/results/e27-03-saved/{fields.json, manifest.json, cases.json}
Run from the repository root with Git history available:
  python3 -B -m experiments.claude_e27_03_saved --check   (read-only, about 80 s)
  python3 -B -m experiments.claude_e27_03_saved           (fields, trace and ten isolated copies, about 15 min)
Written by Opus (Claude Opus 5.5) for todo.md task E27-03.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from hashlib import sha256

MODULES = {'experiments/claude_d27_02_types.py': 'ead4a981bbdaa68af556a3a4bdc35d345fed091240fd0378b40fff6f2bb589ed',
           'experiments/claude_c27_08_report.py': 'b84fc8fc6a99cb608bc458d4a573bcac13f6409d7eb14d1b66fb5a53423228d3',
           'experiments/claude_a27_07_isolated.py': '2c14cdd71dfc531a7a0bf75ac74e8c207707349639387ad764a2582c3e92e2cb',
           'experiments/claude_l26_04_replay_scope.py': '2d51289d603dd8d822e1473aba60bee0247633982a0f68f5c49c8c97aee1467d'}
R = Path('experiments/results')
OUT = R / 'e27-03-saved'
C8_MD, C8_JS, D2_JS = (R / 'c27-08-report/report.md', R / 'c27-08-report/report.json',
                       R / 'd27-02-types/report.json')
SLOT = re.compile(r'\{([a-z_0-9]+(?:\.[A-Z]+)?)\}')


def slots(template, nums):
    """The template as a regex with one group per slot, and the field each slot shows."""
    parts, names, last = [], [], 0
    for m in SLOT.finditer(template):
        parts.append(re.escape(template[last:m.start()]))
        parts.append(r'(unavailable|\d+|)')
        k, _, f = m.group(1).partition('.')
        names.append((k, f or next(iter(nums[k]['fields']))))
        last = m.end()
    parts.append(re.escape(template[last:]))
    return re.compile(''.join(parts), re.S), names


def saved_md(text, template, nums):
    rx, names = slots(template, nums)
    m = rx.fullmatch(text)
    if not m:
        return None
    seen, out = Counter(), []
    for (k, f), v in zip(names, m.groups()):
        seen[(k, f)] += 1
        out.append((f'{k}.{f}' + (f' #{seen[(k, f)]}' if seen[(k, f)] > 1 else ''), k, f, v))
    return out


def saved_json(d, nums, kind):
    """[(label, id, field, saved value or KeyError)] for every field of every number."""
    out = []
    for k, n in nums.items():
        for f in n['fields']:
            try:
                if kind == 'C27-08':
                    v = d['numbers'][k]['value']
                    v = v if f == 'value' else v['total' if f == 'positions' else f]
                else:
                    v = d['numbers'][k]['fields'][f]['value']
            except (KeyError, TypeError, IndexError):
                v = KeyError
            out.append((f'{k}.{f}', k, f, v))
    return out


def compare_saved(nums, template):
    """Per saved report: (status, lines, records)."""
    res = {}
    for label, path, kind in (('saved C27-08 report.md', C8_MD, 'md'), ('saved C27-08 report.json', C8_JS, 'C27-08'),
                              ('saved D27-02 report.json', D2_JS, 'D27-02')):
        if not path.is_file():
            res[label] = dict(status='missing input', detail='absent', compared=0, not_compared=0, zeros=0,
                              differ=[])
            continue
        try:
            items = (saved_md(path.read_text(), template, nums) if kind == 'md' else
                     saved_json(json.loads(path.read_text()), nums, kind))
        except (ValueError, UnicodeDecodeError) as e:
            res[label] = dict(status='structural error', detail=f'cannot be read: {type(e).__name__}', compared=0,
                              not_compared=0, zeros=0, differ=[])
            continue
        if items is None:
            res[label] = dict(status='disagreement', detail='text outside the slots differs from the template',
                              compared=0, not_compared=0, zeros=0, differ=[])
            continue
        differ, comp, skip, zeros, absent = [], 0, 0, 0, []
        for name, k, f, v in items:
            fld = nums[k]['fields'][f]
            if fld['status'] != 'ok':
                skip += 1
                continue
            comp += 1
            want = fld['value']
            zeros += want == 0
            if v is KeyError:
                absent.append(name)
                continue
            # the Markdown shows text, and C27-08's report.json keeps CSV counts as strings: both are compared as text;
            # D27-02's report.json comes from the same resolver and is compared with its types
            textual = kind in ('md', 'C27-08')
            if (str(v) if textual else v) != (str(want) if textual else want):
                differ.append(dict(field=name, saved=v, resolved=want))
        st = 'structural error' if absent else 'disagreement' if differ else 'ok'
        res[label] = dict(status=st, detail=f'key absent: {", ".join(absent)}' if absent else '', compared=comp,
                          not_compared=skip, zeros=zeros, differ=differ)
    return res


def run_children():
    """The checks D27-02 runs before its report, run the same way."""
    from experiments import claude_c27_08_report as c8
    st = {}
    p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_c27_07_isolated', '--check'],
                       capture_output=True, text=True)
    st['C27-07 combined reader'] = ('failure' if 'Traceback' in p.stderr else
                                    {0: 'ok', 1: 'disagreement', 2: 'missing input'}.get(p.returncode, 'failure'))
    print(f"C27-07 combined reader: {st['C27-07 combined reader']} | exit {p.returncode}")
    tmp = Path(tempfile.mkdtemp(prefix='e27-03c-')).resolve()
    try:
        for name, (mod, committed, outs) in c8.CHILDREN.items():
            out = tmp / committed
            q = subprocess.run([sys.executable, '-B', '-c', c8.REDIRECT, mod, str(out)], capture_output=True,
                               text=True)
            if q.returncode == 0:
                missing = [f for f in outs if not (R / committed / f).is_file()]
                diff = [f for f in outs if f in missing or (out / f).read_bytes() != (R / committed / f).read_bytes()]
                s = 'missing input' if missing else 'disagreement' if diff else 'ok'
                detail = f"outputs {'identical' if not diff else 'differ: ' + ', '.join(diff)}"
            else:
                tail = (q.stderr.strip().splitlines() or [''])[-1]
                s = 'missing input' if 'FileNotFoundError' in q.stderr or q.returncode == 2 else 'failure'
                detail = f'not rebuilt ({tail[:120]})'
            st[name] = s
            print(f'{name}: {s} | exit {q.returncode} | {detail}')
    finally:
        shutil.rmtree(tmp)
    return st


def check(write_to=None):
    st, rec = {}, {}
    try:
        bad = [p for p, h in MODULES.items() if not Path(p).is_file() or sha256(Path(p).read_bytes()).hexdigest() != h]
        if not bad:
            from experiments import claude_d27_02_types as d2
            bad = [p for p, h in d2.MODULES.items()
                   if not Path(p).is_file() or sha256(Path(p).read_bytes()).hexdigest() != h]
        if bad:
            st['pinned modules'] = 'missing input' if all(not Path(p).is_file() for p in bad) else 'disagreement'
            print(f"pinned modules: {st['pinned modules']} | {', '.join(bad)}")
            raise StopIteration
        from experiments import claude_c27_08_report as c8
        st.update(run_children())
        md, rep = d2.build_report()
        nums = rep['numbers']
        nf = sum(len(n['fields']) for n in nums.values())
        cls = Counter(d2.klass(v['status']) for v in rep['fields_not_ok'].values())
        fs = 'structural error' if cls['structural error'] else 'missing input' if cls['missing input'] else 'ok'
        st['fields'] = fs
        print(f"fields: {fs} | {nf - len(rep['fields_not_ok'])} of {nf} usable | missing input "
              f"{cls['missing input']} | structural error {cls['structural error']}")
        for k, v in rep['fields_not_ok'].items():
            print(f"   {k}: {v['status']} ({d2.klass(v['status'])}) | {v['detail']}")
        if rep['problems']:
            st['rebuilt Markdown'] = 'disagreement'
            print(f"rebuilt Markdown: disagreement | {'; '.join(rep['problems'])}")
        saved = compare_saved(nums, c8.TEMPLATE)
        for label, s in saved.items():
            st[label] = s['status']
            print(f"{label}: {s['status']} | {s['compared']} resolved fields compared ({s['zeros']} of them zero), "
                  f"{s['not_compared']} not compared (field unavailable)"
                  + (f", {len(s['differ'])} differ" if s['differ'] else '') + (f" | {s['detail']}" if s['detail'] else ''))
            for x in s['differ']:
                print(f"   {label} | {x['field']}: disagreement | saved {x['saved']} | resolved {x['resolved']}")
        rec = dict(fields={f'{k}.{f}': dict(status=x['status'], klass=d2.klass(x['status']),
                                            value=x['value'], detail=x['detail'])
                           for k, n in sorted(nums.items()) for f, x in n['fields'].items()},
                   saved=saved, problems=rep['problems'])
    except StopIteration:
        pass
    except Exception as e:  # report, never raise: the final status must always be printed
        st['E27-03 reader'] = 'failure'
        print(f'E27-03 reader: failure | {type(e).__name__}: {e}')
    vals = set(st.values())
    for c in ('missing input', 'structural error', 'disagreement', 'failure'):
        print(f"{c}: {', '.join(k for k, v in st.items() if v == c) or 'none'}")
    code = 1 if vals & {'disagreement', 'structural error', 'failure'} else 2 if 'missing input' in vals else 0
    print(f'E27-03 final status: exit {code} (1 if any disagreement, structural error or failure; otherwise 2 if any '
          f'missing input; otherwise 0)')
    if write_to is not None:
        write_to.update(rec, statuses=st, exit=code)
    return code


# ---------- cases in isolated copies ----------

def jedit(path, fn):
    d = json.loads(path.read_text())
    fn(d)
    path.write_text(json.dumps(d, indent=1, sort_keys=True) + '\n')


def text_edit(path, old, new):
    t = path.read_text()
    assert t.count(old) == 1, (path, old)
    path.write_text(t.replace(old, new))


MD = 'experiments/results/c27-08-report/report.md'
EDITS = {
    'file': lambda w: (w / R / 'c27-04-selected/summary.json').unlink(),
    'saved 313': lambda w: text_edit(w / MD, '| checked originals | 312 | 169 | 143 |',
                                     '| checked originals | 313 | 169 | 143 |'),
    'null': lambda w: jedit(w / R / 'b27-06-receipts/summary.json', lambda d: d['levels'][2]['kept'].update(SAT=None)),
    'saved absent': lambda w: (w / MD).unlink(),
    'saved json 313': lambda w: jedit(w / R / 'c27-08-report/report.json',
                                      lambda d: d['numbers']['checked']['value'].update(total=313)),
    'saved zero 0 -> 1': lambda w: text_edit(w / MD, '| a clean exit on the selected call too | 0 | 0 | 0 |',
                                             '| a clean exit on the selected call too | 1 | 0 | 0 |'),
}
S313 = 'saved C27-08 report.md | checked.total: disagreement'
CASES = {  # case: (edits, expected exit, required line prefixes, forbidden line prefixes)
    'complete': ((), 0, ['saved C27-08 report.md: ok', 'saved C27-08 report.json: ok',
                         'saved D27-02 report.json: ok', 'fields: ok | 90 of 90'], []),
    'file alone': (('file',), 2, ['C27-04 selected group: missing input', 'fields: missing input | 68 of 90',
                                  'saved C27-08 report.md: ok', 'saved C27-08 report.json: ok',
                                  'saved D27-02 report.json: ok'], ['disagreement: s', 'disagreement: C']),
    'saved 313 alone': (('saved 313',), 1, [S313, 'fields: ok | 90 of 90'], []),
    'file + saved 313': (('file', 'saved 313'), 1, [S313, 'C27-04 selected group: missing input',
                                                     'fields: missing input | 68 of 90'], []),
    'null alone': (('null',), 1, ['fields: structural error | 88 of 90', '   same_call.SAT: null',
                                  'saved C27-08 report.md: ok', 'saved D27-02 report.json: ok'],
                   ['saved C27-08 report.md | ', 'saved D27-02 report.json | ']),
    'null + saved 313': (('null', 'saved 313'), 1, [S313, 'fields: structural error | 88 of 90',
                                                     '   same_call.SAT: null'], []),
    'saved report absent alone': (('saved absent',), 2, ['saved C27-08 report.md: missing input | 0 resolved'],
                                  ['disagreement: s']),
    'saved report absent + file + saved JSON 313': (
        ('saved absent', 'file', 'saved json 313'), 1,
        ['saved C27-08 report.md: missing input', 'saved C27-08 report.json | checked.total: disagreement',
         'C27-04 selected group: missing input'], []),
    'saved zero 0 -> 1 alone': (('saved zero 0 -> 1',), 1, ['saved C27-08 report.md | r4.total: disagreement'], []),
    'saved zero 0 -> 1 + saved 313 + file': (
        ('saved zero 0 -> 1', 'saved 313', 'file'), 1,
        ['saved C27-08 report.md | r4.total: disagreement', S313, 'C27-04 selected group: missing input'], []),
}


def isolation():
    from experiments import claude_a27_07_isolated as a7
    from experiments import claude_l26_04_replay_scope as l4
    tracked = set(a7.git('ls-files', 'experiments').decode().split('\n'))
    assert 'experiments/claude_e27_03_saved.py' in tracked, 'git add this module before tracing'
    tmp = Path(tempfile.mkdtemp(prefix='e27-03-')).resolve()
    try:
        t = l4.traced(tmp, 'check', ['experiments.claude_e27_03_saved', '--check'])
        cmds = sorted({' '.join(c) for x in (tmp / 'check.jsonl').read_text().splitlines()
                       for c in json.loads(x)['commands'] if c[:1] == ['git']})
        files = sorted(set(t['opened']) & tracked)
        kinds, _ = a7.objects(t['revisions'])
        manifest = dict(task='E27-03', command='python3 -B -m experiments.claude_e27_03_saved --check',
                        exit=t['exit'], processes=t['processes'], count=len(files),
                        bytes=sum(Path(f).stat().st_size for f in files),
                        files={f: dict(bytes=Path(f).stat().st_size, blob=a7.blob(f)) for f in files},
                        revisions=t['revisions'],
                        objects={k: sum(v == k for v in kinds.values()) for k in ('commit', 'tree', 'blob')},
                        git_subcommands=t['git_subcommands'],
                        git_commands_needing_head_or_index=[c for c in cmds if any(
                            a.startswith('HEAD') for a in c.split()[1:]) or c.split()[1] in
                            ('ls-files', 'ls-tree', 'status', 'log', 'diff')], modules=MODULES)
        print('manifest:', manifest['count'], 'files', manifest['objects'], file=sys.stderr, flush=True)
        res = {}
        for n, (case, (edits, expect, need, forbid)) in enumerate(CASES.items()):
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
            p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_e27_03_saved', '--check'], cwd=work,
                               env=env, capture_output=True, text=True)
            lines = p.stdout.splitlines()
            hit = lambda x, y: y.startswith(x) or y.strip().startswith(x)  # per-field lines are indented
            lost = [x for x in need if not any(hit(x, y) for y in lines)]
            present = [y for y in lines for x in forbid if hit(x, y)]
            res[case] = dict(edits=list(edits), exit=p.returncode, expected_exit=expect, required=need, lost=lost,
                             forbidden=forbid, forbidden_present=present, head_resolves=head,
                             index_exists=(db / 'index').exists(), stderr_empty=not p.stderr.strip(),
                             input_tree_preserved=a7.hashes(work) == before, lines=lines)
            res[case]['ok'] = (p.returncode == expect and not lost and not present and res[case]['stderr_empty']
                               and res[case]['input_tree_preserved'] and not head and not res[case]['index_exists'])
            print(case, p.returncode, 'lost', lost, 'forbidden', present, file=sys.stderr, flush=True)
    finally:
        shutil.rmtree(tmp)
    return manifest, res


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_e27_03_saved')
    ap.add_argument('--check', action='store_true', help='read-only check')
    ap.add_argument('--fields-only', action='store_true', help='write fields.json only')
    a = ap.parse_args(argv)
    if a.check:
        return check()
    got = {}
    code = check(got)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'fields.json').write_text(json.dumps(dict(
        task='E27-03', exit=code, statuses=got.get('statuses'), fields=got.get('fields'), saved=got.get('saved'),
        problems=got.get('problems'), reproduce='python3 -B -m experiments.claude_e27_03_saved --check',
        modules=MODULES), indent=1, sort_keys=True) + '\n')
    if a.fields_only:
        return code
    manifest, res = isolation()
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=1, sort_keys=True) + '\n')
    (OUT / 'cases.json').write_text(json.dumps(dict(task='E27-03', cases=res), indent=1, sort_keys=True) + '\n')
    print('manifest:', manifest['count'], 'files,', manifest['bytes'], 'B,', len(manifest['revisions']), 'references',
          manifest['objects'], '| needing HEAD or index:', manifest['git_commands_needing_head_or_index'])
    ok = code == 0 and manifest['exit'] == 0 and not manifest['git_commands_needing_head_or_index']
    for k, r in res.items():
        ok &= r['ok']
        print('##', 'OK ' if r['ok'] else 'BAD', k, '| exit', r['exit'], '(expected', r['expected_exit'], ') lost',
              r['lost'], 'forbidden', r['forbidden_present'])
        for line in r['lines']:
            if line.startswith(('saved', '   saved', 'fields', 'C27-04', 'rebuilt', 'E27-03 final')):
                print('   ', line[:220])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
