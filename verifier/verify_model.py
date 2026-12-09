#!/usr/bin/env python3
"""Standalone checker for OracleMachines SAT witnesses (todo.md W6).

Standard library only; imports nothing from the router or the experiments.

Files, per source NAME (in one directory):
  NAME.cnf         the source, DIMACS CNF, exactly as given to the solver.
  NAME.model.json  {"format": "oracle-model-1", "cnf_sha256": sha256 of
                   NAME.cnf's bytes, "true": [v, ...]}: the variables set
                   true; every other variable is false.
A witness is accepted iff the hash matches and every clause of NAME.cnf
(tautologies included, nothing normalized away) contains a literal that the
assignment makes true. An empty clause rejects every witness.

Usage: python3 verifier/verify_model.py FILE.model.json | DIR
Prints one JSON line per witness and a summary; exit status 0 iff all pass.
Written by Opus (Claude Opus 5.5) for todo.md task W6.
"""
import hashlib
import json
from pathlib import Path
import sys
import time


def read_dimacs(raw):
    clauses, cur = [], []
    for line in raw.decode().splitlines():
        line = line.strip()
        if not line or line[0] in 'cp%':
            continue
        for tok in line.split():
            v = int(tok)
            if v == 0:
                clauses.append(cur)
                cur = []
            else:
                cur.append(v)
    if cur:
        clauses.append(cur)
    return clauses


def verify(model_path):
    model_path = Path(model_path)
    m = json.loads(model_path.read_text())
    if m.get('format') != 'oracle-model-1':
        return False, 'unknown format'
    raw = model_path.with_name(model_path.name[:-len('.model.json')] + '.cnf').read_bytes()
    if hashlib.sha256(raw).hexdigest() != m.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    true = m.get('true')
    if not isinstance(true, list) or any(not isinstance(v, int) or isinstance(v, bool) or v <= 0 for v in true):
        return False, '"true" must be a list of positive integers'
    t = set(true)
    for i, c in enumerate(read_dimacs(raw)):
        if not any((l > 0) == (abs(l) in t) for l in c):
            return False, f'clause {i + 1} falsified'
    return True, None


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    p = Path(argv[1])
    paths = sorted(p.glob('*.model.json')) if p.is_dir() else [p]
    failed = 0
    for c in paths:
        t = time.process_time()
        try:
            ok, why = verify(c)
        except Exception as ex:
            ok, why = False, f'error: {ex!r}'
        failed += not ok
        print(json.dumps(dict(model=c.name, verified=ok, reason=why, cpu=round(time.process_time() - t, 3))), flush=True)
    print(json.dumps(dict(total=len(paths), failed=failed)))
    return 0 if failed == 0 and paths else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
