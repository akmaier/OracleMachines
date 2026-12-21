"""F21-09: the full dependency set of E21-11's offline check, and detection of a changed recovery file.
E21-11 hashed 12 named inputs. Its run also depends on (a) the tracked files the ten recovered D20 objects are read from
(the December 21 review's restore(): cnf-opus-dec17-review/evidence/*.gz, cnf-opus-dec14-review/source-witnesses.tar.gz,
w44-bubble-proof/certs/bubble_3_64.cnf), (b) every repository module it imports transitively, (c) the verifier chain
that v11 and verify_model load. deps() computes them: (b) as the repository modules actually loaded during an E21-11
run (sys.modules of a child process running it; the static import closure, which also follows lazy imports in functions
E21-11 never calls, is a 448-file superset and only its size is recorded), (c) as the verifier/ files reached statically
from v11, v4_fast and verify_model, (a) from replayed.json's 'locations'.
Modes:
  record   write experiments/results/f21-09-dependencies/deps.json (path -> sha256 for every dependency)
  check    recompute and compare; any changed or missing dependency fails with its path
  clone    in a disposable `git clone` of HEAD (temporary directory): run E21-11 and this check (both must pass), then
           rewrite ONE recovery file in the clone (a dec17 evidence .gz re-compressed with one changed byte), run both
           again (both must fail) and report the messages; the tracked originals in this checkout are never touched.
Run from the repository root: python3 -m experiments.claude_f21_09_dependencies record | check | clone
Written by Opus (Claude Opus 5.5) for todo.md task F21-09.
"""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

OUT = Path('experiments/results/f21-09-dependencies')
ROOT_MODULE = 'experiments/claude_e21_11_offline_check.py'
IMP = re.compile(r'^\s*(?:import|from)\s+([\w.]+)', re.M)
LIT = re.compile(r"'((?:experiments|verifier)/[\w./-]+\.py)'")


def resolve(name, here):
    cands = [Path(*name.split('.')).with_suffix('.py'), Path('verifier') / (name + '.py'), here.parent / (name.split('.')[-1] + '.py')]
    return [c for c in cands if c.is_file()]


def modules():
    seen, todo = set(), [Path(ROOT_MODULE), Path('experiments/results/cnf-opus-dec21-review/verify_saved.py'),
                         Path('verifier/verify_certificate_v11.py'), Path('verifier/verify_model.py'), Path('verifier/verify_certificate_v4_fast.py')]
    while todo:
        p = todo.pop()
        if str(p) in seen or not p.is_file():
            continue
        seen.add(str(p))
        s = p.read_text()
        for n in IMP.findall(s):
            todo += resolve(n, p)
        todo += [Path(x) for x in LIT.findall(s)]
    return sorted(seen)


def data():
    import experiments.claude_e21_11_offline_check as E11
    locs = json.loads(Path('experiments/results/cnf-opus-dec21-review/replayed.json').read_text())['locations']
    rec = sorted({v.split('!')[0] for v in locs.values()})
    return sorted(set(E11.INPUTS) | set(rec)), rec


def executed():
    """repository modules actually loaded by an E21-11 run (in a child process), plus the verifier chain its checker
    children load (verifier/ files reached statically from v11, v4_fast and verify_model -- they import only verifier/)."""
    code = ('import sys, json, io, contextlib; sys.path.insert(0, "verifier"); import experiments.claude_e21_11_offline_check as E; '
            'buf = io.StringIO()\nwith contextlib.redirect_stdout(buf): E.run()\n'
            'import os; root = os.getcwd() + "/"; '
            'print(json.dumps(sorted({m.__file__[len(root):] for m in list(sys.modules.values()) if getattr(m, "__file__", None) and m.__file__.startswith(root)})))')
    pr = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, check=True)
    ex = json.loads(pr.stdout.strip().splitlines()[-1])
    ver = [m for m in modules() if m.startswith('verifier/')]
    return sorted(set(ex) | set(ver))


def deps():
    d, rec = data()
    m = executed()
    return {p: sha256(Path(p).read_bytes()).hexdigest() for p in sorted(set(d) | set(m))}, rec, m


def check():
    exp = json.loads((OUT / 'deps.json').read_text())['deps']
    bad = []
    for p, h in exp.items():
        if not Path(p).is_file():
            bad.append(f'missing {p}')
        elif sha256(Path(p).read_bytes()).hexdigest() != h:
            bad.append(f'changed {p}')
    return bad


def clone():
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    res = dict(head=head[:9])
    with tempfile.TemporaryDirectory() as tmp:
        c = Path(tmp) / 'c'
        subprocess.run(['git', 'clone', '-q', '--depth', '1', f'file://{Path.cwd()}', str(c)], check=True)
        run = lambda args: subprocess.run([sys.executable, '-m', *args], cwd=c, capture_output=True, text=True)
        a, b = run(['experiments.claude_e21_11_offline_check']), run(['experiments.claude_f21_09_dependencies', 'check'])
        res['positive'] = dict(e21_11=a.stdout.strip().splitlines()[-1][:160] if a.stdout.strip() else a.stderr[-160:], e21_11_rc=a.returncode,
                               f21_09=b.stdout.strip().splitlines()[-1][:160], f21_09_rc=b.returncode)
        _, rec, _ = deps()
        target = next(p for p in rec if p.endswith('.gz') and 'dec17' in p)
        f = c / target
        raw = bytearray(gzip.decompress(f.read_bytes()))
        raw[len(raw) // 2] ^= 1
        f.write_bytes(gzip.compress(bytes(raw), mtime=0))
        a, b = run(['experiments.claude_e21_11_offline_check']), run(['experiments.claude_f21_09_dependencies', 'check'])
        res['changed_recovery_file'] = dict(file=target, e21_11=a.stdout.strip().splitlines()[-1][:220] if a.stdout.strip() else a.stderr[-220:],
                                            e21_11_rc=a.returncode, f21_09=b.stdout.strip().splitlines()[-1][:220], f21_09_rc=b.returncode)
    tracked_untouched = subprocess.run(['git', 'status', '--porcelain', '--', target], capture_output=True, text=True).stdout == ''
    res['tracked_original_untouched'] = tracked_untouched
    return res


def main(mode):
    if mode == 'record':
        d, rec, m = deps()
        import experiments.claude_e21_11_offline_check as E11
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'deps.json').write_text(json.dumps(dict(deps=d, e21_11_inputs=E11.INPUTS, recovery_files=rec, modules=m,
                                                       static_import_superset=len(modules()),
                                                       not_in_e21_11_inputs=sorted(set(d) - set(E11.INPUTS))), indent=1) + '\n')
        print(json.dumps(dict(dependencies=len(d), e21_11_inputs=len(E11.INPUTS), recovery_files=len(rec), modules=len(m),
                              added=len(set(d) - set(E11.INPUTS))), indent=1))
    elif mode == 'check':
        bad = check()
        print('FAIL ' + '; '.join(bad[:5]) if bad else f"PASS {len(json.loads((OUT / 'deps.json').read_text())['deps'])} dependencies unchanged")
        sys.exit(1 if bad else 0)
    else:
        r = clone()
        (OUT / 'clone.json').write_text(json.dumps(r, indent=1) + '\n')
        print(json.dumps(r, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
