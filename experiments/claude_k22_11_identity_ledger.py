"""K22-11: the 270-input panel count, with direct receipt identities kept apart from inferred joins.
Every one of the 978 panel receipt rows (X255 grid run 1: 94, X255: 278, X259: 330, X260: 276) is listed with:
  digest_in_row   whether the row itself carries a 64-hex input digest (a direct identity);
  command         whether the ledger's reproduce command is documented (J22-04's quoted line) or missing (X255 grid);
  argument        how the row's set reaches its manifest: named in the command ('x195-heldout2=DIR'), elided ('...'),
                  or a path fixed in the code (x246: X248 / X255 read x246-wphp-stops/run.jsonl);
  binding         J22-04's unchanged bind(): the digest when every matching manifest (tracked <set>-*/run.jsonl with
                  the panel's id list) agrees -- resolved / ambiguous / unresolved -- and the matching manifests;
  identity        'direct' only with a digest in the row; otherwise 'inferred: <argument>' -- an inferred identity is
                  never counted as direct evidence.
Per key (set:id): its rows by ledger and trial, the inferred digest and the strongest argument class. The count:
distinct keys, distinct inferred digests, and how many rest on direct evidence.
Disposable copies (temporary git repositories holding only the panel ledgers, the manifests and J22-04): one manifest
digest changed so two matching manifests conflict (x243 j3), a manifest removed (x202), and the code-fixed x246
manifest removed; bind() is rerun on each and the count recomputed.
Output: experiments/results/k22-11-identity-ledger/ledger.json.
Run from the repository root: python3 -m experiments.claude_k22_11_identity_ledger
Written by Opus (Claude Opus 5.5) for todo.md task K22-11.
"""
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import experiments.claude_j22_04_receipt_binding as J4

OUT = Path('experiments/results/k22-11-identity-ledger')
J04 = Path('experiments/results/j22-04-receipt-binding/binding.json')
HEX = re.compile(r'^[0-9a-fA-F]{64}$')
MANIFEST_SETS = re.compile(r'experiments/results/x(195|202|211|215|225|228|237|239|240|243|246)-')


def argument_of(binding_text):
    if binding_text.startswith('command names'):
        return 'named in the command'
    if binding_text.startswith('command elided'):
        return 'elided argument'
    if binding_text.startswith('grid command'):
        return 'path fixed in the code'
    return 'unknown'


def ledger_rows(root='.'):
    rows = []
    for name, cfg in J4.LEDGERS.items():
        for n, line in enumerate((Path(root) / cfg['rows']).read_text().splitlines(), 1):
            if line.strip():
                rows.append((name, n, json.loads(line)))
    return rows


def count(root='.'):
    """bind every ledger (J22-04's bind, unchanged) and count keys and digests"""
    keys = {}
    for name, cfg in J4.LEDGERS.items():
        k, _ = J4.bind(J4.jl(Path(root) / cfg['rows']), root)
        for key, v in k.items():
            e = keys.setdefault(key, dict(status=set(), digests=set()))
            e['status'].add(v['status'])
            if v['sha256']:
                e['digests'].add(v['sha256'])
    st = Counter('resolved' if v['status'] == {'resolved'} and len(v['digests']) == 1 else
                 'unresolved' if v['status'] == {'unresolved'} else 'ambiguous' for v in keys.values())
    digests = {d for v in keys.values() if v['status'] == {'resolved'} and len(v['digests']) == 1 for d in v['digests']}
    return dict(keys=len(keys), by_status=dict(sorted(st.items())), distinct_inferred_digests=len(digests),
                not_resolved=sorted(k for k, v in keys.items() if not (v['status'] == {'resolved'} and len(v['digests']) == 1)))


def main():
    j04 = json.loads(J04.read_bytes())['ledgers']
    rows = ledger_rows()
    assert len(rows) == 978 and Counter(r[0] for r in rows) == {'X255 grid': 94, 'X255': 278, 'X259': 330, 'X260': 276}
    binds = {name: J4.bind(J4.jl(cfg['rows']))[0] for name, cfg in J4.LEDGERS.items()}
    out = []
    for name, n, r in rows:
        key = f"{r['set']}:{r['id']}"
        b = binds[name][key]
        direct = [k for k, v in r.items() if isinstance(v, str) and HEX.match(v)] + \
                 [f'{k}.{kk}' for k, v in r.items() if isinstance(v, dict) for kk, vv in v.items() if isinstance(vv, str) and HEX.match(vv)]
        arg = argument_of(j04[name]['sets'][r['set']]['binding'])
        out.append(dict(ledger=name, line=n, key=key, set=r['set'], id=r['id'], trial=r['run'] or 'first',
                        digest_in_row=direct, command='documented' if j04[name]['command']['line'] else 'missing',
                        command_line_no=j04[name]['command']['line_no'], argument=arg,
                        binding=b['status'], inferred_sha256=b['sha256'], matching_manifests=sorted(b['digests']),
                        identity='direct' if direct else f'inferred: {arg}' + (' (command missing)' if not j04[name]['command']['line'] else '')))
    per_key = {}
    for x in out:
        e = per_key.setdefault(x['key'], dict(rows=[], identities=set(), inferred=set(), arguments=set(), bindings=set()))
        e['rows'].append(f"{x['ledger']}:{x['line']} ({x['trial']})")
        e['identities'].add(x['identity'])
        e['arguments'].add(x['argument'])
        e['bindings'].add(x['binding'])
        if x['inferred_sha256']:
            e['inferred'].add(x['inferred_sha256'])
    keys = {k: dict(rows=v['rows'], n_rows=len(v['rows']), identities=sorted(v['identities']), arguments=sorted(v['arguments']),
                    bindings=sorted(v['bindings']), inferred_sha256=sorted(v['inferred']),
                    direct=any(i == 'direct' for i in v['identities'])) for k, v in sorted(per_key.items())}
    base = count()
    tests = {}
    tracked = subprocess.run(['git', 'ls-files', 'experiments/results/*run.jsonl'], capture_output=True, text=True, check=True).stdout.split()
    files = ['experiments/claude_j22_04_receipt_binding.py', *[str(c['rows']) for c in J4.LEDGERS.values()],
             *[p for p in tracked if MANIFEST_SETS.match(p)]]
    for name, change in (('conflicting manifest: x243 j3 digest of one key changed', ('alter', 'experiments/results/x243-heldout11/j3/run.jsonl')),
                         ('absent manifest: x202 removed', ('remove', 'experiments/results/x202-heldout3/run.jsonl')),
                         ('absent manifest: the code-fixed x246 manifest removed', ('remove', 'experiments/results/x246-wphp-stops/run.jsonl'))):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for f in files:
                (tmp / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, tmp / f)
            kind, path = change
            target = tmp / path
            assert target.exists(), path
            if kind == 'remove':
                target.unlink()
            else:
                rs = J4.jl(target)
                k = next(i for i, x in enumerate(rs) if x.get('family') == 'wphp')
                rs[k]['sha256'] = '0' * 64
                target.write_text(''.join(json.dumps(x) + '\n' for x in rs))
            J4.git('init', '-q', cwd=tmp)
            J4.git('add', '-A', cwd=tmp)
            J4.git('-c', 'user.name=k22', '-c', 'user.email=k22@invalid', 'commit', '-qm', 'disposable', cwd=tmp)
            assert len(ledger_rows(tmp)) == 978
            c = count(tmp)
            tests[name] = dict(c, not_resolved=c['not_resolved'][:20], n_not_resolved=len(c['not_resolved']), rows_preserved=978,
                               counted_as_270=c['distinct_inferred_digests'] == 270)
    summ = dict(rows=len(out), rows_by_ledger=dict(Counter(x['ledger'] for x in out)),
                rows_with_digest=sum(bool(x['digest_in_row']) for x in out),
                rows_by_identity=dict(Counter(x['identity'] for x in out)),
                rows_by_binding=dict(Counter(x['binding'] for x in out)),
                keys=len(keys), keys_direct=sum(v['direct'] for v in keys.values()),
                keys_by_argument=dict(Counter(' + '.join(v['arguments']) for v in keys.values())),
                keys_with_several_matching_manifests=sorted(k for k, v in keys.items() if any(len(x['matching_manifests']) > 1 for x in out if x['key'] == k)),
                count=base, count_rests_on='inferred joins only: 0 of the panel inputs has a direct receipt identity',
                tests={k: dict(by_status=v['by_status'], distinct_inferred_digests=v['distinct_inferred_digests'], n_not_resolved=v['n_not_resolved'])
                       for k, v in tests.items()})
    assert base['keys'] == 270 and base['distinct_inferred_digests'] == 270
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'ledger.json').write_text(json.dumps(dict(summary=summ, tests=tests, keys=keys, rows=out), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
