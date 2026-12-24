"""Cross-check P24 counts from existing logs and replays. No solver or producer runs."""
from collections import Counter, defaultdict
from decimal import Decimal
import json
from pathlib import Path
import subprocess

if not __debug__:
    raise RuntimeError("Enable assertions for this review")

root = Path("experiments/results")


def read(path):
    data = (root / path).read_bytes()
    if path.endswith(".jsonl"):
        return [json.loads(line, parse_float=Decimal) for line in data.splitlines()]
    return json.loads(data, parse_float=Decimal)


def unique(rows, key):
    result = {key(r): r for r in rows}
    assert len(result) == len(rows)
    return result


# Reconstruct the positions without using the Opus record resolver.
raw = {}
for path, fields in read("p24-03-serial-trace/serial_trace.json")["logs"].items():
    pinned = subprocess.check_output(["git", "show", f"{fields['result_commit']}:{root}/{path}"])
    assert pinned == (root / path).read_bytes()
    data = read(path)
    if path.endswith(".jsonl"):
        for i, row in enumerate(data, 1):
            raw[f"{path} line {i} $"] = row
    elif "rows" in data:
        for i, row in enumerate(data["rows"]):
            raw[f"{path} $.rows[{i}]"] = row
    else:
        for key, part in data.items():
            tag = key if isinstance(part, list) else key + ".rows"
            for i, row in enumerate(part if isinstance(part, list) else part["rows"]):
                raw[f"{path} $.{tag}[{i}]"] = row

outcomes = unique(read("p24-02-fit-outcome/fit_outcome.json")["rows"], lambda r: r["at"])
assert raw.keys() == outcomes.keys() and len(raw) == 480
fit, counts = set(), Counter()
for pos, row in raw.items():
    expected = outcomes[pos]
    assert row["result"] == expected["result"] and row.get("replay") == expected["label"]
    if row["result"] != "certified":
        assert row["result"] in {"timeout", "deadline"}
        assert row.get("replay") is None and row.get("checker_cpu") is None
        assert not expected["strict"]
        counts[row["result"]] += 1
        continue
    assert row["replay"] in {"model:ok", "cert:ok"}
    total = row.get("cpu", row.get("worker_cpu")) + row["checker_cpu"]
    assert Decimal(expected["sum"]) == total
    if "fits_10s" in row:
        assert row["fits_10s"] == (total <= 10)
        assert row.get("total", row.get("total_cpu")) == total
    assert expected["strict"] == (total <= 10)
    if total <= 10:
        fit.add(pos)
    counts["fit" if total <= 10 else "over"] += 1

selection = unique(read("n23-09-timing-records/records.json")["records"], lambda r: r["at"])
p24 = read("p24-08-unknowns/unknowns.json")
calls = unique(p24["calls"], lambda r: r["at"])
assert calls.keys() == fit & selection.keys()
assert len(selection) == 283 and len(calls) == 282
w6 = unique(read("x251-php-table/w6/run.jsonl"), lambda r: r["id"])
r19 = unique(read("r19-08-skyscrapers9/manifest.json"), lambda r: r["name"])
checks = unique(read("cnf-opus-dec23-evening-review/audit.json")["verified"], lambda r: (r["run"], r["call"]))
files = unique(read("o23-02-bundle-provenance/provenance.json")["entries"], lambda r: r["log"])
assert len(files) == len(checks) == 252 and files.keys() <= calls.keys()
patterns = defaultdict(Counter)
by_input = defaultdict(set)
verdicts = {}
source_in_log, complete_in_log = set(), set()
for pos, call in calls.items():
    row = raw[pos]
    src = w6[row["id"]]["bytes_sha256"] if "id" in row else r19[row["name"]]["sha256"]
    assert src == call["source"] == selection[pos]["source"]
    verdict = "SAT" if row["replay"] == "model:ok" else "UNSAT"
    assert verdicts.setdefault(src, verdict) == verdict == call["verdict"]
    truth = w6[row["id"]]["truth"] if "id" in row else r19[row["name"]]["truth"]
    assert verdict == ("SAT" if truth else "UNSAT")
    if "answer" in row:
        assert row["answer"] == truth
    if src in json.dumps(row, default=str):
        source_in_log.add(pos)
    serial = not pos.startswith("k20-22-replay-cpu/")
    key = call["run"], call["call"]
    replay = key in checks
    assert replay == (pos in files)
    complete = False
    if replay:
        assert (files[pos]["run"], files[pos]["call"]) == key
        roles = checks[key]["hashes"]
        assert roles == files[pos]["bundle"] and roles["cnf"] == src
        assert checks[key]["label"] == verdict
        if row.get("witness_sha256"):
            assert row["witness_sha256"] == roles["model.json" if verdict == "SAT" else "cert.json"]
            complete = "rup" not in roles
            if complete:
                complete_in_log.add(pos)
            else:
                assert roles["rup"] not in json.dumps(row, default=str)
    else:
        assert row.get("witness_sha256") is None
    assert call["props"] == {"a serial measurement": serial, "b complete witness in that log": complete,
                             "c successful independent replay": replay}
    pattern = "".join(c for c, keep in zip("abc", (serial, complete, replay)) if keep)
    patterns[pattern][verdict] += 1
    by_input[src].add(pattern)

best = defaultdict(Counter)
for src, values in by_input.items():
    # The only multiple pattern is a repeated serial call lacking a deposit.
    assert values in ({"abc"}, {"ac"}, {"ac", "a"}, {"c"})
    best[max(values, key=len)][verdicts[src]] += 1
assert len(by_input) == 215 and len(source_in_log) == 14 and len(complete_in_log) == 6
assert not source_in_log & complete_in_log
assert Counter(verdicts.values()) == {"SAT": 123, "UNSAT": 92}
assert {src: len([r for r in calls.values() if r["source"] == src])
        for src, groups in by_input.items() if "abc" in groups} == {
            r19[name]["sha256"]: 3 for name in ("4779d39ea2f2b052", "abd18d3ca409479a")}

# The old manifest gives intended identities. It cannot certify the worker's input.
as9 = "as9-futoshiki-large/manifest.json"
assert subprocess.check_output(["git", "show", f"ad0395385:{root}/{as9}"]) == (root / as9).read_bytes()
manifest = read(as9)


def group(r):
    return r["n"], r["k"], r["kind"], r["truth"]


producer = subprocess.check_output(["git", "show", "ad0395385:experiments/claude_t19_15_23.py"], text=True)
assert as9 in producer and "scratch / 'as9' / 'src'" in producer
lookup = unique(manifest, group)
t19 = [(k, v) for k, v in raw.items() if "$.T19-15[" in k]
assert len(lookup) == 12 and len(t19) == 72
assert fit - calls.keys() == {k for k, _ in t19 if k in fit}
intended = defaultdict(Counter)
for i, (pos, row) in enumerate(t19):
    m = lookup[group(row)]
    assert m == manifest[i // 6] and row["pair"] == (i % 6) // 2
    assert row["arm"] == ("v7k27", "v7k23", "v7k23", "v7k27", "v7k27", "v7k23")[i % 6]
    assert "witness_sha256" not in row and m["sha256"] not in json.dumps(row, default=str)
    intended[m["sha256"]]["fit" if pos in fit else row["result"]] += 1
assert len(intended) == 12 and len({m["name"] for m in manifest}) == 12
assert Counter((m["truth"], intended[m["sha256"]]["fit"]) for m in manifest) == {
    (True, 6): 5, (False, 6): 5, (True, 0): 1, (False, 0): 1}
index = unique(read("i22-05-aggregate-index/index.json")["rows"], lambda r: r["source"])
trials = read("k22-04-dec14-index/index.json")["trials"]
completed_trials = {r["original_sha256"] for r in trials if r["completed"]}
assert not intended.keys() & (index.keys() | completed_trials | by_input.keys())
misses = unique(read("d21-10-x251-misses/run.json")["rows"], lambda r: r["hash"])
assert len(misses) == len(p24["misses"]) == 41
assert misses.keys() == {r["source"] for r in p24["misses"]}
remainder = defaultdict(Counter)
for r in p24["misses"]:
    src = r["source"]
    assert src == w6[r["id"]]["bytes_sha256"] and r["truth"] == misses[src]["truth"]
    refs = index.get(src, {}).get("refs", [])
    if src in by_input:
        category = "qualifying timing (in the 215)"
    elif src in completed_trials or any(not x["timeout"] and len(x["roles"]) > 1 for x in refs):
        category = "other completed evidence"
    else:
        category = "files only after timeouts" if refs else "unavailable (no checked file)"
        assert all(w6[r["id"]][arm]["result"] == "timeout" for arm in ("v7k17", "v7k18a"))
    assert category == r["category"]
    remainder[category][r["truth"]] += 1
print(json.dumps(dict(
    reviewed="3f53ba323", rows=counts, selected_calls=patterns, selected_originals=best,
    full_source_in_row=len(source_in_log), complete_witness_in_row=len(complete_in_log),
    both_in_row=len(source_in_log & complete_in_log), x251_misses=remainder,
    t19_15_manifest_only={m["sha256"]: dict(id=m["name"], truth=m["truth"], counts=intended[m["sha256"]])
                          for m in manifest}), indent=2, sort_keys=True))
