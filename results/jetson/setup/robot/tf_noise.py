#!/usr/bin/env python3
"""Sample the LiDAR reference pose (TF map -> laser) at 20 Hz while the robot stands still; write CSV and print the
spread (static noise of the reference). Usage: tf_noise.py <seconds> <out_csv> [target_frame=laser]"""
import sys, time, math, csv
import rclpy
from rclpy.node import Node
from rclpy.time import Time
import tf2_ros
DUR, OUT = float(sys.argv[1]), sys.argv[2]; TGT = sys.argv[3] if len(sys.argv) > 3 else 'laser'
rclpy.init(); n = Node('slamnav_tf_noise'); buf = tf2_ros.Buffer(); tf2_ros.TransformListener(buf, n)
rows = []; t0 = time.time(); nxt = t0
while time.time() - t0 < DUR:
    rclpy.spin_once(n, timeout_sec=0.01)
    if time.time() >= nxt:
        nxt += 0.05
        try:
            tr = buf.lookup_transform('map', TGT, Time())
            q = tr.transform.rotation; yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
            st = tr.header.stamp.sec + tr.header.stamp.nanosec * 1e-9
            rows.append((time.time(), st, tr.transform.translation.x, tr.transform.translation.y, tr.transform.translation.z, yaw))
        except Exception as e:
            pass
with open(OUT, 'w') as f:
    w = csv.writer(f); w.writerow(['wall', 'tf_stamp', 'x', 'y', 'z', 'yaw']); w.writerows(rows)
if len(rows) < 5: print('map ->', TGT, ': too few samples', len(rows)); sys.exit(1)
import statistics as S
xs, ys, yw = [r[2] for r in rows], [r[3] for r in rows], [r[5] for r in rows]
mx, my = S.mean(xs), S.mean(ys); d = [math.hypot(x - mx, y - my) for x, y in zip(xs, ys)]
uniq = len({r[1] for r in rows})
print(f'map -> {TGT}: n={len(rows)} distinct_tf_stamps={uniq} mean=({mx:.4f}, {my:.4f}) m, yaw {math.degrees(S.mean(yw)):.2f} deg')
print(f'  std x {S.pstdev(xs)*1000:.1f} mm, y {S.pstdev(ys)*1000:.1f} mm, yaw {math.degrees(S.pstdev(yw)):.3f} deg; '
      f'RMS radial deviation {math.sqrt(S.mean([v*v for v in d]))*1000:.1f} mm, max {max(d)*1000:.1f} mm; range yaw {math.degrees(max(yw)-min(yw)):.3f} deg')
