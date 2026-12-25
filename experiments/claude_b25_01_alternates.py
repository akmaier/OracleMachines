"""B25-01: independent check of the six alternate answers in the Dec 25 early review, file omission by file omission.
Inputs (read only, pinned): the early review's audit.json (six alternates, 17 originals and their timed-loss files);
I22-05's index (the 45 named deposits and the alternates' records); the Dec 14 index (02582's alternate); A25-06's 220
timed sets; T24-02's 282 qualifying positions.
  content    every one of the 45 files is read by content here (tar members, gzip or plain bytes), independently of A25-05
             and of the review's own scan, and the copies of each alternate role are listed;
  omission   for each original, every file whose omission removes all its timed sets (the review's timed_loss) is taken
             in turn. The alternate is assembled only from the other 44 files: each role is read from the first surviving
             file that holds its digest. A role with no surviving copy makes the check unavailable, not failed;
  replay     an assembled alternate is checked with the Dec 23 noon verify(), which runs the unchanged verify_model.py or
             verify_certificate_v11.py serially in a temporary directory;
  classes    fully protected (an answer is checked under every relevant omission), partly protected (some omissions only),
             negative (no relevant omission leaves an answer);
  controls   an invalid model and a truncated proof on copies are rejected by the checker itself (invalid, not
             unavailable); the timing credit is unchanged: no alternate set is one of the 220 timed sets or the roles of
             a qualifying position.
No producer or solver is run. No deposit is written.
Output: experiments/results/b25-01-alternates/alternates.json
Run from the repository root: python3 -m experiments.claude_b25_01_alternates
Written by Opus (Claude Opus 5.5) for todo.md task B25-01.
"""
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tarfile

R = Path('experiments/results')
OUT = R / 'b25-01-alternates'
REPLAY = R / 'cnf-opus-dec23-noon-review/replay.py'
PINS = {'cnf-opus-dec25-early-review/audit.json': '48751580c9e983c6482b01a4b9de22b80b41e8914d50cd68e6d7b11638f086b6',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'k22-04-dec14-index/index.json': '15ccc3248d64fa99afde758957462cdf3380341171358eb196f84646fe309069',
        'a25-06-single-file/single_file.json': '9428483138f2705b6419c12a5fb9099da0e1740264ea7fedb352b916308579f2',
        't24-02-positions-table/positions.json': '110867f3cc8350914b0c4c37b3d0f21c4e31a81c7266bf17bab32c37beaf3c41'}
FULL = {'02156', '992c071e4b8fe218', 'a2e7b37318bada8d'}
PART = {'02807', '02582'}
NEG = {'02871'}


def js(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def members(name):
    """(digest, bytes) of every stored body in one deposit file"""
    p = R / name
    if p.name.endswith(('.tar.gz', '.tgz', '.tar')):
        with tarfile.open(p) as t:
            for m in t:
                if m.isfile():
                    b = t.extractfile(m).read()
                    b = gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b
                    yield sha256(b).hexdigest(), b
    else:
        b = p.read_bytes()
        b = gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b
        yield sha256(b).hexdigest(), b


def main():
    rp = runpy.run_path(str(REPLAY))
    audit = js('cnf-opus-dec25-early-review/audit.json')
    index = js('i22-05-aggregate-index/index.json')['rows']
    dec14 = js('k22-04-dec14-index/index.json')['trials']
    timed_sets = {tuple(sorted(s['roles'].items())) for s in js('a25-06-single-file/single_file.json')['rows']}
    qualifying = js('t24-02-positions-table/positions.json')['table']
    assert len(timed_sets) == 220 and len(qualifying) == 282
    qual_sets = {tuple(sorted(r['roles'].items())) for r in qualifying if r['roles']}

    files = sorted({loc.removesuffix(' (gzip)').split('!')[0].removeprefix('experiments/results/')
                    for r in index for x in r['refs'] for locs in x.get('deposits', {}).values() for loc in locs})
    assert len(files) == 45
    alts = audit['checked_alternatives']
    details = {d['id']: d for d in audit['details']}
    assert len(alts) == 6 and {a['id'] for a in alts} == FULL | PART | NEG and len(details) == 17
    wanted = {h for a in alts for h in a['checked']['hashes'].values()}

    # independent content scan of all 45 files, keeping only the alternate roles
    where, body = defaultdict(list), {}
    for f in files:
        for h, b in members(f):
            if h in wanted:
                if f not in where[h]:
                    where[h].append(f)
                assert body.setdefault(h, b) == b
    assert wanted <= where.keys()

    def records(src, roles):
        """every I22-05 reference or Dec 14 trial whose roles are exactly this set"""
        out = [dict(run=x['run'], call=x['call'], timeout=x['timeout'], historical=x['historical'])
               for r in index if r['source'] == src for x in r['refs'] if x['roles'] == roles]
        out += [dict(run='Dec14', call=t['member'], timeout=not t['completed'], historical=False)
                for t in dec14 if t['original_sha256'] == src and roles == {'cnf': src, 'cert.json': t['witness_sha256']}]
        return out

    rows = []
    for a in sorted(alts, key=lambda a: a['id']):
        src, roles, label = a['source'], a['checked']['hashes'], a['checked']['label']
        d = details[a['id']]
        assert d['source'] == src and d['verdict'] == label
        key = tuple(sorted(roles.items()))
        assert key not in timed_sets and key not in qual_sets            # timing credit unchanged
        recs = records(src, roles)
        assert recs and not any(r['timeout'] or r['historical'] for r in recs)
        assert {r['run'] for r in recs} >= {a['run']}
        copies = {role: where[h] for role, h in sorted(roles.items())}
        assert copies == a['locations'], a['id']                         # my scan agrees with the review's
        omissions = []
        for omit in d['timed_loss']:
            surviving = [f for f in files if f != omit]
            assert len(surviving) == 44
            src_of = {role: next((f for f in surviving if f in where[h]), None) for role, h in roles.items()}
            missing = sorted(role for role, f in src_of.items() if f is None)
            res = dict(omitted=omit, read_from=dict(sorted(src_of.items())), missing_roles=missing)
            if missing:
                res['check'] = 'unavailable'
            else:
                bodies = {}
                for role, f in src_of.items():
                    got = dict(members(f))[roles[role]]                   # bytes re-read from that surviving file
                    bodies[role] = got
                out = rp['verify'](src, label, bodies, roles)
                res['check'] = f"accepted by {out['verifier']}"
            omissions.append(res)
        ok = [o for o in omissions if o['check'] != 'unavailable']
        cls = 'fully protected' if len(ok) == len(omissions) else 'partly protected' if ok else 'negative'
        assert a['id'] in {'fully protected': FULL, 'partly protected': PART, 'negative': NEG}[cls]
        assert sorted(o['omitted'] for o in ok) == a['survives_when_omitted']
        rows.append(dict(id=a['id'], source=src, verdict=label, roles=roles, records=recs, copies=copies,
                         timed_loss=d['timed_loss'], omissions=omissions, protection=cls,
                         timed_set=False, qualifying_position=False))

    # controls on copies: the checker itself rejects an invalid witness (invalid, distinct from unavailable)
    controls = []
    sat = next(r for r in rows if r['id'] == '02156')
    m = json.loads(body[sat['roles']['model.json']])
    m['true'] = []
    bad = json.dumps(m).encode()
    b = {'cnf': body[sat['roles']['cnf']], 'model.json': bad}
    try:
        rp['verify'](sat['source'], 'SAT', b, {k: sha256(v).hexdigest() for k, v in b.items()})
        rejected = False
    except AssertionError:
        rejected = True
    assert rejected
    controls.append(dict(id='02156', copy='model with every variable false', outcome='rejected by verify_model.py'))
    un = next(r for r in rows if r['id'] == '992c071e4b8fe218')
    rup = body[un['roles']['rup']]
    lines = rup.splitlines(keepends=True)
    cut = b''.join(lines[:-2] + lines[-1:])                              # drop the last lemma before the empty clause
    b = {'cnf': body[un['roles']['cnf']], 'cert.json': body[un['roles']['cert.json']], 'rup': cut}
    try:
        rp['verify'](un['source'], 'UNSAT', b, {k: sha256(v).hexdigest() for k, v in b.items()})
        rejected = False
    except AssertionError:
        rejected = True
    assert rejected
    controls.append(dict(id='992c071e4b8fe218', copy='proof without its last lemma',
                         outcome='rejected by verify_certificate_v11.py'))

    summary = dict(
        alternates=len(rows), omissions_checked=sum(len(r['omissions']) for r in rows),
        accepted=sum(o['check'] != 'unavailable' for r in rows for o in r['omissions']),
        unavailable=sum(o['check'] == 'unavailable' for r in rows for o in r['omissions']),
        protection={c: sorted(r['id'] for r in rows if r['protection'] == c)
                    for c in ('fully protected', 'partly protected', 'negative')},
        verdicts=dict(Counter(r['verdict'] for r in rows)),
        timing_credit='unchanged: no alternate set is a timed set or a qualifying position')
    out = dict(summary=summary, rows=rows, controls=controls, files=files)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'alternates.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
