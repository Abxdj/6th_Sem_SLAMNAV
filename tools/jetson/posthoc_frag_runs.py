#!/usr/bin/env python3
"""Thin wrapper over the FROZEN tools/proposal_v2/posthoc_frag.py (md5 610bdb7a...), for run dirs outside the laptop's
hardcoded RUNS/PARTS (the Jetson runs). It imports the frozen module unchanged and calls its own run() on each dir;
no classification logic lives here. Per run it adds only cross = ('cross' in the run's merge classes), the same
expression posthoc_frag.main() uses.

Usage: posthoc_frag_runs.py <out_json> <run_dir> [<run_dir> ...]
"""
import sys, os, json, hashlib

FROZEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'proposal_v2', 'posthoc_frag.py')
FROZEN_MD5 = '610bdb7afcade9ba4d54b8db36e8d92a'

md5 = hashlib.md5(open(FROZEN, 'rb').read()).hexdigest()
if md5 != FROZEN_MD5:
    sys.exit(f'posthoc_frag.py md5 {md5} != frozen {FROZEN_MD5}')
sys.path.insert(0, os.path.dirname(os.path.abspath(FROZEN)))
import posthoc_frag  # noqa: E402

out = {'note': 'POST HOC classification via frozen posthoc_frag.run()', 'posthoc_frag_md5': md5, 'runs': {}}
for r in sys.argv[2:]:
    R = posthoc_frag.run(r.rstrip('/'))
    c = [m['cls'] for m in R['merges']]
    out['runs'][os.path.basename(r.rstrip('/'))] = dict(R, any_merge=len(c) > 0, cross=('cross' in c))
json.dump(out, open(sys.argv[1], 'w'), indent=1)
for n, R in out['runs'].items():
    print(n, f"any={R['any_merge']} cross={R['cross']} merges={len(R['merges'])} finished={R['n_merge_finished']} method={R['method']}")
