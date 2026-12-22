"""J22-06: evidence for each W6 status change (02403, 02871, 02535, 02798, 02804), from stored records and tracked files.
Ledgers: X255 and X260 W6 (w6/run.jsonl first trials, w6/replay.jsonl selective repeats; arms labelled v7k18a / v7k17,
bound per ledger by the module's W.ARMS.update: v7k18a = the ledger's candidate module, v7k17 = claude_x248_gate_slice).
X259's W6 run is unknown: stopped, partial log deleted, no rows; it enters no comparison.
Per input: every trial (ledger, first / repeat, arm, module, result, route, worker cpu, answer, every recorded field) and
how its digest is bound -- run.jsonl rows carry bytes_sha256 (direct); replay.jsonl rows carry only the id, so their
digest is the same ledger's run.jsonl row for that id (by id). The status change is stated under the recorded rule
(certified) and the strict rule (certified and worker cpu <= 10.0 s).
Retained witnesses: H22-04's scanner (scan_file, unchanged) is run over every tracked file with its wanted set replaced by
the five digests: source bytes, witness JSON (cnf_sha256 = digest) and mentions. Each witness is attributed from its own
fields and location, and joined to I22-05's index (evidence, run, call, verifier) where the index lists it. A witness is
bound to a W6 trial only if its name or record identifies that ledger, arm and trial; the receipts' checker-time fields
are counted (expected none).
Output: experiments/results/j22-06-w6-status-changes/changes.json; then 'verify' replays every witness found with the
input's retained source bytes through the unchanged verifiers -> verify.json.
Run from the repository root: python3 -m experiments.claude_j22_06_w6_status_changes  (scan, about 20 min on 4 workers)
                              python3 -m experiments.claude_j22_06_w6_status_changes verify
Written by Opus (Claude Opus 5.5) for todo.md task J22-06.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from multiprocessing import Pool
from pathlib import Path
import re
import subprocess

import experiments.claude_h22_04_x253_scope as H

R = Path('experiments/results')
OUT = R / 'j22-06-w6-status-changes'
IDS = ['02403', '02871', '02535', '02798', '02804']
W6 = {'X255': (R / 'x255-canon-shape-first/w6', 'experiments/claude_x255_canon_shape_first.py'),
      'X260': (R / 'x260-lazy-split/w6', 'experiments/claude_x260_lazy_split.py')}
CHECKER_FIELDS = ('check_cpu', 'checker_cpu', 'verify_cpu', 'replay_cpu', 'replay')


def jl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def binding(module):
    m = re.search(r"W\.ARMS\.update\((\{[^}]*\})\)", Path(module).read_text())
    return eval(m.group(1), {})


def init(wanted):
    H.X253 = set(wanted)


def ok(x, strict):
    return x['result'] == 'certified' and (not strict or x['cpu'] <= 10.0)


def main(workers=4):
    trials, digest = defaultdict(list), {}
    for led, (d, mod) in W6.items():
        bind = binding(mod)
        run = {r['id']: r for r in jl(d / 'run.jsonl')}
        for i in IDS:
            r = run[i]
            assert digest.setdefault(i, r['bytes_sha256']) == r['bytes_sha256']
            for a in ('v7k18a', 'v7k17'):
                trials[i].append(dict(ledger=led, trial='first', arm=a, module=bind[a], digest_binding='direct (bytes_sha256 in the row)',
                                      arm_position=[k for k in r if isinstance(r[k], dict)].index(a), **r[a]))
        for r in jl(d / 'replay.jsonl'):
            if r['id'] in IDS:
                for a in ('v7k18a', 'v7k17'):
                    trials[r['id']].append(dict(ledger=led, trial=f"repeat {r['rep']}", arm=a, module=bind[a],
                                                digest_binding=f'by id via {led} run.jsonl (replay row has no digest)',
                                                arm_position=[k for k in r if isinstance(r[k], dict)].index(a), **r[a]))
    rows = {}
    for i in IDS:
        t = trials[i]
        first = {(x['ledger'], x['arm']): x for x in t if x['trial'] == 'first'}
        change = {}
        for rule in ('recorded', 'strict'):
            s = rule == 'strict'
            change[rule] = {a: {led: [ok(x, s) for x in t if x['ledger'] == led and x['arm'] == a] for led in W6} for a in ('v7k18a', 'v7k17')}
        cells = {led: ('both' if ok(first[(led, 'v7k18a')], 0) and ok(first[(led, 'v7k17')], 0) else 'candidate only' if ok(first[(led, 'v7k18a')], 0)
                       else 'reference only' if ok(first[(led, 'v7k17')], 0) else 'neither') for led in W6}
        rows[i] = dict(sha256=digest[i], trials=t, first_cells=cells, outcomes_by_rule=change,
                       reference_first_changes=ok(first[('X255', 'v7k17')], 0) != ok(first[('X260', 'v7k17')], 0),
                       reference_first_changes_strict=ok(first[('X255', 'v7k17')], 1) != ok(first[('X260', 'v7k17')], 1),
                       checker_fields=sorted({f for x in t for f in CHECKER_FIELDS if f in x}),
                       certified_over_cap=[(x['ledger'], x['trial'], x['arm'], x['cpu']) for x in t if x['result'] == 'certified' and x['cpu'] > 10.0])
    # scan every tracked file for the five digests
    tracked = [p for p in subprocess.run(['git', 'ls-files', '-z'], capture_output=True, text=True, check=True).stdout.split('\0') if p]
    comp = [p for p in tracked if re.search(r'\.(gz|tgz|zip)$', p)]
    other = [p for p in tracked if not re.search(r'\.(gz|tgz|zip)$', p)]
    with Pool(workers, initializer=init, initargs=(list(digest.values()),)) as pool:
        res = pool.map(H.scan_file, comp + other, chunksize=16)
    inv = {v: k for k, v in digest.items()}
    found = defaultdict(lambda: dict(source_bytes=[], witnesses=[], mentions=[], errors=0))
    errors = [(r['path'], r['error']) for r in res if r['error']]
    for r in res:
        for h in r['hits']:
            member = None if r['kind'] in ('plain', 'gzip') else h['name']
            e = found[inv[h['digest']]]
            where = f"{r['path']}!{member}" if member else r['path']
            if h['hit'] == 'source bytes':
                e['source_bytes'].append(where)
            elif h['hit'] == 'witness':
                e['witnesses'].append(dict(where=where, kind=h['kind'], proof=h.get('proof'), size=h['size'], sha256=h['sha256']))
            else:
                e['mentions'].append(where)
    # join witnesses to I22-05's index
    idx = json.loads((R / 'i22-05-aggregate-index/index.json').read_bytes())
    by_src = {r['source']: r for r in idx['rows']}
    for i in IDS:
        e = found[i]
        ref = by_src.get(digest[i])
        roles = {}
        if ref:
            for x in ref['refs']:
                for role, dg in x['roles'].items():
                    if role != 'cnf':
                        roles.setdefault(dg, []).append(dict(evidence=x['evidence'], run=x['run'], call=x['call'], status=x['status'],
                                                             timeout=x['timeout'], verifier=x['verifier'], result=x['result']))
        for w in e['witnesses']:
            w['index_records'] = roles.get(w['sha256'], [])
            name = w['where'].split('!')[-1]
            w['names_w6_trial'] = bool(re.search(r'(v7k18a|v7k17|v7k22[ceg])', name)) and any(l.lower() in w['where'].lower() for l in ('x255', 'x260'))
        rows[i]['retained'] = dict(source_bytes=sorted(set(e['source_bytes'])), witnesses=e['witnesses'], distinct_witness_digests=len({w['sha256'] for w in e['witnesses']}),
                                   mentions=len(e['mentions']), mention_files=sorted({m.split('!')[0] for m in e['mentions']}),
                                   in_i22_05_index=ref is not None, index_label=ref and ref['label'],
                                   index_producers=sorted({f"{x['run']} {x['call']}" for v in roles.values() for x in v}),
                                   witness_bound_to_a_w6_trial=any(w['names_w6_trial'] for w in e['witnesses']))
    summ = dict(inputs={i: dict(name=next(r['name'] for r in jl(W6['X255'][0] / 'run.jsonl') if r['id'] == i), sha256=v['sha256'], first_cells=v['first_cells'],
                                reference_first_changes=v['reference_first_changes'], reference_first_changes_strict=v['reference_first_changes_strict'],
                                certified_over_cap=v['certified_over_cap'], checker_fields=v['checker_fields'],
                                source_bytes=len(v['retained']['source_bytes']), witnesses=len(v['retained']['witnesses']),
                                distinct_witness_digests=v['retained']['distinct_witness_digests'], index_producers=v['retained']['index_producers'],
                                witness_bound_to_a_w6_trial=v['retained']['witness_bound_to_a_w6_trial']) for i, v in rows.items()},
                scanned_files=len(res), scan_errors=len(errors),
                X259='unknown: W6 run stopped after 1,120 of 3,500 sources, partial log deleted; no rows enter this audit',
                X259_w6_directory_present=(R / 'x259-split-gated/w6').exists())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'changes.json').write_text(json.dumps(dict(summary=summ, inputs=rows, scan_errors=errors), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


def verify():
    """'verify': every witness found by the scan, with the input's retained source bytes, replayed by the unchanged
    verifiers in a temporary directory (model: verify_model.verify; certificate: verify_certificate_v11.py). Reads
    changes.json, writes verify.json; changes.json is not modified."""
    import io
    import sys
    import tarfile
    import tempfile
    sys.path.insert(0, 'verifier')
    import verify_model as VM

    def read(where):
        path, _, member = where.partition('!')
        if not member:
            return Path(path).read_bytes()
        with tarfile.open(path) as tf:
            ms = [m for m in tf.getmembers() if m.name == member]
            assert len(ms) == 1
            return tf.extractfile(ms[0]).read()
    data = json.loads((OUT / 'changes.json').read_bytes())
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, v in data['inputs'].items():
            src = v['retained']['source_bytes']
            for k, w in enumerate(v['retained']['witnesses']):
                d = Path(tmp) / f'{i}_{k}'
                d.mkdir()
                row = dict(input=i, witness=w['where'], kind=w['kind'], witness_sha256=w['sha256'], source=src[0] if src else None)
                if not src:
                    row.update(result='not replayed: no retained source bytes')
                    rows.append(row)
                    continue
                cnf = read(src[0])
                assert sha256(cnf).hexdigest() == v['sha256']
                body = read(w['where'])
                stem = 'w'
                if w['kind'] == 'model':
                    (d / f'{stem}.model.json').write_bytes(body)
                    (d / f'{stem}.cnf').write_bytes(cnf)
                    ok, why = VM.verify(d / f'{stem}.model.json')
                    row.update(verifier='verify_model.verify', accepted=ok, message=why)
                else:
                    (d / f'{stem}.cert.json').write_bytes(body)
                    (d / f'{stem}.cnf').write_bytes(cnf)
                    p = subprocess.run([sys.executable, str(Path('verifier/verify_certificate_v11.py').resolve()), str(d / f'{stem}.cert.json')],
                                       capture_output=True, text=True, timeout=3600)
                    last = (p.stdout.strip().splitlines() or [''])[-1][:100]
                    row.update(verifier='verify_certificate_v11.py', rc=p.returncode, last=last, accepted=p.returncode == 0 and last == 'ACCEPT',
                               message=p.stderr.strip()[-120:].replace(tmp, '<tmp>'))
                rows.append(row)
    (OUT / 'verify.json').write_text(json.dumps(dict(note='witness replays only; no CPU recorded (not a timing measurement)', rows=rows), indent=1) + '\n')
    print(json.dumps(rows, indent=1))


if __name__ == '__main__':
    import sys
    verify() if sys.argv[1:] == ['verify'] else main()
