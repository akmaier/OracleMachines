"""L20-05: one shared parse across the chain (v7k56 = v7k55 + a parse cache). PROTOCOL FROZEN HERE BEFORE ANY RUN.
K20-23 / L20-25: the same CNF bytes are parsed several times per call -- v7k53's front route, the exactly-one coverage
test, threshold_3cnf's fallback, v7k15's fast_read -- and v7k55's paired losses (02296 / 02503 / 02830) are v7k23
decisions at 9.2-9.9 s pushed past the clock by that front work.
Change: verify_model.read_dimacs and X225.fast_read are wrapped by a cache keyed on the bytes' (length, blake2b digest):
the first call parses (with the original reader), later calls on equal bytes return a fresh list of fresh clause lists
(cheap copy, so callers that mutate clauses are unaffected). Everything else is v7k55.
Smoke before the freeze: 02296 certified (v67), 02830 certified (construct), 02503 not (single calls).
Panel: the 27 W6 sources of the v7k55 paired check, three calls each, v7k56 vs v7k23 paired (alternating, load
recorded, replay with checker CPU through the v26 / v11 dispatcher); compared with v7k55's paired result.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_l20_05_v7k56 run SCRATCH WORK
  python3 -m experiments.claude_l20_05_v7k56 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task L20-05.
"""
import hashlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/l20-05-v7k56')


def install_cache():
    import verify_model as VM
    import experiments.claude_x225_v7k15 as X225
    cache = {}
    orig = VM.read_dimacs
    orig_fast = X225.fast_read

    def key(raw):
        return (len(raw), hashlib.blake2b(raw, digest_size=16).digest())

    def cached(raw, parse):
        k = key(raw)
        if k not in cache:
            cache[k] = [tuple(c) for c in parse(raw)]
        return [list(c) for c in cache[k]]

    def read(data, *a, **kw):
        if isinstance(data, (bytes, bytearray)) and not a and not kw:
            return cached(bytes(data), orig)
        return orig(data, *a, **kw)
    VM.read_dimacs = read
    X225.fast_read = lambda raw, fallback: cached(bytes(raw), lambda r: orig_fast(r, fallback))


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    install_cache()
    import experiments.claude_l20_25_v7k55_w6 as L25
    L25.worker(cnf_path, truth, outdir, name)


def run(scratch, work):
    src = Path('experiments/claude_l20_26_v7k55_paired.py').read_text()
    src = src.replace("OUT = Path('experiments/results/l20-26-v7k55-paired')", "OUT = Path('experiments/results/l20-05-v7k56')")
    src = src.replace("ARMS = {'v7k55': 'experiments.claude_l20_25_v7k55_w6', 'v7k23': 'experiments.claude_x257_cdcl_first'}",
                      "ARMS = {'v7k56': 'experiments.claude_l20_05_v7k56', 'v7k23': 'experiments.claude_x257_cdcl_first'}")
    src = src.replace("'v7k55'", "'v7k56'").replace('v7k55_loses', 'v7k56_loses').replace('v7k55_gains', 'v7k56_gains')
    g = {'__name__': 'l2005_paired'}
    exec(compile(src, 'l2005_paired', 'exec'), g)
    assert g['ARMS'] == {'v7k56': 'experiments.claude_l20_05_v7k56', 'v7k23': 'experiments.claude_x257_cdcl_first'}, g['ARMS']
    g['main'](scratch, work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
