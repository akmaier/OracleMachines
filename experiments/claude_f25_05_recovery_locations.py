"""F25-05: where to read one surviving set per input after each critical single omission from the 43-deposit option.
The option is E25-01's index: deposits.tsv (43 files) and members.tsv (every member with its content digest). For each of
the 312 originals the selected set is the C25-07 manifest's; the other accepted sets are those with a checked receipt:
  the Dec 23 noon replay ($.records['<source>']), the Dec 24 noon extra checks ($[i]), the Dec 16 proof audit
  (line N; cnf + rup), the Dec 23 evening verified records ($.verified[i]) and the Dec 25 early review's six checked
  alternatives ($.checked_alternatives[i].checked).
Their union must equal the Dec 25 morning review's accepted sets (its audit is run unchanged; stdout = its pin).
An omission of one option file is critical for an original when that file holds a role of the selected set at its
manifest location, or is the only holder of one of its roles. For every such (original, file) the outcome is
  another copy      every selected role is still held: the same set, read from the first remaining holder;
  another answer    the selected set is lost, an accepted set with another witness (or proof) survives;
  no replacement    no accepted set survives (an afternoon loss pair),
and for the first two the roles are given with digest, deposit and member. The counts are compared with the afternoon
review's option row (selected: 204 survive, 122 loss pairs; any checked: 207, 118, worst 37). No payload is copied.
Outputs: experiments/results/f25-05-recovery-locations/{locations.tsv, locations.json}
Run from the repository root: python3 -m experiments.claude_f25_05_recovery_locations
Written by Opus (Claude Opus 5.5) for todo.md task F25-05.
"""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy

R = Path('experiments/results')
OUT = R / 'f25-05-recovery-locations'
PINS = {'e25-01-backup-index/deposits.tsv': 'd3aab72afce415fc1dcda1f47379a6d9f601abf342d4e3aa10635fce8c9fdf82',
        'e25-01-backup-index/members.tsv': '9ea227530fc054add161b22e2a8758324b04fbf0a2bff939d85e6d574e55e483',
        'e25-01-backup-index/index.json': '3991990f58346ebc4b97e6911ba0968e7987be130c7ab7601546d0a8c4b2cfe8',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'cnf-opus-dec23-noon-review/replay.json': '9bf9c56cde0ee556bb7c96faebd497a7224dc5cfebdc3f8b8d174bc8b0165b10',
        'cnf-opus-dec24-noon-review/extra.json': 'eaa4888b4ac3bcce80fce6e2d054d5bef4968d775ea22c96534253473a699574',
        'cnf-opus-dec16-noon/proof-audit.jsonl': '77f95361f69e1fdc68c1e1a41f26cb3a5998fe68149f85232781b5fd7c285379',
        'cnf-opus-dec23-evening-review/audit.json': 'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2',
        'cnf-opus-dec25-early-review/audit.json': '48751580c9e983c6482b01a4b9de22b80b41e8914d50cd68e6d7b11638f086b6',
        'cnf-opus-dec25-morning-review/audit.py': 'c2c0a0b6a6ddcc9173ce205889e3cc16f1333e20d52ff4df8ea7e3966943d770',
        'cnf-opus-dec25-morning-review/audit.json': '0606b3885fadbd470e862bbffcf0fdd932384edbff54389b97990a59699ab111',
        'cnf-opus-dec25-afternoon-review/audit.json':
            '03e152615a90db92f6a9176d17f4b9a652a1a5f265359df189d110381e7061ca'}
BACKUP = ('d21-05-y2018-deposit/objects.tar.gz', 'g22-11-aj5-replication/bundles.tar.gz')


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def tsv(p):
    head, *body = pinned(p).decode().splitlines()
    keys = head.split('\t')
    return [dict(zip(keys, line.split('\t'))) for line in body]


def key_of(hashes):
    return tuple(sorted(hashes.items()))


def main():
    deposits = tsv('e25-01-backup-index/deposits.tsv')
    members = tsv('e25-01-backup-index/members.tsv')
    manifest = json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']
    afternoon = json.loads(pinned('cnf-opus-dec25-afternoon-review/audit.json'))
    ref = next(r for r in afternoon['comparisons'] if r['added'] == sorted(BACKUP))
    option = [d['path'] for d in deposits]
    assert len(option) == 43

    holders = defaultdict(list)  # content digest -> [(deposit, member)], sorted
    for m in members:
        holders[m['content_sha256']].append((m['deposit'], m['member']))
    for d in holders:
        holders[d].sort()

    # accepted sets with their first checked receipt
    receipts = defaultdict(dict)

    def add(hashes, label, where):
        k = key_of(hashes)
        receipts[hashes['cnf']].setdefault(k, (label, where))

    noon = json.loads(pinned('cnf-opus-dec23-noon-review/replay.json'))['records']
    for s, r in noon.items():
        add(r['hashes'], r['label'], f"cnf-opus-dec23-noon-review/replay.json $.records['{s}']")
    for i, r in enumerate(json.loads(pinned('cnf-opus-dec24-noon-review/extra.json'))):
        add(r['hashes'], r['label'], f'cnf-opus-dec24-noon-review/extra.json $[{i}]')
    for i, line in enumerate(pinned('cnf-opus-dec16-noon/proof-audit.jsonl').decode().splitlines(), 1):
        r = json.loads(line)
        assert r['checked']
        add(dict(cnf=r['sha256'], rup=r['proof_sha256']), 'UNSAT', f'cnf-opus-dec16-noon/proof-audit.jsonl line {i}')
    for i, r in enumerate(json.loads(pinned('cnf-opus-dec23-evening-review/audit.json'))['verified']):
        add(r['hashes'], r['label'], f'cnf-opus-dec23-evening-review/audit.json $.verified[{i}]')
    for i, a in enumerate(json.loads(pinned('cnf-opus-dec25-early-review/audit.json'))['checked_alternatives']):
        add(a['checked']['hashes'], a['checked']['label'],
            f'cnf-opus-dec25-early-review/audit.json $.checked_alternatives[{i}].checked')

    pinned('cnf-opus-dec25-morning-review/audit.py')
    stream = io.StringIO()
    with redirect_stdout(stream):
        morning = runpy.run_path(str(R / 'cnf-opus-dec25-morning-review/audit.py'))
    assert stream.getvalue().encode() == pinned('cnf-opus-dec25-morning-review/audit.json')
    assert {h: set(v) for h, v in receipts.items()} == {h: set(v) for h, v in morning['answers'].items()}

    rows, outcome = [], Counter()
    survive_sel, survive_any = set(), set()
    pairs_sel, pairs_any = Counter(), Counter()
    for e in manifest:
        h = e['source']
        sel = key_of({k: x['sha256'] for k, x in e['set']['roles'].items()})
        assert sel in receipts[h]
        primary = {k: (x['deposit'], x['member'] or '-') for k, x in e['set']['roles'].items()}  # '-': a loose file
        others = sorted(k for k in receipts[h] if k != sel)
        files = lambda k: {dep for _, d in k for dep, _ in holders.get(d, [])}
        critical = set()
        for role, d in sel:
            hs = {dep for dep, _ in holders[d]}
            assert hs, (e['id'], role)
            if len(hs) == 1:
                critical |= hs
            critical.add(primary[role][0])
        lost_sel, lost_any = False, False
        for f in sorted(critical):
            assert f in option
            if all(any(dep != f for dep, _ in holders[d]) for _, d in sel):
                kind, use = 'another copy', sel
            else:
                lost_sel = True
                pairs_sel[f] += 1
                alive = [k for k in others if all(any(dep != f for dep, _ in holders.get(d, [])) for _, d in k)]
                kind, use = ('another answer', alive[0]) if alive else ('no replacement', None)
                if not alive:
                    lost_any = True
                    pairs_any[f] += 1
            outcome[kind] += 1
            row = dict(id=e['id'], verdict=e['verdict'], omitted=f, outcome=kind)
            if use is None:
                row.update(set='', receipt='', roles='')
            else:
                label, where = receipts[h][use]
                assert label == e['verdict']
                locs = []
                for role, d in use:
                    loc = next((dep, mem) for dep, mem in holders[d] if dep != f)
                    if use == sel and primary[role][0] != f:
                        loc = (primary[role][0], primary[role][1])
                        assert loc in holders[d]
                    locs.append(f'{role}={d}@{loc[0]}!{loc[1]}')
                row.update(set='selected' if use == sel else 'alternate', receipt=where, roles=' '.join(locs))
            rows.append(row)
        if not lost_sel:
            survive_sel.add(h)
        if not lost_any:
            survive_any.add(h)
    verdict = {e['source']: e['verdict'] for e in manifest}
    got = dict(selected=dict(surviving=dict(SAT=sum(verdict[h] == 'SAT' for h in survive_sel),
                                             UNSAT=sum(verdict[h] == 'UNSAT' for h in survive_sel), n=len(survive_sel)),
                             loss_pairs=sum(pairs_sel.values()), worst=max(pairs_sel.values())),
               any_checked=dict(surviving=dict(SAT=sum(verdict[h] == 'SAT' for h in survive_any),
                                               UNSAT=sum(verdict[h] == 'UNSAT' for h in survive_any),
                                               n=len(survive_any)),
                                loss_pairs=sum(pairs_any.values()), worst=max(pairs_any.values())))
    assert got == dict(selected=ref['selected'], any_checked=ref['any_checked']), (got, ref)
    assert outcome['no replacement'] == 118 and outcome['another answer'] == 122 - 118

    by_file = defaultdict(Counter)
    for r in rows:
        by_file[r['omitted']][r['outcome']] += 1
    alt = [r for r in rows if r['outcome'] == 'another answer']
    OUT.mkdir(parents=True, exist_ok=True)
    keys = ['id', 'verdict', 'omitted', 'outcome', 'set', 'receipt', 'roles']
    lines = ['\t'.join(keys)] + ['\t'.join(r[k] for k in keys) for r in rows]
    (OUT / 'locations.tsv').write_text('\n'.join(lines) + '\n')
    result = dict(task='F25-05', inputs=PINS, originals=len(manifest), critical_omissions=len(rows),
                  outcomes=dict(outcome), afternoon_option_row=dict(selected=ref['selected'],
                                                                    any_checked=ref['any_checked']),
                  reproduced=got, accepted_sets=sum(len(v) for v in receipts.values()),
                  alternate_rescues=[{k: r[k] for k in ('id', 'omitted', 'receipt', 'roles')} for r in alt],
                  by_omitted_file={f: dict(c) for f, c in sorted(by_file.items())},
                  originals_with_a_critical_omission=len({r['id'] for r in rows}),
                  originals_by_outcome={k: len({r['id'] for r in rows if r['outcome'] == k}) for k in outcome})
    (OUT / 'locations.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: result[k] for k in ('critical_omissions', 'outcomes', 'reproduced', 'alternate_rescues',
                                             'originals_by_outcome')}, indent=1))


if __name__ == '__main__':
    main()
