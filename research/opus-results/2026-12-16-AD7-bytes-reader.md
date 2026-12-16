# AD7 (claim falsified): No pure-Python reader parses the 80 MB orderings in ≤ 3 s. The best one, the clause body rewritten as JSON and parsed by the C json decoder, is 10–23 % faster than verify_model.read_dimacs (81.7 MB: 5.77 s vs 6.38 s) and identical on all 3,500 W6 sources. The floor is the creation of millions of Python int and list objects, not tokenising, so n = 155 / 160 orderings still cannot certify within 10 s by parsing faster alone

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AD7.

## Method (`experiments/claude_ad7_bytes_reader.py`, base `08e4927a`)

**Readers.** Each candidate falls back to read_dimacs on anything it does not handle:

| reader | method |
|---|---|
| read_dimacs (verify_model) | per line, decode to str, int() per token |
| x225_fast_read | per line on bytes, int() per token (X225) |
| lines_map | per line, `list(map(int, line.split()))` |
| bulk | header / comments removed, one `bytes.split()` and one `map(int)` over all tokens, clauses cut at the zeros (list comprehension) |
| bulk_index | bulk, with zeros found by `list.index` |
| json_bulk | each clause line `l1 l2 … 0` rewritten as `[l1,l2,…]` by bytes replacements, then one `json.loads` (C decoder). Used only when the clause count equals the line count and every line ends in ` 0` |

**Measured** in one session, host load 18.2–19.1, so the readers are comparable with each other but absolute CPU is inflated (AD9):
* equality of the clause lists with read_dimacs on all 3,500 W6 sources;
* median of 3 runs on AC5's orderings.

**Results file:** `run.json` `94acf502…`.

## Result

**W6 equality:** every reader returns read_dimacs's clause list on 3,500 / 3,500 sources (0 mismatches each).

**Median CPU (s):**

| ordering | MB | read_dimacs | x225 | lines_map | bulk | bulk_index | **json_bulk** | json gain |
|---|---|---|---|---|---|---|---|---|
| 52_renamed | 2.3 | 0.160 | 0.162 | 0.210 | 0.171 | 0.159 | 0.164 | −2 % |
| ord_130_renamed | 42.2 | 3.311 | 3.305 | 3.985 | 4.185 | 3.689 | **2.744** | 17 % |
| ord_140_renamed | 53.5 | 4.276 | 4.200 | 4.693 | 4.741 | 4.868 | **3.748** | 12 % |
| ord_150_renamed | 66.6 | 5.121 | 4.964 | 5.506 | 6.166 | 5.595 | **4.464** | 13 % |
| 155_drop_pred | 73.9 | 6.257 | 5.695 | 6.134 | 7.427 | 6.091 | **4.840** | 23 % |
| 160_transformed | 81.7 | 6.384 | 7.568 | 7.523 | 7.343 | 6.519 | **5.765** | 10 % |

## Reading

* **The ≤ 3 s claim fails by about 2×** at 80 MB. Cost is roughly linear in bytes: 70–80 ns / byte for json_bulk, 78–85 ns / byte for read_dimacs.
* **All readers build the same object graph:** one Python int per literal, small ints cached, larger ones allocated, plus one list per clause. Changing the tokeniser moves only 10–23 %.
* **Bulk splitting does not help.** A single split and map over ~20 M tokens is slower than per-line work (memory traffic), except when the C json decoder does the integer conversion.
* **Consequence for AC5's misses.** With json_bulk, one parse of the n = 155 / 160 inputs takes 4.8–5.8 s (at this load), and the ordering detector fired at 9.3–9.5 s after a 6.5–7.3 s parse. A ~1 s saving leaves no room for the proof. Getting there would need to avoid building a full clause list:
  * stream detection over the bytes;
  * keep literals packed in an `array('i')`;
  * or use a native parser.

  Each is a separate design change, outside this row's claim.
* **json_bulk is a safe drop-in** (identical on all of W6, with fallbacks) if a 10–20 % parse saving matters elsewhere.

## Files

* Code: `experiments/claude_ad7_bytes_reader.py`
* Results: `experiments/results/ad7-bytes-reader/run.json`
