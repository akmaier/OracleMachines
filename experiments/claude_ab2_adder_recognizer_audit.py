"""AB2: X150's adder-chain recognizer on non-members and sparse IDs, and a byte-bounded guard for it.

X150.recognize loops s = 1 .. n over the largest ID n; for every s dividing n with t = (n / s - 1) / 2 >= 1 and the start
units -1 .. -s present it rebuilds AA5.adder_build(s, t, R) and compares clause multisets. Like AA16 (AB1) this is not
bounded by the input bytes: the s units -1 .. -s plus one positive literal on n = s (2t + 1) (O(s log s + log n) bytes)
make (s, t) a candidate, and the rebuild has about 7 s t ~ 3.5 n clauses; a sparse ID makes the width loop run n times.
Guard (recognize_guarded; X150 unchanged; acceptance is still "rebuild and compare"), from AA5.adder_build's exact shape:
  clauses  a member has exactly M(s, t) + |R| clauses, M(s, t) = s + t (7 s - 3) (per layer: XNOR 4, and for s > 1 the
           carry OR 3, s - 1 XORs of 4, s - 2 ANDs of 3), 0 <= |R| <= 2^s
  IDs      n = s (2t + 1) <= M / 2 + M <= 1.5 m (st <= M / 4 since 7s - 3 >= 4s), so n > 1.5 m is rejected at once; the
           width loop then visits only divisors s of n with s <= n <= 1.5 m
  support  every variable 1 .. n occurs; units -1 .. -s present; |R| (distinct width-s clauses over x_t) = m - M(s, t)
Work: one pass O(B) over the B input bytes, at most 1.5 m width steps of O(1) arithmetic, and a rebuild (exactly m
clauses) only after all checks match: O(B log B) literal operations, independent of ID magnitude.
Comparison (old = X150.recognize with rebuilds and loop steps counted, new = recognize_guarded):
  X150's 36 members (s = 2 .. 12, t = 4, 16, 64, SAT / UNSAT R; clause order shuffled) and its controls per member
  (drop / flip / add / rename, Y11 table encoding); AB1's edge inputs (empty formula, empty clause); the review's units
  family; the adder blow-up family (units -1 .. -s plus +n with n = s (2t + 1), t = 10 .. 10^5 for old, up to 10^12 new);
  sparse IDs (a member with its largest variable renumbered to 10^6 / 10^9 / 10^12).
Cost on every miss: both guarded recognizers (AB1 table, AB2 adder) and both originals on all 3,500 W6 sources (none is
a member): CPU and rebuilt clauses per source, as the cheap rejection that would run ahead of a policy fallback.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ab2_adder_recognizer_audit W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task AB2.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_aa16_fixed_scheme as AA16
import experiments.claude_aa5_reachable_table as AA5
import experiments.claude_ab1_guarded_recognizer as AB1
import experiments.claude_x150_adder_route as X150
import experiments.claude_y11_recursive_rule as Y11

OUT = Path('experiments/results/ab2-adder-recognizer-audit')
WORK = Counter()
_ADDER = AA5.adder_build


def counted_adder(s, t, R):
    out = _ADDER(s, t, R)
    WORK['rebuilt_clauses'] += len(out[0])
    WORK['rebuilds'] += 1
    return out


def M_adder(s, t):
    return s + t * (7 * s - 3)


def recognize_old(cnf):
    saved = AA5.adder_build
    AA5.adder_build = counted_adder
    try:
        n = max(abs(l) for c in cnf for l in c)
        WORK['loop'] += n
        return X150.recognize(cnf)
    finally:
        AA5.adder_build = saved


def recognize_guarded(cnf):
    m = len(cnf)
    if m == 0 or any(len(c) == 0 for c in cnf):
        return None
    vs, units, n = set(), set(), 0
    for c in cnf:
        for l in c:
            v = abs(l)
            vs.add(v)
            if v > n:
                n = v
        if len(c) == 1:
            units.add(c[0])
    if 2 * n > 3 * m or len(vs) != n:                  # members: n <= 1.5 m and every variable 1 .. n occurs
        return None
    for s in range(1, n + 1):
        WORK['loop'] += 1
        if n % s or (n // s - 1) % 2 or (n // s - 1) // 2 < 1:
            continue
        t = (n // s - 1) // 2
        M = M_adder(s, t)
        if M > m:
            continue
        if not all(-b in units for b in range(1, s + 1)):
            continue
        xt = {t * s + b + 1 for b in range(s)}
        R = sorted({sum(1 << b for b in range(s) if -(t * s + b + 1) in c) for c in cnf if len(c) == s and {abs(l) for l in c} == xt})
        if len(R) != m - M:
            continue
        ref, *_ = counted_adder(s, t, R)
        if Counter(map(X150.key, ref)) == Counter(map(X150.key, cnf)):
            return s, t, R
    return None


def run(fn, cnf):
    WORK.clear()
    t0 = time.process_time()
    try:
        r = fn(cnf)
        res = 'reject' if r is None else [r[0], r[1], list(r[2])]
    except Exception as e:
        res = f'error:{type(e).__name__}'
    return dict(result=res, cpu=round(time.process_time() - t0, 5), rebuilt_clauses=WORK['rebuilt_clauses'], loop=WORK['loop'])


def nbytes(cnf):
    return sum(len(' '.join(map(str, c))) + 3 for c in cnf) + 12


def main(w6):
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []

    def add(kind, label, cnf, old=True, expect=None):
        r = dict(kind=kind, label=label, clauses=len(cnf), bytes=nbytes(cnf), expect=expect,
                 old=run(recognize_old, cnf) if old else None, new=run(recognize_guarded, cnf))
        o = r['old']
        if o is not None and not str(o['result']).startswith('error'):
            r['correct'] = r['new']['result'] == o['result'] and (expect is None or r['new']['result'] == expect)
        else:
            r['correct'] = expect is not None and r['new']['result'] == expect
        rows.append(r)
        print(json.dumps(r), flush=True)
    members = []
    for s in (2, 4, 6, 8, 10, 12):
        for t in (4, 16, 64):
            St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)}) if t + 1 < 2 ** s else list(range(2 ** s))
            rng = random.Random(f'x150:{s}:{t}')
            extra = rng.sample([v for v in range(2 ** s) if v not in St], min(3, 2 ** s - len(St)))
            Ru = sorted(set(St) | set(extra))
            Rs = sorted(set(Ru) - {St[rng.randrange(len(St))]})
            for tag, R in (('unsat', Ru), ('sat', Rs)):
                cnf, *_ = AA5.adder_build(s, t, R)
                members.append((s, t, tag, R, cnf))
                add('member', f'{s}_{t}_{tag}', AA16.perturb(cnf, 'shuffle', random.Random(f'ab2:{s}:{t}:{tag}')), expect=[s, t, R])
                for k in ('drop', 'flip', 'add', 'rename'):
                    add(f'control_{k}', f'{s}_{t}_{tag}', AA16.perturb(cnf, k, random.Random(f'x150:{s}:{t}:{tag}:{k}')))
                add('control_table', f'{s}_{t}_{tag}', Y11.build(s, t, R)[0] if s <= 8 else [(-1,)])
    add('edge_empty_formula', 'empty', [], expect='reject')
    add('edge_empty_clause', 'empty_clause', [()], expect='reject')
    for s in (1, 4, 8, 12, 64, 1024):
        add('review_units', f's={s}', [(-b,) for b in range(1, s + 1)] + [(2 * s + 1,)], old=s <= 64, expect='reject')
    for s in (2, 4):
        for t in (10, 100, 1000, 10 ** 4, 10 ** 5, 10 ** 9, 10 ** 12):
            n = s * (2 * t + 1)
            add('adder_blowup', f's={s}_t={t}', [(-b,) for b in range(1, s + 1)] + [(n,)], old=t <= 10 ** 5, expect='reject')
    for big in (10 ** 6, 10 ** 9, 10 ** 12):
        s, t, tag, R, cnf = members[2]
        n = max(abs(l) for c in cnf for l in c)
        sp = [tuple((big if abs(l) == n else abs(l)) * (1 if l > 0 else -1) for l in c) for c in cnf]
        add('sparse_id', f'member_{s}_{t}_{tag}_n->{big}', sp, old=big <= 10 ** 6, expect='reject')
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    # cost on every W6 miss
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    miss = []
    for s_ in json.loads((Path(w6) / 'sources.json').read_text()):
        raw = (Path(w6) / 'src' / f"{s_['id']}.cnf").read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        e = dict(id=s_['id'], name=s_['aliases'][0]['name'], clauses=len(cnf), bytes=len(raw))
        AB1.WORK.clear()
        e['ab1_old'] = AB1.run_both(cnf)['old']
        AB1.WORK.clear()
        e['ab1_new'] = AB1.run_both(cnf, old=False)['new']
        e['ab2_old'] = run(recognize_old, cnf)
        e['ab2_new'] = run(recognize_guarded, cnf)
        miss.append(e)
    (OUT / 'w6_miss.jsonl').write_text(''.join(json.dumps(e) + '\n' for e in miss))
    stat = lambda k, f: dict(accepted=sum(isinstance(e[k]['result'], list) for e in miss), errors=sum(str(e[k]['result']).startswith('error') for e in miss),
                             cpu_total=round(sum(e[k]['cpu'] for e in miss), 2), cpu_max=max(e[k]['cpu'] for e in miss),
                             rebuilt_total=sum(e[k]['rebuilt_clauses'] for e in miss), rebuilt_max=max(e[k]['rebuilt_clauses'] for e in miss),
                             sources_with_rebuild=sum(e[k]['rebuilt_clauses'] > 0 for e in miss),
                             max_rebuilt_over_clauses=round(max(e[k]['rebuilt_clauses'] / max(1, e['clauses']) for e in miss), 3))
    s = dict(rows=len(rows), correct=sum(r['correct'] for r in rows),
             incorrect=[(r['kind'], r['label'], r['old'] and r['old']['result'], r['new']['result']) for r in rows if not r['correct']],
             by_kind={k: dict(n=sum(r['kind'] == k for r in rows), correct=sum(r['correct'] for r in rows if r['kind'] == k),
                              old_max_rebuilt=max((r['old']['rebuilt_clauses'] for r in rows if r['kind'] == k and r['old']), default=None),
                              new_max_rebuilt=max(r['new']['rebuilt_clauses'] for r in rows if r['kind'] == k),
                              new_max_rebuilt_over_clauses=round(max(r['new']['rebuilt_clauses'] / max(1, r['clauses']) for r in rows if r['kind'] == k), 3),
                              old_max_loop=max((r['old']['loop'] for r in rows if r['kind'] == k and r['old']), default=None),
                              new_max_loop=max(r['new']['loop'] for r in rows if r['kind'] == k)) for k in sorted({r['kind'] for r in rows})},
             blowup=[(r['label'], r['bytes'], r['old'] and r['old']['rebuilt_clauses'], r['old'] and r['old']['cpu'], r['new']['rebuilt_clauses'], r['new']['cpu'])
                     for r in rows if r['kind'] == 'adder_blowup'],
             w6_miss={k: stat(k, None) for k in ('ab1_old', 'ab1_new', 'ab2_old', 'ab2_new')})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
