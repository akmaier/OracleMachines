# N23-07 · Provenance of the 42 arm readings in M23-09

Opus (Claude Opus 5.5), 2026-12-23. Pin `ee1cb1ece`. Inputs, all read only:
- M23-09's `trace.json`: 26 records and 42 arm readings;
- the 19 record files;
- the source of each producer module and the runner it delegates to, read with `git show` at the pin.

**Provenance comes from the producers' code, not from CPU values.** Each class rests on code snippets that must occur in the module at the pin; if one is missing, the audit fails. For the two producers classed as copies, the audit also checks that their source never imports `subprocess` or `Popen`. No module was run.

```sh
python3 -m experiments.claude_n23_07_arm_provenance     # about 2 s; a rerun is byte-identical
```

Output: [`provenance.json`](../../experiments/results/n23-07-arm-provenance/provenance.json), sha256 `1e6c6ea6…`. It holds:
- for each producer: module, runner, first commit of the result file, the evidence snippets found, and any relabelled keys;
- for each arm: class, detail, M23-09's class and the recomputed CPU rule;
- the two controls.

## Classes

| Class | Meaning |
|---|---|
| documented execution | The producer starts one worker per arm in a subprocess. It stores the CPU the worker reports for itself (the child's `process_time()`, taken from its final event), or 10.0 / the limit when the worker was killed. |
| documented copy | The producer starts no worker and copies the arm from an earlier result file. The source row is re-read and the copied value compared with it. |
| unknown identity | Neither can be shown from the code. |

## Result

| Provenance | Arms | Inputs |
|---|---:|---|
| **documented execution** | **40** | 02186 1, 02535 30, 03116 5, 03201 2, 03231 2 |
| **documented copy** | **1** | D21-10 `x238_v7k18a` (02535), 9.987 s |
| documented copy, result only (no CPU) | 1 | Y3 identity join (02535): X105's result copied, no CPU field |
| unknown identity | **0** | |

The code-based classes agree arm for arm with M23-09's classes: 40 / 1 / 1. **The agreement does not come from the CPU rule.** The two controls below show that CPU equality alone gives wrong answers.

### Producers

| Record file | Producer (runner) | First commit | Evidence |
|---|---|---|---|
| ab8-complement | `claude_ab8_complement` | `2dbad9f32` Dec 14 | `'experiments.claude_ab8_complement', 'one'` in a subprocess, ThreadPoolExecutor; 120 s limit |
| x1-one-clock | `claude_x1_one_clock` | `a2efe4f84` Dec 10 | `'experiments.claude_x1_one_clock', 'one'`, `cpu=fin['cpu']` |
| y4-complement | `claude_y4_complement` | `de9efbfd6` Dec 13 | `call(arm, cnf_path, d)` in a subprocess; `ref` has a 120 s wall cap |
| aa1, x149, x171, x175, x194, x201, x214 | each its own `_w6` harness | Dec 13–15 | `subprocess.run([sys.executable …`, `cpu=fin['cpu']` |
| x191-tree-decline | `claude_x191_tree_decline` (X125 `call_full`) | `db8b2f003` Dec 14 | `V7J.call_full(`; X125 `subprocess.run(`, `cpu=fin['cpu']` |
| x238-v7k18a | `claude_x238_w6` | `b9cb4124a` Dec 15 | `subprocess.run`, `cpu=fin['cpu']` |
| x238-v7k18a/b, x232, x248, x255, x260 | own module (X238's runner) | Dec 15 – Dec 22 | `W.ARMS…` / `W.OUT = …` and X238's `cpu=fin['cpu']` |
| **d21-10-x251-misses** | `claude_d21_10_x251_misses` | `2b5941dca` Dec 21 | **`jl('x238-v7k18a/w6/run.jsonl')`, `x238_v7k18a_cpu=x238[i]['v7k18a']['cpu']`**; no subprocess |
| y3-identity-join | `claude_y3_identity_join` | `618491c39` Dec 13 | `open('experiments/results/x105-policy-v7/run.jsonl')`, `result=r['x105']['result']`; no subprocess |

## The X238 → D21-10 link

D21-10's producer starts no worker. It reads X238's `w6/run.jsonl` and stores `x238[i]['v7k18a']['cpu']` as its `x238_v7k18a` reading. Its result string, "certified (correct)", is built from X238's `result`.

The source row, X238 line 2536 (`v7k18a`: certified, cdcl, 9.987), was re-read and equals the copied value. **D21-10's 9.987 s is X238's measurement, not a second one.**

## Labels that name other workers

**Five runs** use X238's runner and reuse its arm keys, so the key does not name the worker that ran:

| Run | `v7k17` ran | `v7k18a` ran |
|---|---|---|
| X232 | `claude_x240_v7k19` | `claude_x232_bubble_pre` |
| X238/b | (X238's v7k17) | `claude_x238b_v7k18b` |
| X248 | `claude_x247_v7k21b` | `claude_x248_gate_slice` |
| X255 | `claude_x248_gate_slice` | `claude_x255_canon_shape_first` |
| X260 | `claude_x248_gate_slice` | `claude_x260_lazy_split` |

- **X238 and X238/b are two separate runs.** Their `v7k17` arms, 9.675 and 9.771 s, are a true repeat of one worker. Their `v7k18a` keys, 9.987 and 9.805 s, are two different workers.
- **X255's "v7k17" at 10.014 s is X248's worker,** not v7k17.

## Controls on copies of the readings

| Control | Arm | Code-based | M23-09's CPU rule |
|---|---|---|---|
| **equal-time independent records:** X149 `v7k` set to 9.987 | X149 v7k (Dec 13) | documented execution | independent execution |
| | **X238 v7k18a (Dec 15)** | **documented execution** | **copy** (of X149, wrong) |
| | D21-10 x238_v7k18a | documented copy | copy |
| **rounded copy:** D21-10 written as 9.99 | **D21-10 x238_v7k18a** | **documented copy, value differs from source** | **independent execution** (wrong) |
| | X238 v7k18a | documented execution | independent execution |

- **The CPU rule fails both ways.** An equal CPU between two documented executions makes the later one a copy, and a rounded copy looks like a new execution.
- **The code-based class does not move.** In the rounded control it flags the copied value as differing from its source.

Near-equal readings already occur between documented separate workers:
- AA1 v7 8.563 and v7j 8.562;
- X149 v7j 8.579 and v7k 8.578.

## Limits

- **Documented means the code at the pin.** A producer that ran different code than its committed module would be misclassed. The commit order of producer modules and result files is not checked here.
- **The worker reports its own CPU.** The parent does not measure it.
