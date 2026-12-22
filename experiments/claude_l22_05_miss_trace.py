"""L22-05: the 22 X251 misses without a checked file, traced to the earliest retained evidence.
The 22 are K22-06's inputs other than 02498 and 02902 (the two timeout certificates). Only what K22-06 located is used:
its mention files (every tracked file whose content names the input's W6 bytes_sha256) and its name hits, plus the
complete W6 panel files (tracked */w6/run.jsonl with 3,500 rows), which are read by id.
  records   every JSON / JSON-lines object in a mention file that names the digest as one of its own values, with
            file, line or JSON path, the key that holds the digest, and per arm (a sub-object with a result / status /
            answer) its result, classed as
              reported success  certified, verified, model, SAT, refuted, success, ACCEPT (a worker or checker report),
              offline label     a label from an offline solver that is marked unchecked (e.g. 'UNSAT (z3, unchecked)'),
              timeout           timeout, unknown (<n> s),
              declined / none / error,
              label only        an object with only a truth / label field;
            and the fields it carries: source (the key holding the digest), witness (keys naming a witness, model,
            certificate, proof or artifact, and 64-hex values under other keys), other source digests (64-hex values
            under keys naming source / bytes / norm / cnf / original), timing (keys naming cpu / time / wall / seconds);
  earliest  each file's first tracked commit (git log --diff-filter=A, oldest), per input and per class;
  panels    each complete W6 panel file: the input's row by id, whether that row names the digest, its result; a
            panel without a row for the id is a missing record in that file (no wider absence is inferred);
  names     K22-06's nine name-only files: whether the id or the instance name occurs with another source digest in
            tracked JSON / JSON-lines rows (git grep by id or name; rows with an id / name field and a 64-hex value under
            a source key: sha256, bytes_sha256, source_sha256, cnf_sha256, original_sha256, source),
            i.e. whether a name can stand for different bytes; plus an inert fixture in a temporary directory (two
            files named 02188.rup.gz with different bytes, one record naming 02188 with another digest) on which a
            name resolver must return 'ambiguous' and a digest resolver 'not located'.
Output: experiments/results/l22-05-miss-trace/trace.json.
Run from the repository root: python3 -m experiments.claude_l22_05_miss_trace      (a few minutes: git grep / git log)
Written by Opus (Claude Opus 5.5) for todo.md task L22-05.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import subprocess
import tempfile

R = Path('experiments/results')
OUT = R / 'l22-05-miss-trace'
HEX = re.compile(r'^[0-9a-fA-F]{64}$')
ARMF = ('result', 'status', 'answer', 'verdict', 'outcome', 'cls')
TIMING = re.compile(r'(cpu|time|wall|seconds|_s$|elapsed)', re.I)
SOURCE_KEYS = ('sha256', 'bytes_sha256', 'source_sha256', 'cnf_sha256', 'original_sha256', 'source')
WITNESS = re.compile(r'(witness|model|cert|proof|artifact|checked|rup|drat)', re.I)


def classify(v):
    s = str(v).lower()
    if 'unchecked' in s:
        return 'offline label'
    if s.startswith('timeout') or s.startswith('unknown'):
        return 'timeout'
    if s in ('declined', 'none', 'error', 'null', 'decline') or s.startswith('error'):
        return 'declined / none / error'
    if s in ('certified', 'verified', 'model', 'sat', 'unsat', 'refuted', 'success', 'accept') or s.startswith(('certified', 'accept')):
        return 'reported success'
    return f'other: {v}'


def walk(x, path='$'):
    if isinstance(x, dict):
        yield path, x
        for k, v in x.items():
            yield from walk(v, f'{path}.{k}')
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from walk(v, f'{path}[{i}]')


def docs(path):
    text = Path(path).read_text()
    if path.endswith('.jsonl'):
        for n, line in enumerate(text.splitlines(), 1):
            try:
                yield f'line {n}', json.loads(line)
            except ValueError:
                pass
    else:
        try:
            yield '', json.loads(text)
        except ValueError:
            pass


def fields_of(o, digest):
    """keys holding the digest; witness fields (named digests / paths); other source digests; timing fields"""
    src = sorted(k for k, v in o.items() if isinstance(v, str) and v.lower() == digest)
    wit, other_src, tim = set(), set(), set()
    for p, sub in walk(o):
        for k, v in sub.items():
            if isinstance(v, (dict, list)):
                continue
            loc = f'{p}.{k}'[2:]
            if isinstance(v, str) and HEX.match(v) and v.lower() != digest:
                if re.search(r'(source|byte|norm|cnf|original)', k, re.I):
                    other_src.add(loc)
                else:
                    wit.add(loc + ' (64-hex)')
            elif WITNESS.search(k) and v not in (None, '', False):
                wit.add(loc)
            if TIMING.search(k) and isinstance(v, (int, float)) and not isinstance(v, bool):
                tim.add(loc)
    return src, sorted(wit), sorted(other_src), sorted(tim)


def arms_of(o):
    arms = {}
    for k, v in o.items():
        if isinstance(v, dict) and any(f in v for f in ARMF):
            r = next(v[f] for f in ARMF if f in v)
            c = classify(r)
            arms[k] = dict(result=r, cls='offline label' if 'offline' in k.lower() and c == 'reported success' else c)
    if not arms and any(f in o for f in ('result', 'status', 'verdict')):
        r = next(o[f] for f in ('result', 'status', 'verdict') if f in o)
        if isinstance(r, dict):                     # a result per run (e.g. D21-10's {run_arm: result})
            arms.update({k: dict(result=v, cls=classify(v)) for k, v in r.items() if not isinstance(v, (dict, list))})
        else:
            arms['(record)'] = dict(result=r, cls=classify(r))
    return arms


def first_commit(path):
    p = subprocess.run(['git', 'log', '--diff-filter=A', '--format=%h %aI', '--', path], capture_output=True, text=True)
    lines = p.stdout.split('\n')
    lines = [l for l in lines if l.strip()]
    return lines[-1].split() if lines else [None, None]


def records(inputs, files):
    out = defaultdict(list)
    want = {v['sha256']: k for k, v in inputs.items()}
    for f in files:
        if not f.endswith(('.json', '.jsonl')):
            continue
        for where, doc in docs(f):
            for p, o in walk(doc):
                hit = {v.lower() for v in o.values() if isinstance(v, str)} & set(want)
                for d in hit:
                    src, wit, osrc, tim = fields_of(o, d)
                    arms = arms_of(o)
                    lab = {k: o[k] for k in ('truth', 'label') if k in o and not isinstance(o[k], (dict, list))}
                    out[want[d]].append(dict(file=f, at=f'{where} {p}'.strip(), source_keys=src, witness_fields=wit, other_source_digests=osrc, timing_fields=tim,
                                             arms=arms, labels=lab,
                                             classes=sorted({a['cls'] for a in arms.values()}) or (['label only'] if lab else ['no result field'])))
    return out


def panels(inputs):
    out = {}
    files = subprocess.run(['git', 'ls-files', 'experiments/results/*w6/run.jsonl'], capture_output=True, text=True).stdout.split()
    for f in files:
        rows = [json.loads(l) for l in Path(f).read_text().splitlines() if l.strip()]
        ids = {str(r.get('id')) for r in rows}
        if len(rows) != 3500 or len(ids) != 3500:
            continue
        by = {str(r.get('id')): r for r in rows}
        for i, v in inputs.items():
            r = by.get(i)
            names = r and any(isinstance(x, str) and x.lower() == v['sha256'] for x in r.values())
            arms = arms_of(r) if r else {}
            out.setdefault(i, []).append(dict(file=f, first_commit=first_commit(f), row=r is not None, row_names_digest=bool(names),
                                              arms=arms, timing_fields=fields_of(r, v['sha256'])[3] if r else []))
    return out


def collisions(inputs):
    """ids and instance names of the inputs seen with another 64-hex sha256 in tracked JSON rows"""
    pats = sorted({k for k in inputs} | {v['name'] for v in inputs.values()})
    args = ['git', 'grep', '-l', '-F']
    for p in pats:
        args += ['-e', p]
    files = subprocess.run(args + ['--', 'experiments/results/*.json', 'experiments/results/*.jsonl'], capture_output=True, text=True).stdout.split()
    seen = defaultdict(lambda: defaultdict(set))
    for f in files:
        try:
            ds = list(docs(f))
        except (OSError, UnicodeDecodeError):
            continue
        for _, doc in ds:
            for p, o in walk(doc):
                shas = {v.lower() for k, v in o.items() if isinstance(v, str) and HEX.match(v) and k in SOURCE_KEYS}
                if not shas:
                    continue
                for key in ('id', 'name', 'source', 'instance'):
                    v = o.get(key)
                    if isinstance(v, str) and v in pats:
                        for s in shas:
                            seen[v][s].add(f)
    out = {}
    for i, v in inputs.items():
        for label, key in (('id', i), ('name', v['name'])):
            other = {s: sorted(fs) for s, fs in seen[key].items() if s != v['sha256']}
            out.setdefault(i, {})[label] = dict(value=key, rows_with_own_digest_files=len(seen[key].get(v['sha256'], ())),
                                                other_digests=len(other), example=dict(list(other.items())[:3]))
    return out, len(files)


def fixture():
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / 'a').mkdir()
        (t / 'b').mkdir()
        (t / 'a' / '02188.rup.gz').write_bytes(b'\x1f\x8b fixture A')
        (t / 'b' / '02188.rup.gz').write_bytes(b'\x1f\x8b fixture B')
        (t / 'rec.json').write_text(json.dumps(dict(id='02188', sha256='1' * 64, result='certified')))
        want = '2' * 64
        by_name = sorted(str(p.relative_to(t)) for p in t.rglob('*02188*'))
        recs = [json.loads((t / 'rec.json').read_text())]
        by_digest = [r for r in recs if r['sha256'] == want]
        name_ids = [r for r in recs if r['id'] == '02188']
    name = 'ambiguous' if len(by_name) > 1 else 'unique' if by_name else 'not located'
    dig = 'located' if by_digest else 'not located'
    return dict(files_named=by_name, name_resolver=name, digest_resolver=dig,
                record_with_id_but_other_digest=len(name_ids) == 1 and not by_digest,
                ok=name == 'ambiguous' and dig == 'not located')


def main():
    inv = json.loads((R / 'k22-06-miss-inventory/inventory.json').read_bytes())
    inputs = {k: v for k, v in inv['inputs'].items() if k not in ('02498', '02902')}
    assert len(inputs) == 22
    files = sorted({f for v in inputs.values() for f in v['mention_files']})
    recs = records(inputs, files)
    commits = {f: first_commit(f) for f in files}
    pan = panels(inputs)
    col, col_files = collisions(inputs)
    fx = fixture()
    assert fx['ok'], fx
    rows = []
    for i, v in sorted(inputs.items()):
        rs = recs.get(i, [])
        for r in rs:
            r['first_commit'] = commits[r['file']]
        by_cls = defaultdict(list)
        for r in rs:
            for c in r['classes']:
                by_cls[c].append(r)
        earliest = {c: min(((x['first_commit'][1], x['first_commit'][0], x['file'], x['at']) for x in xs), default=None) for c, xs in sorted(by_cls.items())}
        succ = by_cls.get('reported success', [])
        p = pan.get(i, [])
        rows.append(dict(
            w6_id=i, name=v['name'], label=v['label'], sha256=v['sha256'],
            records=len(rs), files=len({r['file'] for r in rs}), classes=dict(sorted(Counter(c for r in rs for c in r['classes']).items())),
            earliest={c: dict(date=e[0], commit=e[1], file=e[2], at=e[3]) for c, e in earliest.items() if e},
            earliest_any=min(((r['first_commit'][1], r['first_commit'][0], r['file']) for r in rs), default=None),
            reported_success=[dict(file=r['file'], at=r['at'], arms={k: a['result'] for k, a in r['arms'].items() if a['cls'] == 'reported success'},
                                   witness_fields=r['witness_fields'], other_source_digests=r['other_source_digests'],
                                   timing_fields=r['timing_fields'], first_commit=r['first_commit']) for r in succ],
            located=dict(source_key_records=sum(bool(r['source_keys']) for r in rs),
                         source_keys=dict(Counter(k for r in rs for k in r['source_keys'])),
                         records_with_witness_field=sum(bool(r['witness_fields']) for r in rs),
                         witness_fields=dict(Counter(re.sub(r'\[\d+\]', '[]', w) for r in rs for w in r['witness_fields'])),
                         records_with_other_source_digest=sum(bool(r['other_source_digests']) for r in rs),
                         records_with_timing_field=sum(bool(r['timing_fields']) for r in rs),
                         success_records_with_witness_field=sum(bool(r['witness_fields']) for r in succ),
                         success_records_with_timing_field=sum(bool(r['timing_fields']) for r in succ),
                         source_bytes=v['source_bytes'], witness_files=v['witness_shaped']),
            panels=dict(complete_w6_panels=len(p), with_row=sum(x['row'] for x in p), row_names_digest=sum(x['row_names_digest'] for x in p),
                        rows_by_id_only=[x['file'] for x in p if x['row'] and not x['row_names_digest']],
                        missing_row=[x['file'] for x in p if not x['row']],
                        results=dict(Counter(a['cls'] for x in p for a in x['arms'].values()))),
            names=dict(files=v['ambiguous_names'], collisions=col[i]),
            record_list=rs))
    summ = dict(
        inputs=len(rows), by_label=dict(Counter(r['label'] for r in rows)), mention_files=len(files),
        records=sum(r['records'] for r in rows),
        inputs_by_strongest_class=dict(Counter(next((c for c in ('reported success', 'offline label', 'timeout', 'declined / none / error', 'label only') if c in r['classes']), 'none') for r in rows)),
        reported_success_inputs={r['w6_id']: [sorted(x['arms'].items()) for x in r['reported_success']] for r in rows if r['reported_success']},
        success_records=sum(len(r['reported_success']) for r in rows),
        success_records_with_witness_field=sum(r['located']['success_records_with_witness_field'] for r in rows),
        success_records_with_timing_field=sum(r['located']['success_records_with_timing_field'] for r in rows),
        source_bytes_located=sum(bool(r['located']['source_bytes']) for r in rows),
        witness_files_located=sum(bool(r['located']['witness_files']) for r in rows),
        earliest_any={r['w6_id']: r['earliest_any'][:2] for r in rows},
        panels=dict(complete=len({x['file'] for p in pan.values() for x in p}),
                    missing_rows={r['w6_id']: r['panels']['missing_row'] for r in rows if r['panels']['missing_row']},
                    rows_by_id_only=dict(Counter(f for r in rows for f in r['panels']['rows_by_id_only']))),
        name_collisions=dict(id_with_other_digest=sorted(r['w6_id'] for r in rows if r['names']['collisions']['id']['other_digests']),
                             name_with_other_digest=sorted(r['w6_id'] for r in rows if r['names']['collisions']['name']['other_digests']),
                             named_files={r['w6_id']: r['names']['files'] for r in rows if r['names']['files']},
                             files_searched=col_files),
        fixture=fx)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'trace.json').write_text(json.dumps(dict(summary=summ, inputs=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
