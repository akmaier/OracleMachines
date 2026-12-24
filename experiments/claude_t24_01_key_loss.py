"""T24-01: the first loss of the T19-23 run number, from the producer to P24-08 and the reviews that keyed on it.
Inputs (read only): T19-23's log and producer at ad0395385; every later stage that reads the 25 T19-23 positions, each
at the commit that added it (snippets asserted with git show); their committed outputs; O23-02's call_of, imported
unchanged and applied to N23-09's 283 records and P24-08's 282 calls.
  stages   per stage: commit, date, the code that carries or drops the position, and its class:
             producer        distinct tag per call;
             positions kept  rows keyed by the log position (or the file row);
             relabel         a label (run, <id>__<arm>) computed per position and used only for lookups; every position
                             stays its own row;
             drops positions a dict or set keyed by the label, so several positions become one entry;
             corrected       a key that restores the row's run number;
           and, from the committed output, how many T19-23 positions the stage still carries as distinct rows;
  keys     distinct keys over the 283 records and 282 calls under each key, and which positions a dict keeps;
  counts   each published count that passes through a label key, recomputed with the positional key.
No producer, solver or checker is run.
Output: experiments/results/t24-01-key-loss/key_loss.json
Run from the repository root: python3 -m experiments.claude_t24_01_key_loss
Written by Opus (Claude Opus 5.5) for todo.md task T24-01.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from experiments.claude_o23_02_bundle_provenance import call_of

R = Path('experiments/results')
OUT = R / 't24-01-key-loss'
T = 't19-15-23/run.json'
PINS = {'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'n23-09-timing-records/records.json':
        'f89c27ffecef3d455d25ddba06a8d67892f08a0c746e40131418216446f24657', 'p24-08-unknowns/unknowns.json':
        '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b',
        'cnf-opus-dec23-evening-review/audit.json':
        'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2', 'cnf-opus-dec24-noon-review/audit.json':
        'a5437d40820b9f0679d147b61538e055a0fa1818903cf2b1f78fb847e13023ad',
        'o23-02-bundle-provenance/provenance.json':
        '83fc4c6f1e5ce1772ac0cabf5c58f3fc88bc027229c4ba700bafabd16bc7a71a'}

# (id, file, first commit, date, class, snippets at that commit, committed outputs)
STAGES = [
    ('T19-23 producer', 'experiments/claude_t19_15_23.py', '4fb71e6c5', 'producer',
     ["for j in range(5):",
      "out.append(dict(id=i, run=j, **call(scratch / 'w6' / 'src' / f'{i}.cnf', 'v7k25', certs, f'{i}_{j}')))"],
     [T]),
    ('L22-01 receipt reread', 'experiments/claude_l22_01_receipt_reread.py', 'e56762c8c', 'positions kept', [],
     ['l22-01-receipt-reread/reread.json']),
    ('M23-07 call identity', 'experiments/claude_m23_07_call_identity.py', '201eab4cb', 'positions kept',
     ["'t19-15-23'"], ['m23-07-call-identity/identity.json']),
    ('Dec 23 afternoon review', 'experiments/results/cnf-opus-dec23-afternoon-review/audit.py', '9486ff798',
     'positions kept', ['if at.startswith("$.T19-23"):', 'assert len({(x["file"], x["at"]) for x in identity}) == len(identity) == 276'],
     ['cnf-opus-dec23-afternoon-review/audit.json']),
    ('N23-09 timing records', 'experiments/claude_n23_09_timing_records.py', '0c5f0c420', 'positions kept', [],
     ['n23-09-timing-records/records.json']),
    ('Dec 23 evening review', 'experiments/results/cnf-opus-dec23-evening-review/audit.py', 'b083562be', 'relabel',
     ['if run == "T19-15":', 'run = "T19-23"', 'call = f"{raw[\'id\']}__{raw[\'arm\']}"',
      'if (run, call) not in refs:', 'missing[run] += 1', 'assert missing == {"T19-23": 25, "K20-20": 5}'],
     ['cnf-opus-dec23-evening-review/audit.json']),
    ('O23-02 bundle provenance', 'experiments/claude_o23_02_bundle_provenance.py', 'b33eaaeab', 'drops positions',
     ['"""the evening audit\'s join of a timing record to its (run, call)"""', "at[run, call] = (e['at'], src)",
      'log, src2 = at[key]'], ['o23-02-bundle-provenance/provenance.json']),
    ('O23-07 boundary precision', 'experiments/claude_o23_07_boundary_precision.py', '216688f0f', 'relabel',
     ['copy = tix.get((run, call))', "rows.append(dict(at=e['at'], run=run, call=call"],
     ['o23-07-boundary-precision/boundary.json']),
    ('Dec 24 midnight review', 'experiments/results/cnf-opus-dec24-midnight-review/audit.py', '17c3ff414',
     'positions kept', ['assert len({r["at"] for r in times}) == len(times) == 283'],
     ['cnf-opus-dec24-midnight-review/audit.json']),
    ('P24-01 log witness', 'experiments/claude_p24_01_log_witness.py', '287aefc82', 'relabel',
     ['matched = (run, call) in ledger', "assert len({c['at'] for c in calls}) == 282"],
     ['p24-01-log-witness/log_witness.json']),
    ('P24-02 fit outcome', 'experiments/claude_p24_02_fit_outcome.py', '795a2bcf2', 'relabel',
     ['e = ledger.get((run, call))'], ['p24-02-fit-outcome/fit_outcome.json']),
    ('P24-03 serial trace', 'experiments/claude_p24_03_serial_trace.py', '33a7a2caa', 'relabel',
     ["x = dict(at=e['at'], run=run, call=call"], ['p24-03-serial-trace/serial_trace.json']),
    ('P24-04 clock trace', 'experiments/claude_p24_04_clock_trace.py', '7a1f471e6', 'relabel',
     ["records.append(dict(at=e['at'], run=run, call=call"], ['p24-04-clock-trace/clock_trace.json']),
    ('P24-08 unknowns', 'experiments/claude_p24_08_unknowns.py', '3f53ba323', 'relabel',
     ["w1 = {c['at']: c for c in p1['calls']}"], ['p24-08-unknowns/unknowns.json']),
    ('Dec 24 early review', 'experiments/results/cnf-opus-dec24-early-review/audit.py', 'd4d84f0ae', 'positions kept',
     ['calls = unique(p24["calls"], lambda r: r["at"])'], ['cnf-opus-dec24-early-review/audit.json']),
    ('Dec 24 noon review', 'experiments/results/cnf-opus-dec24-noon-review/audit.py', '04327df3a', 'drops positions',
     ['positions = {r["at"]: (r["source"], r["run"], r["call"]) for r in calls}',
      'frequency = Counter(positions.values())', 'timed = set(frequency)',
      'assert Counter(frequency.values()) == {1: 257, 5: 5}'], ['cnf-opus-dec24-noon-review/audit.json']),
    ('S24-08 reconcile', 'experiments/claude_s24_08_reconcile.py', '383fb64db', 'relabel',
     ["keys = Counter((c['source'], c['run'], c['call']) for c in calls)",
      "assert timed_src == fit and len(calls) == len({c['at'] for c in calls}) == 282 and len(keys) == 262"],
     ['s24-08-reconcile/reconcile.json']),
    ('Dec 24 afternoon review', 'experiments/results/cnf-opus-dec24-afternoon-review/audit.py', 'd4ad6995f',
     'corrected', ['if batch == "T19-23":', 'return f"{row[\'id\']}_{row[\'run\']}"'],
     ['cnf-opus-dec24-afternoon-review/audit.json']),
]


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def read(p):
    b = (R / p).read_bytes()
    if PINS.get(p):
        assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def t19_positions(node, found):
    """T19-23 positions a committed output carries as rows: a dict whose at (with its file) is a T19-23 position"""
    if isinstance(node, dict):
        at = node.get('at')
        if isinstance(at, str):
            full = at if at.startswith(T) else f"{node.get('file', '').split('experiments/results/')[-1]} {at}"
            if full.startswith(f'{T} $.T19-23['):
                found.append(full)
        for v in node.values():
            t19_positions(v, found)
    elif isinstance(node, list):
        for v in node:
            t19_positions(v, found)
    return found


def text_positions(text):
    return sorted({f'{T} $.T19-23[{i}]' for i in range(25) if f'$.T19-23[{i}]' in text})


def main():
    w6 = {r['id']: r['bytes_sha256'] for r in map(json.loads, (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines())}
    prefixes = {r['name']: r['sha256'] for r in read('r19-08-skyscrapers9/manifest.json')}
    log = json.loads(git('show', f'ad0395385:{R}/{T}'))['T19-23']
    assert (R / T).read_text() == git('show', f'ad0395385:{R}/{T}')
    assert all(s in git('show', f'ad0395385:{STAGES[0][1]}') for s in STAGES[0][4])

    stages = []
    for name, path, commit, cls, snippets, outputs in STAGES:
        first = git('log', '--diff-filter=A', '--format=%h %ad', '--date=format:%Y-%m-%d %H:%M', '--', path).split('\n')[-2]
        assert first.split()[0] == commit, (name, first)
        code = git('show', f'{commit}:{path}')
        assert all(s in code for s in snippets), name
        carried = {}
        for o in outputs:
            text = (R / o).read_text()
            if o == T:
                found = [f'{T} $.T19-23[{i}]' for i in range(len(json.loads(text)['T19-23']))]
            elif o.endswith('.json'):
                found = t19_positions(json.loads(text), [])
            carried[o] = dict(rows=len(found), distinct=len(set(found)), mentioned_in_text=len(text_positions(text)))
        stages.append(dict(stage=name, file=path, commit=commit, date=' '.join(first.split()[1:]), cls=cls,
                           code=snippets, output=carried))

    # keys over the records every later stage reads
    recs = read('n23-09-timing-records/records.json')['records']
    calls = read('p24-08-unknowns/unknowns.json')['calls']
    assert len({e['at'] for e in recs}) == 283 and len({c['at'] for c in calls}) == 282
    labelled = []
    for e in recs:
        run, call, src, raw = call_of(e, w6, prefixes)
        tag = f"{raw['id']}_{raw['run']}" if run == 'T19-23' else call
        labelled.append(dict(at=e['at'], run=run, call=call, source=src, tag=tag))
    t19 = [x for x in labelled if x['run'] == 'T19-23']
    assert len(t19) == 25 and all(raw['run'] == i % 5 for i, raw in enumerate(log))
    o23_dict = {}
    for x in labelled:
        o23_dict[x['run'], x['call']] = x['at']
    kept = sorted(v for (run, _), v in o23_dict.items() if run == 'T19-23')
    keys = {}
    for name, rows in (('N23-09 records', labelled), ('P24-08 calls', calls)):
        keys[name] = dict(
            positions=len(rows),
            label_run_call=len({(x['run'], x['call']) for x in rows}),
            source_run_call=len({(x['source'], x['run'], x['call']) for x in rows}),
            source_run_call_rowrun=len({(x['source'], x['run'], x['call'],
                                         log[int(x['at'].split('[')[1][:-1])]['run'] if x['run'] == 'T19-23' else None)
                                        for x in rows}),
            position=len({x['at'] for x in rows}))
    by_at = {x['at']: x for x in labelled}
    p24_keys = Counter((c['source'], c['run'], c['call']) for c in calls)
    assert all(by_at[c['at']]['call'] == c['call'] and by_at[c['at']]['run'] == c['run'] for c in calls)
    assert len({(c['run'], by_at[c['at']]['tag']) for c in calls}) == 282

    # effect on each published count that passes through a label key
    ev = read('cnf-opus-dec23-evening-review/audit.json')
    noon = read('cnf-opus-dec24-noon-review/audit.json')
    o23 = read('o23-02-bundle-provenance/provenance.json')
    ledger = {(r['run'], r['call']) for r in ev['verified']}
    index = [(x['run'], x['call']) for r in read('i22-05-aggregate-index/index.json')['rows'] for x in r['refs']]
    assert len(index) == len(set(index)) == 661 and not any(r == 'T19-23' for r, _ in index)
    collapsed = {k for k, n in Counter((x['run'], x['call']) for x in labelled).items() if n > 1}
    assert len(collapsed) == 5 and all(k[0] == 'T19-23' for k in collapsed) and not ledger & collapsed
    indexed = {(m['source'], m['run'], m['call']) for m in noon['matches']}
    whole = {(m['source'], m['run'], m['call']) for m in noon['matches'] if m['complete']}
    pos_indexed = [c for c in calls if (c['source'], c['run'], c['call']) in indexed]
    pos_whole = [c for c in calls if (c['source'], c['run'], c['call']) in whole]
    no_ref = Counter(x['run'] for x in labelled if x['at'] in {c['at'] for c in calls} and (x['run'], x['call']) not in ledger)
    counts = [
        dict(count='evening review: replayed file checks', published=len(ev['verified']), positional=len(ledger),
             through='lookup of each position in I22-05 by (run, label)', changed=False),
        dict(count='evening review: timed positions without an indexed reference', published=ev['summary']['no_reference'],
             positional=dict(no_ref), through='counted once per position', changed=False),
        dict(count='O23-02: entries / distinct bundles', published=[o23['summary']['entries'], o23['summary']['distinct_bundles']],
             positional=[len(ledger), o23['summary']['distinct_bundles']],
             through='dict at[(run, label)] read only for the 252 ledger keys, none of them collapsed', changed=False),
        dict(count='P24-08: timed positions / originals', published=[len(calls), len({c['source'] for c in calls})],
             positional=[len({c['at'] for c in calls}), len({c['source'] for c in calls})],
             through='rows keyed by position', changed=False),
        dict(count='noon review: distinct timing keys', published=noon['distinct_timing_keys'],
             positional=keys['P24-08 calls']['source_run_call_rowrun'],
             through='set(Counter of (source, run, label))', changed=True),
        dict(count='noon review: repeated timing tags', published=len(noon['repeated_timing_tags']), positional=0,
             through='labels counted more than once in that Counter', changed=True),
        dict(count='noon review: timed calls', published=noon['timed']['calls'], positional=len(calls),
             through='counted over positions (dict values)', changed=False),
        dict(count='noon review: logged and timed', published=noon['logged_and_timed']['calls'], positional=len(pos_indexed),
             through='timed set & indexed set; no collapsed key is indexed', changed=False),
        dict(count='noon review: complete and timed', published=noon['complete_and_timed']['calls'], positional=len(pos_whole),
             through='timed set & complete set; no collapsed key is complete', changed=False),
        dict(count='S24-08: timing keys (reported as 257 single + 5 collapsing 25)', published=len(p24_keys),
             positional=len({c['at'] for c in calls}), through='Counter of (source, run, label), reported as such',
             changed=False),
    ]
    assert len(pos_indexed) == noon['logged_and_timed']['calls'] == 12 and len(pos_whole) == 6
    assert not collapsed & {(k[1], k[2]) for k in indexed}

    out = dict(
        stages=stages,
        first_relabel=next(s['stage'] + ' ' + s['commit'] for s in stages if s['cls'] == 'relabel'),
        first_drop=next(s['stage'] + ' ' + s['commit'] for s in stages if s['cls'] == 'drops positions'),
        keys=keys,
        o23_02_dict=dict(entries=len(o23_dict), t19_23_positions_kept=kept,
                         note='each label keeps the last of its five positions; read only for ledger keys'),
        i22_05_refs=dict(refs=len(index), distinct_run_call=len(set(index)), t19_23=0,
                         note='the lookup side (the evening review refs dict) is lossless'),
        collapsed_labels=sorted(f'{r} {c}' for r, c in collapsed),
        counts=counts,
    )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'key_loss.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(first_relabel=out['first_relabel'], first_drop=out['first_drop'], keys=keys,
                          changed=[c['count'] for c in counts if c['changed']]), indent=1))


if __name__ == '__main__':
    main()
