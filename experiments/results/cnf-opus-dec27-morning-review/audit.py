"""Independently check the B27 archive counts, receipts and selected configurations."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from pathlib import Path
import io
import json
import runpy

assert __debug__
prev = Path("experiments/results/cnf-opus-dec27-early-review")
with redirect_stdout(io.StringIO()) as log:
    base = runpy.run_path(str(prev / "audit.py"))
assert log.getvalue().encode() == (prev / "audit.json").read_bytes()
raw, old, selected, archive, timed, mixed, read, records = (
    base[k] for k in ("raw", "old", "selected", "archive", "timed", "mixed", "read", "records"))
index = old["table"]
per_input = index("b27-04-mixed/originals.csv", "digest")
calls = index("b27-04-mixed/positions.csv", "position")
classes = index("b27-05-classes/originals.csv", "source")
receipts = index("b27-06-receipts/originals.csv", "source")
assert per_input.keys() == classes.keys() == timed
assert receipts.keys() == archive.keys()
assert calls.keys() == {p for p, (h, *_) in raw.items() if h in mixed} and len(calls) == 147


def condition(p):
    _, log, _, call = raw[p]
    section = "(lines)" if log.endswith(".jsonl") else p.split(" $.")[1].rsplit("[", 1)[0]
    return (log, section, call.get("arm", ""))


def split(keys):
    return dict(total=len(keys), **old["split"](keys))


def locate(ref, h):
    source = ref.split(" [")[0]
    matches = [p for p in raw if source == p or source.startswith(p + ".")]
    if not matches:
        assert ((source.startswith("cnf-opus-dec14-review/") and archive[h]["id"] == "02582") or
                (source.startswith("y20-18-c7-union/run.json ") and archive[h]["strongest_class"] == "neither: table only"))
        return ""
    p, = matches
    assert raw[p][0] == h
    return p


by = old["by_source"]
selected_positions = {v["position"] for v in selected.values()}
sides = {p for p in raw if "pair" in raw[p][3]}
assert len(sides) == 120 and len(sides & selected_positions) == 3
assert len(sides | selected_positions) == 332
assert not (sides | selected_positions) & base["exits"].keys()
assert not base["clean"] & old["matched"]
r2 = {raw[p][0] for p in old["identical"]}
r3 = {raw[p][0] for p in old["exact"] & selected_positions}
assert r2 == timed and {archive[h]["id"] for h in r2 - r3} == {"02582", "02830"}
for h, a in archive.items():
    r = receipts[h]
    assert (r["id"], r["verdict"]) == (a["id"], a["verdict"])
    assert int(r["level"]) == (3 if h in r3 else 2 if h in r2 else 0)
    assert int(r["fit_positions"]) == len(set(by.get(h, ())) & base["base"]["fit"])
    assert int(r["own_file_receipts"]) == len(set(by.get(h, ())) & old["identical"])
    assert r["receipt_and_clean_exit_on_one_call"] == "0"
    assert not r["lost_next"].startswith("wrong answer")

single, repeats, scope, first_other, strongest = set(), {}, defaultdict(set), set(), defaultdict(set)
for h in timed:
    p, a = selected[h]["position"], archive[h]
    row, c = per_input[h], classes[h]
    assert p == row["selected"] == c["selected"] == receipts[h]["selected"]
    assert c["qualifying_class"] == a["qualifying_class"] and c["strongest_class"] == a["strongest_class"]
    q = [locate(s, h) for s in a["qualifying_records"]]
    s = [locate(t, h) for t in a["strongest_records"]]
    assert p in q and c["qualifying_position"] == q[0] and c["strongest_position"] == s[0]
    if q[0] != p:
        first_other.add(h)
    strongest["selected" if p in s else "another" if any(s) else "review"].add(h)
    assert (p in s) == (s[0] == p)
    assert (c["receipt"] == "receipt from the same call") == (h in r3)
    groups, logs = defaultdict(list), defaultdict(set)
    for k in by[h]:
        cfg = condition(k)
        groups[cfg].append(raw[k][2])
        logs[cfg[:2]].add(raw[k][2])
        if h in mixed:
            t = calls[k]
            assert cfg == (t["log"], t["section"], t["arm"]) and t["cls"] == raw[k][2]
            assert t["selected"] == str(k == p) and t["id"] == a["id"]
    assert (len(by[h]), len(groups), len(logs)) == tuple(int(row[x]) for x in ("positions", "conditions", "logs"))
    if h in mixed:
        def varied(xs):
            return "fit" in xs and len(set(xs)) > 1
        bucket = ("same arm" if any(map(varied, groups.values())) else
                  "other arms" if any(map(varied, logs.values())) else "other logs")
        scope[bucket].add(h)
    if len(by[h]) == 1:
        single.add(h)
    same = groups[condition(p)]
    if len(same) > 1:
        repeats[a["id"]] = dict(verdict=a["verdict"], arm_recorded=bool(condition(p)[2]), outcomes=Counter(same))
assert len(single) == 199 and len(repeats) == 7
assert {archive[h]["id"] for h in scope["same arm"]} == {"02401"}
assert repeats["02401"]["outcomes"] == {"fit": 1, "timeout": 3}
assert sum("timeout" in x["outcomes"] for x in repeats.values()) == 1
assert set().union(*scope.values()) == mixed
once = {h for h in timed if archive[h]["id"] not in repeats}
assert single <= once and len(once) == 208
assert len(once - single) == 9

# Resolve the 42 published rows by their keys and check the totals against the independent sets.
record = read("b27-08-record/record.json")
csv_rows = records("b27-08-record/record.csv")
assert len({r["denominator"] for r in csv_rows}) == len(csv_rows) == 42
for r, other in zip(record["rows"], csv_rows, strict=True):
    assert {k: str(v) for k, v in r.items()} == other and r["resolved"]
    src = str(Path(r["source"]).relative_to("experiments/results"))
    key = json.loads(r["key"])
    if src.endswith(".csv"):
        v = index(src, key[0])[key[1]]
    else:
        v = read(src)
        for k in key:
            v = v[k]
    assert all(str(v[k]) == str(r[k]) for k in ("total", "SAT", "UNSAT"))
assert [r["total"] for r in record["rows"]] == [
    480, 408, 282, 312, 215, 97, 107, 215, 17, 215, 60, 332, 0, 38, 7, 5, 2, 30, 12, 22, 23, 312,
    len(mixed), len(scope["same arm"]), len(scope["other arms"]), len(scope["other logs"]),
    len(timed - mixed), len(single), len(timed - mixed - single), 199, 8, 2, 6, len(first_other),
    len(strongest["another"]), len(strongest["review"]), len(timed), len(r2), len(r3), 0, 0, 0]
first_ids = sorted(archive[h]["id"] for h in first_other)
assert first_ids == ["02582", "a2e7b37318bada8d"] and len(strongest["selected"]) == 210
multiple = {k: sum(len(archive[h][k]) > 1 for h in timed)
            for k in ("qualifying_records", "strongest_records")}
assert multiple == {"qualifying_records": 15, "strongest_records": 211}
print(json.dumps(dict(record_rows=len(csv_rows), selected=split(timed), receipt_same_call=split(r3),
                      first_qualifying_elsewhere=first_ids, multiple_records=multiple,
                      receipt_equal_content_only=sorted(archive[h]["id"] for h in timed-r3),
                      receipt_and_clean_exit_within_budget=0, one_observation=split(single),
                      selected_condition_seen_once=split(once), repeated_selected_conditions=repeats,
                      mixed={k: split(v) for k, v in scope.items()},
                      strongest={k: split(v) for k, v in strongest.items()}), indent=2, sort_keys=True))
