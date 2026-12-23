"""O23-08: a portable manifest for the O23 rows, checked in small exports with explicitly enumerated files.
For each completed O23 row (status 'Ready for review' in todo.md at HEAD, O23-08 itself excluded):
  pin        the last commit that changed the row's output;
  command    python3 -m <module> (no arguments);
  inputs     the enumerated tracked files: the module, its repository imports (static closure over `import` statements
             of the files at the pin, experiments/ and verifier/ modules, plus modules named in strings that the
             row loads by path or in a child), and the data files listed per row in DATA (deposit archives
             computed from the index refs the row resolves);
  history    the commits the row reads with `git show` (from the row's own code), checked to exist;
  checks     each reported separately:
               present   every input exists at the pin (git cat-file -e);
               exported  every input written to a disposable directory from Git objects (git show), nothing else;
               command   the module run there unchanged with `python3 -I` (runpy), cwd = the export, GIT_DIR set only
                         for rows with history needs (read-only git show); exit status, last stderr line on failure;
               identity  the output written in the export, byte-compared with the tracked output at the pin.
Rows are run serially; no clone, no worktree and no trace. Paths a row does not read are not tested; the listed
'untested' notes name what the export does not exercise.
Output: experiments/results/o23-08-portable-manifest/manifest.json
Run from the repository root: python3 -m experiments.claude_o23_08_portable_manifest     (serial; about 12 min)
Written by Opus (Claude Opus 5.5) for todo.md task O23-08.
"""
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

R = 'experiments/results/'
OUT = Path('experiments/results/o23-08-portable-manifest')
LOGS8 = [R + p for p in ('k20-22-replay-cpu/run.json', 'k20-21-r1908-fresh/run.json', 's19-02-quiet/runs.jsonl',
                         'd17-02-budget/runs.jsonl', 'k20-20-exit-records/runs.jsonl', 't19-15-23/run.json',
                         'd17-01-ag1-repeats/runs.jsonl', 'r19-02-low-load/runs.jsonl')]
IDX = R + 'i22-05-aggregate-index/index.json'
K04 = R + 'k22-04-dec14-index/index.json'
DEC14 = R + 'cnf-opus-dec14-review/source-witnesses.tar.gz'


def deposits(pin, pick):
    """deposit files (archive or plain path) of every role of the index refs selected by pick(source_row, ref)"""
    rows = json.loads(git('show', f'{pin}:{IDX}'))['rows']
    return sorted({loc.split('!')[0].split(' (')[0] for r in rows for x in r['refs'] if pick(r, x)
                   for ls in x['deposits'].values() for loc in ls})


ROWS = {
    'O23-01': dict(
        module='experiments.claude_o23_01_proof_binding', output=R + 'o23-01-proof-binding/binding.json',
        extra_code=['experiments/results/cnf-opus-dec23-evening-review/audit.py', 'experiments/results/cnf-opus-dec23-noon-review/replay.py',
                    'verifier/verify_model.py', 'verifier/verify_certificate.py', 'verifier/verify_certificate_v11.py',
                    'verifier/verify_certificate_v13.py'],
        data=lambda pin: [IDX, K04, R + 'k20-22-replay-cpu/run.json', R + 'e21-01-timer-deposit/index.json',
                          R + 'e21-01-timer-deposit/k20-22-y2018.tar.gz']
                         + deposits(pin, lambda r, x: 'cert.json' in x['roles'] or 'rup' in x['roles']),
        history=[], untested='the 561 refs without a rup role are classed by role only (their certificates and models read, not checked)'),
    'O23-02': dict(
        module='experiments.claude_o23_02_bundle_provenance', output=R + 'o23-02-bundle-provenance/provenance.json',
        data=lambda pin: [R + 'cnf-opus-dec23-evening-review/audit.json', IDX, R + 'x251-php-table/w6/run.jsonl',
                          R + 'r19-08-skyscrapers9/manifest.json', R + 'n23-09-timing-records/records.json',
                          R + 'e21-01-timer-deposit/index.json', R + 'd20-05-replay-index/index.json'] + LOGS8
                         + deposits(pin, lambda r, x: not x['timeout'] and len(x['roles']) > 1 and x['run'] in
                                    ('K20-22', 'K20-21', 'S19-02', 'D17-01', 'D17-02', 'R19-02')),
        history=[], untested='index refs outside the 252 ledger entries are not resolved'),
    'O23-03': dict(
        module='experiments.claude_o23_03_malformed', output=R + 'o23-03-malformed/malformed.json',
        data=lambda pin: [IDX, K04, DEC14] + deposits(pin, lambda r, x: True),
        history=[], untested='no other index or ledger format is diagnosed'),
    'O23-04': dict(
        module='experiments.claude_o23_04_unindexed_repeats', output=R + 'o23-04-unindexed-repeats/repeats.json',
        extra_code=['verifier/verify_model.py'],
        data=lambda pin: [R + 'n23-09-timing-records/records.json', R + 'x251-php-table/w6/run.jsonl',
                          R + 't19-15-23/run.json', R + 'k20-20-exit-records/runs.jsonl', R + 'o23-02-bundle-provenance/provenance.json']
                         + [R + p for p in ('i22-05-aggregate-index/index.json', 'd20-05-replay-index/index.json', 'd20-01-inventory/inventory.json',
                                            'd21-01-deposit/manifest.json', 'd21-05-y2018-deposit/index.json', 'e21-01-timer-deposit/index.json',
                                            'k22-04-dec14-index/index.json', 'k22-07-deposit-audit/audit.json',
                                            'l22-10-deposit-reconcile/reconcile.json', 'm23-03-historical-ledger/ledger.json')]
                         + deposits(pin, lambda r, x: x['run'] == 'S19-02' and x['call'] in ('02583__v7k23', '02583__v7k25')),
        history=['ad0395385', '04466ac3d'], untested='the producers’ host work directories (never read)'),
    'O23-05': dict(
        module='experiments.claude_o23_05_timing_fields', output=R + 'o23-05-timing-fields/fields.json',
        data=lambda pin: [R + 'n23-09-timing-records/records.json'] + LOGS8,
        history=['e990a4ff9', 'da8e5cc9f', 'ce3bc2e98', 'e98aae10d', '04466ac3d', 'ad0395385', '13f524a01', '19d14586c'],
        untested='worker clocks of the v7k23 / v7k23t arm chains below the asserted snippets'),
    'O23-06': dict(
        module='experiments.claude_o23_06_phase_breakdown', output=R + 'o23-06-phase-breakdown/phases.json',
        data=lambda pin: [R + p for p in ('s19-02-quiet/runs.jsonl', 'd17-02-budget/runs.jsonl', 'k20-20-exit-records/runs.jsonl',
                                          'l22-04-selection-reconcile/selection.json', 'x251-php-table/w6/run.jsonl',
                                          'n23-09-timing-records/records.json', 'k20-21-r1908-fresh/run.json',
                                          'r19-08-skyscrapers9/manifest.json', 'd20-05-replay-index/index.json')],
        history=['ce3bc2e98'], untested='stage stamps (not in any log)'),
    'O23-07': dict(
        module='experiments.claude_o23_07_boundary_precision', output=R + 'o23-07-boundary-precision/boundary.json',
        data=lambda pin: [R + p for p in ('n23-09-timing-records/records.json', 'x251-php-table/w6/run.jsonl',
                                          'r19-08-skyscrapers9/manifest.json', 'l22-04-selection-reconcile/selection.json',
                                          'f21-01-timing-join/run.json', 'h22-01-execution-digests/ledger.json',
                                          'k20-13-base-gate/run.json')] + LOGS8,
        history=['ad0395385', 'e990a4ff9', 'e98aae10d', '13f524a01'], untested='timing_index entries outside the 283 records'),
}


def git(*a, check=True):
    p = subprocess.run(['git', *a], capture_output=True)
    if check and p.returncode:
        raise RuntimeError(p.stderr.decode()[-300:])
    return p.stdout


def statuses():
    out = {}
    for line in git('show', 'HEAD:todo.md').decode().splitlines():
        m = re.match(r'\| (O23-\d\d) \|.*\| ([^|]*) \|$', line)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def imports(pin, path, tracked):
    """repository modules imported by the file at the pin (static)"""
    try:
        tree = ast.parse(git('show', f'{pin}:{path}').decode())
    except SyntaxError:
        return set()
    names = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            names |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
            names.add(n.module)
            names |= {f'{n.module}.{a.name}' for a in n.names}
    out = set()
    for name in names:
        for cand in (name.replace('.', '/') + '.py', 'verifier/' + name + '.py'):
            if cand in tracked:
                out.add(cand)
    return out


def closure(pin, roots, tracked):
    seen, todo = set(), list(roots)
    while todo:
        p = todo.pop()
        if p in seen:
            continue
        seen.add(p)
        if p.endswith('.py'):
            todo += sorted(imports(pin, p, tracked) - seen)
    return sorted(seen)


def run_row(rid, spec):
    pin = git('log', '-1', '--format=%H', '--', spec['output']).decode().strip()
    tracked = set(git('ls-tree', '-r', '--name-only', pin).decode().splitlines())
    mod_path = spec['module'].replace('.', '/') + '.py'
    code = closure(pin, [mod_path] + spec.get('extra_code', []), tracked)
    data = sorted(set(spec['data'](pin)))
    inputs = sorted(set(code) | set(data))
    absent = [p for p in inputs if subprocess.run(['git', 'cat-file', '-e', f'{pin}:{p}']).returncode]
    hist = {c: subprocess.run(['git', 'cat-file', '-e', f'{c}^{{commit}}']).returncode == 0 for c in spec['history']}
    res = dict(pin=pin, command=f"python3 -m {spec['module']}", output=spec['output'], code=code, data=data,
               inputs=len(inputs), history_commits=hist, history_needed=bool(spec['history']),
               present=not absent, absent=absent, untested=spec['untested'])
    if absent:
        return dict(res, exported=False, command_succeeded=None, output_identical=None)
    with tempfile.TemporaryDirectory() as work:
        for p in inputs:
            f = Path(work) / p
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(git('show', f'{pin}:{p}'))
        exported = all((Path(work) / p).is_file() for p in inputs)
        env = dict(PATH=os.environ['PATH'])
        if spec['history']:
            env['GIT_DIR'] = git('rev-parse', '--absolute-git-dir').decode().strip()
            env['GIT_WORK_TREE'] = work
        cmd = "import runpy,sys; sys.path.insert(0,'.'); runpy.run_module(sys.argv.pop(1), run_name='__main__')"
        p = subprocess.run([sys.executable, '-I', '-c', cmd, spec['module']], cwd=work, env=env,
                           capture_output=True, text=True, timeout=3600)
        ok = p.returncode == 0
        err = None if ok else (p.stderr.strip().splitlines() or ['(no stderr)'])[-1][:300].replace(work, '<export>')
        f = Path(work) / spec['output']
        new = f.read_bytes() if f.is_file() else None
    old = git('show', f"{pin}:{spec['output']}")
    return dict(res, exported=exported, command_succeeded=ok, exit=p.returncode, error=err,
                output_identical=new == old, output_sha256=sha256(old).hexdigest(),
                export_output_sha256=sha256(new).hexdigest() if new is not None else None)


def main():
    st = statuses()
    rows = {}
    for rid, spec in ROWS.items():
        s = st.get(rid, 'absent')
        if not s.startswith('Ready for review'):
            rows[rid] = dict(status=s.split(' · ')[0], run=False)
            continue
        rows[rid] = dict(status='Ready for review', **run_row(rid, spec))
        print(rid, {k: rows[rid].get(k) for k in ('inputs', 'present', 'exported', 'command_succeeded', 'output_identical', 'error')}, flush=True)
    summary = {rid: ({'status': r['status'], 'run': False} if not r.get('pin') else
                     dict(pin=r['pin'][:9], inputs=r['inputs'], history=r['history_needed'], present=r['present'],
                          exported=r['exported'], command_succeeded=r['command_succeeded'],
                          output_identical=r['output_identical'], error=r.get('error')))
               for rid, r in rows.items()}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'manifest.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
