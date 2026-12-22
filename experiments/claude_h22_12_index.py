"""H22-12: pinned review index of the H22 batch (the G22-12 generator, parameterised for H22; that module is unchanged).
Pinned queue revision: a9634e39d (the commit that introduced the H22 evidence table). Per H22 row of todo.md: status;
Doc path; module(s) claude_h22_* and result directories experiments/results/h22-* named in the doc; RESULT commits =
commits that added or changed those files (mention-only commits are excluded and counted); the FULL reproduce command
block of the doc; required data: 'repository only' when no command needs SCRATCH, otherwise 'host-only (SCRATCH)' with
the scratch subpaths the doc names; deposits: the *.tar.gz bundles under the row's result directory. Path check: every
listed path must be tracked at HEAD (so it resolves in a clean clone); `verify` additionally clones HEAD into a
temporary directory and checks every path there, then runs this index module inside the clone and compares its output
with a build in the checkout at the same HEAD; differences from the tracked index are listed (only its own H22-12
result commits can lag: the tracked index cannot list the commit that stores it). Rows not Ready for review are marked
incomplete, and their partial paths are still checked.
Output: experiments/results/h22-12-index/index.json and research/opus-results/2026-12-22-H22-12-index.md (generated).
Run from the repository root: python3 -m experiments.claude_h22_12_index          (regenerate)
                              python3 -m experiments.claude_h22_12_index verify   (fresh-clone path check + self-reproduction)
Written by Opus (Claude Opus 5.5) for todo.md task H22-12.
"""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

PIN = 'a9634e39d'
OUT = Path('experiments/results/h22-12-index')
DOC = Path('research/opus-results/2026-12-22-H22-12-index.md')
SELF = ['python3 -m experiments.claude_h22_12_index', 'python3 -m experiments.claude_h22_12_index verify']


def git(*a, cwd=None):
    return subprocess.run(['git', *a], capture_output=True, text=True, cwd=cwd).stdout


def build(cwd=None):
    root = Path(cwd) if cwd else Path('.')
    tracked = set(git('ls-tree', '-r', '--name-only', 'HEAD', cwd=cwd).splitlines())
    tdirs = {str(p) for t in tracked for p in Path(t).parents}
    ok = lambda p: p in tracked or p in tdirs
    rows = [l for l in (root / 'todo.md').read_text().splitlines() if re.match(r'\| H22-\d\d \|', l)]
    idx = []
    for l in rows:
        cells = [c.strip() for c in l.strip('|').split('|')]
        tid, status = cells[0], cells[-1]
        st = status.split('·')[0].strip()
        doc = (re.findall(r'Doc: `([^`]+)`', status) or [None])[0]
        mods, res, cmd, scratch, deposits = [], [], None, [], []
        if doc and (root / doc).exists():
            t = (root / doc).read_text()
            found = sorted({p.rstrip('/') for p in re.findall(r'`(experiments/[^`\s]+)`', t) if '*' not in p and '<' not in p and '…' not in p})
            mods = [p for p in found if Path(p).name.startswith('claude_h22_') and p.endswith('.py')]
            res = sorted({'/'.join(p.split('/')[:3]) for p in found if p.startswith('experiments/results/h22-')})
            m = re.search(r'## Reproduce.*?```sh\n(.*?)```', t, re.S)
            cmd = m.group(1).strip() if m else None
            scratch = sorted(set(re.findall(r'SCRATCH/[\w./-]+', t)))
            for r in res:
                deposits += sorted(str(p.relative_to(root)) for p in (root / r).glob('*.tar.gz'))
        if tid == 'H22-12':
            mods, res, cmd = ['experiments/claude_h22_12_index.py'], [str(OUT)], '\n'.join(SELF)
        own = ([doc] if doc else []) + mods + res
        result = git('log', '--format=%h %s', '--', *own, cwd=cwd).splitlines() if own else []
        rc = {c.split()[0] for c in result}
        mention = [c for c in git('log', '--format=%h %s', f'--grep={tid}', 'HEAD', cwd=cwd).splitlines() if c.split()[0] not in rc]
        host = bool(cmd and 'SCRATCH' in cmd)
        check = {p: ok(p) for p in own + deposits}
        idx.append(dict(id=tid, status=st, doc=doc, modules=mods, results=res, deposits=deposits, result_commits=result,
                        mention_only_excluded=len(mention), command=cmd,
                        data='host-only (SCRATCH)' if host else 'repository only', scratch_paths=scratch,
                        paths_resolve=check, all_paths_resolve=all(check.values()) if check else False))
    for r in idx:
        r['incomplete'] = not r['status'].startswith(('Ready for review', 'Reviewed'))
    return dict(queue_pin=PIN, rows=len(idx), ready_for_review=sum(r['status'].startswith('Ready for review') for r in idx),
                incomplete=[r['id'] for r in idx if r['incomplete']],
                repository_only=[r['id'] for r in idx if r['data'] == 'repository only' and r['doc']],
                host_only=[r['id'] for r in idx if r['data'] != 'repository only'],
                all_paths_resolve=all(r['all_paths_resolve'] for r in idx if r['doc']),
                unresolved=[(r['id'], p) for r in idx for p, v in r['paths_resolve'].items() if not v], index=idx)


def write(out):
    out['head'] = git('rev-parse', '--short=9', 'HEAD').strip()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'index.json').write_text(json.dumps(out, indent=1) + '\n')
    md = ['# H22-12: review index of the H22 batch', '',
          f"Generated by `experiments/claude_h22_12_index.py` (Opus, Claude Opus 5.5, todo.md task H22-12) at `{out['head']}`. Queue revision pinned: "
          f"`{PIN}` (the commit that introduced the H22 table). Rerun after any H22 row changes. Machine-readable: `experiments/results/h22-12-index/index.json`.", '',
          f"Rows {out['rows']}, Ready for review {out['ready_for_review']}, incomplete: {', '.join(out['incomplete']) or 'none'}. Every doc / module / result / deposit path tracked at HEAD (resolves in a clean clone): "
          f"**{'yes' if out['all_paths_resolve'] else 'NO'}**. Only result commits (those touching the row's doc, module or results) are linked; "
          'commits that merely mention an ID are excluded and counted.', '',
          f"**Repository only** (repeatable from a clone): {', '.join(out['repository_only']) or '–'}. "
          f"**Host-only** (a command needs the scratch directory; its outputs are tracked): {', '.join(out['host_only']) or '–'}.", '',
          '| ID | Status | Data | Deposits | Result commits | Mention-only excluded | Module |', '|---|---|---|---|---|---:|---|']
    for r in out['index']:
        md.append('| {} | {} | {} | {} | {} | {} | {} |'.format(
            r['id'], r['status'], r['data'] + (' ' + ', '.join('`' + s + '`' for s in r['scratch_paths'][:3]) if r['scratch_paths'] else ''),
            '<br>'.join('`' + Path(d).name + '`' for d in r['deposits']) or '–',
            '<br>'.join('`' + c.split()[0] + '`' for c in r['result_commits'][:4]) or '–', r['mention_only_excluded'],
            '<br>'.join('`' + Path(m).name + '`' for m in r['modules']) or '–'))
    md += ['', '## Full commands', '']
    for r in out['index']:
        md += [f"**{r['id']}**" + (f" (doc `{r['doc']}`)" if r['doc'] else ''), '', '```sh', r['command'] or '(none)', '```', '']
    if 'verify' in out:
        v = out['verify']
        md += ['## Fresh-checkout verification', '', f"Clone of `{v['head']}`: paths checked {v['paths_checked']}, missing {len(v['missing'])}; "
               f"index regenerated inside the clone equals the index built in the checkout at the same HEAD: **{v['self_reproduces']}**; "
               f"it differs from the tracked index only in {v['differs_from_tracked_only_in']} (the tracked index cannot list the commit that stores it).", '']
    DOC.write_text('\n'.join(md) + '\n')


def verify():
    tracked = json.loads((OUT / 'index.json').read_text())
    with tempfile.TemporaryDirectory() as tmp:
        c = Path(tmp) / 'c'
        subprocess.run(['git', 'clone', '-q', f'file://{Path.cwd()}', str(c)], check=True)
        head = git('rev-parse', '--short=9', 'HEAD', cwd=c).strip()
        paths = sorted({p for r in tracked['index'] for p in r['paths_resolve']})
        missing = [p for p in paths if not (c / p).exists()]
        sys.path.insert(0, str(c))
        again = build(cwd=c)
    strip = lambda d: {k: v for k, v in d.items() if k not in ('head', 'verify')}
    here = build()                                    # the same HEAD, built in this checkout
    diff = [(r1['id'], k) for r1, r2 in zip(strip(tracked)['index'], again['index']) for k in r1 if r1[k] != r2.get(k)]
    tracked['verify'] = dict(head=head, paths_checked=len(paths), missing=missing,
                             self_reproduces=strip(again) == strip(here),
                             differs_from_tracked_only_in=diff,
                             note='the tracked index cannot list the commit that stores it, so its own H22-12 result_commits lag by '
                                  'that commit; self_reproduces compares the clone build with a checkout build at the same HEAD')
    write(tracked)
    print(json.dumps(tracked['verify'], indent=1))


if __name__ == '__main__':
    if sys.argv[1:] == ['verify']:
        verify()
    else:
        o = build()
        write(o)
        print(json.dumps({k: v for k, v in o.items() if k != 'index'}, indent=1))
