"""M23-10: the 116 RUP declarations of K22-07 reconciled with the source and proof inventories, each placed in exactly one
outcome by the first requirement it cannot meet:
  certificate unidentified       no witness digest is declared (maps.json records only the kind 'rup');
  certificate bytes missing      a digest is declared but no located bytes hash to it;
  proof reference absent         the certificate's bytes are located but it names no proof file;
  named file absent              it names a proof file that is not a member beside it;
  requirement unverified         certificate and named proof are present, but the source bytes are not located, so
                                 the proof cannot be checked against its formula;
  file verified                  certificate, proof and source are present and the certificate binds the source
                                 (cnf_sha256) -- reached only if a source is located (no checker is run here).
Inventories, read only: K22-07's audit.json records (declaration, source_locations, witness_locations); the Dec 13
new-refutations.tar.gz members (rehashed in memory); the Dec 13 x127 sources are looked up by digest in the same archive
and in K22-07's source locations.
Denominators: by trial (each declaration) and by original (distinct source digest; an original takes the furthest
outcome any of its declarations reaches).
Inert metadata copies (in memory, on copies of the located certificate and of the archive member map): the proof file
renamed; the certificate's 'proof' field removed; the witness digest altered; the witness digest removed; and a source
member added under the certificate's cnf_sha256 name without bytes that hash to it. Each must move only its own
declaration, to the expected outcome.
Output: experiments/results/m23-10-rup-outcomes/outcomes.json.
Run from the repository root: python3 -m experiments.claude_m23_10_rup_outcomes
Written by Opus (Claude Opus 5.5) for todo.md task M23-10.
"""
from collections import Counter, defaultdict
import copy
from hashlib import sha256
import json
from pathlib import Path
import tarfile

R = Path('experiments/results')
OUT = R / 'm23-10-rup-outcomes'
ORDER = ['certificate unidentified', 'certificate bytes missing', 'proof reference absent', 'named file absent', 'requirement unverified', 'file verified']


def outcome(rec, members, by_digest):
    w = rec.get('witness')
    if not w:
        return 'certificate unidentified', {}
    if w not in by_digest:
        return 'certificate bytes missing', dict(witness=w)
    name = by_digest[w]
    try:
        cert = json.loads(members[name])
    except ValueError:
        return 'certificate bytes missing', dict(witness=w, note='located bytes are not JSON')
    p = cert.get('proof')
    det = dict(certificate=name, cnf_sha256=cert.get('cnf_sha256'), binds_declared_source=cert.get('cnf_sha256') == rec['source'])
    if not p:
        return 'proof reference absent', det
    det['proof'] = p
    if p not in members:
        return 'named file absent', det
    det['proof_sha256'] = sha256(members[p]).hexdigest()
    src = rec['source'] in by_digest or bool(rec.get('source_locations'))
    if not src or not det['binds_declared_source']:
        return 'requirement unverified', dict(det, source_located=src)
    return 'file verified', dict(det, source_located=True)


def classify(recs, members):
    by_digest = {sha256(b).hexdigest(): n for n, b in members.items()}
    out = []
    for i, r in enumerate(recs):
        o, det = outcome(r, members, by_digest)
        out.append(dict(i=i, file=r['file'].split('/')[-1], id=r['id'], arm=r['arm'], source=r['source'], control=r['control'], truth=r['truth'],
                        k22_07_missing=r['missing'], outcome=o, detail=det))
    return out


def tallies(rows):
    by_orig = defaultdict(list)
    for r in rows:
        by_orig[r['source']].append(ORDER.index(r['outcome']))
    return dict(by_trial=dict(Counter(r['outcome'] for r in rows)), trials=len(rows),
                by_original=dict(Counter(ORDER[max(v)] for v in by_orig.values())), originals=len(by_orig),
                by_file=dict(Counter(f"{r['file']} / {r['outcome']}" for r in rows)))


def main():
    a = json.loads((R / 'k22-07-deposit-audit/audit.json').read_bytes())
    recs = [r for r in a['records'] if r['status'] != 'no declaration' and r['kind'] == 'rup']
    with tarfile.open(R / 'cnf-opus-dec13-review/new-refutations.tar.gz') as tf:
        members = {m.name: tf.extractfile(m).read() for m in tf.getmembers() if m.isfile()}
    rows = classify(recs, members)
    base = tallies(rows)
    loc = next(r for r in rows if r['outcome'] in ('requirement unverified', 'file verified'))
    cert_name = loc['detail']['certificate']

    def fx(name, mut, want, target=loc['i']):
        rc, mc = copy.deepcopy(recs), dict(members)
        mut(rc, mc)
        new = classify(rc, mc)
        changed = [r['i'] for r, b in zip(new, rows) if r['outcome'] != b['outcome']]
        got = new[target]['outcome']
        return dict(fixture=name, target=f"{rows[target]['id']} {rows[target]['arm']}", outcome=got, expected=want, changed=len(changed),
                    tallies=tallies(new)['by_trial'], ok=got == want and changed in ([target], []) and (changed == [target]) == (want != rows[target]['outcome']))

    def rename_proof(rc, mc):
        p = json.loads(mc[cert_name])['proof']
        mc[p + '.renamed'] = mc.pop(p)

    def drop_field(rc, mc):
        c = json.loads(mc[cert_name])
        c.pop('proof')
        b = json.dumps(c).encode()
        mc[cert_name] = b
        rc[loc['i']]['witness'] = sha256(b).hexdigest()

    def alter_digest(rc, mc):
        rc[loc['i']]['witness'] = 'e' * 64

    def drop_digest(rc, mc):
        rc[loc['i']]['witness'] = None

    def fake_source(rc, mc):
        mc[rc[loc['i']]['source'] + '.cnf'] = b'p cnf 1 1\n1 0\n'
    tests = [
        fx('proof file renamed in the member map (metadata copy)', rename_proof, 'named file absent'),
        fx("certificate's 'proof' field removed (re-hashed copy, declaration follows it)", drop_field, 'proof reference absent'),
        fx('declared witness digest altered', alter_digest, 'certificate bytes missing'),
        fx('declared witness digest removed', drop_digest, 'certificate unidentified'),
        fx('a member named after the source digest, bytes not hashing to it', fake_source, 'requirement unverified'),
    ]
    summ = dict(tallies=base, k22_07_missing_proof=sum('proof' in r['k22_07_missing'] for r in rows),
                k22_07_missing_proof_by_outcome=dict(Counter(r['outcome'] for r in rows if 'proof' in r['k22_07_missing'])),
                located=[dict(id=r['id'], arm=r['arm'], outcome=r['outcome'], **r['detail']) for r in rows if r['detail'].get('certificate')],
                tests_ok=sum(t['ok'] for t in tests), tests=len(tests))
    assert all(t['ok'] for t in tests), tests
    assert base['trials'] == 116 and base['originals'] == 79
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'outcomes.json').write_text(json.dumps(dict(summary=summ, tests=tests, rows=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))
    for t in tests:
        print(t['ok'], t['fixture'], t['outcome'], t['changed'])


if __name__ == '__main__':
    main()
