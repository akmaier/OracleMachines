"""Independent reconciliation of the F25 tables with the checked December 25 records."""
from collections import Counter
import contextlib
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy

assert __debug__
root = Path("experiments/results")


def unique(pairs):
    pairs = list(pairs)
    obj = dict(pairs)
    assert len(obj) == len(pairs)
    return obj


def prior(which):
    d = root / f"cnf-opus-dec25-{which}-review"
    with contextlib.redirect_stdout(io.StringIO()) as out:
        ns = runpy.run_path(str(d / "audit.py"))
    assert out.getvalue().encode() == (d / "audit.json").read_bytes()
    return ns


files = sorted(root.glob("f25-0*/*.*"))
assert len(files) == 18
tables = {}
for path in files:
    if path.suffix == ".json":
        json.loads(path.read_bytes(), object_pairs_hook=unique)
        continue
    with path.open(newline="") as f:
        names, *rows = csv.reader(f, delimiter="\t" if path.suffix == ".tsv" else ",", strict=True)
    assert all(names) and len(names) == len(set(names))
    assert all(len(row) == len(names) for row in rows)
    tables[path.stem] = [dict(zip(names, row)) for row in rows]

am, pm = prior("morning"), prior("evening")
all_sets, timed, copies = am["answers"], am["clock"], am["copies"]
manifest = pm["manifest"]
assert len(manifest) == 312
rows = unique((r["position"], r) for r in tables["companion"])
assert rows.keys() == pm["chosen"].keys()
assert {r["source"] for r in rows.values()} == timed.keys()
digest_rows = unique((r["position"], r) for r in tables["digest_columns"])
timing_rows = unique((r["position"], r) for r in tables["timing_fields"])
assert digest_rows.keys() == timing_rows.keys() == pm["positions"].keys()

for loc, r in digest_rows.items():
    raw = pm["raw"][loc]
    assert raw.get("sha256", "") == r["top_input_sha256"]
    assert raw.get("exit", {}).get("last_event", {}).get("sha256", "") == r["nested_input_sha256"]
    assert raw.get("witness_sha256", "") == r["witness_sha256"]
    field = "total_cpu" if "total_cpu" in raw else "total" if "total" in raw else "components only"
    t = timing_rows[loc]
    assert (t["total_field"], t["total_value"]) == (field, str(raw.get(field, "")))
    assert Decimal(t["component_sum"]) == Decimal(pm["positions"][loc]["final_cpu"]) + Decimal(str(raw["checker_cpu"]))
    if loc in rows:
        c = rows[loc]
        assert c["source"] == pm["chosen"][loc]["source"]
        assert all(t[k] == c[k] for k in ("clock_value", "checker_value", "component_sum", "total_field", "total_value"))

summary = json.loads((root / "f25-08-companion/summary.json").read_bytes(), object_pairs_hook=unique)
assert summary["rows"] == summary["originals"] == len(rows) == 215
for key, value in summary.items():
    if key not in {"rows", "originals", "sums"}:
        assert value == Counter(r[key] for r in rows.values())
for key, value in summary["sums"].items():
    field, subset = key.rsplit("_", 1)
    assert subset in {"all", "logged", "serial", "pooled"}
    assert Decimal(value) == sum(Decimal(r[field]) for r in rows.values()
                                 if r[field] and (subset in {"all", "logged"} or r["pooled"].startswith(subset)))

# Check availability by inspecting each surviving collection. Count each
# original once per omitted deposit, including omissions that affect no row.
plans = unique(((r["id"], r["omitted"]), r["outcome"]) for r in tables["locations"])
chosen = {h: tuple(sorted((k, v["sha256"]) for k, v in m["set"]["roles"].items())) for h, m in manifest.items()}
assert all(chosen[h] in timed[h] for h in timed)
clocks = {c["id"]: c["pooled"].split(",")[0] for c in rows.values()}
assert Counter(clocks.values()) == {"serial": 16, "pooled": 199}
timed_ids = set(clocks)
with (root / "e25-01-backup-index/deposits.tsv").open() as f:
    small = {str(Path(x["path"]).relative_to(root)) for x in csv.DictReader(f, delimiter="\t")}
full = {str(p.relative_to(root)) for p in am["paths"]}
assert len(small) == 43 and len(full) == 45 and small < full
result = {}
for collection in (small, full):
    lost, swaps, restored = set(), [], set()
    keep_timed, keep_chosen, keep_any = timed_ids.copy(), timed_ids.copy(), timed_ids.copy()
    for omitted in sorted(collection):
        present = {d for d, holders in copies.items() if holders & (collection - {omitted})}
        for h, m in manifest.items():
            ident = m["id"]
            surviving = {s for s in all_sets[h] if all(d in present for _, d in s)}
            if ident in clocks:
                if not surviving:
                    keep_any.discard(ident)
                if not surviving.intersection(timed[h]):
                    keep_timed.discard(ident)
                if chosen[h] not in surviving:
                    keep_chosen.discard(ident)
            named = (ident, str(root / omitted))
            if chosen[h] in surviving:
                if collection == small and named in plans:
                    assert plans[named] == "another copy"
                    restored.add(named)
                continue
            assert named in plans
            if not surviving:
                lost.add((ident, omitted))
                if collection == small:
                    assert plans[named] == "no replacement"
                continue
            if collection == small:
                assert plans[named] == "another answer"
            assert h in timed and not (timed[h] & surviving)
            assert len(surviving) == 1
            swaps.append(dict(id=ident, omitted=omitted, verdict=m["verdict"]))
    asserted = {(r["id"], r["file"]) for r in tables["loss_pairs"]
                if r["in_option" if collection == small else "in_archive"] == "loss"}
    assert asserted == lost
    affected = {i for i, _ in lost}
    changing = {x["id"] for x in swaps}
    if collection == small:
        assert len(restored) + len(swaps) + len(lost) == len(plans)
    assert keep_any == timed_ids - affected
    assert keep_chosen == keep_timed == timed_ids - affected - changing
    strata = {}
    for kind in ("serial", "pooled"):
        ids = {x for x in clocks if clocks[x] == kind}
        strata[kind] = dict(total=len(ids), any_checked=len(ids & keep_any),
                            chosen=len(ids & keep_chosen), any_timed=len(ids & keep_timed),
                            require_alternative=sorted((ids & keep_any) - keep_timed),
                            at_risk=sorted(ids - keep_any))
    assert {x for x in keep_timed if clocks[x] == "serial"} == {"4779d39ea2f2b052"}
    result[str(len(collection))] = dict(
        by_clock=strata,
        omissions=len(collection), loss_pairs=len(lost), at_risk=len(affected),
        safe_for_every_omission=len(manifest)-len(affected),
        alternate_only=swaps, still_at_risk=sorted(affected & changing),
        timed_safe_for_every_omission=len(keep_any),
        timed_set_safe_for_every_omission=len(keep_timed),
        max_lost=max(Counter(f for _, f in lost).values()))
print(json.dumps(dict(availability=result, checked_positions=len(timing_rows),
                      checked_companion=len(rows), pins={str(p): sha256(p.read_bytes()).hexdigest() for p in files}),
                 indent=2, sort_keys=True))
