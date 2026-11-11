#!/usr/bin/env python3
"""J4 compare: cosine(laptop, Jetson) per KF id from the two nodes' descs.npz. Pass: all >= 0.999.
Usage: j4_compare.py <laptop.npz> <jetson.npz> <out_json> [extra json fields as k=v]"""
import sys, json, numpy as np
L, J = np.load(sys.argv[1]), np.load(sys.argv[2])
dl = dict(zip(L['ids'].astype(int).tolist(), L['descs'])); dj = dict(zip(J['ids'].astype(int).tolist(), J['descs']))
ids = sorted(set(dl) | set(dj)); rows = []
for i in ids:
    a, b = dl.get(i), dj.get(i)
    c = None if a is None or b is None else float(a @ b / np.linalg.norm(a) / np.linalg.norm(b))
    rows.append(dict(kf=i, cosine=c))
cs = [r['cosine'] for r in rows if r['cosine'] is not None]
out = dict(n_laptop=len(dl), n_jetson=len(dj), n_compared=len(cs), min_cosine=min(cs) if cs else None,
           threshold=0.999, passed=len(cs) == 20 and len(ids) == 20 and min(cs) >= 0.999, per_kf=rows)
out.update(dict(a.split('=', 1) for a in sys.argv[4:]))
json.dump(out, open(sys.argv[3], 'w'), indent=1)
print({k: v for k, v in out.items() if k != 'per_kf'})
