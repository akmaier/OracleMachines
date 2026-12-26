"""L26-01 controls: reproduce the evening review's export control, then run the L26-01 exporter on the correct pair,
two legacy copies, reversed roles, a stale companion digest and unavailable history. Every exporter run is a
subprocess writing to a temporary directory; the I26-07 and K26-01 directories are hashed before and after.
Required: the evening control reproduces byte for byte; the correct pair is verified and equals the committed
export; every other case marks the change-log row 'check failed' or 'unavailable'; the companion is never
described as complete unless its own reader run exited 0.
Output: experiments/results/l26-01-export/controls.json
Run from the repository root: python3 -B -m experiments.claude_l26_01_controls
Written by Opus (Claude Opus 5.5) for todo.md task L26-01.
"""
from hashlib import sha256
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

MODULES = {'experiments/claude_l26_01_export.py': None}
R = Path('experiments/results')
I7, K1, OUT = R / 'i26-07-corrected-tables', R / 'k26-01-complete-changes', R / 'l26-01-export'
EVENING = R / 'cnf-opus-dec26-evening-review'
EVENING_PINS = {'controls.py': '90adbdb908227db38052c8a465c524dc4aa83e15d2aed65a1bc353ff3ac6d69b',
                'controls.json': '13a65d8208a4af2a8b77b52f6888ae6a05b4766ffbf136a3e117f585a914a7f6'}
EXPORT = 'experiments.claude_l26_01_export'
CHANGE = 'change log entries (frozen H26 -> corrected)'


def hashes(d):
    return {f.name: sha256(f.read_bytes()).hexdigest() for f in sorted(d.iterdir()) if f.is_file()}


def evening():
    for f, h in EVENING_PINS.items():
        assert sha256((EVENING / f).read_bytes()).hexdigest() == h, f
    p = subprocess.run([sys.executable, '-B', str(EVENING / 'controls.py')], capture_output=True)
    exports = json.loads(p.stdout)['exports'] if p.returncode == 0 else None
    return dict(exit=p.returncode, stdout_sha256=sha256(p.stdout).hexdigest(),
                identical_to_controls_json=p.stdout == (EVENING / 'controls.json').read_bytes(),
                k26_08_exports={k: dict(companion_exit=v['reader_exits']['companion'], status=v['status'])
                                for k, v in (exports or {}).items()})


def export(tmp, name, args=(), env=None):
    out = tmp / 'out' / name
    p = subprocess.run([sys.executable, '-B', '-m', EXPORT, *args, '--out', str(out)], capture_output=True,
                       text=True, env=env)
    assert not p.stderr, p.stderr
    data = json.loads((out / 'coverage.json').read_text())
    runs = data['reader']['runs']
    statuses = {r['population']: r['status'] for r in data['rows']}
    change, = [r for r in data['rows'] if r['population'] == CHANGE]
    res = dict(exporter_exit=p.returncode,
               runs={k: dict(exit=v['exit'], verdict=v['verdict'].split(':')[0], entries=v['entries'],
                             change_log_stage=v['stages'].get('change log', 'absent').split(' (')[0],
                             role_check=v['role_check']) for k, v in runs.items()},
               change_log=dict(total=change['total'], subsets=change['subsets'], status=change['status']),
               other_rows=sorted(set(s for k, s in statuses.items() if k != CHANGE)),
               cross_checks_agree=data['all_cross_checks_agree'])
    # the invariant the evening control broke
    called_complete = 'companion' in change['subsets'] and ': complete 23-entry log' in change['subsets']
    res['companion_called_complete'] = called_complete
    assert not called_complete or runs['companion']['exit'] == 0
    assert (change['status'] == 'verified') == (runs['companion']['exit'] == 0 and runs['original']['exit'] == 4
                                                and not runs['companion']['role_check']
                                                and not runs['original']['role_check'])
    return res, out


def main():
    MODULES['experiments/claude_l26_01_export.py'] = sha256(Path('experiments/claude_l26_01_export.py')
                                                            .read_bytes()).hexdigest()
    before = {d: hashes(d) for d in (I7, K1)}
    result = dict(task='L26-01', modules=MODULES, evening=evening())
    tmp = Path(tempfile.mkdtemp(prefix='l26-01c-')).resolve()
    try:
        cases = {}
        cases['correct pair'], out = export(tmp, 'correct')
        result['correct_equals_committed'] = all(
            (out / f).read_bytes() == (OUT / f).read_bytes() for f in ('coverage.csv', 'coverage.json'))
        k8 = list(csv.DictReader((R / 'k26-08-coverage/coverage.csv').open()))
        mine = list(csv.DictReader((out / 'coverage.csv').open()))
        result['correct_differs_from_k26_08_only_in'] = sorted(
            {f'{x["population"]}: {k}' for x, y in zip(mine, k8) for k in x if x[k] != y[k]})
        cases['two legacy copies'], _ = export(tmp, 'legacy2', ['--companion-changes', str(I7)])
        complete = shutil.copytree(I7, tmp / 'complete')
        for f in ('changes.csv', 'tables.json'):
            shutil.copyfile(K1 / f, complete / f)
        cases['reversed roles'], _ = export(tmp, 'reversed', ['--original', str(complete),
                                                              '--companion-changes', str(I7)])
        stale = shutil.copytree(K1, tmp / 'stale')
        t = json.loads((stale / 'tables.json').read_bytes())
        t['files']['changes.csv'] = '0' * 64
        (stale / 'tables.json').write_text(json.dumps(t))
        cases['stale companion digest'], _ = export(tmp, 'stale', ['--companion-changes', str(stale)])
        empty = tmp / 'no-git'
        empty.mkdir()
        cases['unavailable history'], _ = export(tmp, 'nogit', env=dict(os.environ, GIT_DIR=str(empty)))
        result['cases'] = cases
    finally:
        shutil.rmtree(tmp)
    result['inputs_unchanged'] = before == {d: hashes(d) for d in before}
    text = json.dumps(result, indent=1, sort_keys=True).replace(str(tmp), '<tmp>') + '\n'
    (OUT / 'controls.json').write_text(text)
    e = result['evening']
    print('evening control reproduced:', e['identical_to_controls_json'], '| K26-08 legacy_in_companion_slot:',
          e['k26_08_exports'].get('legacy_in_companion_slot'))
    print('correct export equals committed:', result['correct_equals_committed'])
    for k, c in cases.items():
        print(f"{k}: exporter {c['exporter_exit']}; exits", {r: v['exit'] for r, v in c['runs'].items()},
              '| change log:', c['change_log']['status'][:150])
    print('inputs unchanged:', result['inputs_unchanged'])


if __name__ == '__main__':
    main()
