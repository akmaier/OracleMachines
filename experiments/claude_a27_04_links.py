"""A27-04: separate the files the coverage report needs for computation from the files its readers follow.
1. Links. The source links of the L26-06 report are read from all three formats: report.md (Markdown links),
   report.json (rows[].sources) and report.csv (the sources column, space-separated), per row. Each is resolved against
   the report directory (experiments/results/l26-06-report): literally, and as the Markdown writes it (`../<path>`).
   The three formats must name the same sources for every row; each resolved link must be a tracked file.
2. Files. The 70 files L26-07 traced for the report command and the two-legacy control (computation) are set beside
   the linked files (readers): both, computation only, readers only; the union with its byte count.
3. Blobs. Every file of the union is hashed as a Git blob and compared with the blob at HEAD (and, for the traced files,
   with the blob L26-07 recorded).
4. History. The 53 historical objects that resolve the 14 K26-05 references (L26-07 objects(), imported unchanged) are
   counted separately: commits, trees, blobs, and any blob id that also occurs among the working files.
Outputs: experiments/results/a27-04-links/{links.csv, files.csv, summary.json, controls.json}
Run from the repository root with Git history available: python3 -B -m experiments.claude_a27_04_links
  [--root DIR] (a checkout-like directory holding the report and the files; default the repository)
Written by Opus (Claude Opus 5.5) for todo.md task A27-04.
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

MODULES = {'experiments/claude_l26_07_moved.py': '2ce5fb52133dfaef46793e71fa9ee0586a3686d8f3897d4cea024df03da111d8'}
R = 'experiments/results'
REPORT = f'{R}/l26-06-report'
PINS = {f'{REPORT}/report.md': '57239e1c42b27c1c225cbcae06eb1f663de1f0a6bd269a0cd76c63cace4a5fc0',
        f'{REPORT}/report.json': '99ad42839bcdaeb7b0163f13ba745a745584d443829266d89bd1d0be97f93880',
        f'{REPORT}/report.csv': 'a37449d2d8d57afa877d34bf46e4ab29492352e24ade4bead7cd8b35830774b6',
        f'{R}/l26-07-moved/files.json': '5399f2b3bc69f34f256dede4152d84d160a2199fc49112c74860815a0ddc78be'}
OUT = Path(R) / 'a27-04-links'
MD_LINK = re.compile(r'\]\(([^)]*)\)')


def git(*args, cwd=None):
    return subprocess.run(['git', *args], capture_output=True, text=True, check=True, cwd=cwd).stdout


def blob(path):
    b = Path(path).read_bytes()
    return sha1(b'blob %d\0' % len(b) + b).hexdigest()


def links(root):
    """{format: {row: [link as written]}} from the three report files under root."""
    rep = root / REPORT
    md_rows = {}
    for line in (rep / 'report.md').read_text().splitlines():
        cells = line.split(' | ')
        if line.startswith('| ') and len(cells) >= 8 and MD_LINK.search(cells[-1]):
            md_rows[cells[0][2:]] = MD_LINK.findall(cells[-1])
    js = {r['population']: list(r['sources']) for r in json.loads((rep / 'report.json').read_text())['rows']}
    cs = {r['population']: r['sources'].split() for r in csv.DictReader(io.StringIO((rep / 'report.csv').read_text()))}
    return {'report.md': md_rows, 'report.json': js, 'report.csv': cs}


def resolve(link):
    """Repository-relative path of a link resolved against the report directory."""
    return posixpath.normpath(posixpath.join(REPORT, link))


def analyse(root, tracked_head):
    fm = links(root)
    rows = sorted(set().union(*(set(v) for v in fm.values())))
    findings, table = [], []
    for row in rows:
        per = {f: fm[f].get(row) for f in fm}
        # the Markdown link is relative to the report directory; JSON / CSV paths are written without '../'
        lit = {f: [resolve(x) for x in v] if v is not None else None for f, v in per.items()}
        md_style = {f: [resolve(x if f == 'report.md' else '../' + x) for x in v] if v is not None else None
                    for f, v in per.items()}
        if any(v is None for v in per.values()):
            findings.append(f'{row}: absent from ' + ', '.join(f for f, v in per.items() if v is None))
        sets = {f: v for f, v in md_style.items() if v is not None}
        if len({tuple(v) for v in sets.values()}) > 1:
            findings.append(f'{row}: formats name different sources ' + json.dumps(sets, sort_keys=True))
        for f, v in per.items():
            for x, a, b in zip(v or [], lit[f] or [], md_style[f] or []):
                table.append(dict(row=row, format=f, link=x, literal=a, literal_exists=(root / a).is_file(),
                                  resolved=b, exists=(root / b).is_file(), tracked=b in tracked_head))
    for t in table:
        if not t['exists']:
            findings.append(f"{t['format']} {t['row']}: {t['link']} does not resolve to a file")
        elif not t['tracked']:
            findings.append(f"{t['format']} {t['row']}: {t['resolved']} is not tracked at HEAD")
    return table, findings


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -B -m experiments.claude_a27_04_links')
    ap.add_argument('--root', type=Path, default=Path('.'))
    ap.add_argument('--out', type=Path, default=OUT)
    ap.add_argument('--controls', action='store_true')
    a = ap.parse_args(argv)
    for p, h in {**MODULES, **PINS}.items():
        assert sha256(Path(p).read_bytes()).hexdigest() == h, p
    from experiments import claude_l26_07_moved as l7
    head = {line.split('\t')[1]: line.split('\t')[0].split()[2]  # path -> blob at HEAD
            for line in git('ls-tree', '-r', 'HEAD', '--', 'experiments').splitlines()}
    table, findings = analyse(a.root, head)
    linked = sorted({t['resolved'] for t in table})
    lit_ok = {f: sum(t['literal_exists'] for t in table if t['format'] == f) for f in ('report.md', 'report.json',
                                                                                       'report.csv')}
    per_format = {f: len({t['resolved'] for t in table if t['format'] == f}) for f in lit_ok}
    moved = json.loads(Path(f'{R}/l26-07-moved/files.json').read_text())
    traced = moved['files']
    union = sorted(set(traced) | set(linked))
    files = []
    for p in union:
        q = a.root / p
        size = q.stat().st_size if q.is_file() else None
        b = blob(q) if q.is_file() else None
        files.append(dict(path=p, role='both' if p in traced and p in linked else
                          'computation only' if p in traced else 'readers only', bytes=size, blob=b,
                          head_blob=head.get(p), matches_head=b is not None and b == head.get(p),
                          matches_l26_07=(b == traced[p]['blob']) if p in traced else ''))
    for f in files:
        if not f['matches_head']:
            findings.append(f"{f['path']}: working blob {f['blob']} differs from HEAD {f['head_blob']}")
    refs, kinds = l7.objects()
    hist_blobs = {o for o, k in kinds.items() if k == 'blob'}
    overlap = sorted(f['path'] for f in files if f['blob'] in hist_blobs)
    by_role = {r: dict(files=sum(f['role'] == r for f in files), bytes=sum(f['bytes'] or 0 for f in files
                                                                           if f['role'] == r))
               for r in ('both', 'computation only', 'readers only')}
    summary = dict(
        task='A27-04', modules=MODULES, pins=PINS,
        links=dict(distinct=len(linked), per_format=per_format, rows=len({t['row'] for t in table}),
                   occurrences={f: sum(t['format'] == f for t in table) for f in lit_ok},
                   literal_resolution_exists=lit_ok,
                   convention='report.md links are relative to the report directory (../<path>); report.json and '
                              'report.csv write the same path relative to experiments/results'),
        files=dict(traced=len(traced), traced_bytes=moved['bytes'], linked=len(linked), union=len(union),
                   union_bytes=sum(f['bytes'] or 0 for f in files), by_role=by_role,
                   readers_only=[f['path'] for f in files if f['role'] == 'readers only'],
                   all_match_head=all(f['matches_head'] for f in files),
                   traced_match_l26_07=all(f['matches_l26_07'] for f in files if f['role'] != 'readers only')),
        history=dict(references=len(refs), objects={k: sum(v == k for v in kinds.values())
                                                    for k in ('commit', 'tree', 'blob')}, total=len(kinds),
                     blobs_also_in_working_files=overlap),
        findings=findings)
    a.out.mkdir(parents=True, exist_ok=True)
    with (a.out / 'links.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(table[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(table)
    with (a.out / 'files.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(files[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(files)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in summary.items() if k not in ('modules', 'pins')}, indent=1)[:3000])
    if a.controls:
        ctl = controls(union, head)
        (a.out / 'controls.json').write_text(json.dumps(ctl, indent=1, sort_keys=True) + '\n')
        for k, v in ctl.items():
            print(k, v)
    return 1 if findings else 0


def controls(union, head):
    """Copies of the 74 files and the report: a link to an absent file, formats that disagree, a changed linked
    file, a linked file absent."""
    tmp = Path(tempfile.mkdtemp(prefix='a27-04-')).resolve()
    out = {}
    try:
        def case(name, edit):
            root = tmp / str(len(out))
            for p in union:
                (root / p).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, root / p)
            edit(root)
            table, findings = analyse(root, head)
            bad = [p for p in union if (root / p).is_file() and blob(root / p) != head.get(p)]
            gone = [p for p in union if not (root / p).is_file()]
            out[name] = dict(findings=findings[:4], n_findings=len(findings), changed_blobs=bad, absent=gone)

        def sub(f, old, new):
            def e(root):
                p = root / REPORT / f
                t = p.read_text()
                assert t.count(old) >= 1, (f, old)
                p.write_text(t.replace(old, new, 1))
            return e
        case('unchanged', lambda root: None)
        case('report.md: one link points to an absent file',
             sub('report.md', '(../k26-04-eligibility/pairs.csv)', '(../k26-04-eligibility/pair.csv)'))
        def js(root):
            p = root / REPORT / 'report.json'
            rec = json.loads(p.read_text())
            row = next(r for r in rec['rows'] if r['population'] == 'Explicit pairs')
            row['sources'] = ['k26-04-eligibility/selected.csv']
            p.write_text(json.dumps(rec, indent=1, sort_keys=True, ensure_ascii=False) + '\n')
        case('report.json: the explicit-pairs source replaced by selected.csv (formats disagree)', js)
        case('report.csv: one source dropped',
             sub('report.csv', ' l26-02-categories/observations.csv', ''))
        case('a linked table changed (overruns.csv, one byte)',
             lambda root: (root / R / 'l26-03-exclusions/overruns.csv').write_bytes(
                 (root / R / 'l26-03-exclusions/overruns.csv').read_bytes().replace(b'12.156', b'12.157', 1)))
        case('a linked table absent (memberships.csv)',
             lambda root: (root / R / 'l26-03-exclusions/memberships.csv').unlink())
    finally:
        shutil.rmtree(tmp)
    return out


if __name__ == '__main__':
    sys.exit(main())
