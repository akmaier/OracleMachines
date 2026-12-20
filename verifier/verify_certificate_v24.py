"""Certificate verifier v24: v20's streamed split-tree certificates checked with v23's compact clause store and with each
case's proof lines decoded and checked one at a time (v1-v23 unchanged; new file).

Format 'oracle-cert-24', kind 'split_tree_hinted_stream': v20's (NAME.cert.json with cnf_sha256, sep, cases_file; the
cases file has one JSON object {"sigma": [...], "proof": [[clause, hints], ...]} per line), with one restriction: in each
case object the key "sigma" must come before "proof" (the proof's clause ids follow the sigma units, so the units must be
known before the first line is checked; v20 accepted either order -- U19-05's files have sigma first). Other keys are
skipped.
Acceptance is v20's: sep distinct positive source variables (at most MAX_SEP); every sigma a non-empty prefix of sep in
order; every case's proof accepted by v13_hints' hinted semantics on (source + sigma units) with no definitions, ending in
the empty clause; the sign strings prefix-free with Kraft sum exactly 1.
What differs from v20 is only the representation:
  * a case line is scanned with json.JSONDecoder.raw_decode: the object's keys are read in turn, 'sigma' decoded whole,
    'proof' decoded element by element, each [clause, hints] checked and dropped before the next is decoded (the line
    itself is held as one string);
  * the source and the proof lines of the current case live in one array('i') of literals with array('q') offsets
    (v23's store); the source part is built once and the case part truncated after each case.
The hinted check of a line is v13_hints' (and v23's), unchanged: literals of C assigned false (a tautology is implied),
each hint must be unsatisfied and unit (repeated literal once) or conflicting; no conflict rejects; empty clause ends.
Usage: python3 verifier/verify_certificate_v24.py NAME.cert.json  (NAME.cnf beside it); other formats go to v23.
Written by Opus (Claude Opus 5.5) for todo.md task Y20-24.
"""
from array import array
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1                # noqa: E402
import verify_certificate_v23 as V23           # noqa: E402

MAX_SEP, MAX_CASES = 64, 1 << 24
_dec = json.JSONDecoder()


def _ws(s, i):
    while i < len(s) and s[i] in ' \t\r\n':
        i += 1
    return i


def _scan_case(s):
    """yields ('sigma', value) once and ('line', [C, H]) per proof element, in file order; raises ValueError."""
    i = _ws(s, 0)
    if s[i] != '{':
        raise ValueError('case is not an object')
    i = _ws(s, i + 1)
    seen = set()
    while True:
        if s[i] == '}':
            break
        key, i = _dec.raw_decode(s, i)
        if key in seen:
            raise ValueError('repeated key')
        seen.add(key)
        i = _ws(s, i)
        if s[i] != ':':
            raise ValueError('expected :')
        i = _ws(s, i + 1)
        if key == 'proof':
            if s[i] != '[':
                raise ValueError('proof is not a list')
            i = _ws(s, i + 1)
            yield ('proof_start', None)
            if s[i] == ']':
                i += 1
            else:
                while True:
                    item, i = _dec.raw_decode(s, i)
                    yield ('line', item)
                    i = _ws(s, i)
                    if s[i] == ',':
                        i = _ws(s, i + 1)
                        continue
                    if s[i] == ']':
                        i += 1
                        break
                    raise ValueError('bad proof list')
        else:
            val, i = _dec.raw_decode(s, i)
            if key == 'sigma':
                yield ('sigma', val)
        i = _ws(s, i)
        if s[i] == ',':
            i = _ws(s, i + 1)
            continue
        if s[i] == '}':
            break
        raise ValueError('bad object')
    if 'sigma' not in seen or 'proof' not in seen:
        raise ValueError('case lacks sigma or proof')


def check_stream(raw_cnf, sep, lines):
    if not isinstance(sep, list) or not sep or len(sep) > MAX_SEP or len(set(sep)) != len(sep):
        return False, 'bad sep'
    vars_ = {abs(l) for c in raw_cnf for l in c}
    if any(type(v) is not int or v <= 0 or v not in vars_ for v in sep):
        return False, 'sep variable not in source'
    lits, off = array('i'), array('q', [0, 0])
    for c in raw_cnf:
        lits.extend(c)
        off.append(len(lits))
    n_src, len_src = len(off), len(lits)
    words = []
    for ln in lines:
        if not ln.strip():
            continue
        k = len(words)
        if k >= MAX_CASES:
            return False, 'too many cases'
        del lits[len_src:]
        del off[n_src:]
        sigma, done, li = None, False, 0
        try:
            for kind, val in _scan_case(ln):
                if kind == 'sigma':
                    if sigma is not None:
                        return False, f'case {k}: repeated sigma'
                    sigma = val
                    if not isinstance(sigma, list) or not 1 <= len(sigma) <= len(sep) or any(type(l) is not int for l in sigma) \
                            or [abs(l) for l in sigma] != sep[:len(sigma)]:
                        return False, f'case {k}: sigma is not a prefix of sep in order'
                    continue
                if kind == 'proof_start':
                    if sigma is None:
                        return False, f'case {k}: proof before sigma'
                    for l in sigma:
                        lits.append(l)
                        off.append(len(lits))
                    continue
                if done:
                    continue                           # lines after the empty clause are ignored, as v13_hints does
                item = val
                if not (isinstance(item, list) and len(item) == 2 and isinstance(item[0], list) and isinstance(item[1], list)):
                    return False, f'case {k} line {li}: not [clause, hints]'
                C, H = item
                n = len(off) - 1
                if not all(type(l) is int and l != 0 for l in C) or not all(type(h) is int and 0 < h < n for h in H):
                    return False, f'case {k} line {li}: malformed'
                v = {}
                for l in C:
                    if v.get(abs(l)) == (l > 0):
                        break
                    v[abs(l)] = l < 0
                else:
                    ok = False
                    for h in H:
                        unit = None
                        for q in range(off[h], off[h + 1]):
                            l = lits[q]
                            a = v.get(abs(l))
                            if a is None:
                                if unit is not None and unit != l:
                                    return False, f'case {k} line {li}: hint {h} is not unit'
                                unit = l
                            elif a == (l > 0):
                                return False, f'case {k} line {li}: hint {h} is satisfied'
                        if unit is None:
                            ok = True
                            break
                        v[abs(unit)] = unit > 0
                    if not ok:
                        return False, f'case {k} line {li}: no conflict'
                if not C:
                    done = True
                    continue
                lits.extend(C)
                off.append(len(lits))
                li += 1
        except (ValueError, IndexError) as e:
            return False, f'case {k}: {e}'
        if sigma is None:
            return False, f'case {k}: no sigma'
        if not done:
            return False, f'case {k}: no empty clause'
        words.append((''.join('1' if l > 0 else '0' for l in sigma), k))
    if not words:
        return False, 'no cases'
    words.sort()
    for (a, ka), (b, kb) in zip(words, words[1:]):
        if b.startswith(a):
            return False, f'case {kb} extends case {ka}'
    if sum(Fraction(1, 2 ** len(w)) for w, _ in words) != 1:
        return False, 'sigmas do not cover every assignment (Kraft sum != 1)'
    return True, None


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-24':
        return V23.verify(cert_path)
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
