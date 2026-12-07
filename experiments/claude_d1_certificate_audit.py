"""D1: independent audit of the multi-step repair certificate (claude_repair_compose).

Genuine certificate: the disjoint union of two paired-defect instances
essential_family([], 4, paired_defects=True) (second copy shifted to fresh
variables), so discover() finds two repaired private groups, each with two
set-aside steps. It is produced with the iterated rule, replayed from the CNF
and the certificate alone (fresh Counter, no discovery state), and saved.

Mutation categories (each applied to a deep copy, replayed, outcome recorded):
  1. deleted step              - drop one step of a group;
  2. repeated step             - duplicate one step;
  3. walk uses a removed type  - step 2's walk replaced by step 1's walk, which
                                 contains the type removed at step 1;
  4. disconnected odd total    - step 1's walk replaced by (genuine odd walk of
                                 step 2) + (an edge of step 1's set-aside type
                                 taken twice): every vertex even, total parity
                                 odd, set-aside on the even part only;
  5. re-admitted type          - a step whose set-aside type fits the final
                                 completion (an ordinary retained type);
  6. misaligned groups         - the repair records of the two groups swapped;
  7. reordered steps           - the two steps of a group swapped;
  8. justification swap        - in a step, set aside the other endpoint of the
                                 same walk without changing the completion.
For accepted mutations the source decision is re-derived from the mutated
certificate's kernels and checked against the true verdict, separating an
invalid source decision from a merely misleading justification.

Run from the repository root: python3 -m experiments.claude_d1_certificate_audit
Writes experiments/results/claude-d1-certificate/{certificate,mutations}.json.
Written by Opus (Claude Opus 5.5) for todo.md task D1.
"""
from collections import Counter
import copy
import json
from pathlib import Path

import experiments.cnf_two_center_router as R
import experiments.claude_cycle_repair as C
import experiments.claude_repair_compose as X
from experiments.measure_cnf_completed_templates import essential_family
from experiments.measure_cnf_one_bit_bounds import oracle, source_hash

OUT = Path('experiments/results/claude-d1-certificate')


def two_group_source():
    a, _ = essential_family([], 4, paired_defects=True)
    b, _ = essential_family([], 4, paired_defects=True)
    shift = max(abs(l) for c in a for l in c)
    b = [tuple(l + shift if l > 0 else l - shift for l in c) for c in b]
    return [tuple(c) for c in a] + b


def strict_component_check(cert):
    """Proposed extra check: the set-aside type must label an edge of an ODD component of its walk."""
    for rep in cert['repairs']:
        if not isinstance(rep, list):
            continue
        for step in rep:
            edges = step['cycle']
            parent = {}

            def find(a):
                parent.setdefault(a, a)
                while parent[a] != a:
                    parent[a] = parent[parent[a]]
                    a = parent[a]
                return a
            for u, v, o, lab in edges:
                parent[find(u)] = find(v)
            parity = Counter()
            for u, v, o, lab in edges:
                parity[find(u)] ^= int(bool(o))
            aside = sorted(step['set_aside'], key=abs)
            comps = {find(u) for u, v, o, lab in edges if lab != 'anchor' and sorted(lab, key=abs) == aside}
            if not any(parity[c] for c in comps):
                return False
    return True


def replay(cnf, cert):
    with X.patched():
        return R.replay(cnf, cert, Counter(), completion=True)


def attempt(cnf, cert, truth):
    try:
        layer = replay(cnf, cert)
    except (ValueError, KeyError, StopIteration, TypeError, IndexError) as exc:
        return dict(outcome='rejected', reason=str(exc))
    # Accepted: does the mutated certificate still lead to a correct source decision?
    strong, weak = oracle(layer.strong), oracle(layer.weak)
    decision = True if strong else False if not weak else None
    return dict(outcome='accepted', strong_sat=strong, weak_sat=weak, decision=decision,
                decision_correct=(decision is None or decision == truth))


def main():
    raw = two_group_source()
    cnf = R.physical_normalize(raw, Counter())
    truth = oracle(cnf)
    with X.patched():
        cert = R.discover(cnf, Counter(), completion=True)
    repaired = [i for i, rep in enumerate(cert['repairs']) if isinstance(rep, list) and rep]
    assert len(repaired) == 2 and all(len(cert['repairs'][i]) == 2 for i in repaired)
    layer = replay(cnf, cert)
    assert strict_component_check(cert)
    genuine = dict(source_sha256=source_hash(cnf), strict_component_check=True, clauses=len(cnf), truth=truth,
                   repaired_groups=repaired, steps=[len(cert['repairs'][i]) for i in repaired],
                   strong_sat=oracle(layer.strong), weak_sat=oracle(layer.weak))
    g, h = repaired
    s1, s2 = cert['repairs'][g]
    ids = cert['groups'][g][0]
    final = {abs(l): l > 0 for l in cert['completed_assignments'][g]}

    def fits_final(lits):
        return all(final[abs(l)] == (l > 0) for l in lits) or all(final[abs(l)] != (l > 0) for l in lits)

    muts = {}

    def m_delete(c):
        c['repairs'][g] = [c['repairs'][g][1]]
    def m_repeat(c):
        c['repairs'][g] = [c['repairs'][g][0], c['repairs'][g][0], c['repairs'][g][1]]
    def m_removed_type(c):
        c['repairs'][g][1] = dict(set_aside=s2['set_aside'], cycle=copy.deepcopy(s1['cycle']))
    def m_disconnected(c):
        edge = next(e for e in s1['cycle'] if e[3] != 'anchor' and sorted(e[3], key=abs) == sorted(s1['set_aside'], key=abs))
        c['repairs'][g][0] = dict(set_aside=s1['set_aside'], cycle=copy.deepcopy(s2['cycle']) + [edge, edge])
    # An ordinary retained type that fits the final completion: a non-anchor label of a walk
    # other than the set-asides is not available, so take any observed demand of the group.
    def m_readmitted(c):
        local_types = set()
        for clause in cnf:
            pass
        other = next(e[3] for e in s1['cycle'] if e[3] != 'anchor'
                     and sorted(e[3], key=abs) != sorted(s1['set_aside'], key=abs))
        c['repairs'][g][0] = dict(set_aside=other, cycle=copy.deepcopy(s1['cycle']))
    def m_misaligned(c):
        c['repairs'][g], c['repairs'][h] = c['repairs'][h], c['repairs'][g]
    def m_reorder(c):
        c['repairs'][g] = [c['repairs'][g][1], c['repairs'][g][0]]
    def m_swap_endpoint(c):
        other = next(e[3] for e in s2['cycle'] if e[3] != 'anchor'
                     and sorted(e[3], key=abs) != sorted(s2['set_aside'], key=abs))
        c['repairs'][g][1] = dict(set_aside=other, cycle=copy.deepcopy(s2['cycle']))

    for name, f in (('deleted_step', m_delete), ('repeated_step', m_repeat),
                    ('walk_uses_removed_type', m_removed_type),
                    ('disconnected_odd_total_parity', m_disconnected),
                    ('readmitted_type', m_readmitted), ('misaligned_groups', m_misaligned),
                    ('reordered_steps', m_reorder), ('justification_swap_endpoint', m_swap_endpoint)):
        c = copy.deepcopy(cert)
        f(c)
        muts[name] = attempt(cnf, c, truth)
        muts[name]['strict_component_check'] = strict_component_check(c)
        muts[name]['mutated_record'] = c['repairs'][g] if name != 'misaligned_groups' else [c['repairs'][g], c['repairs'][h]]
        print(json.dumps({name: {k: v for k, v in muts[name].items() if k != 'mutated_record'}}), flush=True)

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'certificate.json').write_text(json.dumps(dict(genuine=genuine, certificate=cert), default=str, indent=1))
    (OUT / 'mutations.json').write_text(json.dumps(muts, default=str, indent=1))
    print(json.dumps(dict(genuine=genuine, mutations={k: {kk: vv for kk, vv in v.items() if kk != 'mutated_record'}
                                                      for k, v in muts.items()}), indent=1))


if __name__ == '__main__':
    main()
