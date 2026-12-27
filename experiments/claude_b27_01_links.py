"""B27-01: a portable check of the coverage report's linked files against the reviewed 74-file inventory.
1. Inventory. The reviewed A27-04 files.csv (74 paths with role, bytes and Git blob) is the reference. It is pinned by
   sha256; an altered inventory fails before any file is compared. No Git command is run for this comparison.
2. Links. The source links of the L26-06 report are read from report.md, report.json and report.csv and resolved by
   the two declared path conventions (CONVENTIONS): the Markdown links against the report directory, the JSON and CSV
   paths against experiments/results. Per row the three formats must name the same files, every link must resolve to
   a file, and the linked set must equal the inventory's linked roles (both + readers only).
3. Files. Each of the 74 inventory files under --root is compared by size and blob: verified, changed or missing.
4. HEAD (optional, --head). The same 74 paths are compared with `git ls-tree HEAD -- <paths>`; this never scans the
   tree and is reported separately. Without Git the HEAD comparison is `unavailable` and the inventory result stands.
Exit: 0 all verified; 1 a file, link or the inventory differs; 2 a needed file is missing (or --head is unavailable).
Outputs: experiments/results/b27-01-links/{links.csv, files.csv, summary.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_b27_01_links [--root DIR] [--head] [--out DIR]
  --controls rebuilds the controls (temporary copies of the 74 files and the inventory, run with Git disabled).
Written by Opus (Claude Opus 5.5) for todo.md task B27-01.
"""
import argparse
import csv
from hashlib import sha1, sha256
import io
import json
import os
from pathlib import Path
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile

R = 'experiments/results'
REPORT = f'{R}/l26-06-report'
INVENTORY = f'{R}/a27-04-links/files.csv'
INVENTORY_SHA256 = '7edab120ba6c6a6698fd6e683c76493ed2a3dcac7fcd77c74e95907a7bd96bfd'
CONVENTIONS = {'report.md': REPORT, 'report.json': R, 'report.csv': R}  # base directory of each format's links
LINKED_ROLES = ('both', 'readers only')
OUT = Path(R) / 'b27-01-links'
MD_LINK = re.compile(r'\]\(([^)]*)\)')


def blob(path):
    b = Path(path).read_bytes()
    return sha1(b'blob %d\0' % len(b) + b).hexdigest()


def read_inventory(root):
    """(status, rows, finding): the pinned inventory under root."""
    p = root / INVENTORY
    if not p.is_file():
        return 'unavailable', None, f'{INVENTORY}: missing'
    h = sha256(p.read_bytes()).hexdigest()
    if h != INVENTORY_SHA256:
        return 'check failed', None, f'{INVENTORY}: sha256 {h} differs from the reviewed {INVENTORY_SHA256}'
    rows = list(csv.DictReader(io.StringIO(p.read_text())))
    return 'verified', rows, None


def read_links(root):
    """{format: {row: [link as written]}}; a format whose file is absent maps to None."""
    rep, out = root / REPORT, {}
    p = rep / 'report.md'
    if p.is_file():
        out['report.md'] = {}
        for line in p.read_text().splitlines():
            cells = line.split(' | ')
            if line.startswith('| ') and len(cells) >= 8 and MD_LINK.search(cells[-1]):
                out['report.md'][cells[0][2:]] = MD_LINK.findall(cells[-1])
    else:
        out['report.md'] = None
    p = rep / 'report.json'
    out['report.json'] = ({r['population']: list(r['sources']) for r in json.loads(p.read_text())['rows']}
                          if p.is_file() else None)
    p = rep / 'report.csv'
    out['report.csv'] = ({r['population']: r['sources'].split() for r in csv.DictReader(io.StringIO(p.read_text()))}
                         if p.is_file() else None)
    return out


def check(root, conventions=CONVENTIONS):
    """Inventory, link and file comparison under root; no Git."""
    findings, missing = [], []
    inv_status, inv, f = read_inventory(root)
    if f:
        (missing if inv_status == 'unavailable' else findings).append(f)
    fm = read_links(root)
    for fmt, v in fm.items():
        if v is None:
            missing.append(f'{REPORT}/{fmt}: missing')
    present = {f: v for f, v in fm.items() if v is not None}
    rows = sorted(set().union(*(set(v) for v in present.values()))) if present else []
    links = []
    for row in rows:
        per = {}
        for fmt, v in present.items():
            if row not in v:
                findings.append(f'{row}: absent from {fmt}')
                continue
            per[fmt] = []
            for x in v[row]:
                res = posixpath.normpath(posixpath.join(conventions[fmt], x))
                per[fmt].append(res)
                links.append(dict(row=row, format=fmt, link=x, base=conventions[fmt], resolved=res,
                                  exists=(root / res).is_file()))
        if len({tuple(v) for v in per.values()}) > 1:
            findings.append(f'{row}: formats name different files ' + json.dumps(per, sort_keys=True))
    inv_paths = {r['path'] for r in inv} if inv is not None else None
    for t in links:
        if not t['exists'] and (inv_paths is None or t['resolved'] in inv_paths):
            # the file the link names is missing (an inventory file, or no inventory to tell): unavailable
            missing.append(f"{t['format']} {t['row']}: {t['link']} names a missing file {t['resolved']}")
        elif not t['exists']:
            findings.append(f"{t['format']} {t['row']}: {t['link']} does not resolve to a file under base "
                            f"{t['base']}")
    files = []
    if inv is not None:
        expected = {r['path'] for r in inv if r['role'] in LINKED_ROLES}
        resolved = {t['resolved'] for t in links}
        for p in sorted(resolved - expected):
            findings.append(f'{p}: linked but not a linked file of the inventory')
        if len(present) == 3:
            for p in sorted(expected - resolved):
                findings.append(f'{p}: linked file of the inventory that no link names')
        for r in inv:
            q = root / r['path']
            if not q.is_file():
                status, size, b = 'missing', None, None
                missing.append(f"{r['path']}: missing ({r['role']})")
            else:
                size, b = q.stat().st_size, blob(q)
                status = 'verified' if (size, b) == (int(r['bytes']), r['blob']) else 'changed'
                if status == 'changed':
                    findings.append(f"{r['path']}: blob {b} ({size} B) differs from the inventory {r['blob']} "
                                    f"({r['bytes']} B)")
            files.append(dict(path=r['path'], role=r['role'], bytes=r['bytes'], blob=r['blob'], status=status,
                              observed_bytes=size, observed_blob=b))
    status = 'check failed' if findings else 'unavailable' if missing else 'verified'
    return dict(status=status, inventory=inv_status, links=links, files=files, findings=findings, missing=missing)


def head(root, paths):
    """Optional comparison of the inventory paths with HEAD: only these paths are listed."""
    try:
        out = subprocess.run(['git', 'ls-tree', 'HEAD', '--', *paths], capture_output=True, text=True, cwd=root)
    except OSError as e:
        return dict(status='unavailable', reason=str(e))
    if out.returncode:
        return dict(status='unavailable', reason=out.stderr.strip().splitlines()[-1] if out.stderr.strip() else
                    f'git exit {out.returncode}')
    at = {line.split('\t')[1]: line.split('\t')[0].split()[2] for line in out.stdout.splitlines()}
    differ = [p for p, b in paths.items() if at.get(p) != b]
    return dict(status='check failed' if differ else 'verified', compared=len(paths), differ=differ)


def exit_code(*statuses):
    return 1 if 'check failed' in statuses else 2 if 'unavailable' in statuses else 0


def run(root, want_head, conventions=CONVENTIONS):
    res = check(root, conventions)
    if want_head:
        res['head'] = (head(root, {f['path']: f['observed_blob'] for f in res['files'] if f['observed_blob']})
                       if res['files'] else dict(status='unavailable', reason='no inventory'))
    res['exit'] = exit_code(res['status'], res.get('head', {}).get('status', 'verified'))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_b27_01_links')
    ap.add_argument('--root', type=Path, default=Path('.'))
    ap.add_argument('--head', action='store_true', help='also compare the inventory paths with git HEAD')
    ap.add_argument('--out', type=Path, default=None, help=f'write outputs here (default with --controls: {OUT})')
    ap.add_argument('--controls', action='store_true')
    a = ap.parse_args(argv)
    res = run(a.root.resolve(), a.head)
    counts = {s: sum(f['status'] == s for f in res['files']) for s in ('verified', 'changed', 'missing')}
    summary = dict(
        task='B27-01', inventory=dict(path=INVENTORY, sha256=INVENTORY_SHA256, status=res['inventory'],
                                      files=len(res['files']),
                                      by_role={r: sum(f['role'] == r for f in res['files'])
                                               for r in ('both', 'computation only', 'readers only')},
                                      bytes=sum(int(f['bytes']) for f in res['files'])),
        conventions=CONVENTIONS,
        links=dict(occurrences={f: sum(t['format'] == f for t in res['links']) for f in CONVENTIONS},
                   distinct=len({t['resolved'] for t in res['links']}),
                   rows=len({t['row'] for t in res['links']}), resolved=sum(t['exists'] for t in res['links'])),
        files=counts, status=res['status'], head=res.get('head', 'not requested'), exit=res['exit'],
        findings=res['findings'], missing=res['missing'])
    print(json.dumps(summary, indent=1))
    out = a.out or (OUT if a.controls else None)
    if out:
        out.mkdir(parents=True, exist_ok=True)
        for name, rows in (('links.csv', res['links']), ('files.csv', res['files'])):
            with (out / name).open('w', newline='') as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator='\n')
                w.writeheader()
                w.writerows(rows)
        (out / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    if a.controls:
        ctl = controls(res['files'])
        (out / 'controls.json').write_text(json.dumps(ctl, indent=1, sort_keys=True) + '\n')
        for k, v in ctl.items():
            print(f"{v['exit']} {v['status']:<12} head={v['head']:<12} {k}")
        bad = [k for k, v in ctl.items() if v['exit'] != v['expected_exit']]
        if bad:
            print('controls with an unexpected exit:', bad)
            return 1
    return res['exit']


def controls(files):
    """Each control is a copy of the 74 inventory files and the inventory under a directory with spaces, moved
    before the run, and checked by this module in a subprocess with Git disabled (GIT_DIR to an empty directory,
    GIT_CEILING_DIRECTORIES above the copy)."""
    module = Path(__file__).resolve()
    paths = [f['path'] for f in files] + [INVENTORY]
    tmp = Path(tempfile.mkdtemp(prefix='b27-01-')).resolve()
    out = {}
    try:
        (tmp / 'no git').mkdir()

        def case(name, edit, expected, args=(), git=False):
            build = tmp / f'build {len(out)}'
            for p in paths:
                (build / p).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, build / p)
            (build / 'experiments').mkdir(exist_ok=True)
            shutil.copyfile(module, build / 'experiments' / module.name)
            (build / 'experiments' / '__init__.py').touch()
            edit(build)
            root = tmp / f'moved {len(out)}' / 'copy'
            root.parent.mkdir()
            build.rename(root)
            env = dict(os.environ)
            if not git:
                env.update(GIT_DIR=str(tmp / 'no git'), GIT_CEILING_DIRECTORIES=str(tmp))
            env.pop('PYTHONPATH', None)
            before = {p.relative_to(root).as_posix(): sha256(p.read_bytes()).hexdigest()
                      for p in sorted(root.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and '.git' not in p.parts}
            pr = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_b27_01_links', '--root', '.', *args],
                                capture_output=True, text=True, cwd=root, env=env)
            after = {p.relative_to(root).as_posix(): sha256(p.read_bytes()).hexdigest()
                     for p in sorted(root.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and '.git' not in p.parts}
            s = json.loads(pr.stdout) if pr.stdout.startswith('{') else {}
            h = s.get('head', 'not requested')
            out[name] = dict(exit=pr.returncode, expected_exit=expected, status=s.get('status', ''),
                             head=h if isinstance(h, str) else h['status'], files=s.get('files'),
                             findings=s.get('findings', [])[:3], n_findings=len(s.get('findings', [])),
                             missing=s.get('missing', [])[:3], n_missing=len(s.get('missing', [])),
                             traceback='Traceback' in pr.stderr, tree_preserved=before == after)

        def rewrite(rel, fn):
            def e(root):
                p = root / rel
                p.write_text(fn(p.read_text()))
            return e

        def one(old, new):
            def fn(t):
                assert old in t, old
                return t.replace(old, new, 1)
            return fn

        def inv_edit(fn):
            # rewrite one inventory row; the pin still refers to the reviewed bytes
            def e(root):
                p = root / INVENTORY
                rows = list(csv.DictReader(io.StringIO(p.read_text())))
                fn(rows, root)
                with p.open('w', newline='') as fh:
                    w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator='\n')
                    w.writeheader()
                    w.writerows(rows)
            return e

        def json_base(prefix):
            def e(root):
                p = root / REPORT / 'report.json'
                rec = json.loads(p.read_text())
                for r in rec['rows']:
                    r['sources'] = [prefix + s for s in r['sources']]
                p.write_text(json.dumps(rec, indent=1, sort_keys=True, ensure_ascii=False) + '\n')
            return e

        def csv_base(prefix):
            def fn(t):
                rows = list(csv.DictReader(io.StringIO(t)))
                for r in rows:
                    r['sources'] = ' '.join(prefix + s for s in r['sources'].split())
                buf = io.StringIO()
                w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator='\n')
                w.writeheader()
                w.writerows(rows)
                return buf.getvalue()
            return fn

        over = f'{R}/l26-03-exclusions/overruns.csv'
        memb = f'{R}/l26-03-exclusions/memberships.csv'
        case('unchanged, Git disabled', lambda root: None, 0)
        case('unchanged, Git disabled, --head requested', lambda root: None, 2, ('--head',))
        def repo(alter):
            # a fresh Git repository in the copy whose single commit holds the files (one optionally altered); the
            # working files are then restored, so only HEAD differs from the inventory
            def e(root):
                g = ['git', '-c', 'user.name=control', '-c', 'user.email=control@invalid', '-c', 'commit.gpgsign=false']
                env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
                keep = (root / over).read_bytes()
                if alter:
                    (root / over).write_bytes(keep.replace(b'12.156', b'12.157', 1))
                for c in (['init', '-q'], ['add', '-A'], ['commit', '-qm', 'control']):
                    subprocess.run(g + c, cwd=root, env=env, check=True, capture_output=True)
                (root / over).write_bytes(keep)
            return e

        case('unchanged, own Git repository, --head requested', repo(False), 0, ('--head',), git=True)
        case('HEAD differs in one linked file, working files as inventory, --head requested', repo(True), 1,
             ('--head',), git=True)
        case('HEAD differs in one linked file, --head not requested', repo(True), 0, (), git=True)
        case('a linked file changed (overruns.csv 12.156 -> 12.157)',
             lambda root: (root / over).write_bytes((root / over).read_bytes().replace(b'12.156', b'12.157', 1)), 1)
        case('a linked file missing (memberships.csv)', lambda root: (root / memb).unlink(), 2)
        case('a computation-only file changed (L26-06 module, one appended byte)',
             lambda root: (root / 'experiments/claude_l26_06_report.py').write_bytes(
                 (root / 'experiments/claude_l26_06_report.py').read_bytes() + b'\n'), 1)
        case('a computation-only file missing (L26-02 categories module)',
             lambda root: (root / 'experiments/claude_l26_02_categories.py').unlink(), 2)
        case('inventory altered: one blob changed',
             inv_edit(lambda rows, root: rows[0].update(blob='0' * 40)), 1)
        case('inventory altered to match a changed linked file (blob and size re-recorded)',
             lambda root: [(root / over).write_bytes((root / over).read_bytes().replace(b'12.156', b'12.157', 1)),
                           inv_edit(lambda rows, r: next(x for x in rows if x['path'] == over).update(
                               blob=blob(r / over), bytes=str((r / over).stat().st_size)))(root)], 1)
        case('inventory altered: one linked file dropped',
             inv_edit(lambda rows, root: rows.remove(next(x for x in rows if x['path'] == memb))), 1)
        case('inventory missing', lambda root: (root / INVENTORY).unlink(), 2)
        case('path base changed: report.json paths written relative to the report directory (../)',
             json_base('../'), 1)
        case('path base changed: report.csv paths written relative to the repository root',
             rewrite(f'{REPORT}/report.csv', csv_base(R + '/')), 1)
        case('path base changed: report.md links written relative to experiments/results',
             rewrite(f'{REPORT}/report.md', lambda t: t.replace('](../', '](')), 1)
        case('one Markdown link points to another inventory file (formats disagree)',
             rewrite(f'{REPORT}/report.md', one('(../k26-04-eligibility/pairs.csv)',
                                                '(../k26-04-eligibility/selected.csv)')), 1)
    finally:
        shutil.rmtree(tmp)
    return out


if __name__ == '__main__':
    sys.exit(main())
