"""Run the F25-08 validation command on temporary copies. Record its exit status."""
from pathlib import Path
import csv
import json
import subprocess
import sys
import tempfile

root = Path("experiments/results/f25-08-companion")
original = (root / "summary.json").read_text()
with (root / "companion.csv").open(newline="") as f:
    sheet = list(csv.reader(f))
t = next(i for i, row in enumerate(sheet) if row[2] == "02582")
col = sheet[0].index("total_value")
assert sheet[t][col] == "8.317"


def trial(name):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        rows = [r[:] for r in sheet]
        summary = original
        if name == "duplicate total header":
            for i, row in enumerate(rows):
                row.insert(col, "12.156" if i == t else row[col])
        elif name == "extra cell in 02582":
            rows[t].append("12.156")
        elif name == "changed total in 02582":
            rows[t][col] = "12.156"
        elif name == "duplicate summary key":
            assert original.count('"originals": 215') == 1
            summary = original.replace('"originals": 215', '"originals": 216, "originals": 215')
        elif name == "extra null key":
            summary = original.replace("{", '{"extra": null,', 1)
        elif name == "changed original count":
            summary = original.replace('"originals": 215', '"originals": 216')
        else:
            assert name == "unchanged"
        (base / "summary.json").write_text(summary)
        with (base / "companion.csv").open("w", newline="") as f:
            csv.writer(f).writerows(rows)
        p = subprocess.run([sys.executable, "-B", "-m", "experiments.claude_f25_08_companion",
                            "--check", tmp], text=True, capture_output=True, check=False)
        assert not p.stderr and p.returncode in (0, 1)
        return dict(code=p.returncode, output=p.stdout.strip())


cases = ["unchanged", "changed total in 02582", "changed original count", "duplicate total header",
         "extra cell in 02582", "duplicate summary key", "extra null key"]
print(json.dumps({k: trial(k) for k in cases}, sort_keys=True, indent=2))
