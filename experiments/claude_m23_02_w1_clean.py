"""M23-02: the L22-07 W1 discrepancy reconciled from a clean checkout.
Pin: the commit given on the command line (default 8ba2ec2eb, this row's base). Steps:
  trace      L22-07's collect() (imported unchanged) runs in this checkout with every open() (audit hook) and every
             Path.stat() (exists / is_file) recorded; each path is placed as tracked at the pin, ignored (with the
             matching rule from `git check-ignore -v`), untracked and not ignored, or absent.
  clean      the tracked paths that collect() opened, plus its module, are extracted with `git archive <pin>` into an
             empty temporary directory (no ignored or untracked file can enter) and collect() runs there under
             python -I; its per-record classes are compared with this host's run and with the stored scope.json.
  classes    each run's negatives are counted by exact class string. L22-07's summary list
             'intact_rejections_with_transcript' selects by the prefix 'explicit rejection', which both
             'explicit rejection on an intact, correctly bound input' and 'explicit rejection of the witness, source
             binding not recorded' share; the exact-class count is given beside it.
  W1         for each of the 15 controls in w1-checker-fix/run.json: name, kind, the stored reason (kept visible whether
             or not a binding exists), the certificate and .cnf at the pin (`git cat-file -e`), on this host (present,
             ignored by which rule, digests), and the binding read three ways: L22-07 on the host, L22-07 in the clean
             tree, and repository-only (both blobs read from the pin with `git show`, never from the working tree).
  fixtures   on disposable copies of the clean tree: (a) the host's ignored negative-controls files copied in;
             (b) the same files with one .cnf altered; (c) a temporary git repository holding W1's .gitignore and
             run.json in which one pair is force-added and committed. The repository-only verdict must not change
             under (a) or (b), whatever the ignored files contain; under (c) it must see exactly the committed pair.
Output: experiments/results/m23-02-w1-clean/w1.json.
Run from the repository root: python3 -m experiments.claude_m23_02_w1_clean [PIN]
Written by Opus (Claude Opus 5.5) for todo.md task M23-02.
"""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path.cwd().resolve()
OUT = Path('experiments/results/m23-02-w1-clean')
W1 = 'experiments/results/w1-checker-fix'
MOD = 'experiments/claude_l22_07_control_scope.py'
PIN = '8ba2ec2eb'   # the base of this row
RUN_COLLECT = ('import json, sys; sys.path.insert(0, "."); from experiments.claude_l22_07_control_scope import collect; '
               'print(json.dumps(collect()))')


def git(*a, cwd=ROOT, check=True, binary=False):
    p = subprocess.run(['git', *a], cwd=cwd, capture_output=True, text=not binary, check=False)
    if check and p.returncode:
        raise RuntimeError(f'git {a}: {p.stderr}')
    return p


def traced_collect():
    opened, statted = set(), set()

    def hook(ev, args):
        if ev == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
            opened.add(os.fspath(args[0]) if not isinstance(args[0], bytes) else args[0].decode())
    sys.addaudithook(hook)
    orig = Path.stat

    def stat(self, *a, **k):
        statted.add(str(self))
        return orig(self, *a, **k)
    Path.stat = stat
    try:
        from experiments.claude_l22_07_control_scope import collect
        rows = collect()
    finally:
        Path.stat = orig
    return rows, opened, statted


def rel(p):
    q = Path(p)
    q = (ROOT / q).resolve() if not q.is_absolute() else q.resolve()
    try:
        return str(q.relative_to(ROOT))
    except ValueError:
        return None


def place(paths, pin):
    tracked = set(git('ls-tree', '-r', '--name-only', pin).stdout.splitlines())
    out = {}
    for p in sorted(paths):
        if p in tracked:
            out[p] = dict(state='tracked at pin')
            continue
        ig = git('check-ignore', '-v', '--no-index', p, check=False).stdout.strip()
        if ig:
            out[p] = dict(state='ignored', rule=ig.split('\t')[0])
        elif (ROOT / p).exists():
            out[p] = dict(state='untracked, not ignored')
        else:
            out[p] = dict(state='absent')
    return out


def clean_tree(pin, paths, dest):
    arch = git('archive', '--format=tar', pin, '--', *paths, binary=True).stdout
    subprocess.run(['tar', '-x', '-C', str(dest)], input=arch, check=True)


def run_collect(d):
    p = subprocess.run([sys.executable, '-I', '-c', RUN_COLLECT], cwd=d, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr[-800:])
    return json.loads(p.stdout)


def negatives(rows):
    return [r for r in rows if r['cls'] != 'positive']


def counts(rows):
    neg = negatives(rows)
    by = Counter(r['cls'] for r in neg)
    prefix = [r for r in neg if r['cls'].startswith('explicit rejection') and r['evidence'] == 'transcript']
    exact = [r for r in neg if r['cls'] == 'explicit rejection on an intact, correctly bound input' and r['evidence'] == 'transcript']
    return dict(controls=len(rows), negatives=len(neg), by_exact_class=dict(sorted(by.items(), key=lambda kv: (-kv[1], kv[0]))),
                l22_07_prefix_list_intact_rejections_with_transcript=len(prefix),
                exact_class_intact_with_transcript=len(exact),
                exact_class_intact_with_transcript_by_source=dict(Counter(r['source'] for r in exact)))


def w1_rows(rows):
    return [r for r in rows if r['source'] == 'W1']


def repo_only_binding(repo, pin, name):
    """read both blobs from the pin; the working tree is never consulted"""
    c = git('show', f'{pin}:{W1}/negative-controls/{name}', cwd=repo, check=False, binary=True)
    f = git('show', f"{pin}:{W1}/negative-controls/{name.replace('.cert.json', '.cnf')}", cwd=repo, check=False, binary=True)
    if c.returncode or f.returncode:
        return 'no tracked pair at the pin'
    try:
        want = json.loads(c.stdout).get('cnf_sha256')
    except ValueError:
        return 'tracked certificate unreadable'
    return 'bound by tracked bytes' if want == sha256(f.stdout).hexdigest() else 'tracked pair, digest differs'


def host_files(name):
    d = ROOT / W1 / 'negative-controls'
    out = {}
    for f in (name, name.replace('.cert.json', '.cnf')):
        p = d / f
        out[f] = dict(present=p.is_file(), sha256=sha256(p.read_bytes()).hexdigest() if p.is_file() else None,
                      ignored_by=(git('check-ignore', '-v', '--no-index', str(p.relative_to(ROOT)), check=False).stdout.strip().split('\t')[0] or None))
    cert, cnf = d / name, d / name.replace('.cert.json', '.cnf')
    out['host_binding'] = (None if not (cert.is_file() and cnf.is_file()) else
                           json.loads(cert.read_bytes()).get('cnf_sha256') == sha256(cnf.read_bytes()).hexdigest())
    return out


def main(pin):
    pin = git('rev-parse', pin).stdout.strip()
    stored = json.loads(git('show', f'{pin}:experiments/results/l22-07-control-scope/scope.json').stdout)['controls']
    host, opened, statted = traced_collect()
    keep = lambda r: r and '__pycache__' not in r
    rel_open = {r for r in map(rel, opened) if keep(r)}
    rel_stat = {r for r in map(rel, statted) if keep(r)}
    reads = place(rel_open | rel_stat, pin)
    for p in reads:
        reads[p]['how'] = ' + '.join(k for k, s in (('open', rel_open), ('stat', rel_stat)) if p in s)
    tracked_reads = sorted(p for p, v in reads.items() if v['state'] == 'tracked at pin')
    controls = json.loads(git('show', f'{pin}:{W1}/run.json').stdout)['controls']
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / 'clean'
        base.mkdir()
        clean_tree(pin, sorted(set(tracked_reads) | {MOD, f'{W1}/.gitignore', f'{W1}/run.json'}), base)
        present_negdir = (base / W1 / 'negative-controls').exists()
        clean = run_collect(base)
        # fixture (a): the host's ignored files copied into a copy of the clean tree
        fa = Path(tmp) / 'fa'
        shutil.copytree(base, fa)
        shutil.copytree(ROOT / W1 / 'negative-controls', fa / W1 / 'negative-controls')
        rows_a = run_collect(fa)
        # fixture (b): the same with one .cnf altered
        fb = Path(tmp) / 'fb'
        shutil.copytree(fa, fb)
        victim = sorted((fb / W1 / 'negative-controls').glob('*.cnf'))[0]
        victim.write_bytes(victim.read_bytes() + b'c altered\n')
        rows_b = run_collect(fb)
        # fixture (c): a temporary repository with W1's ignore rule; one pair force-added and committed
        fc = Path(tmp) / 'fc'
        (fc / W1).mkdir(parents=True)
        for f in ('.gitignore', 'run.json'):
            (fc / W1 / f).write_bytes((ROOT / W1 / f).read_bytes())
        shutil.copytree(ROOT / W1 / 'negative-controls', fc / W1 / 'negative-controls')
        env = ['-c', 'user.name=fixture', '-c', 'user.email=fixture@invalid', '-c', 'commit.gpgsign=false']
        git('init', '-q', cwd=fc)
        git('add', '.', cwd=fc)
        git(*env, 'commit', '-qm', 'ignore rule and run.json only', cwd=fc)
        c0 = git('rev-parse', 'HEAD', cwd=fc).stdout.strip()
        ignored_listed = git('status', '--porcelain', '--ignored', cwd=fc).stdout.split()
        forced = controls[0]['name']
        git('add', '-f', f'{W1}/negative-controls/{forced}', f"{W1}/negative-controls/{forced.replace('.cert.json', '.cnf')}", cwd=fc)
        git(*env, 'commit', '-qm', 'one pair force-added', cwd=fc)
        c1 = git('rev-parse', 'HEAD', cwd=fc).stdout.strip()
        fix_c = dict(before={c['name']: repo_only_binding(fc, c0, c['name']) for c in controls},
                     after={c['name']: repo_only_binding(fc, c1, c['name']) for c in controls},
                     ignored_entries_reported_by_status=sum(1 for x in ignored_listed if 'negative-controls' in x))
    by_path = lambda rs: {r['path']: r['cls'] for r in rs}
    hs, cs, ss = by_path(host), by_path(clean), by_path(stored)
    repo_only = {c['name']: repo_only_binding(ROOT, pin, c['name']) for c in controls}
    w1 = []
    for i, c in enumerate(controls):
        path = f'w1-checker-fix/run.json $.controls[{i}]'
        w1.append(dict(name=c['name'], kind=c['kind'], stored_reason=c['new_reason'], stored_accepted=c['new'],
                       at_pin=dict(certificate=git('cat-file', '-e', f"{pin}:{W1}/negative-controls/{c['name']}", check=False).returncode == 0,
                                   cnf=git('cat-file', '-e', f"{pin}:{W1}/negative-controls/{c['name'].replace('.cert.json', '.cnf')}", check=False).returncode == 0),
                       host=host_files(c['name']),
                       cls=dict(stored=ss.get(path), host=hs.get(path), clean=cs.get(path), fixture_ignored_copy=by_path(rows_a).get(path),
                                fixture_altered_cnf=by_path(rows_b).get(path)),
                       repo_only=repo_only[c['name']]))
    diff = lambda a, b: sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    tests = [
        dict(test='clean tree: no negative-controls directory exists', ok=not present_negdir),
        dict(test='repository-only verdict at the pin is the same whether or not the host holds ignored files',
             ok=all(v == 'no tracked pair at the pin' for v in repo_only.values())),
        dict(test='fixture (a): ignored copies change L22-07 but not the repository-only verdict',
             l22_07_changed=len(diff(cs, by_path(rows_a))), ok=len(diff(cs, by_path(rows_a))) == 15 and all(v == 'no tracked pair at the pin' for v in repo_only.values())),
        dict(test='fixture (b): one altered ignored .cnf flips exactly one L22-07 W1 row back',
             l22_07_changed_vs_a=diff(by_path(rows_a), by_path(rows_b)), ok=len(diff(by_path(rows_a), by_path(rows_b))) == 1),
        dict(test='fixture (c): repository-only binding sees exactly the force-added, committed pair',
             before=Counter(fix_c['before'].values()), after=Counter(fix_c['after'].values()),
             ok=set(fix_c['before'].values()) == {'no tracked pair at the pin'} and fix_c['after'][forced] == 'bound by tracked bytes'
             and all(v == 'no tracked pair at the pin' for k, v in fix_c['after'].items() if k != forced)),
    ]
    for t in tests:
        for k in ('before', 'after'):
            if k in t:
                t[k] = dict(t[k])
    summ = dict(
        pin=pin, w1_ignore_rule=(ROOT / W1 / '.gitignore').read_text().strip(),
        reads=dict(paths=len(reads), by_state=dict(Counter(v['state'] for v in reads.values())),
                   not_tracked=[dict(path=p, **v) for p, v in reads.items() if v['state'] != 'tracked at pin']),
        counts=dict(stored=counts(stored), host=counts(host), clean=counts(clean), fixture_ignored_copy=counts(rows_a)),
        records_differing=dict(stored_vs_clean=diff(ss, cs), host_vs_clean=diff(hs, cs), stored_vs_host=diff(ss, hs)),
        w1=dict(controls=len(w1), reasons_kept=sum(bool(x['stored_reason']) for x in w1),
                at_pin=Counter('both' if x['at_pin']['certificate'] and x['at_pin']['cnf'] else 'none' if not (x['at_pin']['certificate'] or x['at_pin']['cnf']) else 'one' for x in w1),
                on_host=Counter('both, bound' if x['host']['host_binding'] else 'present, unbound' if x['host']['host_binding'] is False else 'absent' for x in w1),
                repo_only=Counter(x['repo_only'] for x in w1), cls_clean=Counter(x['cls']['clean'] for x in w1),
                cls_host=Counter(x['cls']['host'] for x in w1), cls_stored=Counter(x['cls']['stored'] for x in w1)),
        tests=tests)
    summ['w1'] = {k: dict(v) if isinstance(v, Counter) else v for k, v in summ['w1'].items()}
    assert all(t['ok'] for t in tests), tests
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'w1.json').write_text(json.dumps(dict(summary=summ, w1=w1, reads=reads), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else PIN)
