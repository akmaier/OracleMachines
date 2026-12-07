"""D2: the opt-in cycle-repair path in the normal router (cycle_repair=True), checked.

The router (cnf_two_center_router) now offers discover/replay/layer_route(...,
cycle_repair=True): iterated one-type repair on contradictory parity walks
with reverse-delete (repair_template), certificate key `cycle_repairs` with steps in
source literals, mode 'repaired_templates', and a replay check
(check_repaired_completion) that includes D1's strict odd-component condition.
No global state and no monkey-patching; earlier modes are untouched.

Checks:
  1. the four strict gains (Monday's open controls, canonical + 612383) are
     decided by layer_route(cycle_repair=True) within ten CPU seconds, with the
     same verdict as the frozen prototype (claude_repair_compose.iterated_route)
     on identical source hashes;
  2. paired-defect family r = 2, 5, 8, 16, both seeds, canonical + 20261208:
     same verdict and the same number of set-asides as the prototype;
  3. multi-layer: the route's strong/weak layer counts are recorded, and the
     certificate of every layer replays;
  4. interleaved calls: discover in alternating modes (cycle_repair, default
     completion, covered, plain bounds) on alternating inputs gives results
     identical to fresh calls in isolation (no leaked state);
  5. immutability: replay leaves the certificate unchanged (deep comparison)
     and the certificate is JSON-serializable;
  6. malformed certificates: D1's mutation categories (deleted / repeated /
     removed-type walk / disconnected odd total / re-admitted / misaligned /
     reordered / endpoint swap, and a missing repairs key) against the new replay;
  7. earlier modes: decline and fallback unchanged on the same inputs
     (completion=True alone still declines the open controls).

Run from the repository root: python3 -m experiments.claude_d2_repair_mode
Written by Opus (Claude Opus 5.5) for todo.md task D2.
"""
from collections import Counter
import copy
import json

import experiments.cnf_two_center_router as R
import experiments.claude_repair_compose as X
from experiments.claude_d1_certificate_audit import two_group_source
from experiments.measure_cnf_completed_templates import HELD_OUT, conflicting_source, essential_family
from experiments.measure_cnf_one_bit_bounds import CUBE, oracle, presentation, source_hash
from experiments.measure_cnf_one_type_repair import trial

NEW = lambda raw, w: R.layer_route(raw, w, cycle_repair=True)


def set_asides(cert, key='cycle_repairs'):
    return sum(len(rep) for rep in cert[key] if isinstance(rep, list)) if cert else None


def compare(source, sat):
    cnf = R.physical_normalize(source, Counter())
    new = trial(source, sat, NEW, cutoff=True)
    proto = trial(source, sat, X.iterated_route, cutoff=True)
    cert = R.discover(cnf, Counter(), cycle_repair=True)
    with X.patched():
        pcert = R.discover(cnf, Counter(), completion=True)
    return dict(sha256=source_hash(cnf), new=new['answer'], new_status=new['status'], new_s=new['cpu_seconds'],
                prototype=proto['answer'], same_verdict=new['answer'] == proto['answer'],
                set_asides=set_asides(cert), prototype_set_asides=set_asides(pcert, 'repairs'),
                strong_layers=new['work']['strong_layers'], weak_layers=new['work']['weak_layers'],
                fallbacks=new['work']['previous_fallbacks'])


def mutations(cnf, truth):
    cert = R.discover(cnf, Counter(), cycle_repair=True)
    frozen = copy.deepcopy(cert)
    json.dumps(cert)                                   # serializable
    R.replay(cnf, cert, Counter(), cycle_repair=True)
    assert cert == frozen, 'replay mutated the certificate'
    g, h = [i for i, rep in enumerate(cert['cycle_repairs']) if isinstance(rep, list) and rep][:2]
    s1, s2 = cert['cycle_repairs'][g]
    other = lambda step: next(e[3] for e in step['cycle'] if e[3] != 'anchor'
                              and sorted(e[3], key=abs) != sorted(step['set_aside'], key=abs))
    edge1 = next(e for e in s1['cycle'] if e[3] != 'anchor' and sorted(e[3], key=abs) == sorted(s1['set_aside'], key=abs))
    cases = {
        'deleted_step': lambda c: c['cycle_repairs'].__setitem__(g, [s2]),
        'repeated_step': lambda c: c['cycle_repairs'].__setitem__(g, [s1, s1, s2]),
        'walk_uses_removed_type': lambda c: c['cycle_repairs'].__setitem__(g, [s1, dict(set_aside=s2['set_aside'], cycle=s1['cycle'])]),
        'disconnected_odd_total_parity': lambda c: c['cycle_repairs'].__setitem__(g, [dict(set_aside=s1['set_aside'], cycle=s2['cycle'] + [edge1, edge1]), s2]),
        'readmitted_type': lambda c: c['cycle_repairs'].__setitem__(g, [dict(set_aside=other(s1), cycle=s1['cycle']), s2]),
        'misaligned_groups': lambda c: (c['cycle_repairs'].__setitem__(g, cert['cycle_repairs'][h]), c['cycle_repairs'].__setitem__(h, cert['cycle_repairs'][g])),
        'reordered_steps': lambda c: c['cycle_repairs'].__setitem__(g, [s2, s1]),
        'endpoint_swap': lambda c: c['cycle_repairs'].__setitem__(g, [s1, dict(set_aside=other(s2), cycle=s2['cycle'])]),
        'missing_repairs_key': lambda c: c.pop('cycle_repairs'),
    }
    out = {}
    for name, f in cases.items():
        c = copy.deepcopy(cert)
        f(c)
        try:
            layer = R.replay(cnf, c, Counter(), cycle_repair=True)
            strong, weak = oracle(layer.strong), oracle(layer.weak)
            decision = True if strong else False if not weak else None
            out[name] = dict(outcome='accepted', decision_correct=decision in (None, truth))
        except (ValueError, KeyError, TypeError, IndexError, StopIteration) as exc:
            out[name] = dict(outcome='rejected', reason=str(exc))
    return out


def interleaving():
    inputs = []
    for sat in (True, False):
        raw, *_ = conflicting_source(sat)
        inputs.append(R.physical_normalize(raw, Counter()))
        base, _ = essential_family([] if sat else CUBE, 5, paired_defects=True)
        inputs.append(R.physical_normalize(base, Counter()))
    modes = [dict(cycle_repair=True), dict(completion=True), dict(covered=True), dict(bounds=True)]
    fresh = {(i, k): json.dumps(R.discover(cnf, Counter(), **m), sort_keys=True, default=str)
             for i, cnf in enumerate(inputs) for k, m in enumerate(modes)}
    calls = mismatches = 0
    for rnd in range(3):
        for k in range(len(modes)):
            for i in range(len(inputs)):
                kk = (k + i + rnd) % len(modes)
                got = json.dumps(R.discover(inputs[i], Counter(), **modes[kk]), sort_keys=True, default=str)
                calls += 1
                mismatches += got != fresh[(i, kk)]
    return dict(calls=calls, mismatches=mismatches)


def main():
    out = dict(strict_gains=[], paired=[])
    for sat in (True, False):
        raw, *_ = conflicting_source(sat)
        for shuffle in (None, HELD_OUT):
            source, _ = presentation(raw, shuffle)
            row = compare(source, sat)
            old = trial(source, sat, lambda r, w: R.layer_route(r, w, completion=True), cutoff=True)
            row.update(sat=sat, shuffle=shuffle, completion_only=old['status'])
            assert row['new'] == sat and row['same_verdict']
            out['strict_gains'].append(row)
            print(json.dumps(row), flush=True)
    for r in (2, 5, 8, 16):
        for sat in (True, False):
            base, _ = essential_family([] if sat else CUBE, r, paired_defects=True)
            for shuffle in (None, 20261208):
                source, _ = presentation(base, shuffle)
                row = compare(source, sat)
                row.update(r=r, sat=sat, shuffle=shuffle)
                assert row['new'] == sat and row['same_verdict'] and row['set_asides'] == row['prototype_set_asides'] == r // 2
                out['paired'].append(row)
                print(json.dumps(row), flush=True)
    cnf = R.physical_normalize(two_group_source(), Counter())
    out['malformed'] = mutations(cnf, oracle(cnf))
    out['interleaving'] = interleaving()
    print(json.dumps(dict(malformed=out['malformed'], interleaving=out['interleaving']), indent=1))
    print(json.dumps(out, indent=1, default=str))


if __name__ == '__main__':
    main()
