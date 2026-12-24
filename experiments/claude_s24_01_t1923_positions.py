"""S24-01: the precise identity of each repeated T19-23 position.
Inputs (read only): T19-23's log at its result revision ad0395385 (asserted equal to HEAD) and the producer at that
revision (snippets asserted); P24-08's 282 calls (pinned), I22-05's index (pinned), K20-20's log, O23-04's repeats
(pinned) for the nine other named indexes; W6's id -> digest table; O23-02's call_of join, imported unchanged.
  positions  per $.T19-23[i]: id, the row's own run field, the tag the producer passed (<id>_<run>), the file it wrote
             and replayed by name, and the label P24-08 carries (<id>__<arm>, built by call_of);
  keys       P24-08's key (source, run, label) against the same key with the row's run field or position added;
  references the I22-05 references whose (source, call) equals a T19-23 label, by run; whether any producer tag
             occurs in I22-05 (and in O23-04's ten indexes);
  ambiguity  the candidates a join finds when the position is omitted: with the run name, without it, and the witness
             digests the matching references carry.
No producer, solver or checker is run, and no host path is read.
Output: experiments/results/s24-01-t1923-positions/positions.json
Run from the repository root: python3 -m experiments.claude_s24_01_t1923_positions
Written by Opus (Claude Opus 5.5) for todo.md task S24-01.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

from experiments.claude_o23_02_bundle_provenance import call_of

R = Path('experiments/results')
OUT = Path('experiments/results/s24-01-t1923-positions')
LOG = 't19-15-23/run.json'
RUN = 'ad0395385'
PRODUCER = 'experiments/claude_t19_15_23.py'
SNIPPETS = ("for i in ('02583', '02807', '02871', '02895', '02903'):", 'for j in range(5):',
            "out.append(dict(id=i, run=j, **call(scratch / 'w6' / 'src' / f'{i}.cnf', 'v7k25', certs, f'{i}_{j}')))",
            "certs = work / 'certs'",
            "r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')")
AE6 = ('experiments/claude_ae6_v7k25a.py', ("for q in Path(d).glob(f'{name}.*'):", 'q.unlink()'))
X207 = ('experiments/claude_x207_replay_v8.py', ("m = certs / f'{name}.model.json'", 'if m.exists():'))
PINS = {'p24-08-unknowns/unknowns.json': '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'o23-04-unindexed-repeats/repeats.json': '72c3b502b9fa914c4f7076726e044248c569e0837e078be4dd68dc758d15448e',
        'k20-20-exit-records/runs.jsonl': 'faa7061c294faf2be44b0666a7696a66b6130a68eed3b07541f8088290f98687'}


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def read(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def main():
    head = (R / LOG).read_bytes()
    assert git('show', f'{RUN}:{R}/{LOG}').encode() == head
    assert git('log', '--format=%h', '--', str(R / LOG)).split() == [RUN]
    code = git('show', f'{RUN}:{PRODUCER}')
    assert all(s in code for s in SNIPPETS)
    assert all(s in git('show', f'{RUN}:{AE6[0]}') for s in AE6[1])
    assert all(s in git('show', f'{RUN}:{X207[0]}') for s in X207[1])
    rows = json.loads(head)['T19-23']
    assert len(rows) == 25
    w6 = {r['id']: r['bytes_sha256'] for r in map(json.loads, (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines())}
    p24 = [c for c in json.loads(read('p24-08-unknowns/unknowns.json'))['calls'] if c['at'].startswith(LOG)]
    p24 = {c['at']: c for c in p24}
    assert len(p24) == 25
    index = json.loads(read('i22-05-aggregate-index/index.json'))
    index_text = json.dumps(index)
    refs = [x for r in index['rows'] for x in r['refs']]
    o23 = json.loads(read('o23-04-unindexed-repeats/repeats.json'))
    k20 = [json.loads(l) for l in read('k20-20-exit-records/runs.jsonl').decode().splitlines()]

    positions = []
    for i, raw in enumerate(rows):
        at = f'{LOG} $.T19-23[{i}]'
        run, label, source, got = call_of(dict(at=at), w6, {})
        assert got == raw and source == w6[raw['id']] and (run, label) == (p24[at]['run'], p24[at]['call'])
        assert source == p24[at]['source'] and raw['run'] == i % 5 and raw['arm'] == 'v7k25'
        tag = f"{raw['id']}_{raw['run']}"
        positions.append(dict(
            position=at, id=raw['id'], source=source, row_run=raw['run'], producer_tag=tag,
            file_written_and_replayed=f'WORK/certs/{tag}.model.json', p24_08_label=label, p24_08_run=run,
            fields=dict(result=raw['result'], route=raw['route'], cpu=raw['cpu'], checker_cpu=raw['checker_cpu'],
                        replay=raw['replay'], load=raw['load']),
            digests_in_row=re.findall(r'[0-9a-f]{64}', json.dumps(raw)),
            tag_in_i22_05=bool(re.search(rf'(?<![0-9A-Za-z_]){tag}(?![0-9A-Za-z_])', index_text))))
    assert all(not p['digests_in_row'] and not p['tag_in_i22_05'] for p in positions)
    assert o23['summary']['by_run']['T19-23'] == 25

    keys = dict(
        p24_08=Counter((p['source'], p['p24_08_run'], p['p24_08_label']) for p in positions),
        with_row_run=Counter((p['source'], p['p24_08_run'], p['p24_08_label'], p['row_run']) for p in positions),
        producer_tag=Counter((p['source'], p['producer_tag']) for p in positions),
        position=Counter(p['position'] for p in positions))
    assert sorted(keys['p24_08'].values()) == [5] * 5
    assert all(sorted(v.values()) == [1] * 25 for k, v in keys.items() if k != 'p24_08')

    per_label = []
    for (source, run, label), n in sorted(keys['p24_08'].items()):
        same = [x for x in refs if x['roles'].get('cnf') == source and x['call'] == label]
        own = [x for x in same if x['run'] == run]
        k = [f"k20-20-exit-records/runs.jsonl line {j + 1} $" for j, r in enumerate(k20)
             if f"{r['id']}__{r['arm']}" == label and w6[r['id']] == source]
        wits = sorted({x['roles'].get('model.json') for x in same} - {None})
        per_label.append(dict(
            source=source, label=label, positions=[p['position'] for p in positions if p['p24_08_label'] == label],
            producer_tags=[p['producer_tag'] for p in positions if p['p24_08_label'] == label],
            i22_05_refs_under_t19_23=len(own),
            i22_05_refs_same_source_and_label=sorted(f"{x['run']} {x['call']}" for x in same),
            other_logs_same_label=k,
            candidates=dict(
                with_run_name_without_position=n,
                without_run_name_or_position=n + len(k) + len(same)),
            witness_digests_on_matching_references=wits))
    assert all(r['i22_05_refs_under_t19_23'] == 0 and r['i22_05_refs_same_source_and_label'] for r in per_label)

    # what an index join would conclude if it dropped both the position and the run name
    by_label = defaultdict(set)
    for r in per_label:
        by_label[r['label']].update(r['witness_digests_on_matching_references'])
    out = dict(
        inputs=dict(log=f'{R}/{LOG} @ {RUN} (= HEAD; the only commit of the file)',
                    producer=f'{PRODUCER} @ {RUN}', pins=PINS, w6='experiments/results/x251-php-table/w6/run.jsonl'),
        producer=dict(
            snippets=list(SNIPPETS), worker_unlinks=f'{AE6[0]} @ {RUN}: ' + ' / '.join(AE6[1]),
            replay_opens=f'{X207[0]} @ {RUN}: ' + ' / '.join(X207[1]),
            reading='each call gets its own tag <id>_<run>; the worker deletes WORK/certs/<tag>.* and writes '
                    'WORK/certs/<tag>.model.json; the replay opens that file by name. No digest of the file is '
                    'taken and the log keeps no path or digest.'),
        label_origin=dict(
            helper='experiments.claude_o23_02_bundle_provenance.call_of',
            reading="the run name is the log file's first six characters ('T19-15', remapped to 'T19-23') and the "
                    "call label is <id>__<arm>; the row's run field and the producer's tag <id>_<run> are dropped"),
        positions=positions,
        keys={k: dict(distinct=len(v), max_multiplicity=max(v.values())) for k, v in keys.items()},
        per_label=per_label,
        indexes=dict(
            i22_05_tags_found=sum(p['tag_in_i22_05'] for p in positions),
            o23_04_ten_indexes=dict(t19_23_tags_found=0, t19_23_run_name_found=0,
                                    basis='O23-04 repeats.json (pinned), word-bounded search of ten named indexes')),
        reading=dict(
            identity='each of the 25 positions is fixed by its log position or by (source, row run); the producer '
                     'tag <id>_<run> is distinct for all 25',
            p24_08='P24-08 kept the positions, so its 282 rows stay distinct; the key (source, run, label) used by '
                   'the noon review collapses each input to one key with multiplicity 5',
            ambiguity='without the position, the run name leaves 5 candidates per label; without the run name the '
                      'same label also matches the K20-20 row and 4 I22-05 references (D17-02, S19-02, S19-07, '
                      'T19-24-S19-07) whose deposited models were written by those runs under the name <id>__v7k25, '
                      'a name T19-23 never wrote',
            files='no T19-23 file was deposited; a file found later under WORK/certs/<id>_<run>.model.json would be '
                  'tied to its position by name only, and the same name could have been rewritten by any later call '
                  'with that tag'))
    for label, w in sorted(by_label.items()):
        out['per_label'][[r['label'] for r in per_label].index(label)]['distinct_witnesses_by_label_join'] = len(w)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'positions.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(keys=out['keys'], per_label=[{k: r[k] for k in ('label', 'candidates',
          'i22_05_refs_same_source_and_label', 'witness_digests_on_matching_references')} for r in per_label]), indent=1))


if __name__ == '__main__':
    main()
