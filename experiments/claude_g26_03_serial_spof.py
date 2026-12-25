"""G26-03: the single points of failure for the 16 serial originals.
The 16 originals whose chosen call has a serial (unpooled) checker reading are taken from the reviewed F25-08
companion. For each of them, each collection (the compact 43-deposit option and the complete 45-file archive) and each
file of that collection, the file is omitted and the remaining holders are read from the Dec 25 morning review's copy
index (its audit.py run unchanged, stdout equal to its pin; the same index the midnight review uses):
  critical   the omission removes the chosen (selected) set: some role of it has no other holder;
  outcome    lost (no checked answer survives), verdict only (another checked answer survives, none of them timed),
             or timed alternate (another qualifying timed set survives);
  roles      the chosen roles held by no other file, with every member of the omitted file that holds them: member
             name, stored bytes and decoded bytes, read from the file and rehashed (stored digest = E25-01's
             members.tsv where it indexes the file; content digest = the role digest).
The per-original results are checked against the midnight audit (at risk 13, verdict survivors 3, the two that need a
certificate after losing K20-21, the one surviving timed set 4779d39ea2f2b052) and the loss pairs against F25-07.
Totals are given separately for SAT and UNSAT.
Outputs: experiments/results/g26-03-serial-spof/{critical.tsv, serial_spof.json}
Run from the repository root: python3 -B -m experiments.claude_g26_03_serial_spof
Written by Opus (Claude Opus 5.5) for todo.md task G26-03.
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
import tarfile

R = Path('experiments/results')
OUT = R / 'g26-03-serial-spof'
PINS = {'f25-08-companion/companion.csv': '1f4c207368c9c15e6da95316fc72e47182a79d16c8304993a1b8c3a7b3276cb4',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'e25-01-backup-index/deposits.tsv': 'd3aab72afce415fc1dcda1f47379a6d9f601abf342d4e3aa10635fce8c9fdf82',
        'e25-01-backup-index/members.tsv': '9ea227530fc054add161b22e2a8758324b04fbf0a2bff939d85e6d574e55e483',
        'cnf-opus-dec25-morning-review/audit.py': 'c2c0a0b6a6ddcc9173ce205889e3cc16f1333e20d52ff4df8ea7e3966943d770',
        'cnf-opus-dec25-morning-review/audit.json': '0606b3885fadbd470e862bbffcf0fdd932384edbff54389b97990a59699ab111',
        'cnf-opus-dec26-midnight-review/audit.json': '7812a7665c5e8a11aeea7e0775d660cedd36fbfbd55f40b47e400eb19358663e',
        'f25-07-option-vs-archive/loss_pairs.tsv': '0ac2765e07950b0f1dfef7b2afaddfca71cbd1f8e037def61d6257c8c625c62f'}
COLLECTIONS = ('43', '45')


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def rows(p, delimiter):
    return list(csv.DictReader(io.StringIO(pinned(p).decode()), delimiter=delimiter))


def morning():
    d = R / 'cnf-opus-dec25-morning-review'
    pinned('cnf-opus-dec25-morning-review/audit.py')
    with contextlib.redirect_stdout(io.StringIO()) as out:
        ns = runpy.run_path(str(d / 'audit.py'))
    assert out.getvalue().encode() == pinned('cnf-opus-dec25-morning-review/audit.json')
    return ns


class Members:
    """Every member of a file, read once: name -> stored bytes."""
    def __init__(self):
        self.cache = {}

    def __call__(self, f):
        if f not in self.cache:
            p = R / f
            if p.name.endswith('.tar.gz'):
                with tarfile.open(p, 'r|*') as t:
                    self.cache[f] = {i.name: t.extractfile(i).read() for i in t if i.isfile()}
            else:
                self.cache[f] = {'-': p.read_bytes()}
        return self.cache[f]


def decode(b):
    return gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b


def main():
    am = morning()
    answers, timed, copies = am['answers'], am['clock'], am['copies']
    manifest = {m['source']: m for m in json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']}
    companion = rows('f25-08-companion/companion.csv', ',')
    serial = {r['source']: r for r in companion if r['pooled'].startswith('serial')}
    assert len(companion) == 215 and len(serial) == 16
    small = {str(Path(d['path']).relative_to(R)) for d in rows('e25-01-backup-index/deposits.tsv', '\t')}
    full = {str(p.relative_to(R)) for p in am['paths']}
    assert len(small) == 43 and len(full) == 45 and small < full
    collections = {'43': small, '45': full}
    index = defaultdict(list)
    for r in rows('e25-01-backup-index/members.tsv', '\t'):
        index[str(Path(r['deposit']).relative_to(R))].append(r)
    members = Members()

    table, per = [], {}
    for h, c in sorted(serial.items(), key=lambda x: x[1]['id']):
        m = manifest[h]
        assert m['id'] == c['id'] and m['verdict'] == c['verdict']
        chosen = tuple(sorted((k, v['sha256']) for k, v in m['set']['roles'].items()))
        assert chosen in timed[h] and chosen in answers[h]
        result = {}
        for name, coll in collections.items():
            holders = {d: copies[d] & coll for _, d in chosen}
            assert all(holders.values()), (c['id'], name)
            crit = []
            for f in sorted(coll):
                present = lambda d: bool(copies[d] & (coll - {f}))
                if all(present(d) for _, d in chosen):
                    continue
                surviving = {s for s in answers[h] if all(present(d) for _, d in s)}
                outcome = ('timed alternate' if surviving & timed[h] else 'verdict only' if surviving else 'lost')
                lost = [(role, d) for role, d in chosen if not present(d)]
                assert all(holders[d] == {f} for _, d in lost)
                held = []
                for role, d in lost:
                    found = [(mem, b) for mem, b in members(f).items() if sha256(decode(b)).hexdigest() == d]
                    assert found, (f, role)
                    for mem, b in sorted(found):
                        pin = [r for r in index.get(f, []) if r['member'] == mem]
                        if f in small:
                            assert len(pin) == 1 and int(pin[0]['stored_bytes']) == len(b) and \
                                pin[0]['stored_sha256'] == sha256(b).hexdigest() and pin[0]['content_sha256'] == d
                        else:
                            assert not pin
                        held.append(dict(role=role, digest=d, member=mem, stored_bytes=len(b),
                                         decoded_bytes=len(decode(b)), indexed_in_members_tsv=bool(pin)))
                crit.append(dict(file=f, outcome=outcome,
                                 surviving_answers=sorted('+'.join(f'{k}={v[:16]}' for k, v in s) for s in surviving),
                                 roles=held))
            result[name] = dict(
                critical=crit, holders={role: sorted(holders[d]) for role, d in chosen},
                chosen_survives_every_omission=not crit,
                some_answer_survives_every_omission=all(x['outcome'] != 'lost' for x in crit),
                timed_survives_every_omission=all(x['outcome'] == 'timed alternate' for x in crit))
        per[c['id']] = dict(source=h, verdict=m['verdict'], position=c['position'], match=c['match'],
                            roles=dict(chosen), collections=result)
        for name in COLLECTIONS:
            for x in result[name]['critical']:
                for r in x['roles'] or [dict(role='', digest='', member='', stored_bytes='', decoded_bytes='')]:
                    table.append(dict(collection=name, id=c['id'], verdict=m['verdict'], file=x['file'],
                                      outcome=x['outcome'], role=r['role'], digest=r['digest'], member=r['member'],
                                      stored_bytes=r['stored_bytes'], decoded_bytes=r['decoded_bytes']))

    # against the midnight audit
    mid = json.loads(pinned('cnf-opus-dec26-midnight-review/audit.json'))['availability']
    for name in COLLECTIONS:
        s = mid[name]['by_clock']['serial']
        at_risk = sorted(i for i, p in per.items() if not p['collections'][name]['some_answer_survives_every_omission'])
        need_alt = sorted(i for i, p in per.items() if p['collections'][name]['some_answer_survives_every_omission']
                          and not p['collections'][name]['chosen_survives_every_omission'])
        keep = sorted(i for i, p in per.items() if p['collections'][name]['chosen_survives_every_omission'])
        assert s['total'] == 16 and at_risk == s['at_risk'] and need_alt == s['require_alternative']
        assert s['any_checked'] == 16 - len(at_risk) == 3 and s['chosen'] == s['any_timed'] == len(keep) == 1
        assert keep == ['4779d39ea2f2b052']
        assert not any(x['outcome'] == 'timed alternate' for p in per.values() for x in p['collections'][name]['critical'])
        alt = {(a['id'], a['omitted']) for a in mid[name]['alternate_only'] if a['id'] in per}
        assert alt == {(i, x['file']) for i, p in per.items() for x in p['collections'][name]['critical']
                       if x['outcome'] == 'verdict only'}
    # against F25-07's loss pairs
    loss = rows('f25-07-option-vs-archive/loss_pairs.tsv', '\t')
    for name, col in (('43', 'in_option'), ('45', 'in_archive')):
        mine = {(i, x['file'], '+'.join(sorted(r['role'] for r in x['roles']))) for i, p in per.items()
                for x in p['collections'][name]['critical'] if x['outcome'] == 'lost'}
        theirs = {(r['id'], r['file'], r['lost_roles']) for r in loss if r[col] == 'loss' and r['id'] in per}
        assert mine == theirs, (name, mine ^ theirs)

    def totals(name, verdict):
        ps = {i: p for i, p in per.items() if verdict in (None, p['verdict'])}
        crit = [(i, x) for i, p in ps.items() for x in p['collections'][name]['critical']]
        files = {x['file'] for _, x in crit}
        held = {(x['file'], r['member']): r for _, x in crit for r in x['roles']}
        return dict(originals=len(ps),
                    chosen_survives_every_omission=sorted(i for i, p in ps.items()
                                                          if p['collections'][name]['chosen_survives_every_omission']),
                    some_answer_survives_every_omission=sorted(
                        i for i, p in ps.items() if p['collections'][name]['some_answer_survives_every_omission']),
                    critical_pairs=len(crit), outcome=dict(sorted(Counter(x['outcome'] for _, x in crit).items())),
                    critical_files=len(files),
                    originals_by_number_of_critical_files=dict(sorted(Counter(
                        len(p['collections'][name]['critical']) for p in ps.values()).items())),
                    critical_members=len(held),
                    critical_member_stored_bytes=sum(r['stored_bytes'] for r in held.values()),
                    critical_member_decoded_bytes=sum(r['decoded_bytes'] for r in held.values()),
                    roles=dict(sorted(Counter('+'.join(sorted(r['role'] for r in x['roles']))
                                              for _, x in crit).items())))
    summary = {name: {v or 'all': totals(name, v) for v in ('SAT', 'UNSAT', None)} for name in COLLECTIONS}
    diff = sorted({(i, x['file'], x['outcome']) for i, p in per.items() for x in p['collections']['43']['critical']}
                  ^ {(i, x['file'], x['outcome']) for i, p in per.items() for x in p['collections']['45']['critical']})

    OUT.mkdir(parents=True, exist_ok=True)
    keys = ['collection', 'id', 'verdict', 'file', 'outcome', 'role', 'digest', 'member', 'stored_bytes',
            'decoded_bytes']
    with (OUT / 'critical.tsv').open('w', newline='') as f:
        w = csv.DictWriter(f, keys, delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(table)
    out = dict(task='G26-03', inputs=PINS, collections={k: len(v) for k, v in collections.items()},
               only_in_45=sorted(full - small), summary=summary, differences_43_vs_45=[list(x) for x in diff],
               midnight_audit='serial at_risk, require_alternative, chosen and alternate_only equal for 43 and 45',
               f25_07='lost pairs and their roles equal the loss_pairs.tsv rows for both collections',
               originals=per)
    (OUT / 'serial_spof.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(summary=summary, diff=diff), indent=1))


if __name__ == '__main__':
    main()
