# Z20-13 — a header-size trigger cannot help the Graeco or Golomb gates. Graeco fires only on large sources (140k–280k clauses), and Golomb's fired sources (682–118k clauses) overlap the Langford / exactly-one sources the gates must decline (42k–291k clauses) and AS5's 32 large non-gate sources. No variant is frozen; the measured decline cost on large non-family inputs (nonogram 1.8 s, costas 1.2 s on Langford 38) needs a cheaper structural pre-test, not a size bound

Task (todo.md Z20-13): does a size trigger (header variables) also help the Graeco and Golomb gates, as it did for Skyscraper (Y20-13)? Report a header-size table for each gate's fired sources, a variant and a paired run.

## Method (no new solver run; DIMACS headers of committed panels)

- **Fired sources.** The headers (variables, clauses) of every source on which a v7k42 gate fired: AS5 under v7k46 (Z20-01), AT9's four and AS11's two.
- **Compared against:**
  - every AS5 source not decided by a gate (270);
  - the Langford n = 33–38 and Y20-22 exactly-one sources that the gates must decline.
- **Decline cost.** From Z20-17's pre-run trace on Langford 38.

## Results

| Gate | Fired sources | Header variables | Header clauses |
|---|---|---|---|
| mycielski | 4 | 10–235 | 20–1,697 |
| latin | 10 | 64–512 | 466–7,836 |
| costas | 11 | 186–3,856 | 842–49,472 |
| **golomb** | 7 | 150–4,859 | **682–117,658** |
| nonogram | 6 | 65–3,393 | 380–**318,262** |
| **graeco** | 6 | 1,024–1,458 | **140,176–280,440** |
| *not decided by a gate (AS5)* | 270 | up to 32,992 | up to 302,932 (32 with ≥ 60k) |
| *Langford 33–38 / exactly-one (decline required)* | — | 364–3,843 | 42,056–290,720 |

**Why a size trigger cannot separate them.**

- **Graeco** fires only on large sources, and AT9 needs it (v7k23 decides none of AT9). A maximum-size trigger would remove exactly its gains. A minimum-size trigger (≥ 140k clauses) would still run it on Langford 37 / 38, complete 19 / 20 and AS5's large non-gate sources.
- **Golomb** fires from 682 to 117,658 clauses (AS11 m = 12). Its range covers Langford 33 / 34 (116k / 127k clauses) and most of the exactly-one sources.
- By **variables**, Graeco's 1,024–1,458 lie inside the Langford / exactly-one range (364–3,843) and within the non-gate range.
- **Skyscraper differed (Y20-13):** its gains were all small (≤ 5,000 variables) and its losses all large, so a bound separated them.

**Where the decline cost goes (Langford 38, 179k clauses; Z20-17 pre-run trace).**

| Stage | CPU |
|---|---|
| shared parse + costas | 1.16 s |
| latin | 0.16 s |
| golomb | 0.31 s |
| mycielski | 0.18 s |
| **nonogram** | **1.80 s** |
| graeco | 0.76 s |
| total | 4.37 s |

Graeco and Golomb together cost 1.07 s here. The large items are nonogram's decline and the parse plus costas. A size trigger on Graeco / Golomb would save at most 1.07 s on such inputs, and only by giving up AT9 / AS11.

**Answer: no.** The header-size table shows no bound that keeps Graeco's and Golomb's gains and skips the inputs they must decline, so no variant was frozen. The cost that matters for Z20-17 is the total decline time of the chain on large non-family inputs. A structural pre-test shared by the gates (for example "every clause is a binary exclusion or one long exactly-one clause", which identifies Langford / exactly-one encodings before any gate runs) is the more promising lever.

Data: DIMACS headers of the sources in `experiments/results/z20-01-v7k46/as5/run.jsonl`, AT9, AS11, V20-20 and Y20-22 (scratch copies of the committed manifests' bytes).
