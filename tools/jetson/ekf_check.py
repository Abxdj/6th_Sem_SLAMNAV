#!/usr/bin/env python3
"""Compare raw /odom yaw with the EKF (/odometry/filtered) yaw in a bag: net change, total |yaw| travelled, per-sample
steps, max |yaw rate|. Usage: ekf_check.py <bag_dir> [t_from_s t_to_s]"""
import sys, math
import numpy as np
from pathlib import Path
from rosbags.highlevel import AnyReader
yaw = lambda q: math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
D = {'/odom': [], '/odometry/filtered': []}
with AnyReader([Path(sys.argv[1])]) as r:
    for c, t, raw in r.messages(connections=[c for c in r.connections if c.topic in D]):
        m = r.deserialize(raw, c.msgtype); D[c.topic].append((t * 1e-9, yaw(m.pose.pose.orientation), m.twist.twist.angular.z))
t0 = min(v[0][0] for v in D.values() if v)
for k, v in D.items():
    a = np.array(v)
    if len(sys.argv) > 3: a = a[(a[:, 0] - t0 >= float(sys.argv[2])) & (a[:, 0] - t0 <= float(sys.argv[3]))]
    if not len(a): print(k, 'no data'); continue
    st = np.degrees(np.arctan2(np.sin(np.diff(a[:, 1])), np.cos(np.diff(a[:, 1]))))
    net = math.degrees(math.atan2(math.sin(a[-1, 1] - a[0, 1]), math.cos(a[-1, 1] - a[0, 1])))
    print(f'{k}: n={len(a)} net yaw {net:.1f} deg, total |yaw| travelled {np.abs(st).sum():.0f} deg, max step {np.abs(st).max():.1f} deg, '
          f'steps > 5 deg: {int((np.abs(st) > 5).sum())}, max |yaw rate| field {math.degrees(np.abs(a[:, 2]).max()):.0f} deg/s')
