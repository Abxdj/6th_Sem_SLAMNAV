#!/usr/bin/env python3
"""Odometry diagnostic: raw wheel ticks vs /odom. Usage: odom_diag.py <bag_dir> <out_png>
Robot config (arjuna_odometry_config.yaml): wheel radius 0.0625 m, 740 ticks/rev, track 0.4 m; odometry uses FL/FR ticks.
Plausible |dticks| per 50 ms sample at 0.5 m/s max: ~47."""
import sys, math
import numpy as np
from pathlib import Path
from rosbags.highlevel import AnyReader
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
bag, outp = Path(sys.argv[1]), sys.argv[2]
R, TPR, TW = 0.0625, 740, 0.4; M_PER_TICK = 2 * math.pi * R / TPR
yaw = lambda q: math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
ticks = {k: [] for k in ('FL', 'FR', 'BL', 'BR')}; od, cmd = [], []
with AnyReader([bag]) as r:
    want = [c for c in r.connections if c.topic in ('/FL_ticks', '/FR_ticks', '/BL_ticks', '/BR_ticks', '/odom', '/cmd_vel')]
    for c, t, raw in r.messages(connections=want):
        m = r.deserialize(raw, c.msgtype); ts = t * 1e-9
        if c.topic.endswith('_ticks'): ticks[c.topic[1:3]].append((ts, m.data))
        elif c.topic == '/odom': od.append((ts, m.pose.pose.position.x, m.pose.pose.position.y, yaw(m.pose.pose.orientation), m.twist.twist.linear.x, m.twist.twist.angular.z))
        else: cmd.append((ts, m.linear.x, m.angular.z))
od = np.array(od); t0 = od[0, 0]
print(f'duration {od[-1, 0] - t0:.0f} s; cmd_vel msgs {len(cmd)}:', [(round(a - t0, 1), round(b, 2), round(c, 2)) for a, b, c in cmd])
T = {k: np.array(v) for k, v in ticks.items()}
for k, a in T.items():
    d = np.diff(a[:, 1]); big = np.abs(d) > 100
    print(f'{k}: n={len(a)} first {int(a[0, 1])} last {int(a[-1, 1])} net {int(a[-1, 1] - a[0, 1])} ticks = {(a[-1, 1] - a[0, 1]) * M_PER_TICK:.3f} m; '
          f'|d| max {int(np.abs(d).max())}, samples with |d|>100: {int(big.sum())}, sign flips of nonzero d: {int(np.sum(np.diff(np.sign(d[d != 0])) != 0))}')
    if big.any(): print('    big jumps (t, d):', [(round(a[i + 1, 0] - t0, 2), int(d[i])) for i in np.where(big)[0][:8]])
L = T['FL'][:, 1] - T['FL'][0, 1]; Rr = T['FR'][:, 1] - T['FR'][0, 1]; n = min(len(L), len(Rr))
dist = (L[n - 1] + Rr[n - 1]) / 2 * M_PER_TICK; dyaw = (Rr[n - 1] - L[n - 1]) * M_PER_TICK / TW
print(f'from FL/FR ticks: forward {dist:.3f} m, yaw {math.degrees(dyaw):.1f} deg (diff-drive formula, track {TW})')
print(f'/odom: start ({od[0, 1]:.3f}, {od[0, 2]:.3f}, {math.degrees(od[0, 3]):.1f} deg) end ({od[-1, 1]:.3f}, {od[-1, 2]:.3f}, {math.degrees(od[-1, 3]):.1f} deg); '
      f'net {math.hypot(od[-1, 1] - od[0, 1], od[-1, 2] - od[0, 2]):.3f} m, yaw change {math.degrees(math.atan2(math.sin(od[-1, 3] - od[0, 3]), math.cos(od[-1, 3] - od[0, 3]))):.1f} deg')
path = float(np.sum(np.hypot(np.diff(od[:, 1]), np.diff(od[:, 2]))))
dy = np.degrees(np.abs(np.arctan2(np.sin(np.diff(od[:, 3])), np.cos(np.diff(od[:, 3])))))
print(f'/odom path length {path:.2f} m; total |yaw| travelled {dy.sum():.0f} deg; |v| max {np.abs(od[:, 4]).max():.2f} m/s; |w| max {math.degrees(np.abs(od[:, 5]).max()):.0f} deg/s; '
      f'odom samples with |w|>180 deg/s: {int((np.degrees(np.abs(od[:, 5])) > 180).sum())}')
# /odom rate vs ticks rate: per-step yaw jumps
big = np.where(dy > 5)[0]
print('odom per-sample yaw steps > 5 deg:', len(big), [(round(od[i + 1, 0] - t0, 2), round(float(dy[i]), 1)) for i in big[:10]])
fig, ax = plt.subplots(3, 1, figsize=(11, 8), sharex=True)
for k, a in T.items(): ax[0].plot(a[:, 0] - t0, a[:, 1] - a[0, 1], lw=0.8, label=k)
ax[0].set_ylabel('ticks (rel)'); ax[0].legend(fontsize=7)
ax[1].plot(od[:, 0] - t0, np.degrees(od[:, 3]), lw=0.8); ax[1].set_ylabel('/odom yaw (deg)')
ax[2].plot(od[:, 0] - t0, od[:, 4], lw=0.6, label='v'); ax[2].plot(od[:, 0] - t0, od[:, 5], lw=0.6, label='w (rad/s)'); ax[2].set_ylabel('/odom twist'); ax[2].legend(fontsize=7)
for a in ax:
    for c in cmd: a.axvline(c[0] - t0, color='k', lw=0.3)
ax[2].set_xlabel('s'); fig.tight_layout(); fig.savefig(outp, dpi=110); print('saved', outp)
