"""AD7: a bytes-level DIMACS reader for the 40-80 MB orderings (AC5: X225.fast_read is 10-20 % slower than
verify_model.read_dimacs there, and one parse alone takes 6.5-7.3 s at n = 155 / 160).

Candidates (each returns exactly verify_model.read_dimacs's clause list on DIMACS whose clauses end in ' 0' lines, and
falls back to read_dimacs otherwise):
  lines_map   per line: list(map(int, line.split()))[:-1]
  bulk        drop header / comment lines, then ONE bytes.split() and ONE map(int) over all tokens; clauses are cut at
              the zero tokens with list slicing (zero positions found by a list comprehension over the int list)
  bulk_index  bulk with the zero positions found by list.index (C speed)
  json_bulk   the clause body rewritten as JSON ('l1 l2 0' lines -> '[l1,l2]') and parsed by the C json decoder; only
              when every clause is one line ending in ' 0' (clause count = line count), else read_dimacs
Measured: equality with read_dimacs on all 3,500 W6 sources (clause lists identical); CPU on AC5's orderings
(n = 52 / 130 / 140 / 150 / 155 / 160), 3 repetitions each in one session (host load recorded), against read_dimacs
and X225.fast_read. End-to-end decisions are not re-run here (they need a quiet host; see AD9).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ad7_bytes_reader W6DIR X253WORK AC5WORK
Written by Opus (Claude Opus 5.5) for todo.md task AD7.
"""
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/ad7-bytes-reader')


def body(raw):
    """The clause part: header / comment lines removed (only at line starts, as read_dimacs skips them)."""
    if b'c' not in raw[:1] and b'p' not in raw[:1] and b'\nc' not in raw and b'\np' not in raw and b'%' not in raw:
        return raw
    keep = [ln for ln in raw.split(b'\n') if ln.strip()[:1] not in (b'c', b'p', b'%')]
    return b'\n'.join(keep)


def lines_map(raw):
    out = []
    for line in raw.split(b'\n'):
        s = line.strip()
        if not s or s[:1] in (b'c', b'p', b'%'):
            continue
        v = list(map(int, s.split()))
        if v[-1] != 0 or 0 in v[:-1]:
            return VM.read_dimacs(raw)
        out.append(v[:-1])
    return out


def bulk(raw):
    nums = list(map(int, body(raw).split()))
    zeros = [i for i, x in enumerate(nums) if x == 0]
    out, start = [], 0
    for z in zeros:
        out.append(nums[start:z])
        start = z + 1
    if start != len(nums):
        out.append(nums[start:])
    return out


def bulk_index(raw):
    """bulk with the zero positions found by repeated list.index (C speed) instead of a comprehension."""
    nums = list(map(int, body(raw).split()))
    out, start, n = [], 0, len(nums)
    idx = nums.index
    while start < n:
        try:
            z = idx(0, start)
        except ValueError:
            out.append(nums[start:])
            break
        out.append(nums[start:z])
        start = z + 1
    return out


def json_bulk(raw):
    """The clause body rewritten as JSON text and parsed by the C json decoder: every clause line 'l1 l2 ... 0'
    becomes '[l1,l2,...]'. Valid only when every clause is one line ending in ' 0' with single spaces (checked by
    comparing the clause count with the number of lines; otherwise read_dimacs)."""
    import json as _j
    b = body(raw).strip()
    lines = b.split(b'\n')
    if any(not ln.endswith(b' 0') and ln != b'0' for ln in lines):
        return VM.read_dimacs(raw)
    t = b'[[' + b.replace(b' 0\n', b'],[').replace(b'  ', b' ').replace(b' ', b',')
    t = t[:-2] + b']]' if t.endswith(b',0') else t + b']]'
    try:
        out = _j.loads(t)
    except ValueError:
        return VM.read_dimacs(raw)
    if len(out) != len(lines) or any(0 in c for c in out):
        return VM.read_dimacs(raw)
    return out


READERS = dict(read_dimacs=VM.read_dimacs, lines_map=lines_map, bulk=bulk, bulk_index=bulk_index, json_bulk=json_bulk)


def main(w6, x253work, ac5work):
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_x225_v7k15 as X225
    READERS['x225_fast_read'] = lambda raw: X225.fast_read(raw, VM.read_dimacs)
    srcs = json.loads((Path(w6) / 'sources.json').read_text())
    bad = {k: 0 for k in READERS}
    for s in srcs:
        raw = (Path(w6) / 'src' / f"{s['id']}.cnf").read_bytes()
        ref = VM.read_dimacs(raw)
        for k, f in READERS.items():
            if k != 'read_dimacs' and [list(c) for c in f(raw)] != ref:
                bad[k] += 1
    files = [Path(x253work) / 'src' / f'ordering__{i}.cnf' for i in ('52_renamed', '160_transformed', '155_drop_pred')]
    files += [Path(ac5work) / 'gen' / f'ord_{n}_renamed.cnf' for n in (130, 140, 150)]
    timing = []
    load0 = os.getloadavg()
    for p in files:
        raw = p.read_bytes()
        row = dict(file=p.name, mb=round(len(raw) / 1e6, 1))
        ref = None
        for k, f in READERS.items():
            ts = []
            for _ in range(3):
                t0 = time.process_time()
                r = f(raw)
                ts.append(round(time.process_time() - t0, 3))
            if ref is None:
                ref = r
            row[k] = dict(cpu=sorted(ts)[1], equal=[list(c) for c in r] == [list(c) for c in ref])
            del r
        timing.append(row)
        print(json.dumps(row), flush=True)
    s = dict(w6_mismatches=bad, w6_sources=len(srcs), timing=timing, load=[load0, os.getloadavg()])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(dict(w6_mismatches=bad, load=s['load']), indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:4])
