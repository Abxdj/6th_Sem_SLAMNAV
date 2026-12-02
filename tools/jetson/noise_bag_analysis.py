#!/usr/bin/env python3
"""Noise-test bag diagnosis: map->odom (slam_toolbox) and odom->base_footprint (EKF) from /tf; wheel /odom yaw rate.
Prints a time profile and the mark times; saves a plot. Usage: noise_bag_analysis.py <bag_dir> <marks_csv> <out_png>"""
import sys, math, csv
import numpy as np
from rosbags.highlevel import AnyReader
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
bag, marks, outp = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
yaw = lambda q: math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
mo, ob, od = [], [], []
with AnyReader([bag]) as r:
    for c, t, raw in r.messages(connections=[c for c in r.connections if c.topic in ('/tf', '/odom')]):
        m = r.deserialize(raw, c.msgtype)
        if c.topic == '/odom':
            od.append((t * 1e-9, m.pose.pose.position.x, m.pose.pose.position.y, yaw(m.pose.pose.orientation), m.twist.twist.linear.x, m.twist.twist.angular.z))
            continue
        for tr in m.transforms:
            p, q = tr.transform.translation, tr.transform.rotation; row = (t * 1e-9, p.x, p.y, yaw(q))
            if tr.header.frame_id == 'map' and tr.child_frame_id == 'odom': mo.append(row)
            elif tr.header.frame_id == 'odom' and tr.child_frame_id == 'base_footprint': ob.append(row)
mo, ob, od = np.array(mo), np.array(ob), np.array(od)
def at(A, t):
    i = min(max(np.searchsorted(A[:, 0], t), 0), len(A) - 1); return A[i]
def compose(t):
    a, b = at(mo, t), at(ob, t); c, s = math.cos(a[3]), math.sin(a[3])
    return a[1] + c * b[1] - s * b[2], a[2] + s * b[1] + c * b[2], math.degrees(math.atan2(math.sin(a[3] + b[3]), math.cos(a[3] + b[3])))
M = list(csv.DictReader(open(marks)))
print('marks:'); [print(' ', m['label'], f"{float(m['wall']):.1f}", m['x'], m['y'], m['yaw_deg']) for m in M]
t0 = float(M[0]['wall'])
moving = od[np.abs(od[:, 4]) + np.abs(od[:, 5]) > 0.02]
print(f'odom samples {len(od)}, moving {len(moving)}; first motion {moving[0, 0] - t0:.0f} s after map_start' if len(moving) else 'no motion')
segs = [(t0, float(M[1]['wall'])), (float(M[1]['wall']), float(M[2]['wall']))] if len(M) >= 3 else []
for k, (a, b) in enumerate(segs, 1):
    s = od[(od[:, 0] > a) & (od[:, 0] < b)]; mv = s[np.abs(s[:, 4]) + np.abs(s[:, 5]) > 0.02]
    if not len(mv): print(f'loop {k}: no motion'); continue
    dist = float(np.sum(np.hypot(np.diff(s[:, 1]), np.diff(s[:, 2]))))
    wz = np.abs(mv[:, 5]); vx = np.abs(mv[:, 4])
    print(f'loop {k}: {a - t0:.0f}-{b - t0:.0f} s, odom path {dist:.1f} m, |v| median {np.median(vx):.2f} max {vx.max():.2f} m/s, '
          f'|w| median {math.degrees(np.median(wz)):.0f} p95 {math.degrees(np.percentile(wz, 95)):.0f} max {math.degrees(wz.max()):.0f} deg/s, '
          f'odom yaw change {math.degrees(s[-1, 3] - s[0, 3]):.0f} deg')
    # map->odom correction jumps within the loop
    mm = mo[(mo[:, 0] > a) & (mo[:, 0] < b)]
    if len(mm) > 1:
        dj = np.hypot(np.diff(mm[:, 1]), np.diff(mm[:, 2])); dy = np.degrees(np.abs(np.diff(mm[:, 3])))
        print(f'        map->odom updates {len(mm)}; largest step {dj.max():.3f} m / {dy.max():.2f} deg')
fig, ax = plt.subplots(1, 2, figsize=(12, 5))
tt = np.arange(ob[0, 0], ob[-1, 0], 0.2); P = np.array([compose(t) for t in tt])
ax[0].plot(ob[:, 1], ob[:, 2], lw=0.8, label='odom -> base (EKF, wheel only)'); ax[0].plot(P[:, 0], P[:, 1], lw=0.8, label='map -> base (slam_toolbox)')
for m in M: ax[0].plot(float(m['x']) - 0.125, float(m['y']), 'k+'); ax[0].annotate(m['label'], (float(m['x']) - 0.125, float(m['y'])), fontsize=7)
ax[0].set_aspect('equal'); ax[0].legend(fontsize=7); ax[0].set_title('noise test paths (m)')
ax[1].plot(tt - t0, P[:, 2], lw=0.8, label='map yaw'); ax[1].plot(ob[:, 0] - t0, np.degrees(ob[:, 3]), lw=0.8, label='odom yaw')
[ax[1].axvline(float(m['wall']) - t0, color='k', lw=0.5) for m in M]; ax[1].legend(fontsize=7); ax[1].set_xlabel('s since map_start'); ax[1].set_ylabel('deg')
fig.tight_layout(); fig.savefig(outp, dpi=110); print('saved', outp)
