"""Certificate verifier v18: split-tree certificates -- cases assign prefixes (of varying length) of one ordered list of
variables, each case a hinted (LRAT-style) refutation of the whole source (v1-v17 unchanged; new file).

Format 'oracle-cert-18', kind 'split_tree_hinted':
  {"format": "oracle-cert-18", "kind": "split_tree_hinted", "cnf_sha256": ..., "sep": [v1, ..., vk],
   "cases": [{"sigma": [l1, ..., lj], "proof": [[clause, hints], ...]}, ...]}     (1 <= j <= k, |li| = vi)
Clause ids per case as v17: the source's clauses in file order are 1..m, the sigma units m+1..m+j, proof lines follow.
Acceptance:
  sep       distinct positive variables of the source, at most MAX_SEP of them;
  sigmas    each assigns a non-empty prefix of sep in order; as sign strings they are prefix-free (no sigma extends
            another, which also excludes repeats) and their Kraft sum (sum of 2^-j) is exactly 1. For a prefix-free set
            of binary strings, Kraft sum 1 holds exactly when every infinite (here: every full length-k) sign string
            extends one of them -- so the cases cover every assignment of sep, as v17's full enumeration does;
  cases     every case's proof accepted by verify_certificate_v13_hints.check_hinted on (source + sigma units) with no
            definitions, ending in the empty clause.
Then the source is unsatisfiable: any assignment extends some sigma, and that case refutes source + sigma.
Usage: python3 verifier/verify_certificate_v18.py NAME.cert.json  (NAME.cnf beside it); other formats go to v17.
Written by Opus (Claude Opus 5.5) for todo.md task U19-05.
"""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1                # noqa: E402
import verify_certificate_v17 as V17           # noqa: E402
import verify_certificate_v13_hints as V13H    # noqa: E402

MAX_SEP = 64


def check_tree(raw_cnf, cert):
    sep = cert.get('sep')
    if not isinstance(sep, list) or not sep or len(sep) > MAX_SEP or len(set(sep)) != len(sep):
        return False, 'bad sep'
    vars_ = {abs(l) for c in raw_cnf for l in c}
    if any(not isinstance(v, int) or v <= 0 or v not in vars_ for v in sep):
        return False, 'sep variable not in source'
    cases = cert.get('cases')
    if not isinstance(cases, list) or not cases:
        return False, 'no cases'
    words = []
    for k, case in enumerate(cases):
        sigma = case.get('sigma') if isinstance(case, dict) else None
        if not isinstance(sigma, list) or not 1 <= len(sigma) <= len(sep) or any(not isinstance(l, int) for l in sigma) \
                or [abs(l) for l in sigma] != sep[:len(sigma)]:
            return False, f'case {k}: sigma is not a prefix of sep in order'
        words.append((''.join('1' if l > 0 else '0' for l in sigma), k))
    words.sort()
    for (a, ka), (b, kb) in zip(words, words[1:]):
        if b.startswith(a):                           # in sorted order a prefix sits right before its extensions
            return False, f'case {kb} extends case {ka}'
    if sum(Fraction(1, 2 ** len(w)) for w, _ in words) != 1:
        return False, 'sigmas do not cover every assignment (Kraft sum != 1)'
    src = [tuple(c) for c in raw_cnf]
    for k, case in enumerate(cases):
        proof = case.get('proof')
        if not isinstance(proof, list):
            return False, f'case {k}: no proof'
        ok, why = V13H.check_hinted(src + [(l,) for l in case['sigma']], dict(defs=[], proof=proof))
        if not ok:
            return False, f'case {k}: {why}'
    return True, None


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-18':
        return V17.verify(cert_path)
    base = cert_path.name[:-len('.cert.json')]
    raw = cert_path.with_name(base + '.cnf').read_bytes()
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    if cert.get('kind') != 'split_tree_hinted':
        return False, 'kind is not split_tree_hinted'
    return check_tree([tuple(c) for c in V1.read_dimacs(cert_path.with_name(base + '.cnf'))], cert)


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print(json.dumps(dict(certificate=sys.argv[1], verified=bool(ok), reason=why)))
    sys.exit(0 if ok else 1)
