"""Certificate verifier v20: v18's split-tree certificates read as a stream -- one case in memory at a time (v1-v19
unchanged; new file).

Format 'oracle-cert-20', kind 'split_tree_hinted_stream':
  NAME.cert.json   {"format": "oracle-cert-20", "kind": "split_tree_hinted_stream", "cnf_sha256": ...,
                    "sep": [v1, ..., vk], "cases_file": FILE}
  FILE             (in the same directory, a plain file name) JSON lines: one case per line,
                   {"sigma": [l1, ..., lj], "proof": [[clause, hints], ...]}   (blank lines ignored)
Acceptance is v18's, unchanged in substance: sep distinct positive source variables (at most MAX_SEP); every case's sigma
a non-empty prefix of sep in order and its proof accepted by verify_certificate_v13_hints.check_hinted on (source +
sigma units) with no definitions, ending in the empty clause; the sigmas, as sign strings, prefix-free with Kraft sum
exactly 1 (so every assignment of sep extends exactly one case). The cases are checked as they are read; only the
sign strings are kept until the end, where prefix-freeness and the Kraft sum are checked. Soundness as v18: any
assignment extends some sigma, whose case refutes source + sigma. The order of the cases is irrelevant.
Usage: python3 verifier/verify_certificate_v20.py NAME.cert.json  (NAME.cnf beside it); other formats go to v19.
Written by Opus (Claude Opus 5.5) for todo.md task V20-02.
"""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1                # noqa: E402
import verify_certificate_v19 as V19           # noqa: E402
import verify_certificate_v13_hints as V13H    # noqa: E402

MAX_SEP, MAX_CASES = 64, 1 << 24


def check_stream(raw_cnf, sep, lines):
    if not isinstance(sep, list) or not sep or len(sep) > MAX_SEP or len(set(sep)) != len(sep):
        return False, 'bad sep'
    vars_ = {abs(l) for c in raw_cnf for l in c}
    if any(type(v) is not int or v <= 0 or v not in vars_ for v in sep):
        return False, 'sep variable not in source'
    src = [tuple(c) for c in raw_cnf]
    words = []
    for ln in lines:
        if not ln.strip():
            continue
        k = len(words)
        if k >= MAX_CASES:
            return False, 'too many cases'
        try:
            case = json.loads(ln)
        except ValueError:
            return False, f'case {k}: not JSON'
        sigma = case.get('sigma') if isinstance(case, dict) else None
        if not isinstance(sigma, list) or not 1 <= len(sigma) <= len(sep) or any(type(l) is not int for l in sigma) \
                or [abs(l) for l in sigma] != sep[:len(sigma)]:
            return False, f'case {k}: sigma is not a prefix of sep in order'
        proof = case.get('proof')
        if not isinstance(proof, list):
            return False, f'case {k}: no proof'
        ok, why = V13H.check_hinted(src + [(l,) for l in sigma], dict(defs=[], proof=proof))
        if not ok:
            return False, f'case {k}: {why}'
        words.append((''.join('1' if l > 0 else '0' for l in sigma), k))
        del case, proof
    if not words:
        return False, 'no cases'
    words.sort()
    for (a, ka), (b, kb) in zip(words, words[1:]):
        if b.startswith(a):                           # in sorted order a prefix sits right before its extensions
            return False, f'case {kb} extends case {ka}'
    if sum(Fraction(1, 2 ** len(w)) for w, _ in words) != 1:
        return False, 'sigmas do not cover every assignment (Kraft sum != 1)'
    return True, None


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-20':
        return V19.verify(cert_path)
    base = cert_path.name[:-len('.cert.json')]
    raw = cert_path.with_name(base + '.cnf').read_bytes()
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    if cert.get('kind') != 'split_tree_hinted_stream':
        return False, 'kind is not split_tree_hinted_stream'
    cf = cert.get('cases_file')
    if not isinstance(cf, str) or not cf or Path(cf).name != cf:
        return False, 'cases_file must be a plain file name'
    with open(cert_path.with_name(cf)) as f:
        return check_stream([tuple(c) for c in V1.read_dimacs(cert_path.with_name(base + '.cnf'))], cert.get('sep'), f)


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print(json.dumps(dict(certificate=sys.argv[1], verified=bool(ok), reason=why)))
    sys.exit(0 if ok else 1)
