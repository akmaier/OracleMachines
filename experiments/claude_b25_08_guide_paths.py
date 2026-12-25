"""B25-08: test every path, link, command and stated digest of the consolidated offline guide from the repository root.
Checked texts: the B25-08 guide, and the stated output digests of the A25-01 to A25-08 and B25-01 to B25-07 reports and
the Dec 25 early review.
  links     every relative markdown link resolves to a tracked file;
  paths     every backticked repository path (experiments/, research/, verifier/) is a tracked file (a backticked
            'path $...' or 'path line N' keeps only the path);
  digests   every guide table row 'path | `prefix…`' and every report statement '`path` (sha256 `prefix…`' matches the
            file's sha256;
  commands  every 'python3 -m experiments.X' names a tracked experiments/X.py; every 'sh path' a tracked file;
  controls  (1) A25-03's text before this task's correction (5bb68cb3f) fails the digest check on exactly its two swapped
            outputs; (2) a copy of the guide with one path changed fails the path check on that path.
Nothing is run except git and file reads. The guide's own output (this file's OUT) is exempt from the existence check.
Output: experiments/results/b25-08-guide/paths.json
Run from the repository root: python3 -m experiments.claude_b25_08_guide_paths
Written by Opus (Claude Opus 5.5) for todo.md task B25-08.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

D = Path('research/opus-results')
OUT = Path('experiments/results/b25-08-guide')
GUIDE = D / '2026-12-25-B25-08-offline-guide.md'
REPORTS = sorted(D.glob('2026-12-25-A25-0*.md')) + sorted(D.glob('2026-12-25-B25-0[1-7]-*.md')) + [D / '2026-12-25-early-review.md']
SELF = {str(OUT / 'paths.json')}
ROOTS = ('experiments/', 'research/', 'verifier/')


def tracked():
    return set(subprocess.run(['git', 'ls-files'], capture_output=True, text=True, check=True).stdout.splitlines())


def digest(p):
    return sha256(Path(p).read_bytes()).hexdigest()


def links(text, base, files):
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        for target in re.findall(r'\]\(([^)#\s]+)(?:#[^)]*)?\)', line):
            if '://' in target:
                continue
            p = str((base / target).resolve().relative_to(Path.cwd().resolve()))
            out.append(dict(line=n, target=target, path=p, ok=p in files))
    return out


def paths(text, files):
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        for tok in re.findall(r'`([^`]+)`', line):
            tok = re.split(r' \$| line \d', tok)[0].strip()
            if tok.startswith(ROOTS) and ' ' not in tok and '…' not in tok and not tok.endswith('/'):
                out.append(dict(line=n, path=tok, ok=tok in files or tok in SELF))
    return out


def digests(text, guide=False):
    """(line, path, stated prefix) from guide table rows and report output statements"""
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        if guide:
            m = re.search(r'\| `(experiments/[^`]+)` \| `([0-9a-f]{8,})…` \|', line)
            if m:
                out.append((n, m.group(1), m.group(2)))
        for p, h in re.findall(r'`(experiments/results/[^`]+)`[^`\n]{0,40}?\(sha256 `([0-9a-f]{8,})…`', line):
            out.append((n, p, h))
    return out


def check_digests(rows):
    return [dict(line=n, path=p, stated=h, ok=Path(p).exists() and digest(p).startswith(h)) for n, p, h in rows]


def commands(text, files):
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        for mod in re.findall(r'python3 -m experiments\.([a-z0-9_]+)', line):
            p = f'experiments/{mod}.py'
            out.append(dict(line=n, command=f'python3 -m experiments.{mod}', path=p, ok=p in files))
        for p in re.findall(r'`sh ([^`\s]+)`', line):
            out.append(dict(line=n, command=f'sh {p}', path=p, ok=p in files))
    return out


def main():
    files = tracked()
    guide = GUIDE.read_text()
    g_links, g_paths = links(guide, GUIDE.parent, files), paths(guide, files)
    g_digests, g_cmds = check_digests(digests(guide, guide=True)), commands(guide, files)
    reports = {}
    for p in REPORTS:
        t = p.read_text()
        reports[p.name] = dict(digests=check_digests(digests(t)), commands=commands(t, files), links=links(t, p.parent, files))
    failed = [(k, x) for k, v in dict(links=g_links, paths=g_paths, digests=g_digests, commands=g_cmds).items() for x in v if not x['ok']]
    failed += [(f'{name}:{k}', x) for name, r in reports.items() for k, v in r.items() for x in v if not x['ok']]
    assert not failed, failed
    assert len(g_digests) >= 18 and len(g_cmds) >= 10 and all(len(r['digests']) for name, r in reports.items() if 'early' not in name)

    # control 1: A25-03 before the correction made with this guide
    old = subprocess.run(['git', 'show', '5bb68cb3f:research/opus-results/2026-12-25-A25-03-source-location.md'],
                         capture_output=True, text=True, check=True).stdout
    bad = [x for x in check_digests(digests(old)) if not x['ok']]
    assert sorted(x['path'].rsplit('/', 1)[1] for x in bad) == ['locations.csv', 'locations.json']
    # control 2: one path changed in a copy of the guide
    changed = guide.replace('experiments/results/b25-07-wider-omissions/omissions.json',
                            'experiments/results/b25-07-wider-omissions/omission.json', 1)
    miss = [x for x in paths(changed, files) if not x['ok']]
    assert [x['path'] for x in miss] == ['experiments/results/b25-07-wider-omissions/omission.json']

    summary = dict(
        guide=dict(links=len(g_links), paths=len(g_paths), digests=len(g_digests), commands=len(g_cmds), failed=0),
        reports={k: {x: len(v) for x, v in r.items()} for k, r in reports.items()},
        report_digests_checked=sum(len(r['digests']) for r in reports.values()), failed=0,
        controls=dict(a25_03_before_correction=[dict(line=x['line'], path=x['path'], stated=x['stated']) for x in bad],
                      changed_path_in_guide_copy=[x['path'] for x in miss]))
    out = dict(summary=summary, guide=dict(links=g_links, paths=g_paths, digests=g_digests, commands=g_cmds), reports=reports)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'paths.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
