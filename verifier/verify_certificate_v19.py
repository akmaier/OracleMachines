"""Certificate verifier v19: RUP refutations preceded by substitution-redundancy (SR) steps whose witnesses are
syntactic automorphisms of the source -- the checked form of symmetry breaking (v1-v18 unchanged; new file).

Format 'oracle-cert-19', kind 'sr_symmetry_rup':
  {"format": "oracle-cert-19", "kind": "sr_symmetry_rup", "cnf_sha256": ...,
   "steps": [{"clause": [l, ...], "witness": [[x, y], ...]} | {"clause": [l, ...]}, ...],
   "proof": [[l, ...], ...]}
G starts as the source F; each step adds its clause C to G after a check:
  without witness   C is RUP over G (unit propagation from the negation of C conflicts);
  with witness      sigma = the variable map {x -> y} (positive variables of F; the xs distinct, the ys distinct,
                    {xs} = {ys}, every other variable fixed; at most MAX_WITNESS pairs), extended to literals by sign.
                    Checked: (a) sigma maps F onto F as a multiset of clauses (literals sorted, so clause order and
                    literal order do not matter); (b) for every clause D added by an earlier step and for C itself,
                    sigma(D) is in G or is RUP over G plus the units of -C.
The proof is then checked over G by verify_rup_array.check_rup (v1's acceptance) and must reach the empty clause.
Soundness of an SR step: let alpha satisfy G. If alpha satisfies C, it satisfies G + C. Otherwise alpha satisfies
G and -C, so by (a) and (b) alpha satisfies sigma(D) for every D in G + C (for D in F, sigma(D) is in F); the
assignment alpha' with alpha'(x) = alpha(sigma(x)) then satisfies every D in G + C (alpha' satisfies D exactly when
alpha satisfies sigma(D)). So G + C is satisfiable whenever G is, and a refutation of the final G refutes F.
Usage: python3 verifier/verify_certificate_v19.py NAME.cert.json  (NAME.cnf beside it); other formats go to v18.
Written by Opus (Claude Opus 5.5) for todo.md task U19-01.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1                # noqa: E402
import verify_certificate_v18 as V18           # noqa: E402
import verify_rup_array as VRA                 # noqa: E402

MAX_WITNESS, MAX_STEPS = 1 << 20, 100000


def _int(x):
    return isinstance(x, int) and not isinstance(x, bool) and x != 0


def implied(G, assume, D):
    """D is in G-closure by RUP: G plus the units of assume and of -D propagate to a conflict."""
    ok, _, _ = VRA.check_rup(G + [(l,) for l in assume] + [(-l,) for l in D], [[]])
    return ok


def check(raw_cnf, cert):
    F = [tuple(c) for c in raw_cnf]
    vars_ = {abs(l) for c in F for l in c}
    key = lambda c: tuple(sorted(c))
    fcount = Counter(key(c) for c in F)
    steps = cert.get('steps')
    if not isinstance(steps, list) or len(steps) > MAX_STEPS:
        return False, 'bad steps'
    G = list(F)
    gset = set(fcount)
    added = []
    for i, st in enumerate(steps):
        C = st.get('clause') if isinstance(st, dict) else None
        if not isinstance(C, list) or any(not _int(l) or abs(l) not in vars_ for l in C):
            return False, f'step {i}: bad clause'
        C = tuple(C)
        w = st.get('witness')
        if w is None:
            if not implied(G, [], C):
                return False, f'step {i}: clause not RUP'
        else:
            if not isinstance(w, list) or not w or len(w) > MAX_WITNESS or any(not isinstance(p, list) or len(p) != 2 or
                                                                               not all(_int(x) and x > 0 and x in vars_ for x in p) for p in w):
                return False, f'step {i}: bad witness'
            xs, ys = [p[0] for p in w], [p[1] for p in w]
            if len(set(xs)) != len(xs) or set(xs) != set(ys):
                return False, f'step {i}: witness is not a permutation'
            sig = dict(zip(xs, ys))
            m = lambda c: tuple(sig.get(abs(l), abs(l)) * (1 if l > 0 else -1) for l in c)
            if Counter(key(m(c)) for c in F) != fcount:
                return False, f'step {i}: witness is not an automorphism of the source'
            for D in added + [C]:
                sD = m(D)
                if key(sD) not in gset and not implied(G, [-l for l in C], sD):
                    return False, f'step {i}: sigma({list(D)}) not implied under -C'
        G.append(C)
        gset.add(key(C))
        added.append(C)
    proof = cert.get('proof')
    if not isinstance(proof, list):
        return False, 'no proof'
    ok, why, _ = VRA.check_rup(G, proof)
    return (True, None) if ok else (False, f'proof: {why}')


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-19':
        return V18.verify(cert_path)
    base = cert_path.name[:-len('.cert.json')]
    raw = cert_path.with_name(base + '.cnf').read_bytes()
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    if cert.get('kind') != 'sr_symmetry_rup':
        return False, 'kind is not sr_symmetry_rup'
    return check([tuple(c) for c in V1.read_dimacs(cert_path.with_name(base + '.cnf'))], cert)


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print(json.dumps(dict(certificate=sys.argv[1], verified=bool(ok), reason=why)))
    sys.exit(0 if ok else 1)
