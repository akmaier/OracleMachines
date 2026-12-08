"""V48: twenty-third freeze -- ordered certified dispatch.

Route (one 10 CPU-second trial() budget), cheap certificate searches first:
  1. V41 positive counting (512 seeds);
  2. V47 GF(2) with XOR width <= 12;
  3. V46 Hall-violator certificate;
  4. V45 literal-level counting with the RUP-justified pre-pass;
  5. V36 CDCL with RUP logging (V18-checked), SAT models checked by trial().
Every verdict carries an independently checked certificate.
Inputs (frozen before inspection): V42's 2,202; V43's 46; V45's 45 encoding
instances; V46's 102; V47's 18 Tseitin instances.

Run from the repository root:
  python3 -m experiments.claude_v48_ordered_certified --freeze   (once; commit)
  python3 -m experiments.claude_v48_ordered_certified
Written by Opus (Claude Opus 5.5) for todo.md task V48.
"""
from collections import Counter
import json
import os
from pathlib import Path
import random
import sys
import time

import experiments.claude_u1_union as U
import experiments.claude_v36_cdcl_rup as V36
import experiments.claude_v41_cardinality as V41
import experiments.claude_v42_certified as V42
import experiments.claude_v43_proof_zoo as V43
import experiments.claude_v45_encoding_robustness as V45
import experiments.claude_v46_hall_certificates as V46
import experiments.claude_v47_wide_xor as V47
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v48-ordered-certified')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = ['experiments/claude_v48_ordered_certified.py', 'experiments/claude_v36_cdcl_rup.py',
               'experiments/claude_v40_xor_reasoning.py', 'experiments/claude_v41_cardinality.py',
               'experiments/claude_v45_encoding_robustness.py', 'experiments/claude_v46_hall_certificates.py',
               'experiments/claude_v47_wide_xor.py', 'experiments/claude_v18_fast_rup.py']
V41.SEEDS = 512
STEPS = [('counting', V41.route), ('gf2', V47.route), ('hall', V46.route),
         ('lit_counting', V45.lit_route(True)), ('cdcl', V36.route)]


def route(raw, work):
    for _, r in STEPS:
        a, m = r(raw, work)
        if a is not None:
            return a, m
    return None, None


def extra():
    out = []
    for (fam, size, raw, _), m in zip(V43.instances(), json.loads(V43.MANIFEST.read_text())['inputs']):
        out.append(('v43', fam, f'{fam}_{size}', raw, m['truth']))
    rng = random.Random(45)
    for n in (4, 6, 8, 10, 12):
        out.append(('v45', 'php_pairwise', f'php_pairwise_{n}', V45.php_pairwise(n), False))
        out.append(('v45', 'php_sequential', f'php_sequential_{n}', V45.php_sequential(n), False))
        out.append(('v45', 'php_pairwise_signed', f'php_pairwise_signed_{n}', V45.signed(V45.php_pairwise(n), rng),
                    False))
    for d in (4, 6, 8):
        for v in (20, 60, 120):
            out.append(('v45', f'tseitin_d{d}', f'tseitin_d{d}_{v}', V45.tseitin_d(rng, v, d, False), False))
            out.append(('v45', f'tseitin_d{d}_split', f'tseitin_d{d}_split_{v}', V45.tseitin_d(rng, v, d, True), False))
    from experiments.claude_v3_transfer_panel import php
    for m in (4, 6, 8, 10, 12, 16, 20):
        out.append(('v46', 'mutilated', f'mutilated_{m}', V43.mutilated(m, True), False))
        out.append(('v46', 'mutilated_full', f'mutilated_full_{m}', V43.mutilated(m, False), True))
    for n in (4, 8, 12, 16, 20):
        out.append(('v46', 'php', f'php_{n}', php(n + 1, n), False))
        out.append(('v46', 'fphp', f'fphp_{n}', V43.fphp(n), False))
        out.append(('v46', 'onto_php', f'onto_php_{n}', V43.fphp(n, True), False))
        out.append(('v46', 'php_sat', f'php_sat_{n}', V43.php_sat(n), True))
    rng = random.Random(47)
    for d in (8, 10, 12):
        for v in (20, 40, 60):
            for split in (False, True):
                out.append(('v47', f'tseitin_d{d}_{"split" if split else "direct"}', f'v47_d{d}_{v}_{int(split)}',
                            V45.tseitin_d(rng, v, d, split), False))
    return out


def items():
    m42 = {(r['group'], r['name']): r['truth'] for r in json.loads(V42.MANIFEST.read_text())['inputs']}
    xs = [(g, p, n, raw, m42[(g, n)]) for g, p, n, raw, *_ in V42.V38.items()]
    xs += [(g, p, n, raw, m42[(g, n)]) for g, p, n, raw, _ in V42.new_families()]
    return xs + extra()


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = items()
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
        dispatch=' -> '.join(t for t, _ in STEPS),
        route_files={p: U.file_hash(p) for p in ROUTE_FILES},
        inputs=[dict(group=g, panel=p, name=n, truth=t,
                     sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
                for g, p, n, raw, t in xs]), indent=1))
    print(f'froze {len(xs)} inputs')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = items()
    assert [(g, n) for g, _, n, _, _ in xs] == [(r['group'], r['name']) for r in man['inputs']]
    load_start = os.getloadavg()
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for g, p, n, raw, truth in xs:
            if truth is None:
                t = V42.unknown_truth_run([tuple(c) for c in raw])
            else:
                t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
            step = next((k[5:] for k in t['work'] if k.startswith('step_')), None)
            row = dict(group=g, panel=p, name=n, truth=truth, decided=t['answer'] is not None, step=step,
                       status=t['status'], cpu=round(t['cpu_seconds'], 3))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        s[f'{r["group"]}|inputs'] += 1
        s[f'{r["group"]}|decided'] += r['decided']
        s[f'step|{r["step"]}'] += r['decided']
        s['budget'] += r['status'] == 'budget'
    s['max_cpu_decided'] = max(r['cpu'] for r in rows if r['decided'])
    out = dict(summary=dict(sorted(s.items())), load_average=dict(start=load_start, end=os.getloadavg()),
               undecided=[{k: r[k] for k in ('group', 'panel', 'name', 'truth', 'status')} for r in rows
                          if not r['decided']])
    (OUT / 'run.json').write_text(json.dumps(dict(out, rows=rows), indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
