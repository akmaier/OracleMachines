"""J22-04: which panel receipt identities are direct and which rely on a manifest (records, git history, disposable copies).
A receipt identity is direct when the receipt row itself carries the input's digest (W6 rows: bytes_sha256); it relies on
a manifest when the row carries only (set, id) and the digest must be looked up. For each panel ledger (X255 grid run 1,
X255, X259, X260) this binds:
  command      the documented reproduce command (result note, line quoted) and which '<res>=<dir>' arguments it names;
               elided arguments ('...') and an undocumented command are listed as missing;
  code         the ledger's commit (first commit of panels.jsonl), the module's freeze commit, and whether the harness
               chain (X240 -> X248 -> X249 -> own module) is byte-identical between freeze, ledger commit and HEAD;
  paths        per set: every tracked run.jsonl under experiments/results/<set>-*, the manifest(s) whose wphp id list
               equals the ledger's first-row id list, whether the command names it, and whether its only commit is an
               ancestor of the ledger commit (the bytes the harness read are then the tracked ones, if the working
               tree matched the commit -- not recorded);
  assertions   the pre-run sha256 assertion (X240 / X248 text) binds bytes to the manifest digest only conditionally:
               it runs only without python -O, only for items the run reached, and the receipts do not record it.
Disposable test: in a temporary minimal git copy, one digest in the second X243 manifest (j3) is changed -- and, as a
second case, in the first (j1); this module's binder must report that X243 key as ambiguous (two matching manifests,
different digests), and I22-08's unchanged module, run on the same copy, is checked for what it reports
(digests_agree_across_matches) and which digest it assigns.
Output: experiments/results/j22-04-receipt-binding/binding.json.
Run from the repository root: python3 -m experiments.claude_j22_04_receipt_binding
Written by Opus (Claude Opus 5.5) for todo.md task J22-04.
"""
from collections import defaultdict
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

R = Path('experiments/results')
OUT = R / 'j22-04-receipt-binding'
CHAIN = ['experiments/claude_x240_v7k19.py', 'experiments/claude_x248_gate_slice.py', 'experiments/claude_x249_shape_first.py']
LEDGERS = {
    'X255 grid': dict(rows=R / 'x255-canon-shape-first/grid-run1/panels.jsonl', module='experiments/claude_x255_canon_shape_first.py',
                      freeze='7c11ba504', note='research/opus-results/2026-12-22-X255-canon-shape-first.md', command=None),
    'X255': dict(rows=R / 'x255-canon-shape-first/panels.jsonl', module='experiments/claude_x255_canon_shape_first.py', freeze='7c11ba504',
                 note='research/opus-results/2026-12-22-X255-canon-shape-first.md', command='claude_x255_canon_shape_first pair'),
    'X259': dict(rows=R / 'x259-split-gated/panels.jsonl', module='experiments/claude_x259_split_gated.py', freeze='0a06cb167',
                 note='research/opus-results/2026-12-22-X259-split-gated.md', command='claude_x259_split_gated pair'),
    'X260': dict(rows=R / 'x260-lazy-split/panels.jsonl', module='experiments/claude_x260_lazy_split.py', freeze='ad98e86aa',
                 note='research/opus-results/2026-12-22-X260-lazy-split.md', command='claude_x260_lazy_split pair'),
}
W6 = {'X255': R / 'x255-canon-shape-first/w6/run.jsonl', 'X260': R / 'x260-lazy-split/w6/run.jsonl'}


def git(*a, cwd=None):
    return subprocess.run(['git', *a], capture_output=True, text=True, cwd=cwd)


def jl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def same(path, a, b):
    return git('diff', '--quiet', a, b, '--', path).returncode == 0


def manifests_for(s, ids, root='.'):
    """I22-08's selection rule, reimplemented: tracked run.jsonl under <set>-*, wphp (x246: enc) id list == panel ids."""
    tracked = git('ls-files', 'experiments/results/*run.jsonl', cwd=root).stdout.split()
    out = []
    for p in tracked:
        if not p.startswith(f'experiments/results/{s}-'):
            continue
        try:
            man = jl(Path(root) / p)
        except ValueError:
            continue
        if s == 'x246':
            got = {f"{r['enc']}_{r['k']}_{r['n']}": r['sha256'] for r in man if 'enc' in r and 'sha256' in r}
            n = sum('enc' in r for r in man)
        else:
            got = {r['id']: r['sha256'] for r in man if r.get('family') == 'wphp' and 'sha256' in r}
            n = sum(r.get('family') == 'wphp' for r in man)
        out.append(dict(path=p, rows=got, matches=sorted(got) == sorted(ids) and len(got) == n))
    return out


def bind(ledger_rows, root='.'):
    """per key: digest if every matching manifest agrees, else 'ambiguous' / 'unresolved'."""
    sets = defaultdict(list)
    for r in ledger_rows:
        if r['run'] == '':
            sets[r['set']].append(r['id'])
    keys, per_set = {}, {}
    for s, ids in sorted(sets.items()):
        m = [c for c in manifests_for(s, ids, root) if c['matches']]
        per_set[s] = dict(candidates=[c['path'] for c in manifests_for(s, ids, root)], matching=[c['path'] for c in m], items=len(ids))
        for i in ids:
            ds = {c['path']: c['rows'][i] for c in m}
            st = 'unresolved' if not ds else 'resolved' if len(set(ds.values())) == 1 else 'ambiguous'
            keys[f'{s}:{i}'] = dict(status=st, sha256=next(iter(ds.values())) if st == 'resolved' else None, digests=ds)
    return keys, per_set


def command_args(note, command):
    """the reproduce line of the note and the '<res>=DIR' arguments it names; '...' marks elided arguments."""
    lines = Path(note).read_text().splitlines()
    if command is None:
        return dict(line=None, line_no=None, named=[], elided=None)
    i, line = next((i, l) for i, l in enumerate(lines, 1) if command in l)
    named = re.findall(r'\b(x\d+-[\w/]+)=DIR', line)
    return dict(line=line.strip(), line_no=i, named=named, elided=' ... ' in line)


def disposable_x243(which):
    """minimal git copy; one X243 manifest's (j1 or j3) digest for one wphp key changed; this binder and I22-08 (unchanged)
    run on it."""
    res = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        files = ['experiments/claude_i22_08_x260_panel_identity.py', *CHAIN, 'experiments/claude_x260_lazy_split.py',
                 'experiments/results/x260-lazy-split/panels.jsonl', 'experiments/results/x260-lazy-split/panels.json']
        files += git('ls-files', 'experiments/results/*run.jsonl').stdout.split()
        files = [f for f in files if not f.startswith('experiments/results/') or re.match(r'experiments/results/x(195|202|211|215|225|228|237|239|240|243|246|260)-', f)]
        for f in files:
            (tmp / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, tmp / f)
        j3 = tmp / f'experiments/results/x243-heldout11/{which}/run.jsonl'
        rows = jl(j3)
        k = next(i for i, r in enumerate(rows) if r.get('family') == 'wphp')
        old = rows[k]['sha256']
        rows[k]['sha256'] = '0' * 64
        j3.write_text(''.join(json.dumps(r) + '\n' for r in rows))
        changed = f"x243:{rows[k]['id']}"
        git('init', '-q', cwd=tmp)
        git('add', '-A', cwd=tmp)
        git('-c', 'user.name=j22', '-c', 'user.email=j22@invalid', 'commit', '-qm', 'disposable', cwd=tmp)
        keys, per_set = bind(jl(tmp / 'experiments/results/x260-lazy-split/panels.jsonl'), tmp)
        env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH',)}
        p = subprocess.run([sys.executable, '-m', 'experiments.claude_i22_08_x260_panel_identity'], cwd=tmp, capture_output=True, text=True, env=env)
        idj = json.loads((tmp / 'experiments/results/i22-08-x260-panel-identity/identity.json').read_bytes()) if p.returncode == 0 else None
        x243_others = [kk for kk, v in keys.items() if kk.startswith('x243:') and kk != changed]
        res = dict(altered_manifest=which, changed_key=changed, original_digest=old, altered_digest='0' * 64,
                   this_binder=dict(status=keys[changed]['status'], digests=keys[changed]['digests'],
                                    other_x243_keys_resolved=sum(keys[kk]['status'] == 'resolved' for kk in x243_others), other_x243_keys=len(x243_others),
                                    ambiguous_keys=sorted(kk for kk, v in keys.items() if v['status'] == 'ambiguous'), matching=per_set['x243']['matching']),
                   i22_08_unchanged=None if idj is None else dict(
                       rc=p.returncode, digests_agree_across_matches=idj['manifests']['x243']['digests_agree_across_matches'],
                       unique=idj['manifests']['x243']['unique'], selected=idj['manifests']['x243']['selected'],
                       assigned=idj['keys'][changed]['sha256'], assigned_from=idj['keys'][changed]['manifest'],
                       unresolved=idj['summary']['unresolved'], manifests_ambiguous=idj['summary']['manifests_ambiguous']),
                   i22_08_rc=p.returncode, i22_08_stderr_tail=p.stderr.strip().splitlines()[-1:] if p.returncode else [])
        res['detected_by_this_binder'] = res['this_binder']['status'] == 'ambiguous' and res['this_binder']['ambiguous_keys'] == [changed]
        res['detected_by_i22_08'] = None if idj is None else (res['i22_08_unchanged']['digests_agree_across_matches'] is False)
        res['i22_08_still_assigns_a_digest'] = None if idj is None else res['i22_08_unchanged']['assigned'] is not None
        res['i22_08_assigns_the_altered_digest'] = None if idj is None else res['i22_08_unchanged']['assigned'] == '0' * 64
    return res


def main():
    i22 = json.loads((R / 'i22-08-x260-panel-identity/identity.json').read_bytes())['keys']
    out = {}
    for name, L in LEDGERS.items():
        rows = jl(L['rows'])
        fields = sorted({k for r in rows for k, v in r.items() if not isinstance(v, dict)})
        commit = git('log', '--diff-filter=A', '--format=%h', '--', str(L['rows'])).stdout.split()[-1]
        code = {f: dict(freeze_eq_ledger=same(f, L['freeze'], commit), ledger_eq_head=same(f, commit, 'HEAD')) for f in CHAIN + [L['module']]}
        keys, per_set = bind(rows)
        cmd = command_args(L['note'], L['command'])
        sets = {}
        for s, v in per_set.items():
            named = [a for a in cmd['named'] if a.split('-')[0] == s]
            anc = {}
            for m in v['matching']:
                cs = git('log', '--format=%h', '--', m).stdout.split()
                anc[m] = dict(commits=cs, ancestor_of_ledger=all(git('merge-base', '--is-ancestor', c, commit).returncode == 0 for c in cs),
                              unchanged_since=same(m, commit, 'HEAD'))
            via = ('grid command: x246-wphp-stops/run.jsonl is fixed in the X248 / X255 code' if s == 'x246' else
                   f'command names {named}' if named else 'command elided (...): bound by set prefix and id list only' if cmd['line'] else
                   'no documented command: bound by set prefix and id list only')
            sets[s] = dict(v, binding=via, command_names=[f'experiments/results/{a}/run.jsonl' for a in named],
                           command_choice_among_matching=(None if len(v['matching']) < 2 else
                                                          [f'experiments/results/{a}/run.jsonl' for a in named if f'experiments/results/{a}/run.jsonl' in v['matching']]),
                           manifest_history=anc)
        st = defaultdict(int)
        for v in keys.values():
            st[v['status']] += 1
        agree_i22 = sum(keys[k]['sha256'] == i22[k]['sha256'] for k in keys if keys[k]['status'] == 'resolved')
        out[name] = dict(rows=len(rows), receipt_fields=fields, digest_in_receipt=any('sha' in f for f in fields), identity='manifest-dependent',
                         ledger_commit=commit, freeze_commit=L['freeze'], code=code, command=cmd, note=L['note'], sets=sets, keys=dict(st),
                         agree_with_i22_08=agree_i22,
                         conditional_assertions=['pre-run sha256(<dir>/src/<id>.cnf) == manifest sha256 (X240 pair; X248 for x246): runs only without -O and only '
                                                 'for items reached; not written to the receipts',
                                                 'manifest bytes at run time = tracked bytes: holds if the working tree matched the commit (not recorded)'] +
                                                (['grid run 1: no command is documented for this log; its 90 grid ids and the x246 manifest are bound by id list only']
                                                 if L['command'] is None else []))
    w6 = {n: dict(rows=len(jl(p)), with_bytes_sha256=sum('bytes_sha256' in r for r in jl(p)), identity='direct (bytes_sha256 in every row)') for n, p in W6.items()}
    test = {f'second manifest altered (j3)': disposable_x243('j3'), 'first manifest altered (j1)': disposable_x243('j1')}
    missing = {n: [s for s, v in o['sets'].items() if not v['command_names'] and s != 'x246'] for n, o in out.items()}
    ambiguous = {n: {s: v['matching'] for s, v in o['sets'].items() if len(v['matching']) > 1} for n, o in out.items()}
    summ = dict(panel_ledgers={n: dict(rows=o['rows'], identity=o['identity'], keys=o['keys'], agree_with_i22_08=o['agree_with_i22_08'],
                                                 command=o['command']['line'], code_identical=all(all(c.values()) for c in o['code'].values()))
                                          for n, o in out.items()},
                w6_ledgers=w6, sets_without_a_command_named_manifest=missing, sets_with_several_matching_manifests=ambiguous,
                manifests_ancestor_and_unchanged=all(h['ancestor_of_ledger'] and h['unchanged_since'] for o in out.values() for v in o['sets'].values()
                                                     for h in v['manifest_history'].values()),
                disposable_x243=test)
    assert all(t['detected_by_this_binder'] for t in test.values())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'binding.json').write_text(json.dumps(dict(summary=summ, ledgers=out), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
