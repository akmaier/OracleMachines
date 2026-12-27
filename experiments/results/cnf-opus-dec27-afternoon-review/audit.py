"""Audit the archived D27 counts by individual call, original and reason."""
from hashlib import sha256
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from pathlib import Path
import io
import json
import runpy

assert __debug__
prev = Path("experiments/results/cnf-opus-dec27-noon-review")
with redirect_stdout(io.StringIO()) as log:
    base = runpy.run_path(str(prev / "audit.py"))
assert log.getvalue().encode() == (prev / "audit.json").read_bytes()
raw, old, selected, archive, timed, read, records, index, by, condition, split = (
    base[k] for k in ("raw", "old", "selected", "archive", "timed", "read", "records", "index", "by", "condition", "split"))

morning = base["base"]
ledger = records("d27-08-record/record.csv")
trace = base["trace"]
assert len(ledger) == len(trace) == 42
for r, t in zip(ledger, trace, strict=True):
    assert all(r[k] == t[k] for k in ("group", "denominator", "total", "SAT", "UNSAT", "unit", "split", "source", "key"))
    if t["recount"]:
        assert r["recounted_by"] == "C27-03" and int(t["recount"].split()[0]) == int(r["total"])
    assert (r["status"] == "partly inherited") == (r["recounted_by"] == "D27-06")
assert Counter(r["recounted_by"] for r in ledger) == {"C27-03": 34, "D27-04": 3, "D27-05": 2, "D27-06": 3}


def check(i, members, verdict=None):
    row = ledger[i]
    assert len(members) == int(row["total"]), row
    if verdict is not None:
        count = Counter(verdict(x) for x in members)
        assert all(int(row[k]) == count[k] for k in ("SAT", "UNSAT"))
    else:
        assert row["SAT"] == row["UNSAT"] == ""


def verdict(h):
    return archive[h]["verdict"]


calls = index("d27-05-calls/calls.csv", "selected")
union = index("d27-05-calls/union.csv", "position")
assert calls.keys() == base["chosen"]
pairs = defaultdict(set)
for p, (h, _, _, a) in raw.items():
    if a.get("pair") is not None:
        pairs[h, condition(p)[:2], a["pair"]].add(p)
assert all(len(ps) == 2 and len({condition(p)[2] for p in ps}) == 2 for ps in pairs.values())
sides = set().union(*pairs.values())
serial = {selected[h]["position"] for h in timed if archive[h]["timing"] == "serial"}
assert len(serial) == 16 and serial <= calls.keys()
assert set(union) == sides | calls.keys() | serial
for p, r in union.items():
    assert r["digest"] == raw[p][0]
    assert (r["selected"], r["serial"], r["pair_side"]) == tuple(str(p in s) for s in (calls, serial, sides))
assert {raw[p][0] for p in union if raw[p][0] not in archive} == {x["sha256"] for x in old["as9"]}
by_kind = defaultdict(set)
for p, r in calls.items():
    h, _, _, a = raw[p]
    assert (r["id"], r["verdict"]) == (archive[h]["id"], verdict(h))
    log, section, arm = condition(p)
    alternatives = {q for q in by[h] if condition(q)[:2] == (log, section) and condition(q)[2] != arm}
    if p in sides:
        other, = pairs[h, (log, section), a["pair"]] - {p}
        assert other in alternatives and r["comparator"] == other and raw[other][2] == "timeout"
        kind = "paired"
    elif alternatives:
        kind = "unpaired"
    elif "r19_08" in a and "t19_24" in a:
        assert not arm and len(by[h]) == 3
        kind = "copied"
    else:
        assert len(by[h]) == 1
        kind = "missing"
    assert kind == r["comparator_kind"]
    by_kind[kind].add(h)
check(0, raw)
check(9, calls)
check(10, pairs)
check(11, union)
check(12, set(union) & base["exits"].keys())
assert by_kind["missing"] == morning["single"] == {h for h in timed if archive[h]["timing"] == "pooled"}
assert not (base["clean"] & old["matched"])

# A first row and a membership test can give different answers on the same list.
lists = index("d27-04-lists/originals.csv", "id")
q_first, s_other, s_review, movable = set(), set(), set(), set()
for h in timed:
    p, a = selected[h]["position"], archive[h]
    q, s = ([morning["locate"](ref, h) for ref in a[k]] for k in ("qualifying_records", "strongest_records"))
    assert p in q
    if q[0] != p:
        q_first.add(h)
    if p not in s:
        assert len(set(map(bool, s))) == 1
        (s_other if any(s) else s_review).add(h)
    elif set(s) - {p}:
        movable.add(h)
    row = lists[a["id"]]
    assert row["strongest_order_dependent"] == str(h in movable)
    assert row["selected_in_strongest"] == str(p in s)
for i, group in enumerate((q_first, s_other, s_review), 33):
    check(i, group, verdict)
assert len(movable) == 209 and q_first == morning["first_other"]

# Distinguish reasons based on timing observations from inherited classifications.
excluded = archive.keys() - timed
reasons = set()
for h in excluded:
    kinds = {raw[p][2] for p in by.get(h, ())}
    if not kinds:
        reasons.add((h, "no timing row"))
    if "over" in kinds:
        reasons.add((h, "over 10 s"))
    if kinds & {"timeout", "deadline"}:
        reasons.add((h, "did not finish"))
assert len(reasons) == 100 and {h for h, _ in reasons} == excluded
prior_map = {"files only after timeouts": "timeout-only files", "other completed evidence": "X251: other evidence"}
prior = {(m["source"], prior_map[m["category"]]) for m in read("p24-08-unknowns/unknowns.json")["misses"]
         if m["category"] in prior_map}
members = records("d27-06-origins/memberships.csv")
assert len(members) == len(reasons | prior) and len(prior) == 7
assert {(m["digest"], m["reason"]) for m in members} == reasons | prior
check(6, reasons | prior)
x = {m["hash"]: m["truth"] for m in read("d21-10-x251-misses/run.json")["rows"] if m["hash"] not in archive}
assert {r["source"]: r["label"] for r in records("d27-06-origins/x251.csv")} == x
check(19, x, x.get)
changes = records("d27-06-origins/changes.csv")
def entry(r):
    return r["table"], r["key"], r["field"]
assert list(map(entry, changes)) == list(map(entry, records("k26-01-complete-changes/changes.csv")))
check(20, set(map(entry, changes)))
assert Counter(r["corrected"] for r in changes) == {"equals I26-07 coverage.csv": 10, "recounted, equal": 5,
                                                   "not recounted": 8}

# Recompute the populations of tied rows. The comparison row projects selected calls to original IDs.
ids = base["ids"]
own = timed - morning["r3"]
assert ids(own & q_first) == ["02582"]
assert by_kind["missing"] == {h for h in morning["r3"] if archive[h]["qualifying_class"].startswith("worker digest")}
assert not (base["clean"] & calls.keys())
pop = {3: ids(archive), 21: ids(h for h in archive if archive[h]["strongest_class"]),
       4: ids(timed), 36: ids({raw[p][0] for p in base["positions"]}), 37: ids(morning["r2"]),
       7: ids(timed), 9: sorted(r["id"] for r in calls.values()), 16: sorted(base["killed"]),
       27: ids(morning["single"]), 29: ids(by_kind["missing"]), 31: ids(own), 33: ids(q_first),
       39: [], 40: [], 41: []}
labels = {ledger[i]["denominator"]: v for i, v in pop.items()}
for name, groups in read("d27-08-record/ties.json")["ties"].items():
    assert len(groups) == (5 if name == "within unit" else 6)
    for t in groups:
        sets = {k: labels[k] for k in t["rows"]}
        assert t["distinct_member_sets"] == len({tuple(v) for v in sets.values()})
        for k, v in sets.items():
            short = sha256(json.dumps(v).encode()).hexdigest()[:16]
            assert t["members"][k] == (v if len(v) <= 5 else f"{len(v)} members, sha256 {short}")

print(json.dumps(dict(ledger=len(ledger), statuses=Counter(r["status"] for r in ledger),
                      comparison_kinds={k:split(v) for k,v in by_kind.items()},
                      selected=len(calls), serial=len(serial), pair_sides=len(sides),
                      overlap=len(sides & calls.keys()), union=len(union),
                      checked_positions=sum(raw[p][0] in archive for p in union),
                      movable_first_strongest=len(movable), first_qualifying_elsewhere=ids(q_first),
                      same_content_only=ids(own), pooled_single_without_comparator=split(by_kind["missing"]),
                      exclusions=split(excluded), raw_reasons=len(reasons), inherited_reasons=len(prior),
                      unchecked_labels=Counter(x.values()), changes=Counter(r["corrected"] for r in changes)),
                 sort_keys=True, indent=2))
