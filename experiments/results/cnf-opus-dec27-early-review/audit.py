"""Audit previously checked file identities, archive populations and worker exits."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from decimal import Decimal
from pathlib import Path
import io
import json
import runpy

assert __debug__
prev = Path("experiments/results/cnf-opus-dec27-midnight-review")
with redirect_stdout(io.StringIO()) as log:
    base = runpy.run_path(str(prev / "audit.py"))
assert log.getvalue().encode() == (prev / "audit.json").read_bytes()
raw, old, selected, archive, coverage, read, records = (
    base[k] for k in ("raw", "old", "selected", "archive", "coverage", "read", "records"))
checked = set(archive)
unresolved = old["unresolved"]
as9 = {r["sha256"]: r for r in old["as9"]}
assert len(checked | unresolved.keys() | as9.keys()) == 346 == len(checked) + len(unresolved) + len(as9)
union = old["table"]("a27-06-union/union.csv", "digest")
assert union.keys() == checked | unresolved.keys() | as9.keys()
states, receipts = defaultdict(set), defaultdict(set)
for p, (h, _, k, _) in raw.items():
    states[h].add(k)
    if h in checked and k == "fit":
        receipts[h].add("verified, selected files, selected call" if p in old["exact"] else
                        "verified, selected files, another call with identical bytes" if p in old["identical"] else
                        "verified, different files" if p in old["matched"] else "no verified record")
timed = {h for h in checked if "fit" in states[h]}
assert timed == selected.keys()
combo, qual, strongest, paired = Counter(), Counter(), Counter(), Counter()
for h, r in union.items():
    assert r["timed"] == str(h in timed)
    assert r["position_classes"] == ("+".join(sorted(states[h])) or "no position")
    if h in checked:
        a = archive[h]
        assert (r["id"], r["verdict"], r["label"]) == (a["id"], a["verdict"], "")
        assert r["population"] == "checked original"
        assert r["receipt_relations"] == ("+".join(sorted(receipts[h])) or "no in-budget position")
        assert r["no_time_reason"] == coverage[h]["timing_missing"]
        assert r["all_records_class"] == a["strongest_class"]
        assert r["qualifying_class"] == (a["qualifying_class"] or "")
        assert r["selected_position"] == (selected[h]["position"] if h in timed else "")
        assert r["checker_reading"] == (("serial" if h in old["serial"] else "pooled") if h in timed else "")
        verdict = r["verdict"]
        combo[r["position_classes"], verdict] += 1
        strongest[a["strongest_class"], verdict] += 1
        if h in timed:
            pos = r["selected_position"]
            assert pos in old["identical"] and raw[pos][0] == h
            same = pos in old["exact"]
            assert r["selected_receipt"] == ("receipt from the same call" if same else
                                              "receipt by content (another call, equal bytes)")
            paired[same, verdict] += 1
            qual[a["qualifying_class"], verdict] += 1
        else:
            assert not r["selected_receipt"]
    else:
        assert not any(r[k] for k in ("verdict", "selected_position", "selected_receipt", "checker_reading"))
        if h in as9:
            assert r["population"] == "AS9 input" and r["id"] == as9[h]["name"]
            assert r["label"] == ("SAT" if as9[h]["truth"] else "UNSAT")
        else:
            assert r["population"] == "unresolved X251 label" and not states[h]
            assert (r["id"], r["label"]) == (unresolved[h]["id"], unresolved[h]["label"])
assert paired == {(True, "SAT"): 123, (True, "UNSAT"): 90, (False, "UNSAT"): 2}
def totals(counter):
    return {k: {"total": counter[k, "SAT"] + counter[k, "UNSAT"], "SAT": counter[k, "SAT"],
                "UNSAT": counter[k, "UNSAT"]} for k, _ in counter}
count = read("a27-06-union/counts.json")
assert totals(combo) == count["overlaps_before_selection"]["position classes of each checked original (312)"]
assert totals(qual) == count["disjoint"]["input evidence of the qualifying calls (215)"]
assert totals(strongest) == count["disjoint"]["input evidence over all records (312)"]
mixed = {h for h in timed if len(states[h]) > 1}
assert old["split"](mixed) == dict(SAT=7, UNSAT=5)
# Neither a reported final event nor a successful process exit identifies a selected receipt.
exits = old["table"]("a27-05-exits/exits.csv", "position")
assert exits.keys() == {p for p, (_, _, k, a) in raw.items() if a.get("exit") is not None}
outcomes, clean, signalled = Counter(), set(), set()
for p, record in exits.items():
    h, _, status, call = raw[p]
    x = call["exit"]
    event = x.get("last_event") or {}
    assert record["digest"] == h and record["cls"] == status
    assert (int(record["returncode"]), record["signal"]) == (x["returncode"], str(x["signal"] or ""))
    assert record["event_sha256"] == event.get("sha256", "")
    ok = x["returncode"] == 0 and x["signal"] is None
    assert record["clean"] == record["bound"] == str(ok)
    if ok:
        assert event["sha256"] == h and event["final"] == "certified"
        assert event["answer"] is (archive[h]["verdict"] == "SAT")
        clean.add(p)
    else:
        assert x["returncode"] == -24 and x["signal"] == 24
        signalled.add(p)
    outcomes[status + (" clean" if ok else " signal 24")] += 1
assert outcomes == {"fit clean": 5, "over clean": 2, "over signal 24": 2, "deadline signal 24": 29}
assert clean & base["fit"] == base["exits"]
assert {archive[raw[p][0]]["id"] for p in clean - base["fit"]} == {"02582", "02830"}
assert all(raw[p][3]["exit"]["last_event"].get("final") == "certified" for p in signalled if raw[p][2] == "over")
unmatched = old["table"]("a27-05-exits/unmatched.csv", "position")
assert unmatched.keys() == base["unmatched"]
unmatched_counts = Counter()
for p, r in unmatched.items():
    h, _, _, call = raw[p]
    assert r["id"] == archive[h]["id"] and archive[h]["verdict"] == "SAT"
    assert Decimal(r["clock_plus_checker"]) == call.get("worker_cpu", call.get("cpu")) + call["checker_cpu"]
    assert r["original_timed_by"] == selected[h]["position"] and r["original_timed_by"] in old["matched"]
    unmatched_counts[r["id"]] += 1
assert len(unmatched_counts) == 5 and set(unmatched_counts.values()) == {6}
assert not (exits.keys() & ({r["position"] for r in selected.values()} | {p for p in raw if "pair" in raw[p][3]}))
ledger = records("a27-08-ledger/ledger.csv")
assert [int(a["total"]) for a in ledger] == [
    len(raw), len(base["inside"]), len(base["fit"]), len(archive), len(timed), len(checked - timed), len(timed),
    sum(k == "over" for _, _, k, _ in raw.values()), len(selected), len(base["audit"]["pairs"]), len(exits),
    len(clean & base["fit"]), len(unmatched), 0, len(as9), len(unresolved),
    len(records("k26-01-complete-changes/changes.csv")), sum(strongest.values())]
print(json.dumps(dict(digests=len(union), checked=old["split"](checked), timed=old["split"](timed),
                      no_time=old["split"](checked - timed), mixed=old["split"](mixed),
                      only_fit=old["split"](timed - mixed), by_position=totals(combo), by_qualifying_class=totals(qual),
                      exit_records=outcomes, unmatched_counts=unmatched_counts, ledger_totals=len(ledger)),
                 sort_keys=True, indent=2))
