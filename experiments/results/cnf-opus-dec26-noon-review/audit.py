"""Check I26 against the morning review's direct log and receipt reads."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import csv
import io
import json
import runpy

assert __debug__
root = Path("experiments/results")
morning = root / "cnf-opus-dec26-morning-review"
with redirect_stdout(io.StringIO()) as output:
    old = runpy.run_path(str(morning / "audit.py"))
assert output.getvalue().encode() == (morning / "audit.json").read_bytes()
rows, archive, selected = (old[k] for k in ("rows", "archive", "selected"))
table = old["table"]
d = root / "i26-07-corrected-tables"
coverage = table(d.relative_to(root) / "coverage.csv")
counts = table(d.relative_to(root) / "positions.csv")
external = table(d.relative_to(root) / "outside_312.csv", "digest")
excluded = table("i26-03-exclusions/exclusions.csv")
assert external.keys() == {r["sha256"] for r in old["as9"]}
assert coverage.keys() == counts.keys() == archive.keys()
assert excluded.keys() == old["outside"].keys()
assert table(d.relative_to(root) / "unresolved.csv") == old["unresolved"]
summary = json.loads((d / "tables.json").read_bytes())
assert summary["files"] == {p.name: sha256(p.read_bytes()).hexdigest() for p in d.glob("*.csv")}
census = table("i26-01-log-sections/positions.csv", "position")
positions = table("i26-02-verified-vs-selected/positions.csv", "position")
cert = table("i26-05-printed-times/certified.csv", "position")
unfinished = table("i26-05-printed-times/unfinished.csv", "position")
assert rows.keys() == census.keys() == cert.keys() | unfinished.keys()
assert not (cert.keys() & unfinished.keys())
assert positions.keys() == old["positions"].keys()
pairs = defaultdict(list)
sums = {}
flags = 0
for p, (h, log, status, call) in rows.items():
    section = "(lines)" if log.endswith(".jsonl") else p.split("$.")[1].split("[")[0]
    c = census[p]
    assert (c["digest"], c["section"], c["cls"]) == (h, section, status)
    if "pair" in call:
        pairs[log, section, h, int(call["pair"])].append(p)
        assert call.get("exit") is None and call.get("load") is not None
    clock = call.get("worker_cpu", call.get("cpu"))
    if status in ("deadline", "timeout"):
        assert p in unfinished and unfinished[p]["result"] == status
        assert clock == 10 and call.get("checker_cpu") is None
        continue
    total = clock + call["checker_cpu"]
    assert Decimal(cert[p]["printed_sum"]) == total == Decimal(c["clock_plus_checker"])
    assert abs(total - 10) > Decimal(".001")
    assert all(call.get(k, total) == total for k in ("total_cpu", "total"))
    if "fits_10s" in call:
        assert call["fits_10s"] == (total <= 10)
        flags += 1
    if p in positions:
        assert positions[p]["source"] == h and Decimal(positions[p]["clock_plus_checker"]) == total
    sums[p] = total

# Match the two *actual* positions in each pair, including repeated arm names.
observed = {"checked": Counter(), "outside": Counter()}
verdicts = Counter()
by_id = Counter()
seen = set()
with (root / "i26-04-explicit-pairs/pairs.csv").open(newline="") as f:
    for r in csv.DictReader(f):
        h = r["digest"]
        key = r["log"], r["section"], h, int(r["pair"])
        assert key in pairs and key not in seen
        seen.add(key)
        a, b = pairs[key]
        assert [a, b] == [r["first"], r["second"]]
        assert rows[a][3]["arm"] != rows[b][3]["arm"]
        outcome = " / ".join(sorted([rows[a][2], rows[b][2]]))
        assert outcome == r["outcome"] and r["qualifies"] == "False"
        observed["checked" if h in archive else "outside"][outcome] += 1
        if h in archive:
            by_id[archive[h]["id"]] += 1
            verdicts[archive[h]["verdict"]] += 1
assert seen == pairs.keys() and len(seen) == 60
assert observed["checked"] == {"fit / timeout": 9, "over / timeout": 4, "timeout / timeout": 11}
assert observed["outside"] == {"fit / fit": 30, "timeout / timeout": 6}
assert verdicts == {"SAT": 16, "UNSAT": 8}

changes = set()
for h, r in coverage.items():
    ps = set(old["by_source"].get(h, []))
    assert r["id"] == archive[h]["id"] == counts[h]["id"]
    assert r["verdict"] == archive[h]["verdict"] == counts[h]["verdict"]
    assert int(r["rows_all_sections"]) == len(ps) == int(counts[h]["rows_all_sections"])
    assert int(r["explicit_pairs"]) == by_id[r["id"]]
    fit = ps & positions.keys()
    assert len(fit) == int(r["rows_fit"]) == int(counts[h]["positions_fit"])
    for suffix, key in [("verified", "matched"), ("selected_files", "identical"), ("selected_call", "exact")]:
        field = "positions_" + suffix
        assert int(r[field]) == len(ps & old[key]) == int(counts[h][field])
    if h in selected:
        p = selected[h]["position"]
        assert p in fit and r["timing_call"] == p
        assert Decimal(r["timing_clock_plus_checker"]) == sums[p]
        assert r["timing"] == ("within 10 s, serial" if h in old["serial"] else "within 10 s, pooled")
        if "pair" in rows[p][3]:
            a, b = old["pairs"][r["id"]]
            assert a == p and r["comparison_observation"].startswith(b + " " + rows[b][3]["arm"] + " timeout ")
    else:
        expected = "missing" if not ps else "completed over budget" if ps & sums.keys() else "unfinished only"
        assert r["timing_category"] == excluded[h]["category"] == expected
        assert not r["timing_call"] and not r["timing_clock_plus_checker"]
    for field, before in old["coverage"][h].items():
        if before != r[field]:
            changes.add((r["id"], field, before, r[field]))
with (d / "changes.csv").open(newline="") as f:
    log = list(csv.DictReader(f))
assert len(log) == 17 and len(changes) == 10
assert changes == {(x["key"], x["field"], x["frozen"], x["corrected"]) for x in log
                   if x["table"] == "h26-08-coverage-table/coverage.csv"}
assert summary["census"] == dict(total=len(rows), fit_on_checked=len(positions),
                                fit_outside_312=sum(rows[p][0] not in archive for p in sums if sums[p] <= 10),
                                over=sum(v > 10 for v in sums.values()),
                                **Counter(rows[p][2] for p in unfinished))
assert flags == 261 and len(sums) == 359
summary_old = json.loads(output.getvalue())
print(json.dumps(dict(census=summary["census"], paired=observed, checked_pairs_by_id=by_id,
                      checked_pairs_by_verdict=verdicts, selected_pairs=old["pairs"],
                      logged_flags=flags, completed=len(sums), changes=len(changes),
                      max_fit=str(max(v for v in sums.values() if v <= 10)),
                      min_over=str(min(v for v in sums.values() if v > 10)),
                      review={k: summary_old[k] for k in ("checked", "timed", "no_rows", "only_timeouts",
                              "over_budget", "verified", "selected_files", "same_call", "unresolved_labels")}),
                 indent=2, sort_keys=True))
