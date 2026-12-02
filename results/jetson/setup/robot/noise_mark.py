#!/usr/bin/env python3
"""Noise test (PLAN_ROBOT §11.2): with the robot stopped on the tape mark, sample TF map -> laser at 20 Hz for 3 s and
append the mean (x, y, yaw) to a CSV with a label. Usage: noise_mark.py <csv> <label>   (label e.g. map_start, map_ret1)"""
import sys, time, math, os, csv, statistics as S
import rclpy
from rclpy.node import Node
from rclpy.time import Time
import tf2_ros
out, label = sys.argv[1], sys.argv[2]
rclpy.init(); n = Node('slamnav_noise_mark'); buf = tf2_ros.Buffer(); tf2_ros.TransformListener(buf, n)
rows, t0, nxt = [], time.time(), time.time() + 1.0          # 1 s to fill the TF buffer, then 3 s of samples
while time.time() - t0 < 4.0:
    rclpy.spin_once(n, timeout_sec=0.01)
    if time.time() >= nxt:
        nxt += 0.05
        try:
            tr = buf.lookup_transform('map', 'laser', Time()); q = tr.transform.rotation
            rows.append((tr.transform.translation.x, tr.transform.translation.y,
                         math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))))
        except Exception: pass
if not rows: sys.exit('no map -> laser transform')
x, y = S.mean(r[0] for r in rows), S.mean(r[1] for r in rows)
yaw = math.atan2(S.mean(math.sin(r[2]) for r in rows), S.mean(math.cos(r[2]) for r in rows))
new = not os.path.exists(out)
with open(out, 'a') as f:
    w = csv.writer(f)
    if new: w.writerow(['wall', 'label', 'n', 'x', 'y', 'yaw_deg'])
    w.writerow([f'{time.time():.3f}', label, len(rows), f'{x:.4f}', f'{y:.4f}', f'{math.degrees(yaw):.3f}'])
print(f'{label}: n={len(rows)} x={x:.4f} y={y:.4f} yaw={math.degrees(yaw):.2f} deg')
