"""I22-04: overlap of the X253 evidence at three levels of identity, from stored files only.
Collections: the three archives with X253 witnesses (cnf-opus-dec16-noon/paired-evidence, cnf-opus-dec16-review/
ripple-replays, g22-11-aj5-replication/bundles; records re-derived from the archive bytes with I22-02's derive(), one per
H22-04 candidate) and the raw RUP checks (cnf-opus-dec16-noon/proofs + proof-audit.jsonl; the files are hashed here).
Levels (all by full sha256; file names never enter an identity):
  original CNF     the source bytes stored beside the witness (= the manifest digest; asserted);
  main witness     the witness JSON (model.json / cert.json); for a raw check, the decompressed proof (it has no wrapper);
  full role set    {role: digest}: cnf, witness and proof (if any) for a bundle record; cnf and proof for a raw check.
Proof bytes are also compared on their own (bundled .rup vs raw proof).
Per level: records and distinct items per collection, pairwise intersections, the union, and inputs with more than one
distinct item. random3__200_0 and random3__200_12 are spelled out by full digest.
Tests on copies (temporary archive copies, original files untouched):
  duplicate records   a copy of paired-evidence with one witness and its cnf added again under new names: record count
                      grows by one, every distinct count stays the same;
  swapped filenames   a copy with two model.json members' names exchanged: the digest-level sets stay the same, the
                      name-level attribution changes for both, and the binding check (witness cnf_sha256 = source beside
                      it = manifest digest) fails for both.
Output: experiments/results/i22-04-identity-levels/levels.json.
Run from the repository root: python3 -m experiments.claude_i22_04_identity_levels
Written by Opus (Claude Opus 5.5) for todo.md task I22-04.
"""
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import io
from itertools import combinations
import json
from pathlib import Path
import tarfile
import tempfile

from experiments.claude_i22_02_format_ledger import derive

R = Path('experiments/results')
OUT = R / 'i22-04-identity-levels'
NAMES = {'cnf-opus-dec16-noon/paired-evidence.tar.gz': 'noon', 'cnf-opus-dec16-review/ripple-replays.tar.gz': 'ripple',
         'g22-11-aj5-replication/bundles.tar.gz': 'g22-11'}
NOON = R / 'cnf-opus-dec16-noon'


def h(b):
    return sha256(b).hexdigest()


def coll(arc):
    return NAMES[str(Path(arc).relative_to(R))]


def items(rec):
    """the three identities of one record"""
    roles = {'cnf': rec['source_sha256'], 'witness': rec['witness_sha256']}
    if rec.get('proof_sha256'):
        roles['proof'] = rec['proof_sha256']
    return dict(source=rec['source_sha256'], witness=rec['witness_sha256'], roles=tuple(sorted(roles.items())), proof=rec.get('proof_sha256'))


def raw_records(manifest):
    out = []
    for l in (NOON / 'proof-audit.jsonl').read_text().splitlines():
        a = json.loads(l)
        src = h((NOON / 'proofs' / (a['id'] + '.cnf')).read_bytes())
        prf = h(gzip.decompress((NOON / 'proofs' / (a['id'] + '.rup.gz')).read_bytes()))
        assert src == a['sha256'] == manifest[a['id']] and prf == a['proof_sha256']
        out.append(dict(id=a['id'], collection='raw', name=a['id'] + '.rup.gz', source_sha256=src, witness_sha256=prf, proof_sha256=prf,
                        roles=(('cnf', src), ('proof', prf))))
    return out


def levels(recs):
    by = defaultdict(lambda: defaultdict(set))
    per_input = defaultdict(lambda: defaultdict(set))
    for r in recs:
        it = dict(source=r['source_sha256'], witness=r['witness_sha256'], roles=r['roles'], proof=r['proof_sha256'])
        for lv, v in it.items():
            if v is not None:
                by[lv][r['collection']].add(v)
                per_input[lv][r['id']].add(v)
    cols = sorted({r['collection'] for r in recs})
    out = {}
    for lv in ('source', 'witness', 'roles', 'proof'):
        s = by[lv]
        out[lv] = dict(records={c: sum(1 for r in recs if r['collection'] == c and (lv != 'proof' or r['proof_sha256'])) for c in cols},
                       distinct={c: len(s[c]) for c in cols},
                       pairwise={f'{a}&{b}': len(s[a] & s[b]) for a, b in combinations(cols, 2)},
                       union=len(set().union(*s.values())),
                       union_bundles_only=len(set().union(*(s[c] for c in cols if c != 'raw'))),
                       inputs_with_several=sorted((k, len(v)) for k, v in per_input[lv].items() if len(v) > 1))
    return out


def bundle_records(cands, manifest):
    recs = derive(cands, manifest)
    for r in recs:
        assert r['source_sha256'] == r['original_sha256'] == r['cnf_sha256']
        r['collection'] = coll(r['archive'])
        r['roles'] = items(r)['roles']
    return recs


def rewrite(src, dst, fn):
    with tarfile.open(src) as tf:
        mem = [(m.name, tf.extractfile(m).read()) for m in tf.getmembers() if m.isfile()]
    mem = fn(mem)
    with tarfile.open(dst, 'w:gz') as tf:
        for n, b in mem:
            ti = tarfile.TarInfo(n)
            ti.size = len(b)
            tf.addfile(ti, io.BytesIO(b))


def binding(recs):
    return [r['member'] for r in recs if not (r['cnf_sha256'] == r['source_sha256'] == r['original_sha256'])]


def main():
    manifest = {json.loads(l)['id']: json.loads(l)['sha256'] for l in (R / 'x253-heldout13/j3/run.jsonl').read_text().splitlines() if l.strip()}
    scope = json.loads((R / 'h22-04-x253-scope/scope.json').read_bytes())
    cands = [(r['id'], c) for r in scope['rows'] for c in r['candidates']]
    bundles = bundle_records(cands, manifest)
    raw = raw_records(manifest)
    allr = bundles + raw
    lv = levels(allr)
    spell = {}
    for sid in ('random3__200_0', 'random3__200_12'):
        spell[sid] = dict(original_sha256=manifest[sid],
                          records=[dict(collection=r['collection'], name=r.get('member', r.get('name')), source_sha256=r['source_sha256'],
                                        witness_sha256=r['witness_sha256'], proof_sha256=r['proof_sha256'],
                                        proof_name=r.get('proof_name'), format=r.get('format'), roles=dict(r['roles']))
                                   for r in allr if r['id'] == sid],
                          distinct=dict(source=len({r['source_sha256'] for r in allr if r['id'] == sid}),
                                        witness=len({r['witness_sha256'] for r in allr if r['id'] == sid}),
                                        roles=len({r['roles'] for r in allr if r['id'] == sid}),
                                        proof=len({r['proof_sha256'] for r in allr if r['id'] == sid and r['proof_sha256']})))
    # tests on copies
    noon_arc = str(R / 'cnf-opus-dec16-noon/paired-evidence.tar.gz')
    noon_c = [(s, c) for s, c in cands if c['witness'][0] == noon_arc]
    base_noon = [r for r in bundles if r['collection'] == 'noon']
    base_lv = levels(base_noon)
    tests = {}
    with tempfile.TemporaryDirectory() as tmp:
        dup = Path(tmp) / 'dup' / 'cnf-opus-dec16-noon' / 'paired-evidence.tar.gz'
        dup.parent.mkdir(parents=True)
        w0 = noon_c[0][1]['witness'][1]
        stem = w0.rsplit('.', 2)[0]
        def add_dup(mem):
            d = dict(mem)
            return mem + [(stem + '_dup.model.json', d[w0]), (stem + '_dup.cnf', d[stem + '.cnf'])]
        rewrite(noon_arc, dup, add_dup)
        dc = [(s, dict(c, witness=[str(dup), c['witness'][1]])) for s, c in noon_c] + [(noon_c[0][0], dict(noon_c[0][1], witness=[str(dup), stem + '_dup.model.json']))]
        drecs = derive(dc, manifest)
        for r in drecs:
            r['collection'] = 'noon'
            r['roles'] = items(r)['roles']
        dl = levels(drecs)
        tests['duplicate records'] = dict(added=stem + '_dup.model.json (+ .cnf)', records=(len(base_noon), len(drecs)),
                                          distinct_before={k: base_lv[k]['distinct']['noon'] for k in ('source', 'witness', 'roles')},
                                          distinct_after={k: dl[k]['distinct']['noon'] for k in ('source', 'witness', 'roles')},
                                          binding_failures=binding(drecs))
        tests['duplicate records']['ok'] = (tests['duplicate records']['records'][1] == len(base_noon) + 1 and
                                            tests['duplicate records']['distinct_before'] == tests['duplicate records']['distinct_after'] and
                                            not tests['duplicate records']['binding_failures'])
        sw = Path(tmp) / 'swap' / 'paired-evidence.tar.gz'
        sw.parent.mkdir(parents=True)
        models = [c['witness'][1] for s, c in noon_c if c['witness'][1].endswith('.model.json')]
        x, y = models[0], next(m for m in models if m.split('__')[0] != models[0].split('__')[0])
        def swap(mem):
            return [((y if n == x else x if n == y else n), b) for n, b in mem]
        rewrite(noon_arc, sw, swap)
        sc = [(s, dict(c, witness=[str(sw), c['witness'][1]])) for s, c in noon_c]
        srecs = derive(sc, manifest)
        name_attr = {r['member']: r['witness_sha256'] for r in base_noon}
        name_attr_sw = {r['member']: r['witness_sha256'] for r in srecs}
        tests['swapped filenames'] = dict(swapped=[x, y],
                                          witness_set_equal={r['witness_sha256'] for r in srecs} == {r['witness_sha256'] for r in base_noon},
                                          source_set_equal={r['source_sha256'] for r in srecs} == {r['source_sha256'] for r in base_noon},
                                          name_attribution_changed=sorted(n for n in name_attr if name_attr[n] != name_attr_sw.get(n)),
                                          binding_failures=sorted(binding(srecs)))
        t = tests['swapped filenames']
        t['ok'] = t['witness_set_equal'] and t['source_set_equal'] and sorted(t['name_attribution_changed']) == sorted([x, y]) and t['binding_failures'] == sorted([x, y])
    summ = dict(records=dict(Counter(r['collection'] for r in allr)),
                levels={k: {f: v[f] for f in ('distinct', 'pairwise', 'union', 'union_bundles_only')} for k, v in lv.items()},
                inputs_with_several={k: len(v['inputs_with_several']) for k, v in lv.items()},
                spelled={k: v['distinct'] for k, v in spell.items()},
                tests_ok={k: v['ok'] for k, v in tests.items()})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'levels.json').write_text(json.dumps(dict(summary=summ, levels=lv, spelled_out=spell, tests=tests), indent=1, default=list) + '\n')
    print(json.dumps(summ, indent=1, default=list))


if __name__ == '__main__':
    main()
