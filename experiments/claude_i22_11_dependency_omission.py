"""I22-11: H22-11's 15-file dependency list tested by omitting each file in a disposable copy.
The command under test is H22-11's repository-only check: python -m experiments.claude_h22_11_x253_portable check
(H22-11's own module, its DEPS list read from it, unchanged). For the full copy and for each of the 15 one-file
omissions: a fresh temporary directory with the remaining files, git init, SCRATCH / PYTHONPATH unset; the check's exit
status, stderr and JSON are classified as
  success              the check completes, D21-14 accepts the bundle, all labels bound, every replay accepted, all
                       controls behave (swaps and omitted proofs rejected) -- the same result as the full copy;
  import failure       the check process or a verifier subprocess stops on ModuleNotFoundError / ImportError;
  missing input        a data file the check reads is absent (FileNotFoundError / no such file), in the check process
                       or in a verifier subprocess;
  semantic rejection   everything loads, but a replay or the D21-14 check rejects (or a control result changes);
and where a replay fails, which entries and through which verifier. A file is necessary for this command when its
omission changes the result. Only this command is assessed; H22-11's 'run' mode and other tools are not.
Output: experiments/results/i22-11-dependency-omission/omission.json.
Run from the repository root: python3 -m experiments.claude_i22_11_dependency_omission
Written by Opus (Claude Opus 5.5) for todo.md task I22-11.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from experiments.claude_h22_11_x253_portable import DEPS

OUT = Path('experiments/results/i22-11-dependency-omission')


def run_check(root):
    env = {k: v for k, v in os.environ.items() if k not in ('SCRATCH', 'PYTHONPATH')}
    p = subprocess.run([sys.executable, '-m', 'experiments.claude_h22_11_x253_portable', 'check'], cwd=root, capture_output=True,
                       text=True, env=env, timeout=3600)
    try:
        res = json.loads(p.stdout)
    except ValueError:
        res = None
    return p.returncode, p.stderr, res


def fingerprint(res):
    if res is None:
        return None
    return dict(d21_14=res['d21_14_check'], labels=res['all_labels_bound'],
                replays=[(e['source'], e['replay']['accepted']) for e in res['entries']],
                controls=[(c['control'], c['witness'], c.get('source_from'), c['result']['accepted']) for c in res['controls']])


def classify(rc, err, res, base):
    text = err + ('' if res is None else json.dumps([e['replay'] for e in res['entries']] + [c['result'] for c in res['controls']]))
    if res is None:
        kind = ('import failure' if ('ModuleNotFoundError' in err or 'ImportError' in err or 'No module named' in err) else
                'missing input' if ('FileNotFoundError' in err or 'No such file' in err) else 'crash')
        return kind, err.strip().splitlines()[-1][:200] if err.strip() else f'rc {rc}'
    if fingerprint(res) == base:
        return 'success', None
    if 'ModuleNotFoundError' in text or 'ImportError' in text:
        return 'import failure', 'in a verifier subprocess (a module the verifier imports)'
    if 'FileNotFoundError' in text or 'No such file' in text:
        return 'missing input', 'in a verifier subprocess (the verifier script run by path is absent)'
    return 'semantic rejection', None


def main():
    assert len(DEPS) == 15 and len(set(DEPS)) == 15
    with tempfile.TemporaryDirectory() as tmp:
        def build(name, omit):
            d = Path(tmp) / name
            for p in DEPS:
                if p != omit:
                    (d / p).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(p, d / p)
            subprocess.run(['git', 'init', '-q', str(d)], check=True)
            return d
        full = build('full', None)
        rc, err, res = run_check(full)
        base = fingerprint(res)
        assert rc == 0 and res and res['all_replayed'] and res['controls_ok'] and res['d21_14_check'], (rc, err[-300:])
        def one(i_p):
            i, p = i_p
            d = build(f'omit{i}', p)
            rc, err, res = run_check(d)
            kind, where = classify(rc, err, res, base)
            fp = fingerprint(res)
            return dict(omitted=p, rc=rc, outcome=kind, detail=where,
                        replays_accepted=None if res is None else sum(e['replay']['accepted'] for e in res['entries']),
                        failed_replays=None if res is None else [(e['source'], e['kind'], e['replay']['err'][-90:] or e['replay']['last'])
                                                                 for e in res['entries'] if not e['replay']['accepted']],
                        d21_14=None if res is None else res['d21_14_check'], labels_bound=None if res is None else res['all_labels_bound'],
                        controls_changed=None if fp is None else sum(a != b for a, b in zip(fp['controls'], base['controls'])),
                        stderr_tail=err.strip().splitlines()[-1][:200] if err.strip() else '')
        with ThreadPoolExecutor(4) as ex:
            rows = list(ex.map(one, enumerate(DEPS)))
    necessary = [r['omitted'] for r in rows if r['outcome'] != 'success']
    summ = dict(files=len(DEPS), full_copy=dict(entries=len(base['replays']), replays_accepted=sum(a for _, a in base['replays']),
                                                controls=len(base['controls']), d21_14=base['d21_14'], labels=base['labels']),
                outcomes=dict(Counter(r['outcome'] for r in rows)),
                by_outcome={k: [r['omitted'] for r in rows if r['outcome'] == k] for k in sorted({r['outcome'] for r in rows})},
                necessary_for_check=necessary, not_necessary_for_check=[r['omitted'] for r in rows if r['outcome'] == 'success'])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'omission.json').write_text(json.dumps(dict(summary=summ, rows=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))
    for r in rows:
        print(r['omitted'], '|', r['outcome'], '|', r['detail'], '|', r['replays_accepted'], r['failed_replays'], '|', r['stderr_tail'][:100])


if __name__ == '__main__':
    main()
