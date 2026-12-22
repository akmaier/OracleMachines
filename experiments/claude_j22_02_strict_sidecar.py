"""J22-02: ambiguous companion proof names as an explicit outcome, by a separate strict resolver (copies and fixtures only).
H22-04's resolve_sidecar (unchanged, imported for comparison) matches a certificate's 'proof' name by basename against
the set of archive member names and takes the first match: with several same-basename members the pick depends on set
order (hash seed) and is not reported. Its manifest route (digest-named bundles) takes the first manifest entry for a
name (setdefault), and its plain-file route takes the last of <name> / <name>.gz that is tracked.
resolve_strict follows the same three routes but never picks among candidates. Outcomes:
  no proof named       the witness names no companion file;
  missing              no candidate;
  unique               exactly one member / file, under one full name occurring once  -> the only outcome that resolves;
  multiple basenames   several distinct full names share the basename (or <name> and <name>.gz both tracked) -> rejected;
  duplicate full name  the one matching full name occurs more than once in the archive              -> rejected;
  ambiguous manifest   the manifests next to a digest-named archive map the name to different digests -> rejected;
  unreadable           the archive cannot be listed.
Fixtures (inert, in a temporary directory): unique, missing, multiple basenames (I22-07's a/ + b/ fixture), duplicate
full name with different and with equal bytes, digest-named bundle with a unique and with a conflicting manifest, and
the plain-file route with <name>, <name>.gz, both, neither. Every archive fixture is built in stored and in reversed
member order, and the whole fixture set is resolved in subprocesses under PYTHONHASHSEED 0-5, by both resolvers.
The nine proof references of the three X253 archives (I22-02 ledger) are resolved by both resolvers under every seed;
the strict result must be 'unique', the ledger's proof member, and the member's bytes must hash to the ledger's digest.
Output: experiments/results/j22-02-strict-sidecar/strict.json.
Run from the repository root: python3 -m experiments.claude_j22_02_strict_sidecar
Written by Opus (Claude Opus 5.5) for todo.md task J22-02.
"""
from collections import Counter
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

import experiments.claude_h22_04_x253_scope as H
from experiments.claude_i22_07_scanner_fixtures import CERT, MODEL, S, D, tar_bytes

OUT = Path('experiments/results/j22-02-strict-sidecar')
LEDGER = Path('experiments/results/i22-02-format-ledger/ledger.json')
SEEDS = range(6)
REJECTED = ('multiple basenames', 'duplicate full name', 'ambiguous manifest')


def manifest_digests(arch):
    """name -> every distinct sha256 the tracked JSON files next to the archive give it (H22-04 keeps only the first)."""
    out = {}
    def walk(x):
        if isinstance(x, dict):
            if isinstance(x.get('name'), str) and isinstance(x.get('sha256'), str):
                out.setdefault(Path(x['name']).name, set()).add(x['sha256'])
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for q in sorted(Path(arch).parent.glob('*.json')):
        try:
            walk(json.loads(q.read_text()))
        except (ValueError, OSError):
            pass
    return out


def by_basename(names, base):
    """outcome over a member-name list (duplicates kept) for one basename."""
    full = Counter(n for n in names if Path(n).name == base)
    if not full:
        return 'missing', None, []
    if len(full) > 1:
        return 'multiple basenames', None, sorted(full)
    (n, c), = full.items()
    if c > 1:
        return 'duplicate full name', None, [n] * c
    return 'unique', n, [n]


def resolve_strict(w, tracked_set):
    if not w.get('proof'):
        return dict(outcome='no proof named', sidecar=None, candidates=[], route=None)
    arch, member = w['where']
    name = Path(w['proof']).name
    if member is not None and not arch.endswith('.zip'):
        try:
            with tarfile.open(arch, 'r:*') as tf:
                names = [m.name for m in tf.getmembers()]
        except (tarfile.TarError, OSError, EOFError) as e:
            return dict(outcome='unreadable', sidecar=None, candidates=[], route='archive member', error=type(e).__name__)
        out, pick, cand = by_basename(names, name)
        route = 'archive member by name'
        if out == 'missing' and re.fullmatch(r'[0-9a-f]{64}', Path(member).name):
            route = 'archive member by manifest digest'
            dg = manifest_digests(arch).get(name, set())
            if len(dg) > 1:
                return dict(outcome='ambiguous manifest', sidecar=None, candidates=sorted(dg), route=route)
            if dg:
                out, pick, cand = by_basename(names, next(iter(dg)))
        return dict(outcome=out, sidecar=(arch, pick) if pick else None, candidates=cand, route=route)
    p = Path(arch).parent / name
    cand = [str(q) for q in (p, Path(str(p) + '.gz')) if str(q) in tracked_set]
    out = 'missing' if not cand else 'unique' if len(cand) == 1 else 'multiple basenames'
    return dict(outcome=out, sidecar=(cand[0], None) if out == 'unique' else None, candidates=cand, route='file next to the witness')


def old(w, tracked_set):
    w = dict(w)
    H.resolve_sidecar(w, tracked_set)
    s = w.get('sidecar')
    return None if s is None else list(s)


# ---------------------------------------------------------------- fixtures

def fixture_set(tmp):
    """(name, expected strict outcome, witness dicts, tracked set, files to write)"""
    cert_b = CERT.replace(b'"w.rup"', b'"sub/../w.rup"')            # proof given with a directory: the basename is what counts
    man = lambda pairs: json.dumps(dict(entries=[dict(name=n, sha256=h) for n, h in pairs])).encode()
    rupA, rupB = b'1 0\n0\n', b'-1 0\n0\n'
    hA = sha256(rupA).hexdigest()
    hB = sha256(rupB).hexdigest()
    cert_digest_name = sha256(CERT).hexdigest()
    fx = [
        ('unique', 'unique', [('a/w.cert.json', CERT), ('a/w.rup', rupA), ('a/w.cnf', S)], ['a/w.cert.json'], None),
        ('missing', 'missing', [('a/w.cert.json', CERT), ('a/w.cnf', S)], ['a/w.cert.json'], None),
        ('multiple basenames (I22-07 fixture)', 'multiple basenames',
         [('a/w.cert.json', CERT), ('a/w.rup', rupA), ('b/w.cert.json', CERT), ('b/w.rup', rupB), ('a/w.cnf', S)], ['a/w.cert.json', 'b/w.cert.json'], None),
        ('multiple basenames, proof named with a directory', 'multiple basenames',
         [('a/w.cert.json', cert_b), ('a/w.rup', rupA), ('b/w.rup', rupB)], ['a/w.cert.json'], None),
        ('duplicate full name, different bytes', 'duplicate full name', [('w.cert.json', CERT), ('w.rup', rupA), ('w.rup', rupB)], ['w.cert.json'], None),
        ('duplicate full name, equal bytes', 'duplicate full name', [('w.cert.json', CERT), ('w.rup', rupA), ('w.rup', rupA)], ['w.cert.json'], None),
        ('digest-named bundle, unique manifest entry', 'unique', [(cert_digest_name, CERT), (hA, rupA), (hB, rupB)], [cert_digest_name],
         man([('w.rup', hA)])),
        ('digest-named bundle, manifest names w.rup twice with different digests', 'ambiguous manifest',
         [(cert_digest_name, CERT), (hA, rupA), (hB, rupB)], [cert_digest_name], man([('w.rup', hA), ('x/w.rup', hB)])),
        ('digest-named bundle, manifest digest present twice as a member', 'duplicate full name',
         [(cert_digest_name, CERT), (hA, rupA), (hA, rupA)], [cert_digest_name], man([('w.rup', hA)])),
    ]
    out = []
    for i, (name, exp, members, wits, manifest) in enumerate(fx):
        for order in ('stored', 'reversed'):
            d = Path(tmp) / f'f{i}_{order}'
            d.mkdir()
            arch = d / 'b.tar.gz'
            arch.write_bytes(tar_bytes(members if order == 'stored' else members[::-1]))
            if manifest:
                (d / 'manifest.json').write_bytes(manifest)
            ws = [dict(where=(str(arch), m), proof=json.loads(dict(members)[m])['proof']) for m in wits]
            out.append(dict(fixture=name, order=order, expected=exp, witnesses=ws, tracked=set()))
    # plain-file route: a certificate on disk, its proof as <name> and / or <name>.gz, 'tracked' per the given set
    for name, have, exp in (('plain file: w.rup only', ('w.rup',), 'unique'), ('plain file: w.rup.gz only', ('w.rup.gz',), 'unique'),
                            ('plain file: w.rup and w.rup.gz both', ('w.rup', 'w.rup.gz'), 'multiple basenames'),
                            ('plain file: neither', (), 'missing')):
        for order in ('stored', 'reversed'):
            d = Path(tmp) / re.sub(r'\W+', '_', name + order)
            d.mkdir()
            (d / 'w.cert.json').write_bytes(CERT)
            for h in have:
                (d / h).write_bytes(gzip.compress(rupA) if h.endswith('.gz') else rupA)
            tracked = [str(d / h) for h in have]
            out.append(dict(fixture=name, order=order, expected=exp, witnesses=[dict(where=(str(d / 'w.cert.json'), None), proof='w.rup')],
                            tracked=set(tracked if order == 'stored' else tracked[::-1])))
    out.append(dict(fixture='no proof named (model witness)', order='stored', expected='no proof named',
                    witnesses=[dict(where=('m.model.json', None), proof=None)], tracked=set()))
    return out


def ledger_refs():
    recs = [x for x in json.loads(LEDGER.read_bytes()) if x['proof_name']]
    assert len(recs) == 9 and len({x['archive'] for x in recs}) == 3
    return recs


def member_sha(arch, name):
    with tarfile.open(arch, 'r:*') as tf:
        ms = [m for m in tf.getmembers() if m.name == name]
        assert len(ms) == 1
        return sha256(tf.extractfile(ms[0]).read()).hexdigest()


def worker(tmp):
    """resolve every fixture witness and the nine ledger references with both resolvers (run once per hash seed)."""
    res = []
    for f in fixture_set(tmp):
        for w in f['witnesses']:
            st = resolve_strict(w, f['tracked'])
            o = old(w, f['tracked'])
            res.append(dict(fixture=f['fixture'], order=f['order'], witness=w['where'][1] or Path(w['where'][0]).name, expected=f['expected'],
                            strict=st['outcome'], strict_pick=st['sidecar'] and [Path(st['sidecar'][0]).name, st['sidecar'][1]],
                            candidates=[Path(c).name if c.startswith('/') else c for c in st['candidates']],
                            old_pick=o and [Path(o[0]).name, o[1]]))
    refs = []
    for x in ledger_refs():
        w = dict(where=(x['archive'], x['member']), proof=x['proof_name'])
        st = resolve_strict(w, set())
        refs.append(dict(archive=x['archive'], witness=x['member'], proof_name=x['proof_name'], ledger_member=x['proof_member'],
                         strict=st['outcome'], route=st['route'], strict_member=st['sidecar'] and st['sidecar'][1], old_member=(old(w, set()) or [None, None])[1]))
    return dict(seed=os.environ.get('PYTHONHASHSEED'), fixtures=res, refs=refs)


def main():
    if len(sys.argv) > 2 and sys.argv[1] == 'worker':
        print(json.dumps(worker(sys.argv[2])))
        return
    runs = []
    for seed in SEEDS:
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, PYTHONHASHSEED=str(seed))
            p = subprocess.run([sys.executable, '-m', 'experiments.claude_j22_02_strict_sidecar', 'worker', tmp], capture_output=True, text=True, env=env, check=True)
            runs.append(json.loads(p.stdout))
    # fixtures: strict outcome per (fixture, order, witness) across seeds; old picks across seeds and orders
    table = {}
    for r in runs:
        for x in r['fixtures']:
            k = (x['fixture'], x['witness'])
            t = table.setdefault(k, dict(fixture=x['fixture'], witness=x['witness'], expected=x['expected'], strict=set(), strict_pick=set(),
                                         candidates=x['candidates'], old_picks=Counter()))
            t['strict'].add(x['strict'])
            t['strict_pick'].add(json.dumps(x['strict_pick']))
            t['old_picks'][f"{x['order']} order: {x['old_pick'] and x['old_pick'][1] or (x['old_pick'] and x['old_pick'][0])}"] += 1
    rows = []
    for t in table.values():
        rows.append(dict(fixture=t['fixture'], witness=t['witness'], expected=t['expected'], strict=sorted(t['strict']),
                         strict_pick=[json.loads(s) for s in sorted(t['strict_pick'])], candidates=t['candidates'],
                         old_picks=dict(sorted(t['old_picks'].items())),
                         old_distinct_picks=len({k.split(': ', 1)[1] for k in t['old_picks']}),
                         as_expected=t['strict'] == {t['expected']}, rejected_without_pick=(t['expected'] in REJECTED and t['strict_pick'] == {'null'})))
    # ledger references
    refs = {}
    for r in runs:
        for x in r['refs']:
            k = (x['archive'], x['witness'])
            e = refs.setdefault(k, dict(x, strict=set(), strict_member=set(), old_member=set()))
            e['strict'].add(x['strict'])
            e['strict_member'].add(x['strict_member'])
            e['old_member'].add(x['old_member'])
    led = {(x['archive'], x['member']): x for x in ledger_refs()}
    ref_rows = []
    for k, e in refs.items():
        x = led[k]
        got = member_sha(x['archive'], x['proof_member'])
        ref_rows.append(dict(archive=e['archive'], witness=e['witness'], proof_name=e['proof_name'], route=e['route'],
                             strict=sorted(e['strict']), strict_member=sorted(e['strict_member']), old_member=sorted(e['old_member']),
                             ledger_member=x['proof_member'], member_sha256=got, ledger_sha256=x['proof_sha256'],
                             preserved=e['strict'] == {'unique'} and e['strict_member'] == {x['proof_member']} == e['old_member'] and got == x['proof_sha256']))
    old_amb = [r for r in rows if r['old_distinct_picks'] > 1]
    summ = dict(seeds=list(SEEDS), orders=['stored', 'reversed'], fixture_witnesses=len(rows), as_expected=sum(r['as_expected'] for r in rows),
                strict_outcomes=dict(Counter(r['strict'][0] for r in rows)),
                rejected=sum(r['strict'][0] in REJECTED for r in rows), rejected_without_pick=sum(r['rejected_without_pick'] for r in rows),
                strict_constant_across_seeds_and_orders=all(len(r['strict']) == 1 and len(r['strict_pick']) == 1 for r in rows),
                old_resolver_picks_vary=[dict(fixture=r['fixture'], witness=r['witness'], picks=r['old_picks']) for r in old_amb],
                old_resolver_picks_on_rejected=sum(r['strict'][0] in REJECTED and any(not k.endswith(': None') for k in r['old_picks']) for r in rows),
                ledger_references=len(ref_rows), ledger_references_preserved=sum(r['preserved'] for r in ref_rows),
                ledger_routes=dict(Counter(r['route'] for r in ref_rows)))
    assert summ['as_expected'] == len(rows) and summ['rejected'] == summ['rejected_without_pick'] and summ['strict_constant_across_seeds_and_orders']
    assert summ['ledger_references_preserved'] == 9
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'strict.json').write_text(json.dumps(dict(summary=summ, fixtures=rows, ledger_references=ref_rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
