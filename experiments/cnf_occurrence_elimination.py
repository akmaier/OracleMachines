"""Checked simultaneous elimination of private literals with one implication link."""
from collections import Counter

from experiments.cnf_one_pin_bridge import one_pin_bridge
from experiments.cnf_probe_equivalence import substitute_block
from experiments.cnf_residual_dag import normalize, restrict
from experiments.cnf_variable_elimination import check_elimination, discover_elimination, lift_elimination
from experiments.verify_partial_plan_models import checked_model


def physical_normalize(raw, work):
    """Use the common normalizer, keeping variable IDs stable across lifting steps."""
    cnf, labels = normalize(raw, work)
    return tuple(tuple(labels[abs(lit) - 1] * (1 if lit > 0 else -1) for lit in clause)
                 for clause in cnf)


def discover_batch(cnf, work):
    """Choose consistent wide-clause occurrences, leaving every signed target alive."""
    occurrences = Counter()
    binary_count = Counter()
    wide_sign = {}
    links = {}
    for c in cnf:
        work['discovery_literals'] += len(c)
        occurrences.update(c)
        if len(c) == 2:
            a, b = c
            for source, target in ((a, b), (b, a)):
                binary_count[abs(source)] += 1
                links[abs(source)] = (source, target)
        elif len(c) > 2:
            for literal in c:
                v = abs(literal)
                if wide_sign.setdefault(v, literal) != literal:
                    wide_sign[v] = 0

    choices = {}
    reserved = set()
    for v in sorted(wide_sign):
        s = wide_sign[v]
        # Zero records a variable with both polarities among the wide clauses.
        if not s or v in reserved or binary_count[v] != 1:
            continue
        endpoint, target = links[v]
        if endpoint == -s and occurrences[-s] == 1 and abs(target) not in choices:
            choices[v] = (s, target)
            reserved.add(abs(target))
        elif occurrences[-s] == 0:
            choices[v] = (s, None)
    if not choices:
        for literal in occurrences:
            if -literal not in occurrences:
                choices[abs(literal)] = (literal, None)
    return choices


def check_batch(cnf, choices, work):
    """Check the occurrences in the source independently of candidate discovery."""
    aliases = {}
    fixed = {}
    for v, (s, target) in choices.items():
        if type(v) is not int or type(s) is not int or v <= 0 or abs(s) != v:
            raise ValueError('Invalid source variable')
        if target is None:
            fixed[v] = s > 0
        else:
            if type(target) is not int or not target or abs(target) in choices:
                raise ValueError('Simultaneous replacement has a deleted target')
            aliases[v] = target if s > 0 else -target
    payloads, implications = set(), set()
    for c in cnf:
        work['checked_source_literals'] += len(c)
        for literal in c:
            v = abs(literal)
            if v not in choices:
                continue
            s, target = choices[v]
            if literal == s:
                payloads.add(v)
            elif target is not None and len(c) == 2 and target in c:
                implications.add(v)
            else:
                raise ValueError('Invalid occurrence polarity or implication')
    if payloads != choices.keys() or implications != aliases.keys():
        raise ValueError('Missing payload or implication')
    kept = restrict(cnf, fixed, work) if fixed else cnf
    if aliases:
        kept = substitute_block(kept, {'mapping': aliases.items()}, work)
    return physical_normalize(kept, work)


def occurrence_kernel(cnf, work):
    steps = []
    while cnf and cnf != ((),):
        choices = discover_batch(cnf, work)
        if not choices:
            break
        cnf = check_batch(cnf, choices, work)
        steps.append(choices)
        work['batches'] += 1
        work['saved_recipes'] += len(choices)
        work['signed_replacements'] += sum(t is not None for s, t in choices.values())
    return cnf, steps


def lift_batch_model(raw, model, steps, work):
    lifted = dict(model)
    for choices in reversed(steps):
        for v, (s, target) in choices.items():
            value = target is None or lifted.get(abs(target), False) == (target > 0)
            lifted[v] = value == (s > 0)
        work['lifted_variables'] += len(choices)
    return checked_model(raw, lifted, work)


def greedy_route(raw, work, *, skip_unchanged=False):
    """Existing non-growing Davis–Putnam rule with its 64-pair and candidate limits."""
    raw = tuple(map(tuple, raw))
    cnf = physical_normalize(raw, work)
    trace = []
    while cnf and cnf != ((),):
        cert = discover_elimination(cnf, work)
        child = check_elimination(cnf, cert, work)
        if child is None:
            break
        trace.append((cnf, cert))
        work['greedy_saved_literals'] += sum(map(len, cnf))
        cnf = child
    if skip_unchanged and not trace:
        return None, None
    answer, model = one_pin_bridge(cnf, work)
    if answer:
        for source, cert in reversed(trace):
            model = lift_elimination(source, cert, model, work)
        model = checked_model(raw, model, work)
    return answer, model


def elimination_route(raw, work, *, fallback=True):
    """Try the contracted kernel, then retain the raw and greedy decisions on a miss."""
    raw = tuple(map(tuple, raw))
    cnf = physical_normalize(raw, work)
    kernel, steps = occurrence_kernel(cnf, work)
    work['kernel_clauses'] += len(kernel)
    work['kernel_literals'] += sum(map(len, kernel))
    answer, model = one_pin_bridge(kernel, work)
    if answer is not None:
        return answer, lift_batch_model(raw, model, steps, work) if answer else None
    if fallback:
        if steps:
            answer, model = one_pin_bridge(raw, work)
            if answer is not None:
                return answer, model
        return greedy_route(raw, work, skip_unchanged=True)
    return None, None
