"""N23-03: a portable W1 control audit, in a separate audit.
Repository part (needs only Git objects at the pin, default 8ba2ec2eb):
  export     the 14 tracked data files that L22-07's collect() reads (M23-02's trace), L22-07's module, and W1's
             run.json and .gitignore are written from `git show <pin>:<path>` into an empty temporary directory;
             collect() (unchanged, at the pin) runs there under python -I. All 271 records are kept with their exact
             L22-07 class.
  bindings   each of the 15 W1 controls (run.json at the pin) gets one exact binding class, read from Git objects only:
               bound                      both blobs at the pin and the certificate's cnf_sha256 = sha256(.cnf)
               digest differs             both blobs, but the digests differ
               certificate unreadable     the certificate blob is not JSON with a cnf_sha256
               unavailable: pair not tracked / certificate not tracked / .cnf not tracked
Optional host part (--host-dir DIR, never part of the repository counts):
  the same classes are read from DIR/<name> and DIR/<name .cnf>, with 'unavailable: directory absent' when DIR does
  not exist (an explicit diagnostic, not an error); the repository counts are recomputed after every host read and
  must stay identical.
Fixtures (temporary directories, inert bytes only): no host directory given; a missing directory; an empty
directory; an inert partial pair (one control's certificate only, its .cnf absent); an inert complete pair whose
certificate names the digest of the inert .cnf (host-bound) and one whose digest differs. Each must leave the
repository counts unchanged and give the expected host classes.
Output (repository part and fixtures only; no host path): experiments/results/n23-03-w1-portable/portable.json.
With --host-dir the host comparison is printed, never written to the tracked output.
Run from the repository root: python3 -m experiments.claude_n23_03_w1_portable [--host-dir DIR] [PIN]
Written by Opus (Claude Opus 5.5) for todo.md task N23-03.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

OUT = Path('experiments/results/n23-03-w1-portable')
PIN = '8ba2ec2ebfab08bed189d88796ffa2118e0b5316'
MOD = 'experiments/claude_l22_07_control_scope.py'
W1 = 'experiments/results/w1-checker-fix'
NEG = f'{W1}/negative-controls'


def git(*a, check=True):
    p = subprocess.run(['git', *a], capture_output=True)
    if check and p.returncode:
        raise RuntimeError(p.stderr.decode())
    return p


def tracked_inputs():
    reads = json.loads(Path('experiments/results/m23-02-w1-clean/w1.json').read_bytes())['reads']
    return sorted(k for k, v in reads.items() if v['state'] == 'tracked at pin')


def export(pin, paths, dest):
    for p in paths:
        b = git('show', f'{pin}:{p}').stdout
        t = Path(dest) / p
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(b)


def collect(d):
    cmd = 'import sys, json; sys.path.insert(0, "."); from experiments.claude_l22_07_control_scope import collect; print(json.dumps(collect()))'
    p = subprocess.run([sys.executable, '-I', '-c', cmd], cwd=d, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr[-500:])
    return json.loads(p.stdout)


def binding(cert, cnf, absent='unavailable'):
    """cert / cnf are bytes or None"""
    if cert is None and cnf is None:
        return f'{absent}: pair'
    if cert is None:
        return f'{absent}: certificate'
    if cnf is None:
        return f'{absent}: .cnf'
    try:
        c = json.loads(cert)
        d = c['cnf_sha256'] if isinstance(c, dict) else None
    except (ValueError, KeyError):
        d = None
    if not isinstance(d, str):
        return 'certificate unreadable'
    return 'bound' if d == sha256(cnf).hexdigest() else 'digest differs'


def repo_bindings(pin, controls):
    out = []
    for c in controls:
        blob = lambda n: (lambda p: p.stdout if p.returncode == 0 else None)(git('show', f'{pin}:{NEG}/{n}', check=False))
        out.append(dict(name=c['name'], kind=c['kind'], stored_reason=c['new_reason'], accepted=c['new'],
                        binding=binding(blob(c['name']), blob(c['name'].replace('.cert.json', '.cnf')), absent='unavailable: not tracked')))
    return out


def host_bindings(d, controls):
    d = Path(d)
    if not d.is_dir():
        return dict(diagnostic=f'host directory absent ({"a file" if d.exists() else "no such path"}); host comparison skipped, repository counts unaffected',
                    rows=[dict(name=c['name'], binding='unavailable: directory absent') for c in controls])
    rd = lambda p: p.read_bytes() if p.is_file() else None
    return dict(diagnostic=None, rows=[dict(name=c['name'], binding=binding(rd(d / c['name']), rd(d / c['name'].replace('.cert.json', '.cnf')), absent='unavailable: absent on host'))
                                       for c in controls])


def repository(pin, paths):
    with tempfile.TemporaryDirectory() as tmp:
        export(pin, paths, tmp)
        assert not (Path(tmp) / NEG).exists()
        rows = collect(tmp)
    controls = json.loads(git('show', f'{pin}:{W1}/run.json').stdout)['controls']
    b = repo_bindings(pin, controls)
    counts = dict(records=len(rows), by_class=dict(sorted(Counter(r['cls'] for r in rows).items())),
                  by_source=dict(sorted(Counter(r['source'] for r in rows).items())),
                  w1_by_l22_07_class=dict(Counter(r['cls'] for r in rows if r['source'] == 'W1')),
                  w1_by_binding=dict(Counter(x['binding'] for x in b)),
                  intact_rejections_with_transcript=[r['source'] for r in rows if r['cls'] == 'explicit rejection on an intact, correctly bound input' and r['evidence'] == 'transcript'])
    return rows, controls, b, counts


def fixtures(pin, paths, controls, base):
    out = []
    first, second = controls[0]['name'], controls[1]['name']
    inert_cnf = b'p cnf 1 1\n1 0\n'
    with tempfile.TemporaryDirectory() as tmp:
        cases = []
        cases.append(('no host directory given', None, None))
        cases.append(('missing directory', Path(tmp) / 'does-not-exist', {c['name']: 'unavailable: directory absent' for c in controls}))
        e = Path(tmp) / 'empty'
        e.mkdir()
        cases.append(('empty directory', e, {c['name']: 'unavailable: absent on host: pair' for c in controls}))
        p = Path(tmp) / 'partial'
        p.mkdir()
        (p / first).write_text(json.dumps(dict(format='inert', cnf_sha256=sha256(inert_cnf).hexdigest())))
        cases.append(('inert partial pair (certificate only)', p, {c['name']: 'unavailable: absent on host: .cnf' if c['name'] == first else 'unavailable: absent on host: pair' for c in controls}))
        q = Path(tmp) / 'pairs'
        q.mkdir()
        (q / first).write_text(json.dumps(dict(format='inert', cnf_sha256=sha256(inert_cnf).hexdigest())))
        (q / first.replace('.cert.json', '.cnf')).write_bytes(inert_cnf)
        (q / second).write_text(json.dumps(dict(format='inert', cnf_sha256='0' * 64)))
        (q / second.replace('.cert.json', '.cnf')).write_bytes(inert_cnf)
        cases.append(('inert complete pairs (one bound, one digest differs)', q,
                      {c['name']: 'bound' if c['name'] == first else 'digest differs' if c['name'] == second else 'unavailable: absent on host: pair' for c in controls}))
        for name, d, want in cases:
            got = None if d is None else {r['name']: r['binding'] for r in host_bindings(d, controls)['rows']}
            diag = None if d is None else host_bindings(d, controls)['diagnostic']
            _, _, _, again = repository(pin, paths)
            out.append(dict(fixture=name, host_classes=None if got is None else dict(Counter(got.values())), diagnostic=diag,
                            repository_counts_unchanged=again == base, ok=again == base and got == want))
    return out


def main(argv):
    host = None
    if '--host-dir' in argv:
        i = argv.index('--host-dir')
        host = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    pin = git('rev-parse', argv[0] if argv else PIN).stdout.decode().strip()
    paths = sorted(set(tracked_inputs()) | {MOD, f'{W1}/run.json', f'{W1}/.gitignore'})
    rows, controls, b, counts = repository(pin, paths)
    fx = fixtures(pin, paths, controls, counts)
    assert all(f['ok'] for f in fx), fx
    if host is not None:
        h = host_bindings(host, controls)
        _, _, _, again = repository(pin, paths)
        print(json.dumps(dict(host_dir_given=True, diagnostic=h['diagnostic'], host_classes=dict(Counter(r['binding'] for r in h['rows'])),
                              per_control=h['rows'], repository_counts_unchanged=again == counts), indent=1))
        return
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'portable.json').write_text(json.dumps(dict(
        summary=dict(pin=pin, exported_paths=len(paths), tracked_data_inputs=len(tracked_inputs()), **counts,
                     fixtures_ok=sum(f['ok'] for f in fx), fixtures=len(fx)),
        exported=paths, w1_bindings=b, fixtures=fx,
        records=[dict(source=r['source'], path=r['path'], cls=r['cls'], evidence=r['evidence']) for r in rows]), indent=1) + '\n')
    print(json.dumps(dict(counts, fixtures=[(f['fixture'], f['ok'], f['host_classes'], f['diagnostic']) for f in fx]), indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
