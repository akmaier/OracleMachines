"""Audit H26 against the complete logs, existing receipts and earlier row census."""
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import csv
import json
import subprocess

assert __debug__
root = Path("experiments/results")


def read(path):
    return json.loads((root / path).read_bytes(), parse_float=Decimal)


def indexed(rows, key):
    ans = {r[key]: r for r in rows}
    assert len(rows) == len(ans)
    return ans


def table(path, key="source"):
    with (root / path).open(newline="") as f:
        names, *rows = csv.reader(f, strict=True)
    assert len(set(names)) == len(names) and all(len(r) == len(names) for r in rows)
    return indexed([dict(zip(names, row)) for row in rows], key)


archive = indexed(read("u24-08-archive-table/archive_table.json")["rows"], "source")
coverage = table("h26-08-coverage-table/coverage.csv")
unresolved = table("h26-08-coverage-table/unresolved.csv")
outside = table("h26-06-outside-union/outside.csv")
selected = table("f25-08-companion/companion.csv")
positions = table("e25-05-timing-companion/positions.csv", "position")
verified = read("cnf-opus-dec23-evening-review/audit.json")["verified"]
evidence = indexed(read("c25-07-portable-manifest/manifest.json")["manifest"], "source")
earlier = indexed(read("q24-08-archive-reconcile/reconcile.json")["rows"], "at")
as9 = read("as9-futoshiki-large/manifest.json")
assert archive.keys() == coverage.keys() == evidence.keys() and len(archive) == 312
assert len(unresolved) == 22 and unresolved.keys().isdisjoint(archive)
assert all(coverage[h]["verdict"] == archive[h]["verdict"] == evidence[h]["verdict"] for h in archive)
by_id = {v["id"]: h for h, v in archive.items()}
assert len(by_id) == 312
rows, by_source = {}, defaultdict(list)
logs = table("h26-04-union-by-log/logs.csv", "log")
refs = indexed(read("d25-02-recovery-export/recovery_export.json")["history_references"], "path")
for log in logs:
    path = root / log
    rev = refs[str(path)]["commit"]
    assert path.read_bytes() == subprocess.check_output(["git", "show", f"{rev}:{path}"])
    if log.endswith(".jsonl"):
        parts = {None: [json.loads(x, parse_float=Decimal) for x in path.read_bytes().splitlines()]}
    else:
        obj = read(log)
        parts = {k + ".rows" if isinstance(v, dict) else k:
                 v["rows"] if isinstance(v, dict) else v for k, v in obj.items()}
    for part, calls in parts.items():
        for i, call in enumerate(calls):
            pos = f"{log} $.{part}[{i}]" if part else f"{log} line {i+1} $"
            if part == "r1901.rows":
                h = obj["r1901"]["source_sha256"]
            elif part == "T19-15":
                entry = as9[i // 6]
                assert all(entry[k] == call[k] for k in ("n", "k", "kind", "truth"))
                h = entry["sha256"]
            else:
                h = by_id[call["id"] if "id" in call else call["name"]]
            assert pos not in rows and h == earlier[pos]["digest"] == call.get("sha256", h)
            outcome = call["result"]
            clock = call.get("worker_cpu", call.get("cpu"))
            if outcome == "certified":
                total = clock + call["checker_cpu"]
                outcome = "fit" if total <= 10 else "over"
                assert call.get("fits_10s", total <= 10) == (total <= 10)
            else:
                assert outcome in ("deadline", "timeout") and clock == 10 and call.get("checker_cpu") is None
            assert outcome == earlier[pos]["cls"], (pos, outcome, earlier[pos]["cls"])
            rows[pos] = (h, log, outcome, call)
            by_source[h].append(pos)
assert rows.keys() == earlier.keys() and len(rows) == 480
assert set(by_source) - archive.keys() == {a["sha256"] for a in as9}
assert len(as9) == 12 and len(by_source) == 232
assert Counter(s for h, _, s, _ in rows.values() if h not in archive) == {"fit": 60, "timeout": 12}
assert not any("pair" in a and a.get("exit") is not None for _, _, _, a in rows.values())
assert {k for k, (h, _, state, _) in rows.items() if h in archive and state == "fit"} == positions.keys()

# Derive two different counts directly from the receipts, ignoring the H26 class names.
matched, identical, exact = set(), set(), set()
used = set()
for pos, p in positions.items():
    h, log, _, call = rows[pos]
    assert p["source"] == h and p["log"] == log
    if not p["verified_record"]:
        continue
    idx = int(p["verified_record"].split("[")[-1][:-1])
    assert idx not in used
    used.add(idx)
    v = verified[idx]
    assert v["hashes"]["cnf"] == h and v["label"] == archive[h]["verdict"]
    assert (p["run"], p["tag"]) == (v["run"], v["call"])
    matched.add(pos)
    assert call.get("exit") is None
    if v["hashes"] == {k: x["sha256"] for k, x in evidence[h]["set"]["roles"].items()}:
        identical.add(pos)
        if (v["run"], v["call"]) == (selected[h]["receipt_run"], selected[h]["receipt_call"]):
            exact.add(pos)
assert used == set(range(252)) and (len(identical), len(exact)) == (246, 213)
timed = {rows[p][0] for p in matched}
assert timed == {rows[p][0] for p in identical} == selected.keys()
assert outside.keys() == archive.keys() - timed
assert len(timed) == 215
for log, data in logs.items():
    remaining = {rows[p][0] for p in matched if rows[p][1] != log}
    assert int(data["union_without_total"]) == len(remaining)
    for verdict in ("SAT", "UNSAT"):
        assert int(data["union_without_" + verdict]) == sum(archive[h]["verdict"] == verdict for h in remaining)
serial = {h for h in timed if selected[h]["pooled"].startswith("serial")}
assert len(serial) == 16 and {rows[k][0] for k in matched if rows[k][1].startswith("k20-22")} == timed - serial
narrow = table("h26-05-serial-interpretation/originals.csv")
for h in timed:
    assert int(narrow[h]["matched"]) == len(identical.intersection(by_source[h]))
    assert coverage[h]["timing_call"] == selected[h]["position"] and selected[h]["position"] in identical

# Classify missing readings by all observed rows. Do not count timeout placeholders as times.
absent = outside.keys() - by_source.keys()
late = {h for h in outside if any(rows[p][2] == "over" for p in by_source.get(h, []))}
stopped = outside.keys() - absent - late
assert len(absent) == 92 and len(late) == 4 and len(stopped) == 1
only = next(iter(stopped))
assert len(by_source[only]) == 9 and all(rows[p][2] == "timeout" for p in by_source[only])
assert {h for h in outside if outside[h]["no_timing_row"] == "True"} == absent | stopped
assert {h for h in coverage if "no timing row" in coverage[h]["timing_missing"].split(";")} == absent | stopped

# Only compare a second arm of the same original in the same recorded pair.
pairs = {}
for h, s in selected.items():
    pos = s["position"]
    _, log, _, a = rows[pos]
    other = [p for p in by_source[h] if rows[p][1] == log and a.get("arm") != rows[p][3].get("arm")]
    assert (coverage[h]["comparison_same_fields"] == "True") == bool(other)
    if other:
        assert all(rows[p][3].get("load") is not None for p in [pos, *other])
        assert all(rows[p][3].get("exit") is None for p in [pos, *other])
    if "pair" in a:
        b, = [p for p in other if rows[p][3].get("pair") == a["pair"]]
        assert rows[b][2] == "timeout" and not rows[b][3].get("exit")
        pairs[s["id"]] = [pos, b]
    assert coverage[h]["comparison_qualifies"] == "False"
assert len(pairs) == 3


def split(keys):
    return Counter(archive[h]["verdict"] for h in keys)


print(json.dumps(dict(raw=Counter(r[2] for r in rows.values()), positions=len(positions),
                      verified=len(matched), selected_files=len(identical), same_call=len(exact),
                      different_evidence=Counter(positions[p]["id"] for p in matched-identical),
                      checked=split(archive), timed=split(timed), serial=split(serial), pooled=split(timed-serial),
                      no_rows=split(absent), over_budget=split(late), only_timeouts=split(stopped),
                      correction=dict(digest=only, rows=by_source[only]), pairs=pairs,
                      unresolved_labels=Counter(x["label"] for x in unresolved.values()),
                      outputs={str(p): sha256(p.read_bytes()).hexdigest() for p in root.glob("h26-0*/*.*")}),
                 indent=2, sort_keys=True))
