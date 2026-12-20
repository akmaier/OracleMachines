"""Certificate verifier v25: v24's streamed split-tree check with the cases file read in fixed-size chunks, so no case line
is ever held whole (v1-v24 unchanged; new file).

Format 'oracle-cert-25', kind 'split_tree_hinted_stream': v24's (NAME.cert.json with cnf_sha256, sep, cases_file; the
cases file holds one JSON object {"sigma": [...], "proof": [[clause, hints], ...]} per line, "sigma" before "proof", other
keys skipped), with two clarifications that v24 left implicit:
  * a case object must not contain a newline (a case is one line, as in v24), and after its closing brace only spaces /
    tabs / carriage returns may follow before the newline or the end of the file (v24 ignored trailing text on a line);
  * a single JSON value inside a case (sigma, one proof element [clause, hints], or a skipped key's value) is at most
    MAX_VALUE characters.
Acceptance is otherwise v24's (= v20's): sep distinct positive source variables (at most MAX_SEP); every sigma a
non-empty prefix of sep in order; every case's proof accepted by v13_hints' hinted semantics on (source + sigma units)
with no definitions, ending in the empty clause; the sign strings prefix-free with Kraft sum exactly 1.
Representation: the file is read in CHUNK-character pieces into a buffer; the object's punctuation is scanned by hand and
each value decoded with json.JSONDecoder.raw_decode from the buffer (refilled when a value runs past its end); a proof
element is checked and dropped before the next is decoded; clauses live in v23 / v24's array('i') store.
Usage: python3 verifier/verify_certificate_v25.py NAME.cert.json  (NAME.cnf beside it); other formats go to v24.
Written by Opus (Claude Opus 5.5) for todo.md task Z20-04.
"""
from array import array
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1                # noqa: E402
import verify_certificate_v24 as V24           # noqa: E402

MAX_SEP, MAX_CASES = 64, 1 << 24
CHUNK, MAX_VALUE = 1 << 22, 1 << 26
_dec = json.JSONDecoder()
WS = ' \t\r'


class Reader:
    def __init__(self, f):
        self.f, self.buf, self.pos, self.eof = f, '', 0, False

    def refill(self):
        if self.eof:
            return False
        more = self.f.read(CHUNK)
        if not more:
            self.eof = True
            return False
        self.buf = self.buf[self.pos:] + more
        self.pos = 0
        return True

    def peek(self, newlines):
        """next character after whitespace (newlines skipped only if allowed), '' at the end of the file"""
        skip = WS + '\n' if newlines else WS
        while True:
            b, i, n = self.buf, self.pos, len(self.buf)
            while i < n and b[i] in skip:
                i += 1
            self.pos = i
            if i < n:
                return b[i]
            if not self.refill():
                return ''

    def take(self, ch):
        if self.peek(False) != ch:
            raise ValueError(f'expected {ch}')
        self.pos += 1

    def value(self):
        if self.peek(False) == '\n':
            raise ValueError('newline inside a case')
        while True:
            try:
                v, j = _dec.raw_decode(self.buf, self.pos)
                if j < len(self.buf) or self.eof:
                    if self.buf.find('\n', self.pos, j) != -1:
                        raise ValueError('newline inside a case')
                    self.pos = j
                    return v
            except json.JSONDecodeError:
                if self.eof:
                    raise ValueError('malformed value')
            if len(self.buf) - self.pos > MAX_VALUE:
                raise ValueError('value too large')
            if not self.refill():
                if self.eof and self.pos >= len(self.buf):
                    raise ValueError('unexpected end of file')


def cases(rd):
    """yields one generator per case; each yields ('sigma', v), ('proof_start', None), ('line', item) as v24's _scan_case"""
    while True:
        c = rd.peek(True)
        if c == '':
            return
        yield _case(rd)


def _case(rd):
    rd.take('{')
    seen = set()
    if rd.peek(False) != '}':
        while True:
            key = rd.value()
            if isinstance(key, (list, dict)):
                raise ValueError('bad key')
            if key in seen:
                raise ValueError('repeated key')
            seen.add(key)
            rd.take(':')
            if key == 'proof':
                rd.take('[')
                yield ('proof_start', None)
                if rd.peek(False) == ']':
                    rd.pos += 1
                else:
                    while True:
                        yield ('line', rd.value())
                        c = rd.peek(False)
                        rd.pos += 1
                        if c == ',':
                            continue
                        if c == ']':
                            break
                        raise ValueError('bad proof list')
            else:
                v = rd.value()
                if key == 'sigma':
                    yield ('sigma', v)
            c = rd.peek(False)
            if c == ',':
                rd.pos += 1
                continue
            if c == '}':
                break
            raise ValueError('bad object')
    rd.pos += 1
    c = rd.peek(False)
    if c not in ('\n', ''):
        raise ValueError('text after the case object')
    if 'sigma' not in seen or 'proof' not in seen:
        raise ValueError('case lacks sigma or proof')


def check_stream(raw_cnf, sep, f):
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
    rd = Reader(f)
    gen = cases(rd)
    k = 0
    while True:
        try:
            case = next(gen)
        except StopIteration:
            break
        except (ValueError, IndexError) as e:
            return False, f'case {k}: {e}'
        k = len(words)
        if k >= MAX_CASES:
            return False, 'too many cases'
        del lits[len_src:]
        del off[n_src:]
        sigma, done, li = None, False, 0
        try:
            for kind, val in case:
                if kind == 'sigma':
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
    if cert.get('format') != 'oracle-cert-25':
        return V24.verify(cert_path)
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
