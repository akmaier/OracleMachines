"""Cross-check the noon reader against archived rows, receipts, and exit identities."""
import re
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from pathlib import Path
import io
import json
import runpy

assert __debug__
prev = Path("experiments/results/cnf-opus-dec27-morning-review")
with redirect_stdout(io.StringIO()) as log:
    base = runpy.run_path(str(prev / "audit.py"))
assert log.getvalue().encode() == (prev / "audit.json").read_bytes()
raw, old, selected, archive, timed, read, records, index, by, condition, split = (
    base[k] for k in ("raw", "old", "selected", "archive", "timed", "read", "records", "index", "by", "condition", "split"))

positions = index("c27-06-scope/positions.csv", "position")
exits = index("c27-06-scope/exits.csv", "position")
groups = index("c27-04-selected/originals.csv", "id")
lists = index("c27-05-lists/originals.csv", "id")
u24 = index("u24-08-archive-table/archive_table.csv", "source")
numbers = read("c27-08-report/report.json")["numbers"]
trace = records("c27-03-trace/rows.csv")
assert len(groups) == len(timed) == 215 and len(lists) == len(u24) == len(archive) == 312
assert len(numbers) == 38 and len(trace) == 42
assert set(positions) == {p for p, (h, _, k, _) in raw.items() if h in archive and k == "fit"}
assert set(exits) == set(base["base"]["exits"])
chosen = base["selected_positions"]


def ids(keys):
    return sorted(archive[h]["id"] for h in keys)


def position_split(ps):
    return dict(total=len(ps), **Counter(archive[raw[p][0]]["verdict"] for p in ps))


for h, a in archive.items():
    i = a["id"]
    row, summary = lists[i], u24[h]
    assert (row["verdict"], row["timed"]) == (a["verdict"], str(h in timed))
    for k in ("qualifying", "strongest"):
        refs = a[k + "_records"]
        assert str(len(refs)) == row[k + "_records"] == summary[k + "_records"]
        assert summary["first_" + k + "_record"] == next(iter(refs), "")
        if h in timed:
            hits = [j for j, t in enumerate(refs) if base["locate"](t, h) == selected[h]["position"]]
            assert row["selected_index_in_" + k] == (str(hits[0]) if hits else "absent")

changed, failures, coarser, unlabeled, repeats = (set() for _ in range(5))
for h in timed:
    p, i = selected[h]["position"], archive[h]["id"]
    key = condition(p)
    if not key[-1]:
        unlabeled.add(h)
    same = {q for q in by[h] if condition(q) == key}
    wider = {q for q in by[h] if condition(q)[:2] == key[:2]}
    assert same == {q for q in by[h] if condition(q)[::2] == key[::2]}
    assert all(bool(condition(q)[2]) == bool(key[2]) for q in wider)
    row = groups[i]
    assert p == row["selected"] == lists[i]["selected"]
    assert tuple(int(row[k]) for k in ("positions_anywhere", "in_selected_group", "group_without_arm")) == (
        len(by[h]), len(same), len(wider))
    assert json.loads(row["outcomes_in_group"]) == Counter(raw[q][2] for q in same)
    if len(same) > 1:
        repeats.add(h)
    if same != wider:
        changed.add(h)
    if same - positions.keys():
        failures.add(h)
    if wider - positions.keys():
        coarser.add(h)
assert ids(failures) == ["02401"] and len(changed) == 12 and len(unlabeled) == 203
assert ids(coarser - failures) == ["02582", "02583", "02807", "02871", "02895", "02903"]

for p, r in positions.items():
    h = raw[p][0]
    assert (r["id"], r["verdict"], r["selected"]) == (archive[h]["id"], archive[h]["verdict"], str(p in chosen))
    assert r["partition"] == ("verified, selected files" if p in old["identical"] else
                              "verified, different files" if p in old["matched"] else "no verified record")
    assert r["exit_record"] == (exits[p]["state"] if p in exits else "")

clean, killed = set(), set()
for p, r in exits.items():
    h, _, cls, call = raw[p]
    x = call["exit"]
    event = x.get("last_event") or {}
    assert (r["id"], r["cls"], r["selected"]) == (archive[h]["id"], cls, str(p in chosen))
    assert int(r["returncode"]) == x["returncode"] and r["signal"] == str(x["signal"] or "")
    assert r["in_282"] == str(p in positions)
    if event.get("final") == "certified":
        assert event["sha256"] == h
        assert r["answer"] == archive[h]["verdict"] == ("SAT" if event["answer"] else "UNSAT")
        (clean if x["returncode"] == 0 else killed).add(p)
assert clean == base["base"]["clean"] and len(killed) == 2
within = clean & positions.keys()
assert len(within) == 5 and not clean & chosen and not within & old["matched"]


def label(p):
    m = re.search(r" line ([0-9]+) ", p)
    assert m and condition(p)[2]
    return raw[p][0], condition(p)[2], int(m[1])


# The worker exit log is a later rerun. Check how a shorter key can pair different calls.
collisions = []
for p in sorted(clean):
    h = raw[p][0]
    q = selected[h]["position"]
    assert label(p)[:2] == label(q)[:2] and condition(p)[0] != condition(q)[0]
    assert (q in old["exact"]) == (p in within)
    collisions.append(dict(id=archive[h]["id"], arm=label(p)[1], exit_position=p, selected_position=q,
                           same_line=label(p) == label(q), exit_in_budget=p in within))
false_matches = sorted(v["id"] for v in collisions if v["same_line"] and v["exit_in_budget"])
assert false_matches == ["02583", "02871", "02895"]
assert ids({raw[p][0] for p in clean - within}) == ["02582", "02830"]

# Check the compact numbers separately from generation of the reader report.
counts = {k: v["value"] for k, v in numbers.items()}
assert all(v["status"] == "ok" for v in numbers.values())
for k, n in numbers.items():
    source = str(Path(n["source"]).relative_to("experiments/results"))
    if source.endswith(".csv"):
        v = index(source, "denominator")[n["key"][0]]
        v = dict(total=int(v["total"]), SAT=v["SAT"], UNSAT=v["UNSAT"])
    else:
        v = read(source)
        for key in n["key"]:
            v = v[key]
        if isinstance(v, list) or k in ("arm_sensitive", "strongest_elsewhere"):
            v = len(v)
        elif isinstance(v, dict):
            v = dict(total=v.get("total", v.get("positions")), SAT=v["SAT"], UNSAT=v["UNSAT"])
    assert v == counts[k], (k, v, counts[k])

equal, with_units = defaultdict(list), defaultdict(list)
for row, src in zip(trace, base["record"]["rows"], strict=True):
    assert row["denominator"] == src["denominator"]
    assert all(str(src[f]) == row[f] for f in ("total", "SAT", "UNSAT"))
    equal[row["total"], row["SAT"], row["UNSAT"]].append(row["denominator"])
    with_units[row["unit"], row["total"], row["SAT"], row["UNSAT"]].append(row["denominator"])
    if row["recount"]:
        assert int(row["recount"].split()[0]) == int(row["total"])
assert sum(bool(r["recount"]) for r in trace) == 34
def ties(groups):
    return sorted(sorted(v) for v in groups.values() if len(v) > 1)


assert len(ties(equal)) == 6 and len(ties(with_units)) == 5
assert ties(with_units) == sorted(read("c27-03-trace/summary.json")["value_identical_rows"])
assert sum(r["SAT"] == r["UNSAT"] == "" for r in trace) == 13
assert sum(r["SAT"] == r["UNSAT"] == "0" for r in trace) == 3
assert counts["one_selected"] == split(timed - repeats)
assert counts["selected_no_arm"] == split(unlabeled)
assert counts["arm_sensitive"] == len(changed) and counts["arm_dropped_failure"] == split(coarser)
assert counts["same_call"] == split(base["r3"])
assert counts["verified_selected"] == position_split(old["identical"])
assert counts["verified_different"] == position_split(old["matched"] - old["identical"])
assert counts["joint"] == 0 and counts["joint_by_original"] == len(within)
print(json.dumps(dict(compact_keys=len(numbers), ledger_rows=len(trace), selected_repeats=split(repeats),
                      without_arm_changed=ids(changed), missing_arm=split(unlabeled), mixed=ids(failures),
                      mixed_without_arm=ids(coarser), clean_exit_comparisons=collisions,
                      false_matches_in_budget_with_arm_and_line=false_matches,
                      in_budget_joint_by_call=0, by_original_and_arm=len(within),
                      equal_with_units=ties(with_units), equal_without_units=ties(equal)),
                 indent=2, sort_keys=True))
