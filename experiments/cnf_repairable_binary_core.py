"""Find binary subclauses with checked conflicts and restore private blocking literals."""
from collections import Counter, defaultdict
from itertools import combinations

from experiments.cnf_affine_patterns import check_affine, extract_affine
from experiments.cnf_binary_block_join import solve_outer
from experiments.cnf_binary_block_projection import fold_to_binary
from experiments.cnf_ordered_propagation import propagate_ordered
from experiments.cnf_residual_dag import normalize, restrict


def blocking_index(clauses, work):
    positions = defaultdict(set)
    for i, c in enumerate(clauses):
        for l in c:
            positions[l].add(i)
            work['blocking_index_literals'] += 1
    return positions


def is_blocked(clauses, positions, i, pivot, work):
    others = [-l for l in clauses[i] if l != pivot]
    for j in positions[-pivot]:
        work['blocking_opposite_clauses'] += 1
        for l in others:
            work['blocking_comparisons'] += 1
            if l in clauses[j]:
                break
        else:
            return False
    return True


def peel_private(block, ports, work):
    clauses = list(map(frozenset, block))
    positions = blocking_index(clauses, work)
    live = set(range(len(block)))
    trace = []
    while True:
        before = len(live)
        for i in sorted(live):
            for l in block[i]:
                work['blocking_candidate_literals'] += 1
                if abs(l) not in ports and is_blocked(clauses, positions, i, l, work):
                    live.remove(i)
                    for t in block[i]:
                        positions[t].remove(i)
                    trace.append((i, l))
                    break
        if before == len(live):
            break

    # Replay every deletion against the then-present opposite clauses before using the core.
    replay = blocking_index(clauses, work)
    for i, l in trace:
        if abs(l) in ports or i not in replay[l] or not is_blocked(clauses, replay, i, l, work):
            raise ValueError('Invalid private blocked-clause deletion')
        for t in block[i]:
            replay[t].remove(i)
    work['checked_deletions'] += len(trace)
    work['peak_local_repair_literals'] = max(work['peak_local_repair_literals'],
                                            sum(len(block[i]) for i,_ in trace))
    return [block[i] for i in sorted(live)], [(block[i], l) for i,l in trace]


def prove_subclause(block, candidate, kernel, work):
    pins = {abs(l): l < 0 for l in candidate}
    child = restrict(block, pins, work)
    short = [c for c in child if len(c) <= 2]
    work['short_kernel_clauses'] += len(short)
    if () in short:
        return True
    if short and (kernel != 'units' or propagate_ordered(short, work)[2] is not None):
        if solve_outer(short, work) is None:
            work['binary_subclause_conflicts'] += 1
            return True
    if kernel == 'binary_affine':
        cnf, _ = normalize(child, work)
        certificate = extract_affine(cnf, work)
        if any(row['mask'] == 0 and row['rhs'] for row in certificate['reductions']):
            if not check_affine(cnf, certificate, work)['inconsistent']:
                raise ValueError('Affine contradiction failed verification')
            work['affine_subclause_conflicts'] += 1
            return True
    return False


def cover_by_subclauses(block, proof_source, kernel, work):
    wide = [c for c in block if len(c) > 2]
    short = {c for c in block if len(c) <= 2}
    frequency = Counter()
    for c in wide:
        frequency.update((l,) for l in c)
        frequency.update(combinations(c, 2))
        work['subclause_index_entries'] += len(c)*(len(c)+1)//2
    work['distinct_subclauses'] += len(frequency)
    work['peak_subclause_keys'] = max(work['peak_subclause_keys'], len(frequency))
    misses = set()
    for c in wide:
        candidates = [(l,) for l in c] + list(combinations(c, 2))
        if any(q in short for q in candidates):
            continue
        for q in sorted(candidates, key=lambda x: (-frequency[x], len(x), x)):
            if q in misses:
                continue
            work['subclause_tests'] += 1
            if prove_subclause(proof_source, q, kernel, work):
                short.add(q)
                work['proved_subclauses'] += 1
                break
            misses.add(q)
        else:
            return None
    return tuple(sorted(short))


def recover_binary(block, ports, work, *, peel=True, kernel='binary_affine'):
    """Called after the original fold has declined; return an exact core and a lift."""
    if kernel not in ('units', 'binary', 'binary_affine'):
        raise ValueError('Unknown conditional refutation method')
    residual, repairs = peel_private(block, ports, work) if peel else (block, [])
    core = fold_to_binary(residual, work) if repairs else None
    if core is None:
        core = cover_by_subclauses(residual, block, kernel, work)
    if core is None:
        return None
    return core, repairs
