"""D25-06: the historical timing positions beside the manifest's selected sets.
For each of the 282 qualifying timing positions (P24-08 calls) this script takes
  the position   run, producer tag (the Dec 24 afternoon review's producer(), as the noon review used it), clock class
                 (C25-05: pooled, serial without exit, clean exit), any exit record, and any producer digest the log
                 row itself carries (`sha256` of the input, `witness_sha256` of the witness);
  its support    the Dec 23 evening review's verified record with the same run, producer tag and input digest, if any;
  the selection  the C25-07 manifest's selected set for the same input, with its receipt run.
It compares the selected set with the position's own supported set by role digests and by run, and lists every case
where they differ. Timing credit is never moved: a position keeps exactly its own call, and a selected set that differs
from it gains nothing from that position.
Inputs are the tracked records only; the noon review module is run unchanged (its stdout must equal its audit.json).
No producer, solver or checker is run.
Output: experiments/results/d25-06-timing-overlap/overlap.json
Run from the repository root: python3 -m experiments.claude_d25_06_timing_overlap
Written by Opus (Claude Opus 5.5) for todo.md task D25-06.
"""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy

R = Path('experiments/results')
OUT = R / 'd25-06-timing-overlap'
PINS = {'cnf-opus-dec25-noon-review/audit.py': 'f92583983db50b4ea62c47f949aeb088fe344b6cd4e85a7873b374fbc750876e',
        'cnf-opus-dec25-noon-review/audit.json': '3c69b56987d6d06e09f78f964cf07d5df451bce4a6eb7ca17a836db920ac2e88',
        'cnf-opus-dec23-evening-review/audit.json': 'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2',
        'p24-08-unknowns/unknowns.json': '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b',
        'c25-05-timing-inputs/timing_inputs.json': '2a49578c591a7be192d13ea6f1ec26cb8b58deb1aa79d4f8bd77ac12996d563d',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a'}


def pinned(p):
    b = (R / p).read_bytes()
    if PINS[p] is not None:
        assert sha256(b).hexdigest() == PINS[p], p
    return b


def main():
    pinned('cnf-opus-dec25-noon-review/audit.py')
    s = io.StringIO()
    with redirect_stdout(s):
        noon = runpy.run_path(str(R / 'cnf-opus-dec25-noon-review/audit.py'))
    assert s.getvalue().encode() == pinned('cnf-opus-dec25-noon-review/audit.json')
    rows, producer = noon['rows'], noon['afternoon']['producer']
    verified = {(r['run'], r['call'], r['hashes']['cnf']): r
                for r in json.loads(pinned('cnf-opus-dec23-evening-review/audit.json'))['verified']}
    assert len(verified) == 252
    calls = json.loads(pinned('p24-08-unknowns/unknowns.json'))['calls']
    positions = {p['position']: p for p in json.loads(pinned('c25-05-timing-inputs/timing_inputs.json'))['positions']}
    manifest = {e['source']: e for e in json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']}
    assert len(calls) == len(positions) == 282

    out = []
    for c in calls:
        pos, h, run = c['at'], c['source'], c['run']
        row = rows[pos]
        tag = producer(row, run)
        e = manifest[h]
        sel = {k: x['sha256'] for k, x in e['set']['roles'].items()}
        sel_run = e['set']['receipt'].get('run')
        v = verified.get((run, tag, h))
        p = positions[pos]
        assert p['source'] == h and p['unsupported_join'] == (v is None)
        if v is None:
            relation = 'no supported set'
            differing = []
        else:
            differing = sorted(k for k in set(sel) | set(v['hashes']) if sel.get(k) != v['hashes'].get(k))
            relation = 'same set' if not differing else 'different set'
        witness = 'model.json' if e['verdict'] == 'SAT' else 'cert.json'
        prod = {}
        if 'sha256' in row:
            prod['input'] = 'equals source' if row['sha256'] == h else 'differs from source'
        if 'witness_sha256' in row:
            w = row['witness_sha256']
            prod['witness'] = dict(digest=w, equals_supported=bool(v) and v['hashes'].get(witness) == w,
                                   equals_selected=sel.get(witness) == w)
        out.append(dict(position=pos, id=e['id'], source=h, verdict=e['verdict'], run=run, producer_tag=tag,
                        clock=p['cls'], exit=('returncode %s' % row['exit']['returncode']) if 'exit' in row else None,
                        supported=v is not None, supported_hashes=v['hashes'] if v else None,
                        supported_verifier=v['verifier'] if v else None,
                        selected_run=sel_run, selected_receipt=e['set']['receipt']['file'].split('/')[-2],
                        same_run=sel_run == run, relation=relation, differing_roles=differing,
                        producer_digests=prod or None))

    # per input: does any of its own supported positions carry exactly the selected set?
    by_input = defaultdict(list)
    for o in out:
        by_input[o['source']].append(o)
    timed = {h for h, e in manifest.items() if e['timed']}
    assert set(by_input) == timed and len(timed) == 215
    inputs = []
    for h, ps in sorted(by_input.items(), key=lambda t: manifest[t[0]]['id']):
        rel = Counter(o['relation'] for o in ps)
        inputs.append(dict(id=manifest[h]['id'], verdict=manifest[h]['verdict'], positions=len(ps),
                           relations=dict(rel), selected_equals_a_supported_set=rel['same set'] > 0,
                           selected_run=ps[0]['selected_run'], runs=sorted({o['run'] for o in ps})))
    differ = [i for i in inputs if not i['selected_equals_a_supported_set']]

    def producer_label(o):
        d = o['producer_digests'] or {}
        if 'witness' in d:
            w = d['witness']
            return 'witness digest logged: ' + ('= supported' if w['equals_supported'] else '≠ supported') + \
                   (', = selected' if w['equals_selected'] else ', ≠ selected')
        if 'input' in d:
            return 'input digest logged only (' + d['input'] + ')'
        return 'no producer digest'

    table = Counter((o['clock'], o['relation'], 'exit record' if o['exit'] else 'no exit record', producer_label(o))
                    for o in out)
    result = dict(
        task='D25-06', inputs={p: sha256(pinned(p)).hexdigest() for p in sorted(PINS)},
        positions=len(out), supported=sum(o['supported'] for o in out), timed_inputs=len(inputs),
        intersection=[dict(clock=k[0], relation=k[1], exit=k[2], producer_digest=k[3], positions=n)
                      for k, n in sorted(table.items())],
        relation_by_same_run={('same run' if k[0] else 'other run') + ', ' + k[1]: n for k, n in sorted(
            Counter((o['same_run'], o['relation']) for o in out).items())},
        relation_by_run={run: dict(Counter(o['relation'] for o in out if o['run'] == run))
                         for run in sorted({o['run'] for o in out})},
        inputs_by_selected_vs_own_supported=dict(Counter(
            ('selected equals a supported set' if i['selected_equals_a_supported_set'] else
             'selected differs from every supported set' if i['relations'].get('different set') else
             'no supported position') for i in inputs)),
        inputs_where_selected_differs=differ,
        different_positions=[o for o in out if o['relation'] == 'different set'],
        unsupported_positions=[dict(position=o['position'], id=o['id'], run=o['run'], producer_tag=o['producer_tag'],
                                    clock=o['clock'], exit=o['exit']) for o in out if not o['supported']],
        rule='a timing position belongs to its own call only; a different selected set receives no timing credit from it',
        records=out)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'overlap.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k not in ('records', 'unsupported_positions')}, indent=1))


if __name__ == '__main__':
    main()
