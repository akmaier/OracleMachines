"""An independently written RUP checker with array-indexed literals; same acceptance as verify_certificate.check_rup.

check_rup(cnf, proof) -> (ok, reason, stats). Semantics (identical to verify_certificate.check_rup):
  * the clauses are added first; a tautology is skipped; a clause whose literals are all false at level 0 makes the
    state inconsistent, after which every line is implied
  * a proof line is implied iff the state is inconsistent, or one of its literals is already true at level 0, or
    assigning the negation of its unassigned literals and unit-propagating reaches a conflict (a tautological line is
    implied, since its second literal is then true)
  * an implied empty line ends the check with acceptance; an implied non-empty line is added (as a clause above);
    the first line that is not implied rejects; running out of lines without an empty one rejects
Whether unit propagation reaches a conflict does not depend on the order of propagation, so the verdict per line is the
same as check_rup's. Representation: literal l -> index 2v + (l < 0); one value array over literal indices (1 true,
-1 false, 0 unassigned), watch lists as lists of lists, clauses as lists of literal indices, no dictionaries in the
propagation loop. stats counts propagated literals, watch visits and clauses added.
Written by Opus (Claude Opus 5.5) for todo.md task AG4.
"""


def check_rup(cnf, proof):
    nv = 0
    for c in cnf:
        for l in c:
            if abs(l) > nv:
                nv = abs(l)
    for c in proof:
        for l in c:
            if abs(l) > nv:
                nv = abs(l)
    N = 2 * nv + 2
    val = [0] * N
    watch = [[] for _ in range(N)]
    cls = []
    trail = []
    st = dict(propagated=0, watch_visits=0, added=0)
    inconsistent = False
    li = lambda l: 2 * l if l > 0 else -2 * l + 1

    def propagate(head):
        visits = 0
        while head < len(trail):
            f = trail[head] ^ 1                         # the literal that just became false
            head += 1
            ws = watch[f]
            i = 0
            while i < len(ws):
                visits += 1
                ci = ws[i]
                c = cls[ci]
                if c[0] == f:
                    c[0], c[1] = c[1], c[0]
                if val[c[0]] == 1:
                    i += 1
                    continue
                for k in range(2, len(c)):
                    if val[c[k]] != -1:
                        c[1], c[k] = c[k], c[1]
                        watch[c[1]].append(ci)
                        ws[i] = ws[-1]
                        ws.pop()
                        break
                else:
                    if val[c[0]] == -1:
                        st['watch_visits'] += visits
                        return False
                    x = c[0]
                    val[x], val[x ^ 1] = 1, -1
                    trail.append(x)
                    i += 1
        st['watch_visits'] += visits
        return True

    def add(c):
        nonlocal inconsistent
        if inconsistent:
            return
        c = [li(l) for l in dict.fromkeys(c)]
        s = set(c)
        if any(x ^ 1 in s for x in c):
            return
        st['added'] += 1
        if any(val[x] == 1 for x in c):
            if len(c) >= 2:
                _watch(c)
            return
        free = [x for x in c if val[x] != -1]
        if not free:
            inconsistent = True
            return
        if len(free) == 1:
            head = len(trail)
            x = free[0]
            val[x], val[x ^ 1] = 1, -1
            trail.append(x)
            if len(c) >= 2:
                _watch(c)
            if not propagate(head):
                inconsistent = True
            return
        _watch(c)

    def _watch(c):
        c = sorted(c, key=lambda x: val[x] == -1)
        idx = len(cls)
        cls.append(c)
        watch[c[0]].append(idx)
        watch[c[1]].append(idx)

    def implied(c):
        if inconsistent:
            return True
        mark = len(trail)
        ok = True
        for l in c:
            x = li(l)
            if val[x] == 1:
                ok = False
                break
            if val[x] == 0:
                y = x ^ 1
                val[y], val[x] = 1, -1
                trail.append(y)
        conflict = ok and not propagate(mark)
        st['propagated'] += len(trail) - mark
        while len(trail) > mark:
            x = trail.pop()
            val[x] = val[x ^ 1] = 0
        return conflict or not ok

    for c in cnf:
        add(c)
    for c in proof:
        if not implied(c):
            return False, f'lemma not RUP: {list(c)[:8]}', st
        if not c:
            return True, None, st
        add(c)
    return False, 'no empty clause', st
