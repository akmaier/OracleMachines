"""X225: the consolidated candidate v7k15 and its sixth untouched panel (see experiments/claude_x225_heldout6.py).

v7k15 = v7k14 (X214) plus the parts that settled with no loss since:
  X220  a 0.3 s probSAT step in front of X1 plans that contain probSAT (random gate): no verdict change on 899 sources
  X218 / X222  the ordering route without a second full parse:
          fast read  verify_model.read_dimacs is replaced, for the worker's one parse, by a per-line reader returning the
                     same clause lists (one clause per line ending in 0; otherwise the original reader); equality is
                     checked on all 3,500 W6 sources (`parsecheck`)
          route      the ordering route runs first (before v7k14's gates, which cost 3.6 s on an n = 120 ordering): X222's
                     fast_detect on the parse; on a hit an oracle-cert-8 certificate (standalone v8 replays it) checked in
                     process against an index of that parse with v10's check (same verdicts as v8); the index is built
                     only when detection fires. X201's own ordering step (later in the chain) is also switched to this
                     in-process check
Not included: X224's bubble pre-route and X226's shared gates (no W6 gate check yet), X216's table.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x225_v7k15 parsecheck W6DIR
  python3 -m experiments.claude_x225_v7k15 one CNF TRUTH OUTDIR NAME   (v7k15 worker)
Written by Opus (Claude Opus 5.5) for todo.md task X225.
"""
import hashlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/x225-heldout6')


def fast_read(raw, fallback):
    out = []
    for line in raw.split(b'\n'):
        s = line.strip()
        if not s or s[:1] in (b'c', b'p', b'%'):
            continue
        toks = s.split()
        if toks[-1] != b'0' or b'0' in toks[:-1]:
            return fallback(raw)
        out.append([int(t) for t in toks[:-1]])
    return out


def install():
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import verify_certificate_v8 as V8
    import verify_certificate_v10 as V10
    orig = VM.read_dimacs
    VM.read_dimacs = lambda data, *a, **kw: fast_read(data, orig) if isinstance(data, (bytes, bytearray)) and not a and not kw else orig(data, *a, **kw)
    v8_verify = V8.verify

    def verify8(cert_path):
        p = Path(cert_path)
        cert = json.loads(p.read_text())
        if cert.get('format') != 'oracle-cert-8' or cert.get('kind') != 'ordering':
            return v8_verify(cert_path)
        raw = p.with_name(p.name[:-len('.cert.json')] + '.cnf').read_bytes()
        if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
            return False, 'cnf hash mismatch'
        idx = {tuple(sorted(set(c))) for c in VM.read_dimacs(raw)}
        if () in idx:
            return True, None
        return V10.check_ordering(idx, cert)
    V8.verify = verify8


def worker(cnf_path, truth, outdir, name):
    """Parse once (fast reader, handed to every later layer through a read_dimacs memo); the ordering route first
    (X222's fast_detect; on a hit an oracle-cert-8 certificate checked in process with v10's check on an index of the
    parse); otherwise X220's worker (v7k14 + probSAT-first)."""
    import resource
    import time
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    install()
    import experiments.claude_x192_ordering_kind as X192
    import experiments.claude_x222_ordering_index as X222
    import verify_certificate_v10 as V10
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    parsed = VM.read_dimacs(raw)
    fast = VM.read_dimacs
    VM.read_dimacs = lambda data, *a, **kw: parsed if isinstance(data, (bytes, bytearray)) and data == raw else fast(data, *a, **kw)
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    t0 = time.process_time()
    d = X222.fast_detect([tuple(c) for c in parsed if len(c) >= 2])
    say(attempt='ordering_detect10', result='fired' if d else 'none', route_cpu=round(time.process_time() - t0, 3))
    if d:
        out = Path(outdir)
        (out / f'{name}.cnf').write_bytes(raw)
        cert = X192.cert_for(d[0], d[1], raw)
        (out / f'{name}.cert.json').write_text(json.dumps(cert))
        idx = {tuple(sorted(set(c))) for c in parsed}
        ok, why = (True, None) if () in idx else V10.check_ordering(idx, cert)
        wrong = truth == 'True'
        r = 'certified' if ok and not wrong else 'wrong' if ok else 'rejected'
        say(attempt='ordering10', result=r, reason=why, route_cpu=round(time.process_time() - t0, 3))
        if r in ('certified', 'wrong'):
            say(final=r, route='ordering10', answer=False, sha256=h)
            return
        for q in out.glob(f'{name}.*'):
            q.unlink()
    import experiments.claude_x220_probsat_first as X220
    X220.worker(cnf_path, truth, outdir, name)


def parsecheck(w6):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    bad, fallback = [], 0
    for s in json.loads((Path(w6) / 'sources.json').read_text()):
        raw = (Path(w6) / 'src' / f"{s['id']}.cnf").read_bytes()
        used = []
        a = fast_read(raw, lambda r: used.append(1) or VM.read_dimacs(r))
        fallback += bool(used)
        if [list(c) for c in a] != [list(c) for c in VM.read_dimacs(raw)]:
            bad.append(s['id'])
    r = dict(sources=3500, mismatches=bad, fallback_to_original=fallback)
    (OUT / 'parsecheck.json').write_text(json.dumps(r, indent=1))
    print(json.dumps(r))


if __name__ == '__main__':
    if sys.argv[1] == 'parsecheck':
        parsecheck(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
