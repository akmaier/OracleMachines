# W107: shared-state mutation in input generators

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W107.

* **Code:**
  * [`experiments/claude_w107_generator_state.py`](../../experiments/claude_w107_generator_state.py)
    (the dynamic audit);
  * the fixes in `claude_w23_local_exclusions.py` and
    `claude_w24_heldout_union.py`.
* **Output:** [`run.json`](../../experiments/results/w107-generator-state/run.json)

## Trigger

W67's first freeze crashed with `KeyError: 'binary'` in W59's generator.

* Earlier in the same process, W34's inputs had been generated. Those
  include W24's.
* W24's generator clears `W21.ENC`, the shared at-most-one encoder table,
  leaves only `adder` and `order` in it, and never restores it.
* W67 now restores the table itself, so its frozen inputs were not
  affected.

## Audit

The audit is dynamic. For each generator, it snapshots every loaded
`experiments.*` module: attribute identities, plus the contents of dict,
list and set attributes. It then calls the generator and diffs the
snapshot.

A static grep was impractical: it finds hundreds of attribute
assignments, most of them patches restored in `finally` blocks.

| generator | module state changed and not restored |
|---|---|
| W21.items | none |
| W45.items | none |
| W59.items | none |
| W10.items | none |
| W27.items | none |
| **W24.presentations** | **`claude_w21_heldout_amo.ENC`** |

**Source of the mutation.** Two code paths inside W24's presentations
clear the table:

* **`W23.instances()`**, called by W24;
* **W24's own W22 block.**

W22's module also clears the table, in code that W24 does not call.

## Fixes

* **`W23.instances`** now saves `W21.ENC`, clears and refills it as
  before, and restores it in a `finally` block.
* **`W24.presentations`** saves the table at its start and restores it in
  a `finally` block.
* **The outputs are unchanged by construction,** because the table is
  restored only after its last use. Verified:
  * W24's 468 presentations hash exactly as in W34's frozen manifest;
  * after either call, `W21.ENC` equals its state before the call.
* **No frozen manifest hashes `claude_w22`, `claude_w23` or `claude_w24`
  modules,** so no freeze is invalidated. The running W67 process imported
  the old modules and is unaffected.

## Order dependence of the existing manifests

* **W34:** generates V85's inputs, then W24's, then W27's. W27 does not
  use `W21.ENC`, so W34's hashes are order-independent. This is the check
  above.
* **W67:** restores `W21.ENC` explicitly before W59's inputs.
* **No other manifest** generates W21-based inputs after W24 in one
  process.

## Remaining

W22's module still clears `W21.ENC` in its `main()`. That only matters if
it is imported and run inside another driver. It is not fixed here, and is
recorded.
