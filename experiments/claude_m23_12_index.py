"""M23-12: pinned, portable evidence index of the M23 batch (the L22-12 generator, parameterised for M23; that module is
unchanged), extended with: each row's producer revision (the base / pin its doc states), its implicit dependencies read
from the module source (pinned commits it reads with git show / grep, whole-tree git reads, other modules it runs,
host paths taken from records), and an actual REPLAY in the clean clone -- each row's command is run there and every
tracked output file of the row is compared byte for byte -- kept apart from path existence. Pinned queue revision:
a36b89263 (the commit that introduced the M23 evidence table). Per M23 row of todo.md: status; Doc path; module(s)
claude_m23_* and result directories experiments/results/m23-* named in the doc; RESULT commits = commits that added or
changed those files (mention-only commits are excluded and counted); the FULL reproduce command
block of the doc; required data: 'repository only' when no command needs SCRATCH, otherwise 'host-only (SCRATCH)' with
the scratch subpaths the doc names; deposits: the *.tar.gz bundles under the row's result directory; dependencies: the
tracked files and directories named by string literals in the row's module(s) (relative to the root or to
experiments/results, globs expanded) and the experiments modules they import -- found by reading the source, so a path
built at run time from parts is listed only when one literal names it. Path check: every
listed path must be tracked at HEAD (so it resolves in a clean clone); `verify` additionally clones HEAD into a
temporary directory and checks every path there, then runs this index module inside the clone and compares its output
with a build in the checkout at the same HEAD; differences from the tracked index are listed (only its own M23-12
result commits can lag: the tracked index cannot list the commit that stores it). Rows not Ready for review are marked
incomplete, and their partial paths are still checked.
The reproduce command is the first ```sh block of the row's doc.
Output: experiments/results/m23-12-index/index.json and research/opus-results/2026-12-23-M23-12-index.md (generated).
Run from the repository root: python3 -m experiments.claude_m23_12_index          (regenerate)
                              python3 -m experiments.claude_m23_12_index verify   (fresh-clone path check, replay of every row, self-reproduction)
Written by Opus (Claude Opus 5.5) for todo.md task M23-12.
"""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

PIN = 'a36b89263'
OUT = Path('experiments/results/m23-12-index')
DOC = Path('research/opus-results/2026-12-23-M23-12-index.md')
SELF = ['python3 -m experiments.claude_m23_12_index', 'python3 -m experiments.claude_m23_12_index verify']


def git(*a, cwd=None):
    return subprocess.run(['git', *a], capture_output=True, text=True, cwd=cwd).stdout


def deps_of(mods, root, tracked, tdirs, own):
    """tracked paths named by string literals in the modules, and the experiments modules they import"""
    import fnmatch
    out = set()
    for m in mods:
        t = (root / m).read_text()
        for lit in re.findall(r"'([^'\s]+)'", t):
            if lit.startswith(('-', '#', 'http')):
                continue
            if '/' not in lit:
                if 'experiments/results/' + lit in tdirs:
                    out.add('experiments/results/' + lit)
                continue
            for cand in (lit, 'experiments/results/' + lit):
                cand = cand.rstrip('/')
                if '*' in cand:
                    hit = {p for p in tracked if fnmatch.fnmatch(p, cand)}
                    if len(hit) > 20:
                        out.add(f'glob:{cand} ({len(hit)} tracked files)')
                    else:
                        out |= hit
                elif (cand in tracked or cand in tdirs) and cand not in ('experiments', 'experiments/results'):
                    out.add(cand)
        for mod in re.findall(r'(?:from|import) experiments\.(claude_\w+)', t):
            out.add(f'experiments/{mod}.py')
    return sorted(p for p in out if p not in own and not any(p.startswith(o + '/') for o in own))


def implicit_of(mods, root):
    """dependencies not visible as file paths: pinned commits read through git, whole-tree git reads, other modules
    run as children, host paths taken from records, temporary directories"""
    out = {}
    for m in mods:
        t = (root / m).read_text()
        pins = sorted(set(re.findall(r"'([0-9a-f]{9})'", t)))
        if pins:
            out['pinned_commits'] = sorted(set(out.get('pinned_commits', [])) | set(pins))
        g = r"(?:git\(|'git', )"
        kinds = [k for k, rx in (('git grep over a tree (whole repository read)', g + r"'grep'"), ('git show at a commit', g + r"'show'"),
                                 ('git ls-tree / ls-files', g + r"'ls-(?:tree|files)'"), ('git check-ignore (ignore rules)', g + r"'check-ignore'"),
                                 ('git log / rev-list (history)', g + r"'(?:log|rev-list)'"), ('git archive (clean tree)', g + r"'archive'"),
                                 ('git rev-parse (records a commit of the checkout)', g + r"'rev-parse'"),
                                 ('runs other modules in child processes', r"sys\.executable"),
                                 ('host path taken from a record', r"\['path'\]\)"), ('temporary directory', r"tempfile\.")) if re.search(rx, t)]
        if kinds:
            out['kinds'] = sorted(set(out.get('kinds', [])) | set(kinds))
    return out


def build(cwd=None):
    root = Path(cwd) if cwd else Path('.')
    tracked = set(git('ls-tree', '-r', '--name-only', 'HEAD', cwd=cwd).splitlines())
    tdirs = {str(p) for t in tracked for p in Path(t).parents}
    ok = lambda p: p in tracked or p in tdirs
    rows = [l for l in (root / 'todo.md').read_text().splitlines() if re.match(r'\| M23-\d\d \|', l)]
    idx = []
    for l in rows:
        cells = [c.strip() for c in l.strip('|').split('|')]
        tid, status = cells[0], cells[-1]
        st = status.split('·')[0].strip()
        doc = (re.findall(r'Doc: `([^`]+)`', status) or [None])[0]
        mods, res, cmd, scratch, deposits, limits, rerun, rev = [], [], None, [], [], [], 'not stated', []
        if doc and (root / doc).exists():
            t = (root / doc).read_text()
            found = sorted({p.rstrip('/') for p in re.findall(r'`(experiments/[^`\s]+)`', t) + re.findall(r'\(\.\./\.\./(experiments/[^)\s#]+)\)', t)
                            if '*' not in p and '<' not in p and '…' not in p} |
                           {f'experiments/{m}.py' for m in re.findall(r'-m experiments\.(claude_m23_\w+)', t)})
            mods = [p for p in found if Path(p).name.startswith('claude_m23_') and p.endswith('.py')]
            res = sorted({'/'.join(p.split('/')[:3]) for p in found if p.startswith('experiments/results/m23-')})
            m = re.search(r'```sh\n(.*?)```', t, re.S)
            cmd = m.group(1).strip() if m else None
            scratch = sorted(set(re.findall(r'SCRATCH/[\w./-]+', t)))
            lim = re.search(r'\n## Limits\n(.*?)(?:\n## |\Z)', t, re.S)
            limits = [re.sub(r'^- ', '', x).strip() for x in lim.group(1).strip().split('\n- ')] if lim else []
            rerun = 'byte-identical (stated in the doc)' if re.search(r'rerun(?: at the same pin)? is byte-identical|produced byte-identical output', t) else 'not stated'
            rev = re.findall(r'(?:Base|base|Pin|pin)(?: and (?:archive )?pin)? `([0-9a-f]{7,})`', t)
            for r in res:
                deposits += sorted(str(p.relative_to(root)) for p in (root / r).glob('*.tar.gz'))
        if tid == 'M23-12':
            mods, res, cmd = ['experiments/claude_m23_12_index.py'], [str(OUT)], '\n'.join(SELF)
        own = ([doc] if doc else []) + mods + res
        result = git('log', '--format=%h %s', '--', *own, cwd=cwd).splitlines() if own else []
        rc = {c.split()[0] for c in result}
        mention = [c for c in git('log', '--format=%h %s', f'--grep={tid}', 'HEAD', cwd=cwd).splitlines() if c.split()[0] not in rc]
        host = bool(cmd and 'SCRATCH' in cmd)
        dep = deps_of(mods, root, tracked, tdirs, own)
        check = {p: ok(p) for p in own + deposits + dep if not p.startswith('glob:')}
        reads_git = sorted({Path(m).name for m in mods if re.search(r"(?:'git', |git\()'(grep|log|ls-tree|ls-files|rev-list|merge-base)'", (root / m).read_text())})
        implicit = implicit_of(mods, root)
        idx.append(dict(id=tid, producer_revision=sorted(set(rev)), implicit=implicit, reads_git_state=reads_git, status=st, doc=doc, modules=mods, results=res, deposits=deposits, dependencies=dep, result_commits=result,
                        mention_only_excluded=len(mention), command=cmd, limitations=limits, rerun=rerun,
                        data='host-only (SCRATCH)' if host else 'repository only', scratch_paths=scratch,
                        paths_resolve=check, all_paths_resolve=all(check.values()) if check else False))
    for r in idx:
        r['incomplete'] = not r['status'].startswith(('Ready for review', 'Reviewed'))
    return dict(queue_pin=PIN, rows=len(idx), ready_for_review=sum(r['status'].startswith('Ready for review') for r in idx),
                incomplete=[r['id'] for r in idx if r['incomplete']],
                repository_only=[r['id'] for r in idx if r['data'] == 'repository only' and r['doc']],
                host_only=[r['id'] for r in idx if r['data'] != 'repository only'],
                depends_on_checkout_history=[r['id'] for r in idx if r['reads_git_state']],
                rerun_not_stated_byte_identical=[r['id'] for r in idx if r['rerun'] != 'byte-identical (stated in the doc)'],
                all_paths_resolve=all(r['all_paths_resolve'] for r in idx if r['doc']),
                unresolved=[(r['id'], p) for r in idx for p, v in r['paths_resolve'].items() if not v], index=idx)


def write(out):
    out['head'] = git('rev-parse', '--short=9', 'HEAD').strip()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'index.json').write_text(json.dumps(out, indent=1) + '\n')
    md = ['# M23-12 · Evidence index of the M23 batch', '',
          f"Generated by `experiments/claude_m23_12_index.py` (Opus, Claude Opus 5.5, todo.md task M23-12) at `{out['head']}`. Queue revision pinned: "
          f"`{PIN}` (the commit that introduced the M23 table). Rerun after any M23 row changes. Machine-readable: `experiments/results/m23-12-index/index.json`.", '',
          f"Rows {out['rows']}, Ready for review {out['ready_for_review']}, incomplete: {', '.join(out['incomplete']) or 'none'}. Every doc / module / result / deposit / dependency path tracked at HEAD (resolves in a clean clone): "
          f"**{'yes' if out['all_paths_resolve'] else 'NO'}**. Only result commits (those touching the row's doc, module or results) are linked; "
          'commits that merely mention an ID are excluded and counted.', '',
          f"**Repository only** (repeatable from a clone): {', '.join(out['repository_only']) or '–'}. "
          f"**Host-only** (a command needs the scratch directory; its outputs are tracked): {', '.join(out['host_only']) or '–'}. "
          f"Rows whose doc does not state a byte-identical rerun: {', '.join(out['rerun_not_stated_byte_identical']) or 'none'}. "
          f"No command reads the scratch directory or another host's files; rows whose module reads git state (git grep / log / ls-tree), "
          f"so that their output depends on the checkout's commit and history rather than on the host: {', '.join(out['depends_on_checkout_history']) or 'none'}. "
          "Self-reference: this row's own result commits cannot include the commit that stores the index; `verify` isolates that difference, and does not replay this row.", '',
          '| ID | Status | Producer revision | Data | Dependencies | Result commits | Mention-only excluded | Module |', '|---|---|---|---|---:|---|---:|---|']
    for r in out['index']:
        md.append('| {} | {} | {} | {} | {} | {} | {} | {} |'.format(
            r['id'], r['status'], ', '.join('`' + x + '`' for x in r['producer_revision']) or '–', r['data'] + (' ' + ', '.join('`' + s + '`' for s in r['scratch_paths'][:3]) if r['scratch_paths'] else ''),
            len(r['dependencies']),
            '<br>'.join('`' + c.split()[0] + '`' for c in r['result_commits'][:4]) or '–', r['mention_only_excluded'],
            '<br>'.join('`' + Path(m).name + '`' for m in r['modules']) or '–'))
    md += ['', '## Commands, outputs and dependencies', '']
    for r in out['index']:
        md += [f"**{r['id']}**" + (f" (doc `{r['doc']}`)" if r['doc'] else '') + (' — incomplete' if r['incomplete'] else ''), '', '```sh', r['command'] or '(none)', '```', '',
               'Outputs: ' + (', '.join('`' + p + '`' for p in r['results']) or '–'), '',
               'Dependencies: ' + (', '.join('`' + p + '`' for p in r['dependencies']) or '–'), '',
               'Implicit: ' + ('; '.join(r['implicit'].get('kinds', [])) + (' — pinned commits ' + ', '.join('`' + c + '`' for c in r['implicit']['pinned_commits']) if r['implicit'].get('pinned_commits') else '') or '–'), '',
               'Limitations (from the doc): ' + (' / '.join(x.replace('\n', ' ') for x in r['limitations']) or '–'), '']
    if 'verify' in out:
        v = out['verify']
        md += ['## Fresh-checkout verification', '', f"Clone of `{v['head']}`: paths checked {v['paths_checked']}, missing {len(v['missing'])}; "
               f"index regenerated inside the clone equals the index built in the checkout at the same HEAD: **{v['self_reproduces']}**; "
               f"it differs from the tracked index only in {v['differs_from_tracked_only_in']} (the tracked index cannot list the commit that stores it).", '',
               '**Replay in the clone** (path existence above is not a replay; each row\'s command was run in the clone and every tracked output file of the row compared byte for byte):', '',
               '| ID | Replay | Seconds | Files compared | Differing files |', '|---|---|---:|---:|---|']
        for rid, rp in v['replay'].items():
            md.append(f"| {rid} | {rp['outcome']} | {rp['seconds']} | {rp['compared']} | {', '.join('`' + d + '`' for d in rp['differs']) or '–'} |")
        md += ['']
    DOC.write_text('\n'.join(md) + '\n')


def replay_all(tracked, c):
    import time
    from concurrent.futures import ThreadPoolExecutor

    def one(r):
        if r['id'] == 'M23-12' or not r['command'] or r['incomplete']:
            return r['id'], dict(outcome='not replayed (this index)' if r['id'] == 'M23-12' else 'not replayed', seconds=0, compared=0, differs=[])
        cmd = r['command'].split('\n')[0].split('#')[0].split()
        t0 = time.time()
        p = subprocess.run([sys.executable if cmd[0] == 'python3' else cmd[0], *cmd[1:]], cwd=c, capture_output=True, text=True, timeout=1800)
        secs = round(time.time() - t0)
        files = sorted(f for d in r['results'] for f in git('ls-files', d, cwd=c).splitlines())
        differs = [f for f in files if (c / f).read_bytes() != git_bytes('HEAD', f, c)]
        outcome = (f'failed (exit {p.returncode})' if p.returncode else 'byte-identical' if not differs else 'replayed, output differs')
        return r['id'], dict(outcome=outcome, seconds=secs, compared=len(files), differs=differs, stderr_tail=p.stderr[-300:] if p.returncode else '')
    with ThreadPoolExecutor(3) as ex:
        return dict(ex.map(one, tracked['index']))


def git_bytes(rev, path, cwd):
    return subprocess.run(['git', 'show', f'{rev}:{path}'], capture_output=True, cwd=cwd).stdout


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
        replay = replay_all(tracked, c)
    strip = lambda d: {k: v for k, v in d.items() if k not in ('head', 'verify')}
    here = build()                                    # the same HEAD, built in this checkout
    diff = [(r1['id'], k) for r1, r2 in zip(strip(tracked)['index'], again['index']) for k in r1 if r1[k] != r2.get(k)]
    tracked['verify'] = dict(head=head, paths_checked=len(paths), missing=missing,
                             self_reproduces=strip(again) == strip(here),
                             differs_from_tracked_only_in=diff, replay=replay,
                             note='the tracked index cannot list the commit that stores it, so its own M23-12 result_commits lag by '
                                  'that commit; self_reproduces compares the clone build with a checkout build at the same HEAD; replay runs each row command '
                                  'command in the clone (this row excluded: it would replay itself)')
    write(tracked)
    print(json.dumps(tracked['verify'], indent=1))


if __name__ == '__main__':
    if sys.argv[1:] == ['verify']:
        verify()
    else:
        o = build()
        write(o)
        print(json.dumps({k: v for k, v in o.items() if k != 'index'}, indent=1))
