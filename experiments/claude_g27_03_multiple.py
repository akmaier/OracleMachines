"""G27-03: originals with more than one checked structural description, from archived witnesses only.

Input: I22-05's aggregate index (307 originals; every ref lists its witness roles by
sha256 and the deposits holding them). Each witness is read from its deposit and
parsed; a recorded digest is matched against the stored or the decompressed bytes.

Per original: distinct model, certificate and RUP digests, the certificate kinds,
and how many certificates name a proof file that no ref deposits. Candidates:
  models    a SAT original with two or more distinct model digests;
  kinds     an UNSAT original with certificates of two or more kinds;
  proofs    an UNSAT original with two or more distinct RUP digests.
For each candidate the parsed contents are compared, so a different file holding
the same assignment or the same lemma list is a duplicate encoding, not a
different proof. Every distinct witness of a candidate is checked with the
unchanged verifier (verify_model.verify; verify_certificate_v13.verify, which
falls back to the earlier formats) on its original's cnf bytes in a temporary
directory.

No solving. Writes experiments/results/g27-03-multiple/{survey.csv,candidates.json}.
"""
import csv
import gzip
import hashlib
import io
import json
import sys
import tarfile
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from verifier import verify_model, verify_certificate_v13 as v13
from verifier.verify_model import read_dimacs

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / 'experiments/results/i22-05-aggregate-index/index.json'
OUT = ROOT / 'experiments/results/g27-03-multiple'


class Store:
    def __init__(self):
        self.tars = {}

    def raw(self, dep):
        dep = dep.split(' (')[0]  # drop an annotation such as ' (gzip)'
        path, _, member = dep.partition('!')
        p = ROOT / path
        if member:
            if path not in self.tars:
                if not p.exists():
                    return None
                t = tarfile.open(p)
                self.tars[path] = (t, {m.name.split('/')[-1]: m for m in t.getmembers() if m.isfile()})
            t, names = self.tars[path]
            m = names.get(member) or next((v for k, v in names.items() if k.startswith(member)), None)
            return None if m is None else t.extractfile(m).read()
        return p.read_bytes() if p.exists() else None

    def get(self, ref, role):
        """Bytes whose sha256 equals the recorded digest, stored or decompressed; else None."""
        want = ref['roles'][role]
        for dep in ref['deposits'].get(role, []):
            b = self.raw(dep)
            if b is None:
                continue
            for cand in (b, gzip.decompress(b) if b[:2] == b'\x1f\x8b' else None):
                if cand is not None and hashlib.sha256(cand).hexdigest() == want:
                    return cand
        return None


def lemmas(b):
    return [tuple(c) for c in read_dimacs(b)]


def check(files, entry):
    """Run a verifier on files written into a fresh temporary directory."""
    with tempfile.TemporaryDirectory() as d:
        for name, data in files.items():
            (Path(d) / name).write_bytes(data)
        try:
            ok, why = entry(Path(d) / next(n for n in files if n.endswith(('.cert.json', '.model.json'))))
        except Exception as ex:
            ok, why = False, f'error: {type(ex).__name__}'
    return ok, why


def main():
    idx = json.loads(INDEX.read_text())
    st = Store()
    survey, cands = [], []
    for r in idx['rows']:
        src = r['source']
        models, certs, rups, cnf = {}, {}, {}, None
        named, deposited, wrappers = set(), set(), {}
        for ref in r['refs']:
            roles = ref['roles']
            if cnf is None and 'cnf' in roles:
                cnf = st.get(ref, 'cnf')
            for role, dig in roles.items():
                if role == 'model.json' and dig not in models:
                    models[dig] = (ref, st.get(ref, role))
                elif role == 'cert.json' and dig not in certs:
                    certs[dig] = (ref, st.get(ref, role))
                elif role == 'rup' and dig not in rups:
                    rups[dig] = (ref, st.get(ref, role))
            if 'cert.json' in roles and 'rup' in roles:
                deposited.add(roles['cert.json'])
                wrappers.setdefault(roles['rup'], set()).add(roles['cert.json'])
        kinds = Counter()
        for dig, (ref, b) in certs.items():
            if b is None:
                kinds['unreadable'] += 1
                continue
            c = json.loads(b)
            kinds[c.get('kind')] += 1
            if c.get('kind') == 'rup' and dig not in deposited:
                named.add(dig)
        row = dict(source=src, label=r['label'], refs=len(r['refs']), models=len(models), certificates=len(certs),
                   rup_proofs=len(rups), kinds=';'.join(f'{k}:{v}' for k, v in sorted(kinds.items())),
                   rup_certificates_without_deposited_proof=len(named), cnf_read=cnf is not None,
                   certificates_sharing_a_proof=sum(len(v) for v in wrappers.values() if len(v) > 1),
                   unreadable=sum(b is None for _, b in list(models.values()) + list(certs.values()) + list(rups.values())))
        survey.append(row)
        kind = ('models' if len(models) > 1 else 'kinds' if len([k for k in kinds if k != 'unreadable']) > 1
                else 'proofs' if len(rups) > 1 else None)
        if kind is None:
            continue
        c = dict(source=src, label=r['label'], class_=kind, witnesses=[])
        if kind == 'models':
            sets = {}
            for dig, (ref, b) in sorted(models.items()):
                m = json.loads(b)
                sets[dig] = set(m['true'])
                ok, why = check({'x.cnf': cnf, 'x.model.json': b}, verify_model.verify)
                c['witnesses'].append(dict(digest=dig, run=ref['run'], call=ref['call'], true_count=len(m['true']),
                                           verified=ok, reason=why))
            ds = list(sets)
            nvar = max(abs(l) for cl in read_dimacs(cnf) for l in cl)
            diff = sorted(sets[ds[0]] ^ sets[ds[1]])
            c['comparison'] = dict(variables=nvar, same_assignment=not diff, differing_variables=len(diff),
                                   first_differing=diff[:5])
        else:
            parsed = {}
            for dig, (ref, b) in sorted(certs.items()):
                cert = json.loads(b)
                files = {'x.cnf': cnf, 'x.cert.json': b}
                size = {}
                if cert.get('kind') == 'rup':
                    rd = ref['roles'].get('rup')
                    pb = rups.get(rd, (None, None))[1] if rd else None
                    if pb is None:
                        c['witnesses'].append(dict(digest=dig, kind='rup', run=ref['run'], call=ref['call'],
                                                   verified=None, reason='proof file not deposited'))
                        continue
                    files[cert['proof']] = pb
                    ls = lemmas(pb)
                    parsed[rd] = ls
                    size = dict(lemmas=len(ls), proof_digest=rd)
                elif cert.get('kind') == 'extended_rup':
                    defs = cert['defs']
                    size = dict(definitions=len(defs), proof_lemmas=len(cert['proof']))
                elif cert.get('kind') == 'adder_chain':
                    size = dict(s=cert['s'], t=cert['t'], final=len(cert['final']))
                ok, why = check(files, v13.verify)
                c['witnesses'].append(dict(digest=dig, kind=cert.get('kind'), format=cert.get('format'), run=ref['run'],
                                           call=ref['call'], verified=ok, reason=why, **size))
            # RUP proofs deposited outside a certificate (e.g. the loose Dec 16 noon proofs)
            for rd, (ref, pb) in sorted(rups.items()):
                if rd in parsed:
                    continue
                if pb is None:
                    c['witnesses'].append(dict(digest=rd, kind='rup (no certificate)', run=ref['run'], call=ref['call'],
                                               verified=None, reason='unreadable'))
                    continue
                ls = lemmas(pb)
                parsed[rd] = ls
                cnf_cl = [list(x) for x in read_dimacs(cnf)]
                from verifier.verify_certificate import check_rup, normalize
                ok, why = check_rup(normalize(cnf_cl), [list(x) for x in ls])
                c['witnesses'].append(dict(digest=rd, kind='rup (no certificate)', run=ref['run'], call=ref['call'],
                                           verified=ok, reason=why, lemmas=len(ls)))
            if len(parsed) > 1:
                (a, la), (b, lb) = sorted(parsed.items())[:2]
                sa, sb = set(map(frozenset, la)), set(map(frozenset, lb))
                c['comparison'] = dict(same_sequence=la == lb, same_lemma_set=sa == sb,
                                       lemmas=[len(la), len(lb)], shared_lemmas=len(sa & sb),
                                       first_lemma_equal=la[:1] == lb[:1])
        cands.append(c)
        print(src[:12], kind, [(w.get('kind'), w['verified']) for w in c['witnesses']], c.get('comparison'), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / 'survey.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(survey[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(survey)
    summary = dict(originals=len(survey), by_class=Counter(c['class_'] for c in cands),
                   rup_certificates_without_deposited_proof=sum(r['rup_certificates_without_deposited_proof'] for r in survey),
                   originals_with_undeposited_proofs=sum(r['rup_certificates_without_deposited_proof'] > 0 for r in survey),
                   originals_with_certificates_sharing_a_proof=sum(r['certificates_sharing_a_proof'] > 0 for r in survey),
                   certificates_sharing_a_proof=sum(r['certificates_sharing_a_proof'] for r in survey),
                   unreadable_witnesses=sum(r['unreadable'] for r in survey),
                   unverified=[(c['source'][:12], w['digest'][:12]) for c in cands for w in c['witnesses'] if w['verified'] is False])
    (OUT / 'candidates.json').write_text(json.dumps(dict(summary=summary, candidates=cands), indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary), flush=True)
    return 1 if summary['unverified'] else 0


if __name__ == '__main__':
    sys.exit(main())
