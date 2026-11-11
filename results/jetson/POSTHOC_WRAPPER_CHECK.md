# posthoc_frag wrapper equivalence check (2026-11-11, laptop)

- **Frozen script:** `tools/proposal_v2/posthoc_frag.py`, md5 `610bdb7afcade9ba4d54b8db36e8d92a`. Not edited.
- **Wrapper:** `tools/jetson/posthoc_frag_runs.py`, md5 `bed96bc1f5b8491d77d4e45366a49cdb`. It verifies the frozen md5, imports the module and calls its own `run()` on given run dirs; it adds only `cross = 'cross' in classes` (the expression `main()` uses).
- **Check:** original run as `posthoc_frag.py <out>` over all laptop runs (exit 0); wrapper run on two Part E runs. The wrapper's per-run record (minus its two added fields) was compared with the original's `parts.E.pairs.XE_MH0205.runs[<run>]` by dict equality.

| run | result | merges (src, class) | cross |
|---|---|---|---|
| XE_MH0205_r1_resnet18 | IDENTICAL | (ext, cross) | True |
| XE_MH0205_r1_none | IDENTICAL | none | False |

The original's MH0205 arm counts are unchanged: none 0/10, load_only 0/10, resnet18 10/10 cross-session.
