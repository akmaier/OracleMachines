"""Standalone certificate checker, format oracle-cert-2 (renamed references).

Usage: python3 verifier/verify_certificate_v2.py CERT.cert.json | DIR

oracle-cert-2 is oracle-cert-1 (see verify_certificate.py, unchanged and
imported here) with one addition for "capacity_hall": a hole may reference
a proof-carrying hole i by a RENAMING instead of listing its own clauses:
  {"lits": [...], "c": c, "ref": i, "rename_to": [v_1, .., v_r]}
      the variables of hole i's "local" clauses, in increasing order, are
      mapped to v_1 .. v_r;
  {"lits": [...], "c": c, "ref": i, "aux_offset": d}
      hole i's literal variables map position by position to this hole's
      literal variables; every other variable v of hole i's local maps to
      v + d.
The checker builds this hole's local clauses as the image of hole i's
local clauses under the map, and then runs verify_certificate.py's own
check_capacity on the expanded certificate. That check is unchanged:
every local clause must be in the source and the two holes must have the
same canonical form (hole literals numbered in order, other variables by
first occurrence), so a map that is not a renaming, merges variables,
misaligns the hole literals or leaves the source is rejected there.
Soundness is therefore exactly that of oracle-cert-1; the new format only
saves the bytes of the referencing holes' clauses.
Other kinds and oracle-cert-1 files are passed to verify_certificate.py.
Written by Opus (Claude Opus 5.5) for todo.md task W75.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1   # noqa: E402


def expand(holes):
    out = []
    for i, h in enumerate(holes):
        if 'ref' in h and ('rename_to' in h or 'aux_offset' in h):
            r = h['ref']
            if not isinstance(r, int) or not 0 <= r < len(holes) or 'proof' not in holes[r] or 'local' not in holes[r]:
                raise ValueError(f'hole {i}: bad reference')
            src_local = holes[r]['local']
            if 'rename_to' in h:
                src_vars = sorted({abs(l) for c in src_local for l in c})
                to = h['rename_to']
                if not isinstance(to, list) or len(to) != len(src_vars) or not all(isinstance(v, int) and v > 0 for v in to):
                    raise ValueError(f'hole {i}: malformed rename_to')
                m = dict(zip(src_vars, to))
            else:
                d = h['aux_offset']
                src_lits, lits = holes[r]['lits'], h['lits']
                if not isinstance(d, int) or len(src_lits) != len(lits):
                    raise ValueError(f'hole {i}: malformed aux_offset')
                m = {abs(a): abs(b) for a, b in zip(src_lits, lits)}
                for c in src_local:
                    for l in c:
                        if abs(l) not in m:
                            m[abs(l)] = abs(l) + d
                if any(v <= 0 for v in m.values()):
                    raise ValueError(f'hole {i}: non-positive variable')
            local = [[m[abs(l)] if l > 0 else -m[abs(l)] for l in c] for c in src_local]
            h = {k: v for k, v in h.items() if k not in ('rename_to', 'aux_offset')}
            h['local'] = local
        out.append(h)
    return out


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') == 'oracle-cert-1':
        return V1.verify(cert_path)
    if cert.get('format') != 'oracle-cert-2':
        return False, 'unknown format'
    base = cert_path.name[:-len('.cert.json')]
    cnf_path = cert_path.with_name(base + '.cnf')
    raw = cnf_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    if cert.get('kind') != 'capacity_hall':
        return False, 'oracle-cert-2 is defined for capacity_hall only'
    cnf = V1.normalize(V1.read_dimacs(cnf_path))
    cset = set(cnf)
    if () in cset:
        return True, None
    try:
        holes = expand(cert['holes'])
    except (ValueError, KeyError, TypeError) as ex:
        return False, str(ex)
    return V1.check_capacity(cnf, cset, cert['pigeons'], holes)


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    p = Path(argv[1])
    paths = sorted(p.glob('*.cert.json')) if p.is_dir() else [p]
    failed = 0
    for c in paths:
        t = time.process_time()
        try:
            ok, why = verify(c)
        except Exception as ex:
            ok, why = False, f'error: {ex!r}'
        failed += not ok
        print(json.dumps(dict(certificate=c.name, verified=ok, reason=why, cpu=round(time.process_time() - t, 3))), flush=True)
    print(json.dumps(dict(total=len(paths), failed=failed)))
    return 0 if failed == 0 and paths else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
