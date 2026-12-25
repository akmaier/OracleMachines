"""G26-02: verify every link in the midnight review's replay receipts.
The midnight review (af40eac19) ran the archived verifiers on all 212 F25-05 replacements and kept one receipt per
replacement in cnf-opus-dec26-midnight-review/replay.json: {line, id, verdict, evidence, verifier, result}. A receipt
names its F25-05 row only by line number. This module joins each receipt to that line of locations.tsv and to the
line's omitted file, and checks every link against existing records only (no verifier is run):
  table     locations.tsv is the reviewed F25-05 file, header and width exact; its (id, omitted) pairs are unique and
            equal the manifest's (original, deposit of a selected role) pairs (330);
  receipt   strict JSON (repeated keys rejected), exact keys and types; one receipt per line, on a line that has a
            replacement, and one for every such line (212); id and verdict equal the line's and the manifest's;
            evidence equals the line's set (selected = another copy, alternate = another answer); result accepted;
  record    the line's receipt link resolves in its pinned source (Dec 23 noon replay, Dec 24 noon extra, Dec 25 early
            alternatives, Dec 16 proof audit); its hashes equal the line's role digests, its label the verdict, and
            the receipt's verifier is the one the record names (the manifest set's for a proof-audit row);
  location  every role location is in E25-01's members.tsv with that content digest and in F25-06's member_bytes.tsv
            as equal; the omitted file supplies no role; the cnf is the original's source;
  summary   checked 212, originals 209, locations 476, locations_tsv = the table's sha256, and the result and verifier
            counters equal the counts recomputed from the receipts.
Validation (read-only): python3 -B -m experiments.claude_g26_02_replay_links --check [DIR]
DIR holds replay.json and locations.tsv (default: the reviewed files); prints OK or each error, exits 0 or 1.
The build writes the joined table and runs the command on disposable copies: a duplicated line, a skipped omission,
incorrect receipts with the right input, and changes to the omitted file of a repeated original.
Outputs: experiments/results/g26-02-replay-links/{links.tsv, controls.json}
Run from the repository root: python3 -B -m experiments.claude_g26_02_replay_links
Written by Opus (Claude Opus 5.5) for todo.md task G26-02.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from experiments import claude_f25_06_backup_check as f6

R = Path('experiments/results')
OUT = R / 'g26-02-replay-links'
MODULE = ('experiments/claude_f25_06_backup_check.py', '85cd013e39cffe3717f077120e50a9a735ae6f9162414dfb853d71168c88f879')
REPLAY = ('cnf-opus-dec26-midnight-review/replay.json', 'b9206470f05156841828f87cfcb8866dba8e3bc5670bf0470eb1aae5752f96e7')
LOCATIONS = 'f25-05-recovery-locations/locations.tsv'
MEMBER_BYTES = ('f25-06-backup-check/member_bytes.tsv', 'ea60f10e1c4211784678664cf8c973feaf13cf73fa6e33e9fed06d4e7052aa26')
TABLE = ['id', 'verdict', 'omitted', 'outcome', 'set', 'receipt', 'roles']
TOP = {'checked': int, 'locations': int, 'locations_tsv': str, 'originals': int, 'receipts': list, 'results': dict,
       'verifiers': dict}
RECEIPT = {'evidence': str, 'id': str, 'line': int, 'result': str, 'verdict': str, 'verifier': str}
EXPECT = dict(checked=212, originals=209, locations=476,
              verifiers={'experiments/results/cnf-opus-dec16-noon/check_saved.py': 7,
                         'verifier/verify_certificate_v11.py': 87, 'verifier/verify_certificate_v4.py': 1,
                         'verifier/verify_model.py': 117},
              results={'alternate SAT': 1, 'alternate UNSAT': 3, 'selected SAT': 116, 'selected UNSAT': 92})
OUTCOME = {'selected': 'another copy', 'alternate': 'another answer'}


class Bad(Exception):
    pass


def pin(path, digest):
    b = (R / path).read_bytes()
    assert sha256(b).hexdigest() == digest, path
    return b


def records():
    """The pinned existing records every link is resolved in."""
    assert sha256(Path(MODULE[0]).read_bytes()).hexdigest() == MODULE[1]
    read = f6.pinned
    return dict(
        manifest={m['id']: m for m in json.loads(read('c25-07-portable-manifest/manifest.json'))['manifest']},
        members={(r['deposit'], r['member']): r for r in f6.tsv(read('e25-01-backup-index/members.tsv'))},
        checked={(r['deposit'], r['member']): r for r in f6.tsv(pin(*MEMBER_BYTES))},
        noon=json.loads(read('cnf-opus-dec23-noon-review/replay.json'))['records'],
        extra=json.loads(read('cnf-opus-dec24-noon-review/extra.json')),
        early=json.loads(read('cnf-opus-dec25-early-review/audit.json'))['checked_alternatives'],
        proofs=[json.loads(x) for x in read('cnf-opus-dec16-noon/proof-audit.jsonl').splitlines()],
        reviewed_table=f6.PINS[LOCATIONS])


def resolve(src, link):
    try:
        name, path = link.split(' ', 1)
        if name == 'cnf-opus-dec23-noon-review/replay.json':
            return src['noon'][re.fullmatch(r"\$\.records\['([a-f0-9]{64})'\]", path)[1]]
        if name == 'cnf-opus-dec24-noon-review/extra.json':
            return src['extra'][int(re.fullmatch(r'\$\[(\d+)\]', path)[1])]
        if name == 'cnf-opus-dec25-early-review/audit.json':
            return src['early'][int(re.fullmatch(r'\$\.checked_alternatives\[(\d+)\]\.checked', path)[1])]['checked']
        if name == 'cnf-opus-dec16-noon/proof-audit.jsonl':
            return src['proofs'][int(re.fullmatch(r'line ([1-9]\d*)', path)[1]) - 1]
    except (ValueError, TypeError, KeyError, IndexError):
        pass
    raise Bad(f'receipt link {link!r} does not resolve')


def no_repeats(pairs):
    keys = [k for k, _ in pairs]
    if len(set(keys)) != len(keys):
        raise Bad(f'replay.json: repeated key {next(k for k in keys if keys.count(k) > 1)!r}')
    return dict(pairs)


def typed(obj, spec, where, errors):
    if not isinstance(obj, dict):
        errors.append(f'{where}: not an object')
        return False
    if set(obj) != set(spec):
        errors.append(f'{where}: keys {sorted(obj)}, expected {sorted(spec)}')
        return False
    bad = [k for k, t in spec.items() if type(obj[k]) is not t]
    for k in bad:
        errors.append(f'{where}.{k}: {type(obj[k]).__name__}, expected {spec[k].__name__}')
    return not bad


def read_table(b):
    try:
        text = b.decode('utf-8')
    except UnicodeDecodeError:
        raise Bad('locations.tsv: not UTF-8')
    head, *body = text.split('\n')
    if body and body[-1] == '':
        body.pop()
    if head.split('\t') != TABLE:
        raise Bad(f"locations.tsv header {head.split(chr(9))}, expected {TABLE}")
    rows = {}
    for n, line in enumerate(body, 2):
        cells = line.split('\t')
        if len(cells) != len(TABLE):
            raise Bad(f'locations.tsv line {n}: {len(cells)} cells, expected {len(TABLE)}')
        rows[n] = dict(zip(TABLE, cells))
    return rows


def link_line(src, n, row, errors):
    """The line's own links: receipt record, role locations, omitted file. Returns (verifier, locations)."""
    m = src['manifest'].get(row['id'])
    if m is None:
        errors.append(f"line {n}: unknown original {row['id']!r}")
        return None, set()
    where = f"line {n} ({row['id']})"
    if row['verdict'] != m['verdict']:
        errors.append(f"{where}: verdict {row['verdict']}, manifest {m['verdict']}")
    if row['outcome'] == 'no replacement':
        if any(row[k] for k in ('set', 'receipt', 'roles')):
            errors.append(f'{where}: no replacement, but set, receipt or roles given')
        return None, set()
    if OUTCOME.get(row['set']) != row['outcome']:
        errors.append(f"{where}: set {row['set']!r} with outcome {row['outcome']!r}")
    hashes, locs = {}, set()
    for loc in row['roles'].split(' '):
        try:
            role, value = loc.split('=', 1)
            digest, ref = value.split('@', 1)
            file, member = ref.split('!', 1)
        except ValueError:
            errors.append(f'{where}: malformed location {loc!r}')
            continue
        if role in hashes:
            errors.append(f'{where}: role {role} given twice')
        hashes[role] = digest
        locs.add((file, member))
        if file == row['omitted']:
            errors.append(f'{where}: the omitted file {file} supplies {role}')
        pinrow, checked = src['members'].get((file, member)), src['checked'].get((file, member))
        if pinrow is None or pinrow['content_sha256'] != digest:
            errors.append(f'{where}: {role} location {file}!{member} not in members.tsv with digest {digest[:16]}')
        if checked is None or checked['content_sha256'] != digest or checked['size_and_digests'] != 'equal':
            errors.append(f'{where}: {role} location {file}!{member} not checked equal in F25-06')
    selected = {k: v['sha256'] for k, v in m['set']['roles'].items()}
    if hashes.get('cnf') != m['source']:
        errors.append(f'{where}: cnf {str(hashes.get("cnf"))[:16]} is not the source')
    if (hashes == selected) != (row['set'] == 'selected'):
        errors.append(f"{where}: set {row['set']!r} but the roles {'are' if hashes == selected else 'are not'} "
                      'the selected set')
    try:
        rec = resolve(src, row['receipt'])
    except Bad as e:
        errors.append(f'{where}: {e}')
        return None, locs
    if 'hashes' in rec:
        if rec['hashes'] != hashes:
            errors.append(f"{where}: the receipt record {row['receipt']} holds other roles")
        if rec.get('label', m['verdict']) != m['verdict']:
            errors.append(f"{where}: the receipt record is labelled {rec['label']}")
        verifier = 'verifier/' + rec['verifier']
    else:
        if rec.get('id') != row['id'] or hashes != {'cnf': rec.get('sha256'), 'rup': rec.get('proof_sha256')}:
            errors.append(f"{where}: the proof-audit record {row['receipt']} is another input or proof")
        verifier = m['set']['verifier']
    return verifier, locs


def validate(directory, src=None):
    src = src or records()
    errors = []
    try:
        tb = (directory / 'locations.tsv').read_bytes()
        table = read_table(tb)
        replay = json.loads((directory / 'replay.json').read_bytes().decode('utf-8'), object_pairs_hook=no_repeats)
    except (Bad, OSError, ValueError) as e:
        return [str(e)], None
    if sha256(tb).hexdigest() != src['reviewed_table']:
        errors.append('locations.tsv differs from the reviewed F25-05 output')
    pairs = Counter((r['id'], r['omitted']) for r in table.values())
    expected = {(i, p['deposit']) for i, m in src['manifest'].items() for p in m['set']['roles'].values()}
    for k in sorted(p for p, c in pairs.items() if c > 1):
        errors.append(f'locations.tsv: ({k[0]}, {k[1]}) on {pairs[k]} lines')
    for k in sorted(expected - set(pairs)):
        errors.append(f'locations.tsv: omission ({k[0]}, {k[1]}) missing')
    for k in sorted(set(pairs) - expected):
        errors.append(f'locations.tsv: ({k[0]}, {k[1]}) is not a manifest omission')
    lines = {n: link_line(src, n, r, errors) for n, r in table.items()}

    if not typed(replay, TOP, 'replay.json', errors):
        return errors, None
    receipts = replay['receipts']
    by_line = Counter()
    joined, used = [], set()
    for i, rc in enumerate(receipts):
        if not typed(rc, RECEIPT, f'replay.json $.receipts[{i}]', errors):
            continue
        n = rc['line']
        by_line[n] += 1
        row = table.get(n)
        where = f"receipt {i} (line {n}, {rc['id']})"
        if row is None:
            errors.append(f'{where}: no such line in locations.tsv')
            continue
        verifier, locs = lines[n]
        if row['outcome'] == 'no replacement':
            errors.append(f"{where}: line {n} is an omission without replacement ({row['id']}, {row['omitted']})")
            continue
        for k, want in (('id', row['id']), ('verdict', row['verdict']), ('evidence', row['set']),
                        ('result', 'accepted'), ('verifier', verifier)):
            if rc[k] != want:
                errors.append(f'{where}: {k} {rc[k]!r}, the line links to {want!r}')
        used |= locs
        joined.append(dict(line=n, id=row['id'], verdict=row['verdict'], omitted=row['omitted'],
                           outcome=row['outcome'], evidence=rc['evidence'], verifier=rc['verifier'],
                           result=rc['result'], receipt=row['receipt'], locations=len(locs)))
    for n in sorted(k for k, c in by_line.items() if c > 1):
        errors.append(f'line {n} ({table[n]["id"] if n in table else "?"}): {by_line[n]} receipts')
    for n, r in sorted(table.items()):
        if r['outcome'] != 'no replacement' and n not in by_line:
            errors.append(f"line {n} ({r['id']}, omitting {r['omitted']}): replacement without a receipt")
    good = [rc for rc in receipts if isinstance(rc, dict) and set(rc) == set(RECEIPT)]
    recount = dict(checked=len(receipts), originals=len({rc['id'] for rc in good}), locations=len(used),
                   locations_tsv=sha256(tb).hexdigest(),
                   results=dict(Counter(f"{rc['evidence']} {rc['verdict']}" for rc in good)),
                   verifiers=dict(Counter(rc['verifier'] for rc in good)))
    for k, v in recount.items():
        if replay[k] != v:
            errors.append(f'replay.json {k}: {replay[k]!r}, recounted {v!r}')
        if k in EXPECT and v != EXPECT[k]:
            errors.append(f'{k}: recounted {v!r}, the review reports {EXPECT[k]!r}')
    return errors, sorted(joined, key=lambda j: j['line'])


# ---- controls on disposable copies -------------------------------------------------------------------------------

def recount(replay):
    """Make a changed copy self-consistent, so only the links can catch it."""
    rs = replay['receipts']
    replay.update(checked=len(rs), originals=len({r['id'] for r in rs}),
                  results=dict(Counter(f"{r['evidence']} {r['verdict']}" for r in rs)),
                  verifiers=dict(Counter(r['verifier'] for r in rs)))


def control(name, replay, table):
    replay = json.loads(json.dumps(replay))
    lines = table.split('\n')
    at = lambda n: next(i for i, r in enumerate(replay['receipts']) if r['line'] == n)
    cell = lambda n, k: lines[n - 1].split('\t')[TABLE.index(k)]
    cnf = lambda n: re.search(r'(?:^| )cnf=([0-9a-f]{64})@', cell(n, 'roles'))[1]

    def put(n, k, v):
        cells = lines[n - 1].split('\t')
        cells[TABLE.index(k)] = v
        lines[n - 1] = '\t'.join(cells)

    if name == 'duplicated line (00054, line 4)':
        replay['receipts'].insert(at(4) + 1, dict(replay['receipts'][at(4)]))
    elif name == 'duplicated line, another receipt moved onto it (00051 line 3 -> line 4)':
        replay['receipts'][at(3)]['line'] = 4
    elif name == 'skipped omission (random3__164_15, line 278)':
        del replay['receipts'][at(278)]
    elif name == 'skipped omission (02156, the alternate model)':
        del replay['receipts'][at(122)]
    elif name == 'receipt on the line without replacement (02582 line 148 -> 147)':
        replay['receipts'][at(148)]['line'] = 147
    elif name == 'incorrect receipt, right input: verifier v11 -> v4 (00054)':
        replay['receipts'][at(4)]['verifier'] = 'verifier/verify_certificate_v4.py'
    elif name == 'incorrect receipt, right input: evidence alternate -> selected (02156)':
        replay['receipts'][at(122)]['evidence'] = 'selected'
    elif name == 'incorrect receipt, right input: 02156 linked to its selected-model record':
        assert cell(122, 'receipt').startswith('cnf-opus-dec25-early-review')
        put(122, 'receipt', "cnf-opus-dec23-noon-review/replay.json $.records['%s']" % cnf(122))
    elif name == 'incorrect receipt, right input: 02582 linked to its selected-certificate record':
        put(148, 'receipt', "cnf-opus-dec23-noon-review/replay.json $.records['%s']" % cnf(148))
    elif name == 'omitted file of a repeated original changed (random3__164_15 line 277: cnf -> rup)':
        put(277, 'omitted', cell(278, 'omitted'))
    elif name == 'omitted files of a repeated original swapped (random3__164_15 lines 277, 278)':
        a, b = cell(277, 'omitted'), cell(278, 'omitted')
        put(277, 'omitted', b)
        put(278, 'omitted', a)
    elif name == 'omitted file of a repeated original changed (random3__200_22 line 318: rup -> another deposit)':
        put(318, 'omitted', 'experiments/results/d21-01-deposit/objects.tar.gz')
    else:
        assert name == 'unchanged'
    table = '\n'.join(lines)
    replay['locations_tsv'] = sha256(table.encode()).hexdigest()
    recount(replay)
    return json.dumps(replay, indent=2, sort_keys=True) + '\n', table


CONTROLS = ['unchanged', 'duplicated line (00054, line 4)',
            'duplicated line, another receipt moved onto it (00051 line 3 -> line 4)',
            'skipped omission (random3__164_15, line 278)', 'skipped omission (02156, the alternate model)',
            'receipt on the line without replacement (02582 line 148 -> 147)',
            'incorrect receipt, right input: verifier v11 -> v4 (00054)',
            'incorrect receipt, right input: evidence alternate -> selected (02156)',
            'incorrect receipt, right input: 02156 linked to its selected-model record',
            'incorrect receipt, right input: 02582 linked to its selected-certificate record',
            'omitted file of a repeated original changed (random3__164_15 line 277: cnf -> rup)',
            'omitted files of a repeated original swapped (random3__164_15 lines 277, 278)',
            'omitted file of a repeated original changed (random3__200_22 line 318: rup -> another deposit)']


def command(directory):
    p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_g26_02_replay_links', '--check',
                        str(directory)], capture_output=True, text=True)
    assert not p.stderr, p.stderr
    return dict(rc=p.returncode, output=p.stdout.strip().replace(str(directory), '<copy>').splitlines())


def main():
    if '--check' in sys.argv:
        i = sys.argv.index('--check')
        if len(sys.argv) > i + 1:
            directory = Path(sys.argv[i + 1])
        else:
            directory = Path(tempfile.mkdtemp(prefix='g26-02-'))
            for f, p in (('replay.json', REPLAY[0]), ('locations.tsv', LOCATIONS)):
                (directory / f).symlink_to((R / p).resolve())
        try:
            errors, _ = validate(directory)
        finally:
            if len(sys.argv) <= i + 1:
                shutil.rmtree(directory)
        print('OK' if not errors else '\n'.join(errors))
        sys.exit(1 if errors else 0)

    src = records()
    replay_b, table_b = pin(*REPLAY), f6.pinned(LOCATIONS)
    watched = {str(R / REPLAY[0]): REPLAY[1], str(R / LOCATIONS): src['reviewed_table']}
    tmp = Path(tempfile.mkdtemp(prefix='g26-02-'))
    try:
        (tmp / 'replay.json').write_bytes(replay_b)
        (tmp / 'locations.tsv').write_bytes(table_b)
        errors, joined = validate(tmp, src)
    finally:
        shutil.rmtree(tmp)
    assert not errors, errors
    assert len(joined) == 212 and len({j['id'] for j in joined}) == 209
    repeated = sorted(i for i, c in Counter(j['id'] for j in joined).items() if c > 1)
    mixed = sorted({r['id'] for r in f6.tsv(table_b) if r['outcome'] == 'no replacement'}
                   & {j['id'] for j in joined})
    assert repeated == ['random3__164_15', 'random3__200_22', 'random3__200_24'] and mixed == ['02582', 'random3__200_12']

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'links.tsv').open('w') as f:
        keys = list(joined[0])
        f.write('\t'.join(keys) + '\n')
        for j in joined:
            f.write('\t'.join(str(j[k]) for k in keys) + '\n')

    p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_g26_02_replay_links', '--check'],
                       capture_output=True, text=True)
    on_reviewed = dict(rc=p.returncode, output=p.stdout.strip().splitlines())
    assert on_reviewed == dict(rc=0, output=['OK']), on_reviewed
    replay, table = json.loads(replay_b), table_b.decode()
    results = []
    for name in CONTROLS:
        r_text, t_text = control(name, replay, table)
        tmp = Path(tempfile.mkdtemp(prefix='g26-02-'))
        try:
            (tmp / 'replay.json').write_text(r_text)
            (tmp / 'locations.tsv').write_text(t_text)
            res = command(tmp)
        finally:
            shutil.rmtree(tmp)
        semantic = [e for e in res['output'] if e != 'locations.tsv differs from the reviewed F25-05 output']
        if name == 'unchanged':
            assert res == dict(rc=0, output=['OK']), res
        else:
            # a self-consistent copy (counters and table digest rewritten): the links alone must catch it
            assert res['rc'] == 1 and semantic, (name, res)
        results.append(dict(case=name, table_changed=t_text != table, **res))
    for p, h in watched.items():
        assert sha256(Path(p).read_bytes()).hexdigest() == h, p

    out = dict(task='G26-02', inputs=dict(replay=dict(zip(('path', 'sha256'), REPLAY)),
                                          locations=dict(path=LOCATIONS, sha256=src['reviewed_table']),
                                          member_bytes=dict(zip(('path', 'sha256'), MEMBER_BYTES)),
                                          records={k: v for k, v in f6.PINS.items() if k != LOCATIONS},
                                          module=dict(zip(('path', 'sha256'), MODULE))),
               command='python3 -B -m experiments.claude_g26_02_replay_links --check [DIR]',
               confirmed=dict(EXPECT, repeated_originals=repeated, originals_with_an_unrecovered_omission=mixed,
                              by_outcome=dict(Counter(j['outcome'] for j in joined))),
               on_reviewed=on_reviewed, controls=results, originals_unchanged=watched)
    (OUT / 'controls.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    for r in results:
        print(r['rc'], r['case'], '|', ' | '.join(r['output'])[:240])


if __name__ == '__main__':
    main()
