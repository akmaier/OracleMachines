"""K22-06: inventory of tracked source and witness evidence for the 24 X251 misses outside the extended selection.
The 24 are K22-05's 'outside' group (no completed call with a witness). Only tracked files are searched, only by the known
digests (the W6 ledger's bytes_sha256 for each id); nothing is solved, regenerated or reconstructed.
  scan       J22-09's wider scanner, unchanged (scan_file / scan_bytes: containers by their bytes, nested to depth 4, any
             letter case, source bytes = a stream whose sha256 is wanted, witness-shaped JSON objects in any layout, strict
             proof resolution), with the 24 digests wanted, over every tracked file; split gzip files (<name>.part-NNNN) are
             scanned joined from their parts instead of part by part;
  records    every JSON / JSON-lines object in a file with a mention that names a wanted digest as a value: its result /
             status / answer fields, so timeouts and other non-witness records are listed (limits: 512 MB leaf, 64 MB JSON);
  names      tracked paths whose file name contains the W6 id or the instance name: an ambiguous name unless the file's
             bytes (or a member's) carry the digest;
  pairs      an input whose exact source bytes and a complete witness (a model, or a certificate with no separate proof
             file, as oracle-cert-4 inline certificates) are both tracked: both are copied into an empty temporary
             directory as w.cnf / w.cert.json and checked there by the unchanged verifier scripts run by absolute path
             under python -I (verify_certificate_v4.py, whose format the certificate names, and verify_certificate_v11.py;
             verify_model for models); a swapped source (another pair's bytes) must be rejected; provenance from git log
             and the depositing note.
Output: experiments/results/k22-06-miss-inventory/inventory.json.
Run from the repository root: python3 -m experiments.claude_k22_06_miss_inventory      (about 30 min, 4 workers)
Written by Opus (Claude Opus 5.5) for todo.md task K22-06.
"""
from collections import Counter
import json
from multiprocessing import Pool
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
from hashlib import sha256

import experiments.claude_j22_09_negative_scope as J9

R = Path('experiments/results')
K05 = R / 'k22-05-x251-misses/misses.json'
W6 = R / 'x251-php-table/w6/run.jsonl'
OUT = R / 'k22-06-miss-inventory'
FIELDS = ('result', 'status', 'answer', 'truth', 'verdict', 'cls', 'outcome')


def scan_joined(arg):
    base, ps = arg
    data = b''.join(Path(p).read_bytes() for p in ps)
    out = dict(path=base + ' (joined)', streams=0, source_bytes=[], mentions=[], witness_shaped=[], unsupported=[], unreadable=[])
    J9.scan_bytes(base + ' (joined)', data, 0, out, None)
    return out


def records_in(path, want):
    """objects in a JSON / JSONL file that carry a wanted digest as a value (any depth)"""
    try:
        data = Path(path).read_bytes()
        if len(data) > J9.MAXJSON:
            return [dict(path=path, note='larger than the JSON limit, not parsed')]
        layout, docs = J9.json_docs(data)
    except OSError:
        return []
    rows = []
    for doc in docs:
        for o in J9.objects(doc):
            hit = {v.lower() for v in o.values() if isinstance(v, str) and v.lower() in want}
            for d in sorted(hit):
                arms = {k: {f: v.get(f) for f in FIELDS if f in v} for k, v in o.items() if isinstance(v, dict) and any(f in v for f in FIELDS)}
                rows.append(dict(path=path, layout=layout, digest=d, id=o.get('id') or o.get('w6_id') or o.get('call'),
                                 fields={f: o[f] for f in FIELDS if f in o and not isinstance(o[f], (dict, list))}, arms=arms))
    return rows


def complete_witnesses(v):
    return [w for w in v['witness_shaped'] if w['exact_key'] and ((w['format'] or '').startswith('oracle-model') and w['model']
                                                                 or (w['format'] or '').startswith('oracle-cert') and not w['proof'])]


def member_bytes(where):
    """'<archive>|gunzip!<member>' -> bytes (tracked archive, read only)"""
    arch, member = where.split('|')[0], where.split('!')[1]
    with tarfile.open(arch, 'r:*') as tf:
        ms = [m for m in tf.getmembers() if m.name == member]
        assert len(ms) == 1
        return tf.extractfile(ms[0]).read()


def replay(i, v, others):
    """unchanged verifier scripts on the exact stored bytes in an empty temporary directory, and a swapped-source control"""
    src = member_bytes(v['source_bytes'][0])
    assert sha256(src).hexdigest() == v['sha256']
    rows = []
    for w in complete_witnesses(v):
        wit = member_bytes(w['where'])
        model = (w['format'] or '').startswith('oracle-model')
        verifiers = ['verifier/verify_model.py'] if model else ['verifier/verify_certificate_v4.py', 'verifier/verify_certificate_v11.py']
        for control, cnf in [('own source', src)] + [(f"swapped source ({o['name']})", member_bytes(o['source_bytes'][0])) for o in others[:1]]:
            for ver in verifiers:
                with tempfile.TemporaryDirectory() as tmp:
                    ext = '.model.json' if model else '.cert.json'
                    (Path(tmp) / 'w.cnf').write_bytes(cnf)
                    (Path(tmp) / ('w' + ext)).write_bytes(wit)
                    p = subprocess.run([sys.executable, '-I', str(Path(ver).resolve()), str(Path(tmp) / ('w' + ext))], cwd=tmp,
                                       capture_output=True, text=True, timeout=3600)
                    last = (p.stdout.strip().splitlines() or [''])[-1]
                    ok = p.returncode == 0 and (last == 'ACCEPT' or '"failed": 0' in last)
                    rows.append(dict(input=i, witness=w['where'], witness_sha256=sha256(wit).hexdigest(), format=w['format'], verifier=ver,
                                     control=control, rc=p.returncode, last=last[:160], stderr=p.stderr.strip()[-160:],
                                     verdict='accepted' if ok else 'rejected' if p.returncode == 1 and not p.stderr.strip() else 'failed to run'))
    log = subprocess.run(['git', 'log', '--format=%h %ad %s', '--date=short', '--', v['source_bytes'][0].split('|')[0]],
                         capture_output=True, text=True).stdout.strip().splitlines()
    for r in rows:
        r['provenance'] = log
    return rows


def main(workers=4):
    k05 = json.loads(K05.read_bytes())['rows']
    outside = [r for r in k05 if r['group'] == 'outside']
    assert len(outside) == 24
    w6 = {r['id']: r for r in map(json.loads, W6.read_text().splitlines())}
    want = {r['source']: r for r in outside}
    assert all(w6[r['w6_id']]['bytes_sha256'] == d for d, r in want.items())
    tracked = [p for p in subprocess.run(['git', 'ls-files', '-z'], capture_output=True, text=True, check=True).stdout.split('\0') if p]
    split = {}
    for p in tracked:
        m = re.fullmatch(r'(.*)\.part-(\d{4})', p)
        if m:
            split.setdefault(m.group(1), []).append(p)
    singles = [p for p in tracked if not re.fullmatch(r'.*\.part-\d{4}', p)]
    with Pool(workers, initializer=J9.init, initargs=(list(want),)) as pool:
        res = pool.map(J9.scan_file, singles, chunksize=32)
        res += pool.map(scan_joined, sorted((b, sorted(ps)) for b, ps in split.items()))
    per = {d: dict(id=r['w6_id'], name=r['name'], label=r['label'], h22_03_group=r['h22_03_group'], mentions=Counter(), mention_files=set(),
                   source_bytes=[], witness_shaped=[], usable=[]) for d, r in want.items()}
    unsupported, unreadable = [], []
    for r in res:
        unsupported += r['unsupported']
        unreadable += r['unreadable']
        for m in r['mentions']:
            for c in m['cases']:
                per[m['digest']]['mentions'][c] += 1
            per[m['digest']]['mention_files'].add(m['where'].split('|')[0].split('!')[0])
        for s in r['source_bytes']:
            per[s['digest']]['source_bytes'].append(s['where'])
        for w in r['witness_shaped']:
            per[w['digest']]['witness_shaped'].append(w)
            if w['usable']:
                per[w['digest']]['usable'].append(w['where'])
    # records naming the digests (timeouts and other non-witness evidence)
    files = sorted({f for e in per.values() for f in e['mention_files']})
    recs = [x for f in files if not f.endswith(' (joined)') and Path(f).suffix in ('.json', '.jsonl') for x in records_in(f, set(want))]
    # ambiguous names: tracked paths named after the id or the instance name
    names = []
    for d, e in per.items():
        pat = re.compile(rf"(^|[^0-9]){e['id']}([^0-9]|$)|(^|[^A-Za-z0-9]){re.escape(e['name'])}([^A-Za-z0-9_]|$)")
        for p in tracked:
            if pat.search(Path(p).name):
                names.append(dict(id=e['id'], path=p, digest_in_file=p in e['mention_files'] or any(s.split('!')[0].split('|')[0] == p for s in e['source_bytes'])))
    out = {}
    for d, e in per.items():
        rr = [x for x in recs if x['digest'] == d]
        out[e['id']] = dict(name=e['name'], label=e['label'], sha256=d, h22_03_group=e['h22_03_group'], mentions=dict(e['mentions']),
                            mention_files=sorted(e['mention_files']), source_bytes=sorted(e['source_bytes']),
                            witness_shaped=e['witness_shaped'], usable=sorted(e['usable']),
                            records=len(rr), record_results=dict(Counter(json.dumps(x['fields'], sort_keys=True) for x in rr)),
                            record_arm_results=dict(Counter(f"{a}:{v.get('result', v.get('status'))}" for x in rr for a, v in x['arms'].items())),
                            names=[n['path'] for n in names if n['id'] == e['id']],
                            ambiguous_names=[n['path'] for n in names if n['id'] == e['id'] and not n['digest_in_file']])
    pairs = [i for i, v in out.items() if v['source_bytes'] and complete_witnesses(v)]
    replays = [r for i in pairs for r in replay(i, out[i], [out[j] for j in pairs if j != i])]
    summ = dict(inputs=len(out), by_label=dict(Counter(v['label'] for v in out.values())),
                files_scanned=len(singles), split_files_joined=len(split), parts=sum(len(v) for v in split.values()),
                streams=sum(r['streams'] for r in res),
                inputs_with_mentions=sum(bool(v['mentions']) for v in out.values()),
                mention_cases=dict(sum((Counter(v['mentions']) for v in out.values()), Counter())),
                mention_files=len(files), mention_files_list=files,
                inputs_with_source_bytes=sorted(i for i, v in out.items() if v['source_bytes']),
                inputs_with_witness_shaped=sorted(i for i, v in out.items() if v['witness_shaped']),
                inputs_with_usable_witness=sorted(i for i, v in out.items() if v['usable']),
                source_witness_pairs=pairs, replays=[{k: r[k] for k in ('input', 'verifier', 'control', 'rc', 'verdict')} for r in replays],
                inputs_with_records=sum(bool(v['records']) for v in out.values()),
                record_arm_results=dict(sum((Counter(v['record_arm_results']) for v in out.values()), Counter())),
                inputs_with_timeout_records=sorted(i for i, v in out.items() if any('timeout' in k for k in v['record_arm_results']) or any('timeout' in k for k in v['record_results'])),
                names=len(names), ambiguous_names=sum(not n['digest_in_file'] for n in names),
                unsupported=dict(Counter(u['reason'] for u in unsupported)), unreadable=len(unreadable))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'inventory.json').write_text(json.dumps(dict(summary=summ, replays=replays, unreadable=unreadable, unsupported=unsupported, inputs=out,
                                                        records=recs, names=names), indent=1, default=sorted) + '\n')
    print(json.dumps({k: v for k, v in summ.items() if k != 'mention_files_list'}, indent=1))


if __name__ == '__main__':
    main()
