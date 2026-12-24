"""T24-02: the 282 timing positions in a lossless table.
Inputs (read only): the eight producing logs, each pinned by sha256 and asserted equal to its only result commit; P24-08's
282 calls (pinned); I22-05's index (pinned); W6's id -> digest table and R19-08's manifest for the source digests.
  table    one row per position: log, position, batch, source digest, verdict, the producer tag (the name the producer
           gave the call: <id>_<run> for T19-23, <name>_<run> for K20-21, the id for K20-22, otherwise the row's
           <id>__<arm> or <id>_p<pair>_<arm>), the comparison label P24-08 carries, and the indexed witness roles of
           the I22-05 reference with the same (source, batch, producer tag): role -> sha256 and the index position;
           positions without such a reference keep roles null and the count of same-label references in other batches;
  mapping  (batch, producer tag) -> position, asserted a bijection over the 282; each row re-read at its position
           rebuilds its own key (reversible); the comparison label is not a key (262 values);
  controls a reordered copy of the table (reversed, then sorted by tag) rebuilds the same mapping; a copy in which
           one T19-23 row's run field equals its neighbour's makes two positions share a key, and the builder refuses
           it; a copy with one row removed loses exactly that position.
No producer, solver or checker is run.
Output: experiments/results/t24-02-positions-table/positions.json (table and summary)
Run from the repository root: python3 -m experiments.claude_t24_02_positions_table
Written by Opus (Claude Opus 5.5) for todo.md task T24-02.
"""
from collections import Counter, defaultdict
import copy
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

R = Path('experiments/results')
OUT = R / 't24-02-positions-table'
LOGS = {'d17-01-ag1-repeats/runs.jsonl': 'D17-01', 'd17-02-budget/runs.jsonl': 'D17-02',
        'k20-20-exit-records/runs.jsonl': 'K20-20', 'k20-21-r1908-fresh/run.json': 'K20-21',
        'k20-22-replay-cpu/run.json': 'K20-22', 'r19-02-low-load/runs.jsonl': 'R19-02',
        's19-02-quiet/runs.jsonl': 'S19-02', 't19-15-23/run.json': 'T19-23'}
LOG_PINS = {'d17-01-ag1-repeats/runs.jsonl': ('13f524a01', '42d2751c4419876010ba40c6bfbf8142dc4025fea95602863caed3e7966f09d2'),
            'd17-02-budget/runs.jsonl': ('e98aae10d', '57bbeaed7305eabb8d6e7814de7266786ce2ef36dd76d63864f97438e501dd56'),
            'k20-20-exit-records/runs.jsonl': ('04466ac3d', 'faa7061c294faf2be44b0666a7696a66b6130a68eed3b07541f8088290f98687'),
            'k20-21-r1908-fresh/run.json': ('da8e5cc9f', '5a4ac9ade41794d742c28f87772a42c0c551384fbf742e0e5f0ee2aa67d5cf00'),
            'k20-22-replay-cpu/run.json': ('e990a4ff9', '1f15d813ab2eaa727188e4b7a28c6360fe31659811fd903afad96730d4d7d886'),
            'r19-02-low-load/runs.jsonl': ('19d14586c', 'c6d908f0743ae612a2f4445cfdf13b6452f545690b4c5f7efdc5d5a33c0c00e6'),
            's19-02-quiet/runs.jsonl': ('ce3bc2e98', 'c4bfa1fbcc5cd4e70f3b282c82844ed69a2568b0c6d1b0dadc78a814a42a77a4'),
            't19-15-23/run.json': ('ad0395385', '6a97a3495d28ae87c3abb1f34d5bd0e2815d42a4133520d79f76044041896518')}
PINS = {'p24-08-unknowns/unknowns.json': '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'cnf-opus-dec23-evening-review/audit.json':
        'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2'}


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def read(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def resolve(logs, at):
    name, pos = at.split(' ', 1)
    m = re.fullmatch(r'line (\d+) \$', pos)
    if m:
        return logs[name][int(m.group(1)) - 1]
    node = logs[name]
    for k, i in re.findall(r'\.([A-Za-z_0-9-]+)|\[(\d+)\]', pos[1:]):
        node = node[k] if k else node[int(i)]
    return node


def producer_tag(row, batch):
    if batch == 'K20-21':
        return f"{row['name']}_{row['run']}"
    if batch == 'K20-22':
        return row['id']
    if batch == 'T19-23':
        return f"{row['id']}_{row['run']}"
    if 'pair' in row:
        return f"{row['id']}_p{row['pair']}_{row['arm']}"
    return f"{row['id']}__{row['arm']}"


def build(table):
    """(batch, producer tag) -> position; refuses a table in which two positions share a key"""
    mapping = {}
    for r in table:
        key = (r['batch'], r['producer_tag'])
        if key in mapping:
            raise ValueError(f'duplicate key {key}: {mapping[key]} and {r["position"]}')
        mapping[key] = r['position']
    return mapping


def rebuild(logs, table, w6, r19):
    """re-read every row at its position and rebuild its key and source from the raw row"""
    for r in table:
        raw = resolve(logs, r['position'])
        assert producer_tag(raw, r['batch']) == r['producer_tag'], r['position']
        assert (w6[raw['id']] if 'id' in raw else r19[raw['name']]) == r['source']
    return build(table)


def main():
    logs, pins = {}, {}
    for name in LOGS:
        p = R / name
        b = p.read_bytes()
        commits = git('log', '--format=%h', '--', str(p)).split()
        assert len(commits) == 1 and git('show', f'{commits[0]}:{p}').encode() == b, name
        pins[name] = dict(sha256=sha256(b).hexdigest(), commit=commits[0])
        assert (pins[name]['commit'], pins[name]['sha256']) == LOG_PINS[name], name
        text = b.decode()
        logs[name] = [json.loads(l) for l in text.splitlines()] if name.endswith('.jsonl') else json.loads(text)
    w6 = {r['id']: r['bytes_sha256'] for r in map(json.loads, (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines())}
    r19 = {r['name']: r['sha256'] for r in json.loads((R / 'r19-08-skyscrapers9/manifest.json').read_text())}
    calls = read('p24-08-unknowns/unknowns.json')['calls']
    index = read('i22-05-aggregate-index/index.json')['rows']
    refs = defaultdict(list)
    for i, r in enumerate(index):
        for j, x in enumerate(r['refs']):
            if len(x['roles']) > 1:
                assert x['roles']['cnf'] == r['source']
                refs[r['source'], x['call']].append((x['run'], f'$.rows[{i}].refs[{j}]', x))

    table = []
    for c in calls:
        name, pos = c['at'].split(' ', 1)
        batch = LOGS[name]
        assert c['run'] == batch
        raw = resolve(logs, c['at'])
        src = w6[raw['id']] if 'id' in raw else r19[raw['name']]
        assert src == c['source'] and raw['result'] == 'certified'
        tag = producer_tag(raw, batch)
        assert (tag == c['call']) == (batch != 'T19-23')
        own = [(run, where, x) for run, where, x in refs[src, tag] if run == batch]
        assert len(own) <= 1
        other = [run for run, _, _ in refs[src, c['call']] if run != batch]
        if own:
            _, where, x = own[0]
            roles, ref = dict(x['roles']), where
        else:
            roles, ref = None, None
        table.append(dict(log=name, position=c['at'], batch=batch, source=src, verdict=c['verdict'],
                          producer_tag=tag, label=c['call'], row_run=raw.get('run'),
                          roles=roles, index_ref=ref,
                          other_batch_refs_same_label=len(other) if not own else None))

    mapping = rebuild(logs, table, w6, r19)
    checked = {(r['run'], r['call']): r['hashes'] for r in read('cnf-opus-dec23-evening-review/audit.json')['verified']}
    assert len(checked) == 252
    assert {(r['batch'], r['producer_tag']): r['roles'] for r in table if r['roles']} == checked
    assert len(mapping) == len(table) == len({r['position'] for r in table}) == 282
    labels = Counter((r['source'], r['batch'], r['label']) for r in table)
    assert len(labels) == 262
    unmatched = [r for r in table if r['roles'] is None]
    assert Counter(r['batch'] for r in unmatched) == {'T19-23': 25, 'K20-20': 5}
    assert all(r['other_batch_refs_same_label'] == 4 for r in unmatched)

    # controls on disposable copies
    reordered = sorted(reversed(copy.deepcopy(table)), key=lambda r: (r['producer_tag'], r['batch']))
    assert [r['position'] for r in reordered] != [r['position'] for r in table]
    same = rebuild(logs, reordered, w6, r19) == mapping
    t = next(i for i, r in enumerate(table) if r['batch'] == 'T19-23')
    dup_logs = copy.deepcopy(logs)
    k = int(table[t]['position'].split('[')[1][:-1])
    u = next(i for i, r in enumerate(table) if r['position'] == f't19-15-23/run.json $.T19-23[{k + 1}]')
    dup_logs['t19-15-23/run.json']['T19-23'][k + 1]['run'] = dup_logs['t19-15-23/run.json']['T19-23'][k]['run']
    dup_table = copy.deepcopy(table)
    dup_table[u]['producer_tag'] = producer_tag(resolve(dup_logs, dup_table[u]['position']), 'T19-23')
    try:
        rebuild(dup_logs, dup_table, w6, r19)
        duplicate = 'accepted'
    except ValueError as e:
        duplicate = f'refused: {e}'
    try:
        build([dict(r, producer_tag=r['label']) for r in table])
        label_key = 'accepted'
    except ValueError as e:
        label_key = f'refused: {e}'
    dropped = rebuild(logs, table[:t] + table[t + 1:], w6, r19)
    lost = sorted(set(mapping.values()) - set(dropped.values()))
    controls = dict(reordered_same_mapping=same, duplicate_run_field=duplicate, label_as_key=label_key,
                    one_row_removed=dict(positions=len(dropped), lost=lost))
    assert same and duplicate.startswith('refused') and label_key.startswith('refused') and lost == [table[t]['position']]

    by_batch = defaultdict(Counter)
    for r in table:
        by_batch[r['batch']]['positions'] += 1
        by_batch[r['batch']]['matched' if r['roles'] else 'unmatched'] += 1
        by_batch[r['batch']][r['verdict']] += 1
    summary = dict(
        positions=len(table), keys_batch_producer_tag=len(mapping), keys_source_batch_label=len(labels),
        originals=len({r['source'] for r in table}), verdicts=Counter(r['verdict'] for r in table),
        matched=len(table) - len(unmatched), unmatched=dict(Counter(r['batch'] for r in unmatched)),
        role_sets=dict(Counter('+'.join(sorted(r['roles'])) for r in table if r['roles'])),
        tag_differs_from_label=dict(Counter(r['batch'] for r in table if r['producer_tag'] != r['label'])),
        by_batch={b: dict(v) for b, v in sorted(by_batch.items())}, logs=pins, controls=controls)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'positions.json').write_text(json.dumps(dict(summary=summary, table=table), indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
