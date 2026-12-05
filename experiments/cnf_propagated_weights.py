"""Clause-weight witness search with unit propagation before every free choice."""
from collections import deque

from experiments.cnf_residual_dag import normalize
from experiments.verify_partial_plan_models import checked_model


def propagated_weights(raw, work):
    raw = tuple(map(tuple, raw))
    cnf, labels = normalize(raw, work)
    postings = [[] for _ in labels]
    widths = [len(c) for c in cnf]
    if 0 in widths:
        work['conflicts'] += 1
        return None
    largest = max(widths, default=0)
    sums = [sum(c) for c in cnf]
    pending = deque(c[0] for c in cnf if len(c) == 1)
    active = [True] * len(cnf)
    values = {}
    for i, clause in enumerate(cnf):
        for lit in clause:
            postings[abs(lit)-1].append((i, lit))
            work['indexed_literals'] += 1

    def assign(lit):
        var = abs(lit)
        if var in values:
            return values[var] == (lit > 0)
        values[var] = lit > 0
        for i, occurrence in postings[var-1]:
            work['assignment_occurrences'] += 1
            if not active[i]:
                continue
            if occurrence == lit:
                active[i] = False
            else:
                widths[i] -= 1
                sums[i] -= occurrence
                if widths[i] == 0:
                    return False
                if widths[i] == 1:
                    pending.append(sums[i])
        return True

    for var in range(1, len(labels)+2):
        while pending:
            lit = pending.popleft()
            work['unit_events'] += 1
            if not assign(lit):
                work['conflicts'] += 1
                return None
        if var > len(labels) or var in values:
            continue
        score = 0
        for i, lit in postings[var-1]:
            work['vote_occurrences'] += 1
            if active[i]:
                weight = 1 << (largest-widths[i])
                score += weight if lit > 0 else -weight
                work['integer_weight_updates'] += 1
        work['polarity_choices'] += 1
        if not assign(var if score > 0 else -var):
            work['conflicts'] += 1
            return None
    return checked_model(raw, {v: values[i] for i, v in enumerate(labels, 1)}, work)
