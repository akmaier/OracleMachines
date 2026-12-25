"""G26-06: the two recovery cases with mixed outcomes, 02582 and random3__200_12.
Each has one omission with a replacement and one without (F25-05 lines 147/148 and 302/303). For both originals, both
collections (compact 43 deposits, complete 45 files) and every file that holds any role of any accepted answer:
  outcome   the file is omitted and the remaining holders are read from the Dec 25 morning copy index (its audit.py
            run unchanged, stdout equal to its pin): chosen set survives, another answer survives, or nothing;
  locations every holder member of every role digest of every accepted answer, read from its file and rehashed
            (stored size and sha256 = E25-01's members.tsv where it indexes the file; content = the digest);
  receipts  the affected roles are checked against the existing receipts: the Dec 23 noon replay (02582 selected),
            the Dec 24 noon extra checks (02582 Dec 14 certificate), the Dec 16 proof audit (random3__200_12) and the
            midnight replay rows of the two recovered lines; F25-05's lines equal the recomputed outcomes.
A table copy in which the two omissions of an original are collapsed into one row per input ID is then checked, on
disposable copies, both by this module's (id, omitted) comparison and by G26-02's link check (module pinned).
Outputs: experiments/results/g26-06-mixed-cases/{locations.tsv, mixed_cases.json}
Run from the repository root: python3 -B -m experiments.claude_g26_06_mixed_cases
Written by Opus (Claude Opus 5.5) for todo.md task G26-06.
"""
from collections import Counter, defaultdict
import contextlib
import csv
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tarfile
import tempfile

R = Path('experiments/results')
OUT = R / 'g26-06-mixed-cases'
PINS = {'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'e25-01-backup-index/deposits.tsv': 'd3aab72afce415fc1dcda1f47379a6d9f601abf342d4e3aa10635fce8c9fdf82',
        'e25-01-backup-index/members.tsv': '9ea227530fc054add161b22e2a8758324b04fbf0a2bff939d85e6d574e55e483',
        'f25-05-recovery-locations/locations.tsv': '61aaa8406521e3c55974a8de7dd2ff30f3e1d8a3fc95db742d881db50c155b01',
        'cnf-opus-dec25-morning-review/audit.py': 'c2c0a0b6a6ddcc9173ce205889e3cc16f1333e20d52ff4df8ea7e3966943d770',
        'cnf-opus-dec25-morning-review/audit.json': '0606b3885fadbd470e862bbffcf0fdd932384edbff54389b97990a59699ab111',
        'cnf-opus-dec23-noon-review/replay.json': '9bf9c56cde0ee556bb7c96faebd497a7224dc5cfebdc3f8b8d174bc8b0165b10',
        'cnf-opus-dec24-noon-review/extra.json': 'eaa4888b4ac3bcce80fce6e2d054d5bef4968d775ea22c96534253473a699574',
        'cnf-opus-dec16-noon/proof-audit.jsonl': '77f95361f69e1fdc68c1e1a41f26cb3a5998fe68149f85232781b5fd7c285379',
        'cnf-opus-dec26-midnight-review/replay.json': 'b9206470f05156841828f87cfcb8866dba8e3bc5670bf0470eb1aae5752f96e7'}
G26_02 = ('experiments/claude_g26_02_replay_links.py', 'a7f01fe3c66f63d74292fd2765ffff27708be274e9780750137959126918019a')
ORIGINALS = ['02582', 'random3__200_12']
TABLE = ['id', 'verdict', 'omitted', 'outcome', 'set', 'receipt', 'roles']


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def tsv(p):
    return list(csv.DictReader(io.StringIO(pinned(p).decode()), delimiter='\t'))


def morning():
    pinned('cnf-opus-dec25-morning-review/audit.py')
    with contextlib.redirect_stdout(io.StringIO()) as out:
        ns = runpy.run_path(str(R / 'cnf-opus-dec25-morning-review/audit.py'))
    assert out.getvalue().encode() == pinned('cnf-opus-dec25-morning-review/audit.json')
    return ns


def members(f, cache={}):
    if f not in cache:
        p = R / f
        if p.name.endswith('.tar.gz'):
            with tarfile.open(p, 'r|*') as t:
                cache[f] = {i.name: t.extractfile(i).read() for i in t if i.isfile()}
        else:
            cache[f] = {'-': p.read_bytes()}
    return cache[f]


def decode(b):
    return gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b


def outcomes(ident, h, chosen, answers, copies, coll):
    """(omitted file -> outcome) for every file of coll that holds a role of an answer of h."""
    files = sorted({f for s in answers[h] for _, d in s for f in copies[d] & coll})
    res = {}
    for f in files:
        present = lambda d: bool(copies[d] & (coll - {f}))
        surviving = [s for s in answers[h] if all(present(d) for _, d in s)]
        res[f] = ('chosen set survives' if chosen in surviving else
                  'another answer survives' if surviving else 'no answer survives')
    return res


def check_table(text, expect):
    """This module's comparison: every (id, omitted) of the mixed originals with its F25-05 outcome."""
    errors = []
    lines = [dict(zip(TABLE, l.split('\t'))) for l in text.split('\n')[1:] if l]
    got = defaultdict(list)
    for r in lines:
        if r['id'] in ORIGINALS:
            got[r['id']].append((r['omitted'], r['outcome']))
    for ident, want in expect.items():
        g = got.get(ident, [])
        if len(g) != len(want):
            errors.append(f'{ident}: {len(g)} rows, expected {len(want)} (one per omission)')
        for om, oc in sorted(want.items()):
            have = [o for f, o in g if f == om]
            if have != [oc]:
                errors.append(f'{ident}: omission {om} has {have or "no row"}, expected {oc!r}')
    return errors


def g26_02(directory):
    p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_g26_02_replay_links', '--check',
                        str(directory)], capture_output=True, text=True)
    assert not p.stderr, p.stderr
    return dict(rc=p.returncode, output=p.stdout.strip().splitlines())


def collapse(name, table_text, replay):
    """A table copy with the two omissions of an original collapsed into one row; receipts renumbered to it."""
    lines = table_text.split('\n')
    replay = json.loads(json.dumps(replay))
    keep, drop = {'02582: keep the recovered row (148), drop 147': (148, 147),
                  '02582: keep the unrecovered row (147), drop 148': (147, 148),
                  'random3__200_12: keep the recovered row (302), drop 303': (302, 303),
                  'random3__200_12: keep the unrecovered row (303), drop 302': (303, 302)}.get(name, (None, None))
    if name.startswith('02582: one row with both omissions'):
        a, b = lines[146].split('\t'), lines[147].split('\t')
        a_om, b_om = a[2], b[2]
        b[2] = a_om + ';' + b_om
        lines[147] = '\t'.join(b)
        drop = 147
    elif drop is None:
        assert name == 'unchanged'
    if drop is not None:
        del lines[drop - 1]
        rs = [r for r in replay['receipts'] if r['line'] != drop]
        for r in rs:
            if r['line'] > drop:
                r['line'] -= 1
        replay['receipts'] = rs
    text = '\n'.join(lines)
    rs = replay['receipts']
    replay.update(checked=len(rs), originals=len({r['id'] for r in rs}),
                  results=dict(Counter(f"{r['evidence']} {r['verdict']}" for r in rs)),
                  verifiers=dict(Counter(r['verifier'] for r in rs)),
                  locations_tsv=sha256(text.encode()).hexdigest())
    return text, json.dumps(replay, indent=2, sort_keys=True) + '\n'


CONTROLS = ['unchanged', '02582: keep the recovered row (148), drop 147', '02582: keep the unrecovered row (147), drop 148',
            'random3__200_12: keep the recovered row (302), drop 303',
            'random3__200_12: keep the unrecovered row (303), drop 302',
            '02582: one row with both omissions (148 omitted = both files), 147 dropped']


def main():
    assert sha256(Path(G26_02[0]).read_bytes()).hexdigest() == G26_02[1]
    am = morning()
    answers, copies, timed = am['answers'], am['copies'], am['clock']
    manifest = {m['id']: m for m in json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']}
    small = {str(Path(d['path']).relative_to(R)) for d in tsv('e25-01-backup-index/deposits.tsv')}
    full = {str(p.relative_to(R)) for p in am['paths']}
    colls = {'43': small, '45': full}
    index = {(str(Path(r['deposit']).relative_to(R)), r['member']): r for r in tsv('e25-01-backup-index/members.tsv')}
    table_b = pinned('f25-05-recovery-locations/locations.tsv')
    table = {n: dict(zip(TABLE, l.split('\t'))) for n, l in enumerate(table_b.decode().split('\n')[1:], 2) if l}
    noon = json.loads(pinned('cnf-opus-dec23-noon-review/replay.json'))['records']
    extra = json.loads(pinned('cnf-opus-dec24-noon-review/extra.json'))
    proofs = [json.loads(x) for x in pinned('cnf-opus-dec16-noon/proof-audit.jsonl').splitlines()]
    mid = {r['line']: r for r in json.loads(pinned('cnf-opus-dec26-midnight-review/replay.json'))['receipts']}

    per, loc_rows, expect = {}, [], {}
    for ident in ORIGINALS:
        m = manifest[ident]
        h = m['source']
        chosen = tuple(sorted((k, v['sha256']) for k, v in m['set']['roles'].items()))
        sets = sorted(answers[h])
        assert chosen in sets
        # every holder member of every role digest, read and rehashed
        locations = {}
        for d in sorted({d for s in sets for _, d in s}):
            locs = []
            for f in sorted(copies[d] & full):
                for name, b in sorted(members(f).items()):
                    if sha256(decode(b)).hexdigest() != d:
                        continue
                    pin = index.get((f, name))
                    if f in small:
                        assert pin and int(pin['stored_bytes']) == len(b) and \
                            pin['stored_sha256'] == sha256(b).hexdigest() and pin['content_sha256'] == d
                    locs.append(dict(file=f, member=name, stored_bytes=len(b), stored_sha256=sha256(b).hexdigest(),
                                     decoded_bytes=len(decode(b)), in_43=f in small))
            assert {x['file'] for x in locs} == copies[d] & full
            locations[d] = locs
        roles = {d: r for s in sets for r, d in s}
        for d, locs in locations.items():
            for x in locs:
                loc_rows.append(dict(id=ident, role=roles[d], digest=d,
                                     answers='+'.join(('chosen' if s == chosen else 'alternate')
                                                      for s in sets if d in dict(s).values()), **x))
        res = {c: outcomes(ident, h, chosen, answers, copies, coll) for c, coll in colls.items()}
        # F25-05's lines are the manifest-location omissions (43): the recovered and the unrecovered one
        lines = {n: r for n, r in table.items() if r['id'] == ident}
        assert len(lines) == 2
        word = {'another copy': 'chosen set survives', 'another answer': 'another answer survives',
                'no replacement': 'no answer survives'}
        expect[ident] = {}
        for n, r in lines.items():
            om = str(Path(r['omitted']).relative_to(R))
            assert res['43'][om] == word[r['outcome']], (ident, n)
            expect[ident][r['omitted']] = r['outcome']
        kinds = sorted(r['outcome'] for r in lines.values())
        assert 'no replacement' in kinds and len(set(kinds)) == 2
        # receipts for the affected roles
        receipts = {}
        if ident == '02582':
            sel = noon[h]
            assert sel['hashes'] == dict(chosen) and sel['verifier'] == 'verify_certificate_v11.py'
            alt = extra[6]
            alt_set = next(s for s in sets if s != chosen)
            assert alt['hashes'] == dict(alt_set) and alt['label'] == 'UNSAT'
            receipts = {'chosen': dict(link=f"cnf-opus-dec23-noon-review/replay.json $.records['{h}']",
                                       run=sel['run'], call=sel['call'], verifier=sel['verifier']),
                        'alternate': dict(link='cnf-opus-dec24-noon-review/extra.json $[6]', run=alt['run'],
                                          call=alt['call'], verifier=alt['verifier'])}
        else:
            assert len(sets) == 1
            pa = proofs[3]
            assert pa['id'] == ident and {'cnf': pa['sha256'], 'rup': pa['proof_sha256']} == dict(chosen)
            assert pa['checked'] is True
            receipts = {'chosen': dict(link='cnf-opus-dec16-noon/proof-audit.jsonl line 4', checked=True,
                                       verifier=m['set']['verifier'])}
        recovered = [n for n, r in lines.items() if r['outcome'] != 'no replacement']
        (rn,) = recovered
        mr = mid[rn]
        assert mr['id'] == ident and mr['result'] == 'accepted' and mr['evidence'] == table[rn]['set']
        receipts['midnight_replay'] = dict(link=f'cnf-opus-dec26-midnight-review/replay.json receipt line {rn}',
                                           verifier=mr['verifier'], evidence=mr['evidence'], result=mr['result'])
        # the recovered line's role locations: the exact members, none in the omitted file
        rec_locs = {}
        for loc in table[rn]['roles'].split(' '):
            role, rest = loc.split('=', 1)
            d, ref = rest.split('@', 1)
            f, mem = ref.split('!', 1)
            f = str(Path(f).relative_to(R))
            assert any(x['file'] == f and x['member'] == mem for x in locations[d])
            assert f != str(Path(table[rn]['omitted']).relative_to(R))
            rec_locs[role] = dict(digest=d, file=f, member=mem)
        per[ident] = dict(
            verdict=m['verdict'], source=h, timed=bool(timed.get(h)),
            answers=[dict(kind='chosen' if s == chosen else 'alternate', roles=dict(s)) for s in sets],
            f25_05_lines={n: dict(omitted=r['omitted'], outcome=r['outcome'], set=r['set'], receipt=r['receipt'])
                          for n, r in sorted(lines.items())},
            recovered_line=rn, recovered_roles_read_from=rec_locs,
            outcomes=res, receipts=receipts,
            holders={c: {f'{roles[d]} {d}': sorted(copies[d] & coll) for d in {d for s in sets for _, d in s}}
                     for c, coll in colls.items()})

    # controls: the two omissions of an original collapsed into one row per input ID
    replay = json.loads(pinned('cnf-opus-dec26-midnight-review/replay.json'))
    text = table_b.decode()
    assert not check_table(text, expect)
    results = []
    for name in CONTROLS:
        t, r = collapse(name, text, replay)
        tmp = Path(tempfile.mkdtemp(prefix='g26-06-'))
        try:
            (tmp / 'locations.tsv').write_text(t)
            (tmp / 'replay.json').write_text(r)
            other = g26_02(tmp)
        finally:
            shutil.rmtree(tmp)
        mine = check_table(t, expect)
        if name == 'unchanged':
            assert not mine and other == dict(rc=0, output=['OK'])
        else:
            assert mine and other['rc'] == 1, name
        semantic = [e for e in other['output'] if e != 'locations.tsv differs from the reviewed F25-05 output']
        assert name == 'unchanged' or semantic
        results.append(dict(case=name, this_check=mine or ['OK'], g26_02=other))
    assert sha256((R / 'f25-05-recovery-locations/locations.tsv').read_bytes()).hexdigest() == \
        PINS['f25-05-recovery-locations/locations.tsv']

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'locations.tsv').open('w', newline='') as f:
        w = csv.DictWriter(f, list(loc_rows[0]), delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(loc_rows)
    out = dict(task='G26-06', inputs=PINS, module=dict(zip(('path', 'sha256'), G26_02)), originals=per,
               controls=results)
    (OUT / 'mixed_cases.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    for i, p in per.items():
        print(i, json.dumps(p['outcomes'], indent=1))
    for r in results:
        print(r['case'], '|', r['this_check'][:2], '|', r['g26_02']['rc'], r['g26_02']['output'][:3])


if __name__ == '__main__':
    main()
