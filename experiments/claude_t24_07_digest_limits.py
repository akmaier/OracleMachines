"""T24-07: the limits of counting by file digest over the 252 matched timing positions.
Inputs (read only): T24-02's table (pinned) for the 252 positions, their batch, producer tag and indexed roles;
I22-05's index (pinned) for each reference's deposit locations; the tracked deposits themselves (members read in memory,
.gz decompressed, every byte string re-hashed here); the per-call file records D20-05 (D20 runs) and E21-01 (K20-21,
K20-22); K20-21's log for the digests written at execution; O23-02's provenance (pinned) only to compare the 220.
  groups      the 252 positions grouped by original, by witness bytes, by complete file set (every role digest) and by
              run; exact multiplicities; groups that cross batches;
  ambiguity   for every file set held by more than one position: how many positions a digest lookup returns;
  reuse       per multi-position file set, what the records establish: each position's own per-call file record (path
              and when its digest was measured) -> separate files with the same bytes; a record that a call reused
              another call's file -> reuse of work; the deposit -> one stored copy referenced several times;
  check 220   the complete file sets rebuilt here from the deposited bytes: every role re-hashed, the witness's
              cnf_sha256 compared with the cnf role, the role set compared with what the witness requires (cnf, the
              witness, and a rup file when a certificate names a proof); distinct sets counted and compared with O23-02.
No producer, solver or checker is run.
Output: experiments/results/t24-07-digest-limits/limits.json
Run from the repository root: python3 -m experiments.claude_t24_07_digest_limits
Written by Opus (Claude Opus 5.5) for todo.md task T24-07.
"""
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import tarfile

R = Path('experiments/results')
OUT = R / 't24-07-digest-limits'
PINS = {'t24-02-positions-table/positions.json': '110867f3cc8350914b0c4c37b3d0f21c4e31a81c7266bf17bab32c37beaf3c41',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'o23-02-bundle-provenance/provenance.json':
        '83fc4c6f1e5ce1772ac0cabf5c58f3fc88bc027229c4ba700bafabd16bc7a71a'}


def read(p):
    b = (R / p).read_bytes()
    if PINS.get(p):
        assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


class Store:
    def __init__(self):
        self.tars = {}

    def get(self, loc):
        path, sep, member = loc.partition('!')
        if sep:
            if path not in self.tars:
                with tarfile.open(path) as t:
                    self.tars[path] = {m.name: t.extractfile(m).read() for m in t.getmembers() if m.isfile()}
            b = self.tars[path][member]
        else:
            b = Path(path).read_bytes()
        if (member or path).endswith('.gz'):
            b = gzip.decompress(b)
        return b


def main():
    table = [r for r in read('t24-02-positions-table/positions.json')['table'] if r['roles']]
    assert len(table) == 252
    index = read('i22-05-aggregate-index/index.json')['rows']
    store = Store()

    # rebuild every complete file set from the deposited bytes
    checked, problems = {}, []
    for r in table:
        i, j = map(int, re.fullmatch(r'\$\.rows\[(\d+)\]\.refs\[(\d+)\]', r['index_ref']).groups())
        ref = index[i]['refs'][j]
        assert ref['run'] == r['batch'] and ref['call'] == r['producer_tag'] and ref['roles'] == r['roles']
        body = {}
        for role, digest in r['roles'].items():
            got = None
            for loc in ref['deposits'][role]:
                b = store.get(loc)
                if sha256(b).hexdigest() == digest:
                    got = b
                    break
            if got is None:
                problems.append(f"{r['position']}: {role} bytes not found")
            body[role] = got
        wit = 'model.json' if 'model.json' in r['roles'] else 'cert.json'
        w = json.loads(body[wit])
        required = {'cnf', wit} | ({'rup'} if isinstance(w.get('proof'), str) else set())
        ok = set(r['roles']) == required and w.get('cnf_sha256') == r['roles']['cnf'] == r['source']
        if not ok:
            problems.append(f"{r['position']}: role set or cnf_sha256 differs")
        checked[r['position']] = dict(required=sorted(required), cnf_sha256_ok=w.get('cnf_sha256') == r['source'])
    assert not problems, problems
    fileset = {r['position']: tuple(sorted(r['roles'].items())) for r in table}
    distinct = set(fileset.values())

    o23 = read('o23-02-bundle-provenance/provenance.json')
    o23_sets = {tuple(sorted(e['bundle'].items())) for e in o23['entries']}
    agree = dict(o23_02_distinct=o23['summary']['distinct_bundles'], here=len(distinct), same_sets=o23_sets == distinct,
                 o23_02_entries=o23['summary']['entries'])
    assert agree['same_sets'] and len(distinct) == 220

    # groupings and multiplicities
    def mult(key):
        g = defaultdict(list)
        for r in table:
            g[key(r)].append(r)
        return g
    wit_of = lambda r: r['roles'].get('model.json') or r['roles']['cert.json']
    groupings = {'original': mult(lambda r: r['source']), 'witness bytes': mult(wit_of),
                 'complete file set': mult(lambda r: fileset[r['position']]), 'run': mult(lambda r: r['batch']),
                 '(run, producer tag)': mult(lambda r: (r['batch'], r['producer_tag']))}
    mults = {k: dict(groups=len(g), multiplicity=dict(sorted(Counter(len(v) for v in g.values()).items())),
                     crossing_batches=sum(len({x['batch'] for x in v}) > 1 for v in g.values()))
             for k, g in groupings.items()}
    per_original_sets = Counter(len({fileset[x['position']] for x in v}) for v in groupings['original'].values())

    # per-call file records for each position
    units = {(u['run'], u['tag']): u for u in read('d20-05-replay-index/index.json')['units']}
    e21 = read('e21-01-timer-deposit/index.json')
    e21_k22 = {r['id']: r for r in e21['k20_22_y2018']}
    e21_k21 = {r['tag']: r for r in e21['k20_21']}
    k21 = json.loads((R / 'k20-21-r1908-fresh/run.json').read_text())['rows']

    def own_record(r):
        key = (r['batch'], r['producer_tag'])
        if r['batch'] == 'K20-21':
            row = k21[int(r['position'].split('[')[1][:-1])]
            assert row['witness_sha256'] == wit_of(r)
            return dict(kind='digest written by the call at execution', record='k20-21-r1908-fresh row witness_sha256',
                        file=f"SCRATCH/k2021/{r['producer_tag']}", per_call=True)
        if r['batch'] == 'K20-22':
            e = e21_k22[r['producer_tag']]
            return dict(kind='per-call file hashed after the call', record='E21-01',
                        file=f"SCRATCH/k2022/y2018/{r['producer_tag']}", per_call=True)
        u = units[key]
        assert all(u['files'][k]['sha256'] == v for k, v in r['roles'].items() if k in u['files'])
        return dict(kind='per-call file hashed after the call', record=f"D20-05 unit ({u['task']})",
                    file=f"{u['task']}/{u['run']}/{u['tag']}", per_call=True, covers=sorted(u['files']))
    records = {r['position']: own_record(r) for r in table}
    assert all(v['per_call'] for v in records.values())

    multi = []
    for fs, rows in groupings['complete file set'].items():
        if len(rows) == 1:
            continue
        files = sorted({records[r['position']]['file'] for r in rows})
        stored = set()
        for r in rows:
            i, j = map(int, re.fullmatch(r'\$\.rows\[(\d+)\]\.refs\[(\d+)\]', r['index_ref']).groups())
            ref = index[i]['refs'][j]
            stored |= {l for l in ref['deposits']['model.json' if 'model.json' in ref['roles'] else 'cert.json']}
        multi.append(dict(
            stored_witness_locations=sorted(stored),
            source=rows[0]['source'], verdict=rows[0]['verdict'], witness=wit_of(rows[0]),
            positions=len(rows), batches=dict(Counter(r['batch'] for r in rows)),
            calls=sorted(f"{r['batch']} {r['producer_tag']}" for r in rows),
            own_files=len(files), own_file_kinds=dict(Counter(records[r['position']]['kind'] for r in rows)),
            digest_lookup_returns=len(rows),
            reading='separate per-call files with the same bytes' if len(files) == len(rows) else 'shared file'))
    multi.sort(key=lambda m: (-m['positions'], m['source']))
    assert all(m['reading'] == 'separate per-call files with the same bytes' for m in multi)

    # earlier counts: 220 file sets against 215 originals and 252 positions
    summary = dict(
        positions=len(table), verdicts=dict(Counter(r['verdict'] for r in table)),
        multiplicities=mults, originals_by_number_of_file_sets=dict(sorted(per_original_sets.items())),
        multi_position_file_sets=len(multi), positions_in_them=sum(m['positions'] for m in multi),
        crossing_batch_sets=[f"{m['source'][:12]} ({m['verdict']}): {m['batches']}" for m in multi if len(m['batches']) > 1],
        reuse=dict(separate_per_call_files_same_bytes=len(multi), shared_file=0, proven_reuse_of_work=0,
                   stored_witness_locations_per_set=dict(Counter(len(m['stored_witness_locations']) for m in multi))),
        own_record_kinds=dict(Counter(v['kind'] for v in records.values())),
        check_220=dict(agree, rebuilt_from_bytes=len(checked), roles_rehashed=sum(len(r['roles']) for r in table),
                       role_sets_as_required=len(checked), cnf_sha256_equals_source=sum(v['cnf_sha256_ok'] for v in checked.values())))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'limits.json').write_text(json.dumps(dict(summary=summary, multi=multi,
                                                     own_records={k: records[k] for k in sorted(records)}),
                                                indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
