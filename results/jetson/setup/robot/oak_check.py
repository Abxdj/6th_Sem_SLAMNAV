#!/usr/bin/env python3
"""OAK left-camera checks: image size/encoding, header stamp vs host receive time (host-time check), camera_info, IMU msgs.
Usage: oak_check.py [seconds]"""
import sys, time, statistics, rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image, CameraInfo, Imu
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 10.0
rclpy.init(); n = Node('slamnav_oak_check')
lat, stamps, info, nimu, fmt = [], [], [], [0], {}
def on_img(m):
    t = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9; now = time.time()
    lat.append(now - t); stamps.append(t); fmt.update(w=m.width, h=m.height, enc=m.encoding, frame=m.header.frame_id, step=m.step)
def on_info(m):
    if not info: info.append(m)
def on_imu(m): nimu[0] += 1
from rclpy.qos import qos_profile_sensor_data
n.create_subscription(Image, '/oak/left/image_raw', on_img, qos_profile_sensor_data)
n.create_subscription(CameraInfo, '/oak/left/camera_info', on_info, qos_profile_sensor_data)
n.create_subscription(Imu, '/oak/imu/data', on_imu, qos_profile_sensor_data)
t0 = time.time()
while time.time() - t0 < DUR: rclpy.spin_once(n, timeout_sec=0.1)
dt = [b - a for a, b in zip(stamps, stamps[1:])]
print('image', fmt, 'n', len(stamps), 'rate_from_stamps_hz %.2f' % (1 / statistics.median(dt)) if dt else '')
print('stamp age at receipt (host now - header stamp) s: min %.4f median %.4f max %.4f' % (min(lat), statistics.median(lat), max(lat)) if lat else 'no images')
print('gaps > 1.5/30 s:', sum(1 for d in dt if d > 1.5 / 30), 'max gap s %.4f' % max(dt) if dt else '')
if info:
    i = info[0]; print('camera_info', i.width, i.height, i.distortion_model, 'D', [round(x, 5) for x in i.d], 'K', [round(x, 2) for x in i.k], 'frame', i.header.frame_id)
print('imu msgs', nimu[0])
