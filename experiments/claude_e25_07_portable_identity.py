"""E25-07: reproducible export identity, kept apart from host diagnostics.
From the existing D25-02 (recovery_export.json) and D25-05 (boundaries.json) records this script
  partition  assigns every leaf of both records to identity or to diagnostics, by an explicit rule per field; a leaf
             is a diagnostic when it is an interpreter or installation path, bytecode-cache state, an error or output
             message, or a count of files opened (which depends on the cache); everything else is identity;
  identity   writes identity.json, the portable part: the 103 content pins and the recovery list's digest (the sha256
             of its sorted paths, one per line), the nine history references (rev:path and blob), the verifier outcomes (D25-02's two restores and D25-05's four C25-08
             cases: id, checker, accepted), the input labels of all 312 originals (id, source, verdict), the control
             outcomes and the reproduction outcomes, all as categories, digests and repository-relative paths;
  check      re-derives that identity from a checkout, reading only the paths and references identity.json names:
             pins from the files, history from a git object store, verifier
             outcomes by running the checkers in the checkout, labels from its manifest, controls by rerunning them.
             It returns the identity, the differences from identity.json, and its own diagnostics (interpreter,
             cache directories present, messages) which are never compared.
The check is run on the repository, on a `git archive` copy of the 103 recovery files without history, on that copy
with the repository's object store (GIT_DIR), and on a copy with one file changed. Expected, and asserted:
  repository and copy with GIT_DIR   identical to identity.json;
  copy without history               only the nine history references differ (missing);
  changed file                       only that file's pin differs.
No producer or solver is run. Nothing outside this task's output directory is written.
Outputs: experiments/results/e25-07-portable-identity/{identity.json, partition.json, check.json}
Run from the repository root: python3 -m experiments.claude_e25_07_portable_identity
Written by Opus (Claude Opus 5.5) for todo.md task E25-07.
"""
from collections import Counter
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

R = Path('experiments/results')
OUT = R / 'e25-07-portable-identity'
PINS = {'d25-02-recovery-export/recovery_export.json':
            '2dd9117769c0ff8985ebcb04762ea13eaf67dbdd35b30098c6db64cbf27ffb44',
        'd25-02-recovery-export/recovery_files.txt': '334c94622b0d33a129aba92c97b2e6d2bf3480b43284833e25737174b5d5913d',
        'd25-02-recovery-export/replay_files.txt': 'd8afe0f705260adda3147aa60aa35198b822721f713b7ebea309f3b9b9907c81',
        'd25-05-access-boundaries/boundaries.json':
            '513baa744e42d20e6bf7457d4a88171ac0f36fa96054ffdd7901056b63b0208f',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a'}
D21_05 = 'experiments/results/d21-05-y2018-deposit/objects.tar.gz'
MANIFEST = 'experiments/results/c25-07-portable-manifest/manifest.json'


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


# ---------------------------------------------------------------- partition of the two records
def reason(path, key, value):
    """None for identity, else why the leaf is a host diagnostic"""
    if key in ('stderr_tail', 'output') or path.endswith("['output']"):
        return 'error or output message'
    if key in ('python_installation_files_opened', 'tracked') or "['trace']" in path:
        return 'count or list of files opened (depends on bytecode caches)'
    if key in ('note_on_other_files', 'other_files_opened') or (isinstance(value, str) and
                                                               ('__pycache__' in value or value.endswith('.pyc'))):
        return 'bytecode-cache state'
    if isinstance(value, str) and value.startswith('/') and value != '/dev/null':
        return 'interpreter or installation path'
    if key == 'module_sources_outside_export_and_prefix':
        return 'interpreter or installation path'
    return None


def leaves(x, path='$', key=None):
    if isinstance(x, dict):
        for k in sorted(x):
            yield from leaves(x[k], f'{path}[{k!r}]', k)
    elif isinstance(x, list) and x:
        for i, v in enumerate(x):
            yield from leaves(v, f'{path}[{i}]', key)
    else:
        yield path, key, x


# ---------------------------------------------------------------- the check
def member(path, name):
    with tarfile.open(path, 'r|*') as t:
        for item in t:
            if item.name == name:
                return t.extractfile(item).read()
    return None


def body(b):
    return gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b


def run_checker(root, verifier, roles, entry=None):
    """the receipt's invocation in a temporary directory; returns (outcome, message)"""
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        if verifier.endswith('check_saved.py'):
            ident = entry['id']
            (base / 'proofs').mkdir()
            (base / f'proofs/{ident}.cnf').write_bytes(roles['cnf'])
            (base / f'proofs/{ident}.rup.gz').write_bytes(gzip.compress(roles['rup'], mtime=0))
            (base / 'check_saved.py').write_bytes((root / verifier).read_bytes())
            line = int(entry['set']['receipt']['path'].split()[1])
            row = json.loads((root / entry['set']['receipt']['file']).read_text().splitlines()[line - 1])
            code = ('import json,runpy,sys; sys.path.insert(0, sys.argv[1]); '
                    'print(json.dumps(runpy.run_path("check_saved.py")["check"](json.loads(sys.argv[2]))))')
            p = subprocess.run([sys.executable, '-I', '-c', code, str(root), json.dumps(row)], cwd=tmp,
                               capture_output=True, text=True, timeout=900)
        else:
            witness = 'model.json' if 'model.json' in roles else 'cert.json'
            for k, b in roles.items():
                name = 'w.' + k
                if k == 'rup':
                    name = json.loads(roles['cert.json'])['proof']
                (base / name).write_bytes(b)
            p = subprocess.run([sys.executable, '-I', str(root / verifier), 'w.' + witness], cwd=tmp,
                               capture_output=True, text=True, timeout=900)
    out = (p.stdout + p.stderr).strip()
    ok = p.returncode == 0 and (out == 'ACCEPT' or '"failed": 0}' in out or '"positive": true' in out)
    return ('accepted' if ok else 'not accepted'), out.splitlines()[-1][:160] if out else ''


def check(root, git_dir, expected):
    """re-derive the identity from the checkout at root; history from git_dir (None: no object store).
    Only the paths and references named by the expected identity are read; nothing is taken from its values."""
    root = Path(root).resolve()
    manifest = {e['id']: e for e in json.loads((root / MANIFEST).read_text())['manifest']}
    diag = dict(python=sys.version.split()[0],
                cache_dirs_present=sorted(str(p.relative_to(root)) for p in
                                          [root / 'verifier/__pycache__', root / 'experiments/__pycache__']
                                          if p.exists()),
                messages={})
    ident = {}
    pins = {}
    for path in expected['content_pins']:
        f = root / path
        if f.exists():
            b = f.read_bytes()
            pins[path] = dict(bytes=len(b), sha256=sha256(b).hexdigest())
        else:
            pins[path] = 'missing'
    ident['content_pins'] = pins
    ident['recovery_list'] = sha256(''.join(p + '\n' for p in sorted(p for p, v in pins.items()
                                                                      if v != 'missing')).encode()).hexdigest()
    hist = {}
    for ref in expected['history_references']:
        if git_dir is None:
            hist[ref] = 'missing'
            continue
        p = subprocess.run(['git', f'--git-dir={git_dir}', 'rev-parse', ref], capture_output=True, text=True)
        hist[ref] = p.stdout.strip() if p.returncode == 0 else 'missing'
        if p.returncode:
            diag['messages'][f'history {ref}'] = p.stderr.strip()[:160]
    ident['history_references'] = hist
    ident['input_labels'] = {i: dict(source=e['source'], verdict=e['verdict']) for i, e in sorted(manifest.items())}

    outcomes = {}
    for case, i in (('SAT', '00003'), ('UNSAT', '00054'), ('timeout', '02498'), ('proof', 'random3__200_1')):
        e = manifest[i]
        roles = {}
        for k, x in e['set']['roles'].items():
            dep = root / x['deposit']
            roles[k] = body(member(dep, x['member']) if x['member'] else dep.read_bytes())
        res, msg = run_checker(root, e['set']['verifier'], roles, e)
        outcomes[f'C25-08 {case}'] = dict(id=i, checker=e['set']['verifier'], outcome=res)
        diag['messages'][f'C25-08 {case}'] = msg
    restored = {}
    for case, i in (('SAT', '00003'), ('UNSAT', '00054')):
        e = manifest[i]
        roles = {k: body(member(root / D21_05, x['sha256'])) for k, x in e['set']['roles'].items()}
        assert all(sha256(b).hexdigest() == e['set']['roles'][k]['sha256'] for k, b in roles.items())
        res, msg = run_checker(root, e['set']['verifier'], roles, e)
        outcomes[f'D25-02 restore {case}'] = dict(id=i, checker=e['set']['verifier'], outcome=res,
                                                  restored_from=str(Path(D21_05).relative_to(R)))
        diag['messages'][f'D25-02 restore {case}'] = msg
        restored[i] = roles
    ident['verifier_outcomes'] = outcomes

    controls = {}
    e = manifest['02780']
    held = {k: member(root / D21_05, x['sha256']) is not None for k, x in e['set']['roles'].items()}
    controls['02780 roles in D21-05'] = dict(sorted(held.items()))
    e = manifest['00054']
    roles = dict(restored['00054'])
    lines = roles['cnf'].rstrip(b'\n').split(b'\n')
    roles['cnf'] = b'\n'.join(lines[:-1]) + b'\n'
    res, msg = run_checker(root, e['set']['verifier'], roles, e)
    controls['00054 cnf without its last clause'] = dict(
        digest='differs from the manifest' if sha256(roles['cnf']).hexdigest() != e['set']['roles']['cnf']['sha256']
        else 'equal', checker=res)
    diag['messages']['control 00054'] = msg
    ident['controls'] = controls
    return ident, diag


def differences(a, b, path='$'):
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            out += differences(a.get(k, '(absent)'), b.get(k, '(absent)'), f'{path}[{k!r}]')
        return out
    return [] if a == b else [dict(at=path, expected=a, found=b)]


def main():
    d02 = json.loads(pinned('d25-02-recovery-export/recovery_export.json'))
    b05 = pinned('d25-05-access-boundaries/boundaries.json')
    d05 = json.loads(b05)
    manifest = {e['id']: e for e in json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']}
    recovery = pinned('d25-02-recovery-export/recovery_files.txt').decode().split()
    pinned('d25-02-recovery-export/replay_files.txt')

    # partition
    part = {}
    for name, record in (('D25-02 recovery_export.json', d02), ('D25-05 boundaries.json', d05)):
        rows = [(p, reason(p, k, v)) for p, k, v in leaves(record)]
        part[name] = dict(leaves=len(rows), identity=sum(1 for _, r in rows if r is None),
                          diagnostics=dict(Counter(r for _, r in rows if r)),
                          diagnostic_paths=sorted(p for p, r in rows if r))

    # identity from the records
    identity = dict(
        content_pins={p['path']: dict(bytes=p['bytes'], sha256=p['sha256']) for p in d02['pins']},
        recovery_list=PINS['d25-02-recovery-export/recovery_files.txt'],
        history_references={f"{r['rev']}:{r['path']}": r['blob'] for r in d02['history_references']},
        input_labels={i: dict(source=e['source'], verdict=e['verdict']) for i, e in sorted(manifest.items())},
        verifier_outcomes={
            **{f'C25-08 {case}': dict(id=c['id'], checker=c['checker'],
                                      outcome='accepted' if c['accepted'] else 'not accepted')
               for case, c in d05['children'].items()},
            **{f'D25-02 restore {case}': dict(id=c['id'], checker=c['verifier'],
                                              outcome='accepted' if c['accepted'] else 'not accepted',
                                              restored_from=str(Path(D21_05).relative_to(R)))
               for case, c in d02['restore'].items()}},
        controls={'02780 roles in D21-05': dict(sorted({'cert.json': False, 'cnf': False}.items())),
                  '00054 cnf without its last clause': dict(
                      digest=d02['controls']['altered D21-05 copy: cnf of 00054 without its last clause'][
                          'digest_check'].replace('digest ', ''),
                      checker='not accepted' if not d02['controls'][
                          'altered D21-05 copy: cnf of 00054 without its last clause'][
                          'checker_given_altered']['accepted'] else 'accepted')})
    assert d02['controls']['02780: roles held only by the lost bundle']['restorable'] is False
    assert sorted(identity['content_pins']) == sorted(recovery)
    assert ''.join(p + '\n' for p in sorted(recovery)) == (R / 'd25-02-recovery-export/recovery_files.txt').read_text()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'identity.json').write_text(json.dumps(identity, indent=1, sort_keys=True) + '\n')
    (OUT / 'partition.json').write_text(json.dumps(part, indent=1, sort_keys=True) + '\n')

    # the check, in four places
    git_dir = subprocess.run(['git', 'rev-parse', '--absolute-git-dir'], capture_output=True, text=True,
                             check=True).stdout.strip()
    runs = {}
    got, diag = check(Path('.'), git_dir, identity)
    runs['repository'] = dict(differences=differences(identity, got), diagnostics=diag)
    tmp = Path(tempfile.mkdtemp(prefix='e25-07-'))
    try:
        copy = tmp / 'export'
        copy.mkdir()
        arch = subprocess.run(['git', 'archive', '--format=tar', 'HEAD', '--', *recovery], capture_output=True,
                              check=True).stdout
        subprocess.run(['tar', '-x', '-C', str(copy)], input=arch, check=True)
        assert sorted(str(p.relative_to(copy)) for p in copy.rglob('*') if p.is_file()) == sorted(recovery)
        got, diag = check(copy, None, identity)
        runs['copy without history'] = dict(differences=differences(identity, got), diagnostics=diag)
        got, diag = check(copy, git_dir, identity)
        runs['copy with the repository object store'] = dict(differences=differences(identity, got),
                                                              diagnostics=diag)
        target = 'experiments/results/g22-01-aj5-witnesses/focus-sources.tar.gz'
        f = copy / target
        b = bytearray(f.read_bytes())
        b[-1] ^= 1
        f.write_bytes(bytes(b))
        got, diag = check(copy, git_dir, identity)
        runs['copy with one file changed'] = dict(changed=target, differences=differences(identity, got),
                                                  diagnostics=diag)
    finally:
        for p in sorted(tmp.rglob('*'), key=lambda p: len(p.parts), reverse=True):
            p.unlink() if p.is_file() or p.is_symlink() else p.rmdir()
        tmp.rmdir()

    assert runs['repository']['differences'] == []
    assert runs['copy with the repository object store']['differences'] == []
    miss = runs['copy without history']['differences']
    assert len(miss) == 9 and all(d['found'] == 'missing' and "['history_references']" in d['at'] for d in miss)
    ch = runs['copy with one file changed']['differences']
    assert len(ch) == 1 and ch[0]['at'] == f"$['content_pins'][{target!r}]['sha256']"
    for name, r in runs.items():
        for d in r['differences']:
            if isinstance(d['expected'], str) and len(d['expected']) == 64:
                d['expected'] = d['expected'][:16] + '…'
            if isinstance(d['found'], str) and len(d['found']) == 64:
                d['found'] = d['found'][:16] + '…'
    # diagnostics differ between places; identity does not
    diag_keys = {n: sorted(r['diagnostics']['cache_dirs_present']) for n, r in runs.items()}
    result = dict(task='E25-07', inputs=PINS,
                  identity_sha256=sha256((OUT / 'identity.json').read_bytes()).hexdigest(),
                  identity_parts={k: len(v) if isinstance(v, dict) else 1 for k, v in identity.items()},
                  runs={n: dict(differences=r['differences'], **({'changed': r['changed']} if 'changed' in r else {}))
                        for n, r in runs.items()},
                  diagnostics_not_compared=sorted(runs['repository']['diagnostics']),
                  message_keys=sorted(runs['repository']['diagnostics']['messages']))
    (OUT / 'check.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(result, cache_dirs_by_run=diag_keys,
                          messages={n: r['diagnostics']['messages'] for n, r in runs.items()}), indent=1,
                     sort_keys=True))


if __name__ == '__main__':
    main()
