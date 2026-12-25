"""D25-03: the originals whose answer survives every single omission inside the 41-deposit export.
The noon review found two selected sets (02894, 4779d39ea2f2b052) that survive every single-file omission of the
export, and two more originals (992c071e4b8fe218, a2e7b37318bada8d) that survive only when another checked set may
stand in. For each of the four this script
  copies     lists every copy, in the 41 export deposits, of every role of every checked set, reading each member and
             checking its stored bytes against the role digest;
  replays    with the unchanged checker the receipts used, in a temporary directory:
               02894, 4779d39ea2f2b052   the selected set, from the copy that is not the manifest's location;
               992c071e…, a2e7b373…      for each deposit holding one of its roles, the omission of that deposit and a
                                         checked set rebuilt only from the remaining deposits;
  omissions  counts, for every one of the 41 single omissions, the checked sets still complete by content, so that a
             counterexample (an omission leaving no set) would be found;
  controls   the D21-01 alternative certificate of 992c071e… with the cnf of a2e7b373… (swapped source), and the same
             set without its proof file (absent role).
No producer or solver is run; nothing is written outside a temporary directory except this task's output.
Output: experiments/results/d25-03-surviving-sets/surviving.json
Run from the repository root: python3 -m experiments.claude_d25_03_surviving_sets
Written by Opus (Claude Opus 5.5) for todo.md task D25-03.
"""
from collections import defaultdict
from contextlib import redirect_stdout
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tarfile
import tempfile

R = Path('experiments/results')
OUT = R / 'd25-03-surviving-sets'
MORNING = R / 'cnf-opus-dec25-morning-review'
PINS = {'cnf-opus-dec25-morning-review/audit.py': 'c2c0a0b6a6ddcc9173ce205889e3cc16f1333e20d52ff4df8ea7e3966943d770',
        'cnf-opus-dec25-morning-review/audit.json': '0606b3885fadbd470e862bbffcf0fdd932384edbff54389b97990a59699ab111',
        'cnf-opus-dec25-early-review/audit.json': '48751580c9e983c6482b01a4b9de22b80b41e8914d50cd68e6d7b11638f086b6',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'd25-01-backup-coverage/coverage.json': '19bdcc5e663388e788b9ca38433b0242e1aed45385308df92a6c7eab07aa8de1'}
SELECTED = ['02894', '4779d39ea2f2b052']
ALTERNATIVE = ['992c071e4b8fe218', 'a2e7b37318bada8d']


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def body(b):
    return gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b


def read_member(deposit, member):
    p = R / deposit
    if member is None:
        return p.read_bytes()
    with tarfile.open(p) as t:
        return t.extractfile(member).read()


def check(verdict, verifier, roles):
    """run verifier/<name> as the receipts did: w.cnf, w.<witness>, and the proof under the name the certificate gives"""
    witness = 'model.json' if verdict == 'SAT' else 'cert.json'
    with tempfile.TemporaryDirectory() as tmp:
        for k, b in roles.items():
            if k == 'rup':
                name = json.loads(roles['cert.json'])['proof']
            else:
                name = 'w.' + k
            (Path(tmp) / name).write_bytes(b)
        p = subprocess.run([sys.executable, '-I', str(Path.cwd() / 'verifier' / verifier), 'w.' + witness],
                           cwd=tmp, capture_output=True, text=True, timeout=600)
    out = (p.stdout + p.stderr).strip()
    ok = p.returncode == 0 and (out == 'ACCEPT' or '"failed": 0}' in out.replace('"failed":0}', '"failed": 0}'))
    last = re.sub(r'"cpu": [0-9.]+', '"cpu": "(not kept)"', out.splitlines()[-1] if out else '')[:160]
    if ok:
        res = 'accepted'
    elif 'FileNotFoundError' in out or 'No such file' in out:
        res = 'unavailable'
    else:
        res = 'not accepted'
    return dict(result=res, rc=p.returncode, output=last)


def main():
    pinned('cnf-opus-dec25-morning-review/audit.py')
    s = io.StringIO()
    with redirect_stdout(s):
        morning = runpy.run_path(str(MORNING / 'audit.py'))
    assert s.getvalue().encode() == pinned('cnf-opus-dec25-morning-review/audit.json')
    manifest = {e['id']: e for e in json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']}
    cov = json.loads(pinned('d25-01-backup-coverage/coverage.json'))
    exp = cov['surviving_every_single_omission']['export']
    assert exp['selected_ids'] == SELECTED and exp['any_checked_ids'] == sorted(SELECTED + ALTERNATIVE)
    alternatives = {a['id']: a for a in json.loads(pinned('cnf-opus-dec25-early-review/audit.json'))['checked_alternatives']}
    export = sorted({str(Path(x['deposit']).relative_to(R)) for e in manifest.values() for x in e['set']['roles'].values()})
    assert len(export) == 41

    def copies(d):
        """(deposit, member) holding digest d inside the export, each re-read and checked"""
        out = []
        for path, member in sorted(morning['members'][d], key=str):
            dep = str(Path(path).relative_to(R))
            if dep in export:
                b = read_member(dep, member)
                assert sha256(body(b)).hexdigest() == d
                out.append(dict(deposit=dep, member=member, stored_gzip=b.startswith(b'\x1f\x8b')))
        return out

    def verifier_of(e, key):
        sel = tuple(sorted((k, x['sha256']) for k, x in e['set']['roles'].items()))
        if key == sel:
            return Path(e['set']['verifier']).name, 'C25-07 manifest (selected set)'
        a = alternatives.get(e['id'])
        if a and tuple(sorted(a['checked']['hashes'].items())) == key:
            return a['checked']['verifier'], 'Dec 25 early review checked_alternatives'
        return None, 'other checked set (not replayed here)'

    result = {}
    for rid in SELECTED + ALTERNATIVE:
        e = manifest[rid]
        h = e['source']
        sets = sorted(morning['answers'][h])
        sel = tuple(sorted((k, x['sha256']) for k, x in e['set']['roles'].items()))
        assert sel in sets
        listing = []
        for key in sets:
            v, src = verifier_of(e, key)
            listing.append(dict(selected=key == sel, verifier=v, verifier_source=src,
                                roles={k: dict(sha256=d, copies=copies(d)) for k, d in key}))
        holders = sorted({c['deposit'] for s_ in listing for r in s_['roles'].values() for c in r['copies']})

        # every single omission of the export: sets still complete by content
        def complete(key, files):
            return all(any(c['deposit'] in files for c in copies_of[d]) for _, d in key)
        copies_of = {d: c for s_ in listing for d, c in ((r['sha256'], r['copies']) for r in s_['roles'].values())}
        omissions = {}
        for f in export:
            rest = set(export) - {f}
            left = [i for i, key in enumerate(sets) if complete(key, rest)]
            omissions[f] = left
        assert all(omissions.values()), 'counterexample: an omission leaves no checked set'
        sel_i = sets.index(sel)
        sel_survives = all(sel_i in v for v in omissions.values())
        assert sel_survives == (rid in SELECTED)

        # replays
        replays = []
        if rid in SELECTED:
            sel_loc = {k: (str(Path(x['deposit']).relative_to(R)), x['member']) for k, x in e['set']['roles'].items()}
            for k, d in sel:
                other = [c for c in copies_of[d] if (c['deposit'], c['member']) != sel_loc[k]]
                assert other, (rid, k)
            for label, pick in (('other copy', lambda k, cs: next(c for c in cs if (c['deposit'], c['member']) != sel_loc[k])),
                                ('manifest location', lambda k, cs: next(c for c in cs if (c['deposit'], c['member']) == sel_loc[k]))):
                src = {k: pick(k, copies_of[d]) for k, d in sel}
                roles = {k: body(read_member(c['deposit'], c['member'])) for k, c in src.items()}
                res = check(e['verdict'], Path(e['set']['verifier']).name, roles)
                assert res['result'] == 'accepted', res
                replays.append(dict(copy=label, set='selected', read_from={k: f"{c['deposit']}!{c['member']}" for k, c in src.items()},
                                    verifier=e['set']['verifier'], **res))
        else:
            for f in holders:
                rest = set(export) - {f}
                left = [i for i in omissions[f] if listing[i]['verifier']]
                assert left, (rid, f)
                i = left[0]
                key = sets[i]
                src = {k: next(c for c in copies_of[d] if c['deposit'] in rest) for k, d in key}
                roles = {k: body(read_member(c['deposit'], c['member'])) for k, c in src.items()}
                res = check(e['verdict'], listing[i]['verifier'], roles)
                assert res['result'] == 'accepted', res
                replays.append(dict(omitted=f, set='selected' if key == sel else 'alternative',
                                    certificate=dict(key)['cert.json'], verifier='verifier/' + listing[i]['verifier'],
                                    read_from={k: f"{c['deposit']}!{c['member']}" for k, c in src.items()}, **res))
        result[rid] = dict(
            source=h, verdict=e['verdict'], checked_sets=len(sets), deposits_holding_a_role=holders,
            selected_survives_every_single_omission=sel_survives,
            sets_left_by_omission={f: len(v) for f, v in omissions.items() if f in holders},
            smallest_sets_left_by_any_single_omission=min(len(v) for v in omissions.values()),
            sets=listing, replays=replays)

    # controls on the D21-01 alternative of 992c071e…
    a = alternatives['992c071e4b8fe218']['checked']
    other = alternatives['a2e7b37318bada8d']['checked']['hashes']['cnf']
    loc = {d: c for r in result['992c071e4b8fe218']['sets'] for x in r['roles'].values() for d, c in [(x['sha256'], x['copies'])]}
    loc[other] = next(x['copies'] for r in result['a2e7b37318bada8d']['sets'] for k, x in r['roles'].items() if k == 'cnf')
    d2101 = 'd21-01-deposit/objects.tar.gz'

    def from_d2101(d):
        c = next(c for c in loc[d] if c['deposit'] == d2101)
        return body(read_member(c['deposit'], c['member']))
    roles = {k: from_d2101(d) for k, d in a['hashes'].items()}
    controls = {
        'swapped source: 992c071e… D21-01 certificate with the cnf of a2e7b373…':
            check('UNSAT', a['verifier'], dict(roles, cnf=from_d2101(other))),
        'absent role: 992c071e… D21-01 set without its proof file':
            check('UNSAT', a['verifier'], {k: v for k, v in roles.items() if k != 'rup'}),
    }
    assert all(v['result'] != 'accepted' for v in controls.values()), controls
    out = dict(task='D25-03', inputs={p: PINS[p] for p in sorted(PINS)}, export_deposits=len(export),
               originals=result, controls=controls)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'surviving.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    for rid, r in result.items():
        print(rid, r['verdict'], r['checked_sets'], r['deposits_holding_a_role'], r['selected_survives_every_single_omission'],
              r['sets_left_by_omission'], [(x.get('copy') or x.get('omitted'), x['set'], x['result']) for x in r['replays']])
    print(json.dumps(controls, indent=1))


if __name__ == '__main__':
    main()
