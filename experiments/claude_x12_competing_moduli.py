"""X12: blind modulus under competing explanations.

W4's decoys were exactly-one groups on fresh, disjoint variables. Here the
competing explanations touch the genuine component or are themselves valid
modular components (generator seeds frozen in this file: 12012, 12013):
  shared_indicator  Tseitin mod q (V117; q = 3, d = 5 or q = 5, d = 3; v = 20)
                    plus ngroups + 5 exactly-one groups of each size p in
                    {2, 5, 7} minus {q}, each containing ONE indicator variable of
                    a genuine edge group and p - 1 fresh variables
  shared_constraint the same groups on fresh variables only, each tied to a
                    genuine indicator by a binary clause (-f v x)
  two_moduli        disjoint Tseitin mod 3 (v = 20, d = 5) and mod 5 (v = 12,
                    d = 3) components, every (SAT, UNSAT) combination; the mod 3
                    component has more groups (50 vs 18), so the blind order
                    tries q = 3 first -- the wrong modulus when mod 3 is the
                    satisfiable component
Each instance also signed-renamed (V88). Planted groups keep the truth
(either the shared indicator is true and the fresh variables false, or one
fresh variable is true); truth is recorded by construction and cross-checked
by V89 CDCL with a 30 s cap where it finishes.
Arms (10 CPU s, safe_trial, V118's fast tuple enumeration as in W4):
  blind  W4.blind_route (candidate moduli by group-size frequency)
  given  the modulus of the UNSAT component (SAT controls: the genuine /
         larger component's)
Each refutation is replayed on the raw clauses: V110.find at the deciding
modulus, written as `linear_modq` (V107.to_file) and checked by the
standalone verifier (W1's repaired rules: bit right sides, disjoint groups).

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x12_competing_moduli
Written by Opus (Claude Opus 5.5) for todo.md task X12.
"""
from collections import Counter
from itertools import combinations
import hashlib
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_v96_parity_principle as V96
import experiments.claude_v105_tseitin_mod3 as V105
import experiments.claude_v107_emit_linear as V107
import experiments.claude_v110_random_3lin as V110
import experiments.claude_v117_tseitin_modq as V117
import experiments.claude_v118_fast_local as V118
import experiments.claude_w4_blind_modulus as W4
import experiments.claude_w6_cold_union as W6

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/x12-competing-moduli')


def shift(raw, off):
    return [tuple(l + off if l > 0 else l - off for l in c) for c in raw]


def planted(raw, q, rng, mode):
    raw = [tuple(c) for c in raw]
    gs = [g for g in V96.groups(raw)]
    top = max(abs(l) for c in raw for l in c)
    for p in (2, 5, 7):
        if p == q:
            continue
        for _ in range(len(gs) + 5):
            x = rng.choice(rng.choice(gs))
            fresh = list(range(top + 1, top + (p if mode == 'shared_constraint' else p - 1) + 1))
            top += len(fresh)
            grp = ([x] if mode == 'shared_indicator' else []) + fresh
            raw.append(tuple(grp))
            raw += [(-a, -b) for a, b in combinations(grp, 2)]
            if mode == 'shared_constraint':
                raw.append((-fresh[0], x))
    return raw


def instances():
    rng = random.Random(12012)
    out = []
    for mode in ('shared_indicator', 'shared_constraint'):
        for q, d in ((3, 5), (5, 3)):
            for sat in (False, True):
                base = V117.tseitin_q(rng, 20, d, q, sat)
                out.append((mode, f'q{q}', planted(base, q, rng, mode), sat, q))
    rng2 = random.Random(12013)
    for s3 in (False, True):
        for s5 in (False, True):
            a = V117.tseitin_q(rng2, 20, 5, 3, s3)
            b = V117.tseitin_q(rng2, 12, 3, 5, s5)
            raw = [tuple(c) for c in a] + shift(b, max(abs(l) for c in a for l in c))
            sat = s3 and s5
            given = 3 if not s3 else 5
            out.append(('two_moduli', f'mod3_{"sat" if s3 else "unsat"}+mod5_{"sat" if s5 else "unsat"}', raw, sat, given))
    res = []
    for fam, tag, raw, sat, q in out:
        res.append((fam, tag, 'original', raw, sat, q))
        res.append((fam, tag, 'renamed', V88.rename(raw, f'x12:{fam}:{tag}:{sat}'), sat, q))
    return res


def replay(d, name, cnf, q):
    c = V110.find(cnf, q)
    if c is None:
        return False, 'no certificate at the deciding modulus'
    text = W6.dimacs([list(x) for x in cnf]).encode()
    (d / f'{name}.cnf').write_bytes(text)
    p = d / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=hashlib.sha256(text).hexdigest(), **V107.to_file(c))))
    return VC.verify(p)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    saved = V105.allowed_tuples
    V105.allowed_tuples = V118.fast_allowed
    rows = []
    try:
        for fam, tag, pres, raw, sat, q in instances():
            cnf = [tuple(c) for c in raw]
            row = dict(family=fam, tag=tag, presentation=pres, truth=sat, given_q=q, clauses=len(cnf),
                       candidates=W4.candidates(cnf), group_sizes=dict(Counter(len(g) for g in V96.groups(cnf))))
            t0 = time.process_time()
            try:
                r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), 30.0)
            except (V93.Slice, TimeoutError):
                r = None
            row['cdcl30'] = r[0] if r else 'budget'
            row['cdcl30_cpu'] = round(time.process_time() - t0, 2)
            row['truth_agrees'] = None if r is None else (r[0] == 'SAT') == sat
            for arm, route in (('blind', W4.blind_route), ('given', W4.given_route(q))):
                t = V89.safe_trial(cnf, sat, route)
                row[arm] = t['answer'] is not None
                row[f'{arm}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{arm}_status'] = t['status']
                if arm == 'blind':
                    row['tried'] = t['work'].get('w4_tried', 0)
                    row['decided_q'] = next((int(k[12:]) for k in t['work'] if k.startswith('w4_decided_q')), None)
                    row['wrong_first'] = row['decided_q'] is not None and row['decided_q'] != row['candidates'][0]
                if t['answer'] is False:
                    qq = row['decided_q'] if arm == 'blind' else q
                    t0 = time.process_time()
                    ok, why = replay(d, f'{fam}_{tag}_{pres}_{arm}', cnf, qq)
                    row[f'{arm}_replay'], row[f'{arm}_replay_reason'] = ok, why
                    row[f'{arm}_replay_cpu'] = round(time.process_time() - t0, 2)
            rows.append(row)
            print(json.dumps(row), flush=True)
    finally:
        V105.allowed_tuples = saved
    s = {}
    for fam in dict.fromkeys(r['family'] for r in rows):
        for truth in (False, True):
            g = [r for r in rows if r['family'] == fam and r['truth'] == truth]
            if g:
                s[f'{fam}|{"SAT" if truth else "UNSAT"}'] = dict(
                    n=len(g), blind=sum(r['blind'] for r in g), given=sum(r['given'] for r in g),
                    candidates_scanned=sum(r['tried'] for r in g), wrong_first=sum(r['wrong_first'] for r in g),
                    replay_ok=sum(bool(r.get('blind_replay')) + bool(r.get('given_replay')) for r in g),
                    replays=sum(('blind_replay' in r) + ('given_replay' in r) for r in g),
                    blind_cpu=round(sum(r['blind_cpu'] for r in g), 2), given_cpu=round(sum(r['given_cpu'] for r in g), 2))
    s['truth_disagreements'] = sum(r['truth_agrees'] is False for r in rows)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
