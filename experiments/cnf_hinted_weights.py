"""Checked SAT witnesses from bounded restrictions, binary aliases and clause weights."""
from experiments.cnf_affine_overlap_tree import clause_weight_model
from experiments.cnf_multiblock_equivalence import check_blocks, discover_all
from experiments.cnf_residual_dag import components, normalize, restrict
from experiments.verify_partial_plan_models import checked_model


def quotient_model(raw, work, *, weights=clause_weight_model):
    raw = tuple(map(tuple, raw))
    cnf, names = normalize(raw, work)
    evidence = discover_all(cnf, work)
    if not evidence:
        return weights(raw, work)
    target, aliases = check_blocks(cnf, evidence, work)
    model = weights(target, work)
    if model is None:
        return None
    result = {}
    for i, label in enumerate(names, 1):
        rep = aliases.get(i, i)
        result[label] = model.get(abs(rep), False) != (rep < 0)
    work['alias_lift_variables'] += len(names)
    return checked_model(raw, result, work)


def first_model(raw, mode, work, *, weights=clause_weight_model):
    """Try the baseline, then at most two witness paths per active variable."""
    if mode not in ('baseline', 'rotate', 'hint', 'quotient'):
        raise ValueError(f'unknown witness policy {mode}')
    raw = tuple(map(tuple, raw))
    model = weights(raw, work)
    if model is not None or mode == 'baseline':
        return model
    cnf, names = normalize(raw, work)
    variables = list(range(1, len(names)+1))
    for i in variables:
        if model is not None:
            break
        for bit in (False, True):
            work['alternative_paths'] += 1
            if mode == 'rotate':
                # Both cyclic orders start at i and use the original tie policy.
                step = -1 if bit else 1
                order = [variables[(i-1 + step*j) % len(names)] for j in range(len(names))]
                renumber = {v: j for j, v in enumerate(order, 1)}
                renamed = [[renumber[abs(l)] if l > 0 else -renumber[-l] for l in c] for c in cnf]
                work['order_relabel_literals'] += sum(map(len, cnf))
                candidate = weights(renamed, work)
                if candidate is not None:
                    model = {v: candidate[j] for v, j in renumber.items()}
            else:
                child = restrict(cnf, {i: bit}, work)
                model = (quotient_model(child, work, weights=weights) if mode == 'quotient'
                         else weights(child, work))
                if model is not None:
                    model[i] = bit
            if model is not None:
                break
    if model is None:
        return None
    physical = {v: model.get(i, False) for i, v in enumerate(names, 1)}
    return checked_model(raw, physical, work)


def component_model(raw, work):
    raw = tuple(map(tuple, raw))
    cnf, names = normalize(raw, work)
    model = {}
    for group in components(cnf, work):
        work['component_calls'] += 1
        part = first_model(group, 'quotient', work)
        if part is None:
            return None
        model.update(part)
    return checked_model(raw, {v: model.get(i, False) for i, v in enumerate(names, 1)}, work)
