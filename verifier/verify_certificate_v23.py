"""Certificate verifier v23: v13's hinted extended-RUP certificates read as a stream, with a compact clause store
(v1-v22 unchanged; new file).

Format 'oracle-cert-23', kind 'extended_lrat_stream':
  NAME.cert.json  {"format": "oracle-cert-23", "kind": "extended_lrat_stream", "cnf_sha256": ..., "defs": [[y, op, lits], ...],
                   "lines_file": FILE}
  FILE            (same directory, plain file name) JSON lines, one proof line per line: [clause, hints]  (blank lines ignored)
Acceptance is verify_certificate_v13_hints.check_hinted's, line for line: the definitions as v13.def_clauses (fresh
AND / OR variables over earlier variables, at most 2,000,000); clause ids: source clauses in file order 1..m, then the
definition clauses in def_clauses' order, then each proof line; a line [C, H] is checked by assigning every literal
of C false (a tautological C is trivially implied), then for each hint id in order: the clause must not be satisfied
and must have exactly one unassigned literal (a repeated literal counts once; it is then set true) or none (a
conflict, which accepts the line); hints ending without a conflict reject; an accepted line gets the next id; the
empty clause accepts the certificate; no empty clause rejects.
Only the representation differs from v13_hints: all clauses live in one array('i') of literals with an array('q') of
offsets (no per-clause Python lists), and the proof lines are read and discarded one at a time.
Usage: python3 verifier/verify_certificate_v23.py NAME.cert.json  (NAME.cnf beside it); other formats go to v22.
Written by Opus (Claude Opus 5.5) for todo.md task W20-06.
"""
from array import array
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate_v13 as V13           # noqa: E402
import verify_certificate_v22 as V22           # noqa: E402
import verify_model as VM                      # noqa: E402


def check_stream(clauses, defs, lines):
    extra, why = V13.def_clauses(clauses, defs)
    if extra is None:
        return False, why
    lits, off = array('i'), array('q', [0, 0])       # clause id i occupies lits[off[i]:off[i + 1]]; id 0 unused
    for c in list(clauses) + extra:
        lits.extend(c)
        off.append(len(lits))
    del extra
    li = 0
    for ln in lines:
        if not ln.strip():
            continue
        try:
            item = json.loads(ln)
        except ValueError:
            return False, f'line {li}: not JSON'
        if not (isinstance(item, list) and len(item) == 2 and isinstance(item[0], list) and isinstance(item[1], list)):
            return False, f'line {li}: not [clause, hints]'
        C, H = item
        n = len(off) - 1
        if not all(type(l) is int and l != 0 for l in C) or not all(type(h) is int and 0 < h < n for h in H):
            return False, f'line {li}: malformed'
        val = {}
        for l in C:
            v = abs(l)
            if val.get(v) == (l > 0):
                break                                          # tautological line: trivially implied
            val[v] = l < 0
        else:
            ok = False
            for h in H:
                unit = None
                for k in range(off[h], off[h + 1]):
                    l = lits[k]
                    a = val.get(abs(l))
                    if a is None:
                        if unit is not None and unit != l:
                            return False, f'line {li}: hint {h} is not unit'
                        unit = l
                    elif a == (l > 0):
                        return False, f'line {li}: hint {h} is satisfied'
                if unit is None:
                    ok = True
                    break
                val[abs(unit)] = unit > 0
            if not ok:
                return False, f'line {li}: no conflict'
        if not C:
            return True, None
        lits.extend(C)
        off.append(len(lits))
        li += 1
    return False, 'no empty clause'


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-23':
        return V22.verify(cert_path)
    base = cert_path.name[:-len('.cert.json')]
    raw = cert_path.with_name(base + '.cnf').read_bytes()
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    if cert.get('kind') != 'extended_lrat_stream':
        return False, 'kind is not extended_lrat_stream'
    lf = cert.get('lines_file')
    if not isinstance(lf, str) or not lf or Path(lf).name != lf:
        return False, 'lines_file must be a plain file name'
    clauses = [tuple(c) for c in VM.read_dimacs(raw)]
    if any(len(c) == 0 for c in clauses):
        return True, None
    with open(cert_path.with_name(lf)) as f:
        return check_stream(clauses, cert.get('defs'), f)


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print(json.dumps(dict(certificate=sys.argv[1], verified=bool(ok), reason=why)))
    sys.exit(0 if ok else 1)
