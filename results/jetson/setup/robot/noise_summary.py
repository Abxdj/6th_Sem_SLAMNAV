#!/usr/bin/env python3
"""Summarise the noise test: per mode (labels map_* and loc_*), spread of the returns around their mean, and each
return vs that mode's start sample. Usage: noise_summary.py <csv>"""
import sys, csv, math, statistics as S
R = list(csv.DictReader(open(sys.argv[1])))
for mode in ('map', 'loc'):
    rr = [r for r in R if r['label'].startswith(mode + '_')]
    if len(rr) < 2: print(mode, ': fewer than 2 samples'); continue
    xs, ys = [float(r['x']) for r in rr], [float(r['y']) for r in rr]; yw = [float(r['yaw_deg']) for r in rr]
    mx, my = S.mean(xs), S.mean(ys); d = [math.hypot(a - mx, b - my) for a, b in zip(xs, ys)]
    st = rr[0]; dst = [math.hypot(float(r['x']) - float(st['x']), float(r['y']) - float(st['y'])) for r in rr[1:]]
    dyw = [abs((float(r['yaw_deg']) - float(st['yaw_deg']) + 180) % 360 - 180) for r in rr[1:]]
    print(f"{mode}: n={len(rr)} ({', '.join(r['label'] for r in rr)})")
    print(f"  x-y spread about mean: RMS {math.sqrt(S.mean(v * v for v in d)) * 1000:.1f} mm, max {max(d) * 1000:.1f} mm; yaw range {max(yw) - min(yw):.2f} deg")
    print(f"  returns vs start: x-y {', '.join(f'{v * 1000:.1f}' for v in dst)} mm; yaw {', '.join(f'{v:.2f}' for v in dyw)} deg")
